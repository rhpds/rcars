"""PostgreSQL + pgvector database layer for RCARS v2."""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from urllib.parse import urlsplit
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

import structlog

from rcars.config import STAGE_PRIORITY
from rcars.services.analysis_identity import donor_matches_commit, donor_matches_content
from rcars.services.retirement import retirement_label
from rcars.services.showroom_source import (
    ResolvedShowroom, analysis_artifacts_complete, content_owner,
    effective_analysis_source, effective_showroom_source, item_family_key, KNOWN_STAGES,
    signature_matches_source,
)

logger = structlog.get_logger()

SCHEMA_SQL = """
-- ═══════════════════════════════════════════════════════════════════
-- content_entities — universal entity registry (replaces catalog_items)
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS content_entities (
    content_id      TEXT PRIMARY KEY,
    source          TEXT NOT NULL,
    content_type    TEXT NOT NULL,
    is_hands_on     BOOLEAN NOT NULL DEFAULT FALSE,

    display_name    TEXT NOT NULL,
    summary         TEXT,
    products_json   JSONB,
    topics_json     JSONB,
    audience_json   JSONB,
    difficulty      TEXT,

    retired_at      TIMESTAMPTZ,
    retirement_reason TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ce_source ON content_entities(source);
CREATE INDEX IF NOT EXISTS idx_ce_content_type ON content_entities(content_type);
CREATE INDEX IF NOT EXISTS idx_ce_retired ON content_entities(retired_at);
CREATE INDEX IF NOT EXISTS idx_ce_products ON content_entities USING gin(products_json);

-- ═══════════════════════════════════════════════════════════════════
-- babylon_items — Babylon-specific extension (1:1 with content_entities)
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS babylon_items (
    content_id      TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,
    ci_name         TEXT NOT NULL UNIQUE,

    category        TEXT,
    stage           TEXT,
    catalog_namespace TEXT,
    is_prod         BOOLEAN DEFAULT FALSE,
    is_published    BOOLEAN DEFAULT FALSE,
    published_ci_name TEXT,
    base_ci_name    TEXT,

    showroom_url    TEXT,
    showroom_ref    TEXT,
    content_path    TEXT,
    showroom_url_override TEXT,

    is_agd_v2       BOOLEAN DEFAULT FALSE,
    agd_config      TEXT,
    cloud_provider  TEXT,
    ocp_version     TEXT,
    os_image        TEXT,
    worker_instance_count TEXT,
    control_plane_instance_count TEXT,
    instances_json  JSONB,

    keywords        TEXT[],
    description     TEXT,
    owners_json     JSONB,
    icon_url        TEXT,
    last_crd_update TIMESTAMPTZ,
    last_refreshed  TIMESTAMPTZ DEFAULT NOW(),

    scan_status     TEXT NOT NULL DEFAULT 'not_scanned',
    scan_error_class TEXT,
    scan_error      TEXT,
    scan_failed_at  TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_bi_ci_name ON babylon_items(ci_name);
CREATE INDEX IF NOT EXISTS idx_bi_stage ON babylon_items(stage);
CREATE INDEX IF NOT EXISTS idx_bi_is_prod ON babylon_items(is_prod);
CREATE INDEX IF NOT EXISTS idx_bi_showroom_url ON babylon_items(showroom_url);
CREATE INDEX IF NOT EXISTS idx_bi_cloud_provider ON babylon_items(cloud_provider);
CREATE INDEX IF NOT EXISTS idx_bi_category ON babylon_items(category);

-- ═══════════════════════════════════════════════════════════════════
-- showroom_analysis — re-keyed from ci_name to content_id
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS showroom_analysis (
    content_id              TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,

    summary                 TEXT,
    products_json           JSONB,
    topics_json             JSONB,
    audience_json           JSONB,
    difficulty              TEXT,
    content_hash            TEXT,
    last_analyzed           TIMESTAMPTZ,
    is_stale                BOOLEAN DEFAULT FALSE,
    stale_commit            TEXT,

    content_type            TEXT,
    modules_json            JSONB,
    learning_objectives_json JSONB,
    estimated_duration_min  INTEGER,
    curated_duration_min    INTEGER CHECK (curated_duration_min >= 0),
    format_suitability_json JSONB,
    use_cases_json          JSONB,

    last_repo_commit        TEXT,
    last_repo_updated       TIMESTAMPTZ,

    enrichment_review_needed BOOLEAN DEFAULT FALSE,
    review_reasons           JSONB,
    notes                   TEXT
);

-- ═══════════════════════════════════════════════════════════════════
-- embeddings — re-keyed, new content_type and source columns
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS embeddings (
    id              SERIAL PRIMARY KEY,
    content_id      TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    content_type    TEXT NOT NULL,
    source          TEXT NOT NULL,
    embed_type      TEXT NOT NULL,
    module_title    TEXT,
    content_text    TEXT,
    embedding       vector(768)
);

CREATE INDEX IF NOT EXISTS idx_emb_content_id ON embeddings(content_id);
CREATE INDEX IF NOT EXISTS idx_emb_content_type ON embeddings(content_type);
CREATE INDEX IF NOT EXISTS idx_emb_embed_type ON embeddings(embed_type);

-- ═══════════════════════════════════════════════════════════════════
-- performance_channels — replaces reporting_metrics
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS performance_channels (
    id                      SERIAL PRIMARY KEY,
    content_id              TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    channel                 TEXT NOT NULL,

    provisions              INTEGER DEFAULT 0,
    unique_users            INTEGER DEFAULT 0,
    requests                INTEGER DEFAULT 0,
    page_views              INTEGER DEFAULT 0,
    downloads               INTEGER DEFAULT 0,
    experiences             INTEGER DEFAULT 0,

    pipeline_touched        NUMERIC,
    closed_amount           NUMERIC,
    marketing_spend         NUMERIC,
    total_cost              NUMERIC,
    avg_cost_per_provision  NUMERIC,
    success_ratio           NUMERIC,

    first_activity          DATE,
    last_activity           DATE,

    windowed_metrics        JSONB DEFAULT '{}'::jsonb,

    synced_at               TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(content_id, channel)
);

CREATE INDEX IF NOT EXISTS idx_pc_content_id ON performance_channels(content_id);
CREATE INDEX IF NOT EXISTS idx_pc_channel ON performance_channels(channel);

-- ═══════════════════════════════════════════════════════════════════
-- performance_scores — per-item scores and windowed metrics
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS performance_scores (
    content_id      TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,
    performance_score INTEGER NOT NULL DEFAULT 0,
    score_breakdown JSONB,
    channel_scores  JSONB,
    computed_at     TIMESTAMPTZ DEFAULT NOW(),
    ignored_until   DATE
);

CREATE INDEX IF NOT EXISTS idx_ps_score ON performance_scores(performance_score DESC);

-- ═══════════════════════════════════════════════════════════════════
-- retirement_workflow — re-keyed from catalog_base_name to content_id
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS retirement_workflow (
    content_id          TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,
    status              TEXT NOT NULL DEFAULT 'reviewed',
    step_reviewed_at    TIMESTAMPTZ,
    step_reviewed_by    TEXT,
    step_approved_at    TIMESTAMPTZ,
    step_approved_by    TEXT,
    approval_reason     TEXT,
    approval_snapshot   JSONB,
    step_notified_at    TIMESTAMPTZ,
    step_notified_by    TEXT,
    step_started_at     TIMESTAMPTZ,
    step_started_by     TEXT,
    retirement_target_date DATE,
    step_retired_at     TIMESTAMPTZ,
    replacement_ci      TEXT,
    replacement_name    TEXT,
    curator_notes       TEXT,
    jira_key            TEXT,
    jira_project        TEXT NOT NULL DEFAULT 'RHDPCD',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_rw_status ON retirement_workflow(status);

-- ═══════════════════════════════════════════════════════════════════
-- nonprod_usage — usage metrics for items without a prod stage
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS nonprod_usage (
    content_id        TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,
    catalog_base_name TEXT NOT NULL,
    provisions        INTEGER DEFAULT 0,
    requests          INTEGER DEFAULT 0,
    experiences       INTEGER DEFAULT 0,
    unique_users      INTEGER DEFAULT 0,
    success_ratio     REAL DEFAULT 0,
    failure_ratio     REAL DEFAULT 0,
    first_provision   TEXT,
    last_provision    TEXT,
    windowed_metrics  JSONB DEFAULT '{}'::jsonb,
    ignored_until     DATE,
    synced_at         TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_nu_base_name ON nonprod_usage(catalog_base_name);

-- ═══════════════════════════════════════════════════════════════════
-- overlap_candidates — deterministic structured matching
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS overlap_candidates (
    id SERIAL PRIMARY KEY,
    content_id_a TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    content_id_b TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    shared_products INTEGER NOT NULL DEFAULT 0,
    shared_topics INTEGER NOT NULL DEFAULT 0,
    content_hash_a TEXT,
    content_hash_b TEXT,
    llm_assessment JSONB,
    assessed_at TIMESTAMPTZ,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(content_id_a, content_id_b)
);
CREATE INDEX IF NOT EXISTS idx_overlap_candidates_a ON overlap_candidates(content_id_a);
CREATE INDEX IF NOT EXISTS idx_overlap_candidates_b ON overlap_candidates(content_id_b);
CREATE INDEX IF NOT EXISTS idx_overlap_candidates_assessed ON overlap_candidates(assessed_at);

-- ═══════════════════════════════════════════════════════════════════
-- portfolio_architectures — OSSPA extension (1:1 with content_entities)
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS portfolio_architectures (
    content_id          TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,
    ppid                INTEGER NOT NULL UNIQUE,
    pa_name             TEXT,
    verticals           TEXT[],
    solutions           TEXT[],
    detail_page         TEXT,
    image_url           TEXT,
    is_live             BOOLEAN DEFAULT FALSE,
    show_in_catalog     BOOLEAN DEFAULT FALSE,
    last_manifest_sync  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pa_ppid ON portfolio_architectures(ppid);

-- ═══════════════════════════════════════════════════════════════════
-- architecture_analysis — LLM output for portfolio architectures
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS architecture_analysis (
    content_id                  TEXT PRIMARY KEY REFERENCES content_entities(content_id) ON DELETE CASCADE,

    -- Shared contract (feeds triage, embeddings, content_entities denormalization)
    summary                     TEXT,
    products_json               JSONB,
    topics_json                 JSONB,
    audience_json               JSONB,
    difficulty                  TEXT,
    content_hash                TEXT,
    last_analyzed               TIMESTAMPTZ,
    is_stale                    BOOLEAN DEFAULT FALSE,
    stale_commit                TEXT,

    -- Architecture-specific
    solution_areas_json         JSONB,
    use_cases_json              JSONB,
    key_components_json         JSONB,
    detailed_topics_json        JSONB,
    recommender_audience_json   JSONB,
    asset_type                  TEXT,

    -- Curator
    enrichment_review_needed    BOOLEAN DEFAULT FALSE,
    review_reasons              JSONB,
    notes                       TEXT
);

-- ═══════════════════════════════════════════════════════════════════
-- babylon_item_workloads — re-keyed from ci_name to content_id
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS babylon_item_workloads (
    id SERIAL PRIMARY KEY,
    content_id TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    workload_fqcn TEXT NOT NULL,
    workload_role TEXT NOT NULL,
    workload_collection TEXT,
    UNIQUE(content_id, workload_fqcn)
);

CREATE INDEX IF NOT EXISTS idx_biw_content_id ON babylon_item_workloads(content_id);
CREATE INDEX IF NOT EXISTS idx_biw_workload_role ON babylon_item_workloads(workload_role);
CREATE INDEX IF NOT EXISTS idx_biw_workload_collection ON babylon_item_workloads(workload_collection);

-- ═══════════════════════════════════════════════════════════════════
-- babylon_item_acl_groups — re-keyed from ci_name to content_id
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS babylon_item_acl_groups (
    id SERIAL PRIMARY KEY,
    content_id TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    group_name TEXT NOT NULL,
    UNIQUE(content_id, group_name)
);

CREATE INDEX IF NOT EXISTS idx_biacl_content_id ON babylon_item_acl_groups(content_id);
CREATE INDEX IF NOT EXISTS idx_biacl_group_name ON babylon_item_acl_groups(group_name);

-- ═══════════════════════════════════════════════════════════════════
-- Independent reference tables
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS workload_aliases (
    id SERIAL PRIMARY KEY,
    product_name TEXT NOT NULL,
    alias TEXT NOT NULL UNIQUE,
    added_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_wa_product_name ON workload_aliases(product_name);

-- ═══════════════════════════════════════════════════════════════════
-- infrastructure — unified workload roles + base configs catalog
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS infrastructure (
    role_name   TEXT PRIMARY KEY,
    fqcn        TEXT,
    collection  TEXT,
    type        TEXT NOT NULL,
    description TEXT,
    products    JSONB DEFAULT '[]',
    capabilities JSONB DEFAULT '[]',
    category    TEXT,
    requires    JSONB DEFAULT '[]',
    source_sha  TEXT,
    scanned_at  TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_infrastructure_type ON infrastructure(type);
CREATE INDEX IF NOT EXISTS idx_infrastructure_category ON infrastructure(category);

-- ponytail: FK dropped globally so infrastructure embeddings (keyed by role_name) can coexist.
-- Orphan risk: content_entity deletions no longer cascade. Separate infra_embeddings table if orphans matter.
ALTER TABLE embeddings DROP CONSTRAINT IF EXISTS embeddings_content_id_fkey;

-- ═══════════════════════════════════════════════════════════════════
-- enrichment_tags — re-keyed from ci_name to content_id
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS enrichment_tags (
    id SERIAL PRIMARY KEY,
    content_id TEXT NOT NULL REFERENCES content_entities(content_id) ON DELETE CASCADE,
    tag_type TEXT NOT NULL,
    tag_value TEXT NOT NULL,
    added_by TEXT,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(content_id, tag_type, tag_value)
);

CREATE INDEX IF NOT EXISTS idx_et_content_id ON enrichment_tags(content_id);

-- ═══════════════════════════════════════════════════════════════════
-- Operational tables (recreated empty, unchanged structure)
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS analysis_log (
    id SERIAL PRIMARY KEY,
    ci_name TEXT,
    action TEXT NOT NULL,
    user_id TEXT,
    details TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS token_usage (
    id SERIAL PRIMARY KEY,
    operation TEXT NOT NULL,
    model TEXT NOT NULL,
    ci_name TEXT,
    query_text TEXT,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    provider TEXT DEFAULT 'anthropic',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    job_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    queue TEXT NOT NULL DEFAULT 'default',
    created_by TEXT,
    progress_json JSONB,
    result_json JSONB,
    error TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS api_keys (
    id SERIAL PRIMARY KEY,
    key_hash TEXT NOT NULL UNIQUE,
    key_prefix TEXT NOT NULL,
    name TEXT NOT NULL,
    created_by TEXT NOT NULL,
    scopes TEXT[],
    role TEXT NOT NULL DEFAULT 'user',
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ
);

-- ═══════════════════════════════════════════════════════════════════
-- advisor_sessions — preserved with new chosen_content_id column
-- ═══════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS advisor_sessions (
    id SERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    turn_index INTEGER NOT NULL,
    user_email TEXT,
    query_text TEXT,
    event_url TEXT,
    results_json JSONB,
    overall_assessment TEXT,
    chosen_ci_name TEXT,
    chosen_content_id TEXT,
    chosen_at TIMESTAMPTZ,
    opted_out BOOLEAN NOT NULL DEFAULT FALSE,
    duration_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ═══════════════════════════════════════════════════════════════════
-- Operational indexes
-- ═══════════════════════════════════════════════════════════════════
CREATE INDEX IF NOT EXISTS idx_analysis_log_ci_name ON analysis_log(ci_name);
CREATE INDEX IF NOT EXISTS idx_analysis_log_created_at ON analysis_log(created_at);
CREATE INDEX IF NOT EXISTS idx_token_usage_created_at ON token_usage(created_at);
CREATE INDEX IF NOT EXISTS idx_token_usage_operation ON token_usage(operation);
CREATE INDEX IF NOT EXISTS idx_token_usage_provider ON token_usage(provider);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at);
CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX IF NOT EXISTS idx_api_keys_created_by ON api_keys(created_by);
CREATE INDEX IF NOT EXISTS idx_advisor_sessions_session ON advisor_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_advisor_sessions_user ON advisor_sessions(user_email);
CREATE INDEX IF NOT EXISTS idx_advisor_sessions_created ON advisor_sessions(created_at);

-- Advisor chat (multi-intent) — RHDPCD-599
ALTER TABLE advisor_sessions ADD COLUMN IF NOT EXISTS intent TEXT;
ALTER TABLE advisor_sessions ADD COLUMN IF NOT EXISTS envelope_json JSONB;
ALTER TABLE advisor_sessions ADD COLUMN IF NOT EXISTS scope_json JSONB;
ALTER TABLE advisor_sessions ADD COLUMN IF NOT EXISTS duration_ms INTEGER;

-- Chat turn index uniqueness — RHDPCD-599
CREATE UNIQUE INDEX IF NOT EXISTS idx_advisor_sessions_session_turn
    ON advisor_sessions (session_id, turn_index);

-- Role assignments — RHDPCD-176
CREATE TABLE IF NOT EXISTS role_assignments (
    id SERIAL PRIMARY KEY,
    type VARCHAR(10) NOT NULL CHECK (type IN ('user', 'group')),
    value VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL CHECK (role IN ('curator', 'admin')),
    added_by VARCHAR(255) NOT NULL,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(type, value)
);

-- Rename completions → experiences — RHDPCD-74
ALTER TABLE performance_channels ADD COLUMN IF NOT EXISTS experiences INTEGER DEFAULT 0;
ALTER TABLE nonprod_usage ADD COLUMN IF NOT EXISTS experiences INTEGER DEFAULT 0;

-- Controlled vocabulary — RHDPCD-507
-- The unit of review is the TERM, not the item: an unknown product means the
-- LIST is missing a term, so vocabulary work never sets enrichment_review_needed.
CREATE TABLE IF NOT EXISTS vocabulary_unknown_terms (
    dimension       TEXT NOT NULL,
    term            TEXT NOT NULL,
    occurrences     INTEGER NOT NULL DEFAULT 1,
    first_seen      TIMESTAMPTZ DEFAULT NOW(),
    last_seen       TIMESTAMPTZ DEFAULT NOW(),
    example_content_id TEXT,
    status          TEXT NOT NULL DEFAULT 'pending',   -- pending | aliased | promoted | rejected
    resolved_to     TEXT,
    resolved_by     TEXT,
    resolved_at     TIMESTAMPTZ,
    PRIMARY KEY (dimension, term)
);

CREATE INDEX IF NOT EXISTS idx_vocab_unknown_status
    ON vocabulary_unknown_terms(status, occurrences DESC);

-- Who at Red Hat should know about this content (distinct from audience_json,
-- which is who the content is FOR). Nothing reads this yet — groundwork for
-- role-aware Advisor routing.
ALTER TABLE showroom_analysis ADD COLUMN IF NOT EXISTS recommender_audience_json JSONB;

-- Universal default-visibility gate — RHDPCD-28.
-- Babylon's vocabulary (prod/event/dev) so one predicate serves every source.
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'prod';
CREATE INDEX IF NOT EXISTS idx_ce_status ON content_entities(status);

-- Backfill MUST ship with the ALTER: DEFAULT 'prod' is wrong for existing
-- dev/event Babylon rows, and without this they leak through the default
-- visibility filter until the next nightly catalog refresh. Idempotent —
-- touches only rows whose status disagrees with their Babylon stage.
UPDATE content_entities ce
SET    status = bi.stage
FROM   babylon_items bi
WHERE  bi.content_id = ce.content_id
  AND  bi.stage IS NOT NULL
  AND  ce.status IS DISTINCT FROM bi.stage;

-- Move scan tracking to content_entities so all sources (Babylon, OSSPA, future)
-- share one consistent field. babylon_items retains the old columns as dead weight
-- (safe — ALTER TABLE IF NOT EXISTS is idempotent). Backfill copies existing
-- Babylon scan state so no data is lost. Idempotent — only touches unset rows.
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS scan_status TEXT NOT NULL DEFAULT 'not_scanned';
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS scan_error_class TEXT;
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS scan_error TEXT;
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS scan_failed_at TIMESTAMPTZ;
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS last_refreshed TIMESTAMPTZ;

UPDATE content_entities ce
SET    scan_status       = bi.scan_status,
       scan_error_class  = bi.scan_error_class,
       scan_error        = bi.scan_error,
       scan_failed_at    = bi.scan_failed_at,
       last_refreshed    = bi.last_refreshed
FROM   babylon_items bi
WHERE  bi.content_id = ce.content_id
  AND  ce.scan_status = 'not_scanned'
  AND  bi.scan_status != 'not_scanned';

UPDATE content_entities ce
SET    scan_status = 'success'
FROM   architecture_analysis aa
WHERE  aa.content_id = ce.content_id
  AND  aa.summary IS NOT NULL
  AND  ce.scan_status = 'not_scanned';

-- Field source provisions — RHDPCD-2028
-- Tracks individual provisions by git repo+ref (catalog_item: 'ocp' or 'rhel').
-- provision_uuid is the dedup key; retired_at reflects the provision end time.
CREATE TABLE IF NOT EXISTS field_source_provisions (
    id              SERIAL PRIMARY KEY,
    catalog_item    TEXT NOT NULL,
    git_repo        TEXT NOT NULL,
    git_ref         TEXT,
    provisioned_at  TIMESTAMPTZ NOT NULL,
    retired_at      TIMESTAMPTZ,
    provision_uuid  TEXT NOT NULL UNIQUE,
    cloud_provider  TEXT,
    cluster_size    TEXT,
    node_size       TEXT,
    synced_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_fsp_catalog_item ON field_source_provisions(catalog_item);
CREATE INDEX IF NOT EXISTS idx_fsp_git_repo ON field_source_provisions(git_repo);
ALTER TABLE field_source_provisions ADD COLUMN IF NOT EXISTS cloud_provider TEXT;
ALTER TABLE field_source_provisions ADD COLUMN IF NOT EXISTS cluster_size TEXT;
ALTER TABLE field_source_provisions ADD COLUMN IF NOT EXISTS node_size TEXT;
ALTER TABLE field_source_provisions ADD COLUMN IF NOT EXISTS user_email TEXT;

ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS agv_notice_pr_url TEXT;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS agv_retire_pr_url TEXT;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS agv_revert_pr_url TEXT;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS cancellation_requested_at TIMESTAMPTZ;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS jira_closed_at TIMESTAMPTZ;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS cleanup_error TEXT;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS jira_event_tracking_started_at
    TIMESTAMPTZ NOT NULL DEFAULT date_trunc('second', NOW());

-- Deliberately independent of workflow/content FKs: pending comments survive cancellation.
CREATE TABLE IF NOT EXISTS retirement_jira_events (
    id BIGSERIAL PRIMARY KEY,
    event_key TEXT NOT NULL UNIQUE,
    content_id TEXT NOT NULL,
    workflow_created_at TIMESTAMPTZ NOT NULL,
    jira_key TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_at TIMESTAMPTZ NOT NULL,
    pr_url TEXT,
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    delivered_at TIMESTAMPTZ,
    comment_id TEXT,
    last_error TEXT
);
CREATE INDEX IF NOT EXISTS idx_retirement_jira_pending ON retirement_jira_events (id)
    WHERE delivered_at IS NULL;
UPDATE retirement_workflow SET cancellation_requested_at = updated_at
WHERE agv_revert_pr_url IS NOT NULL AND cancellation_requested_at IS NULL;

ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS showroom_source_json JSONB;
ALTER TABLE showroom_analysis ADD COLUMN IF NOT EXISTS analysis_provenance_json JSONB;
ALTER TABLE nonprod_usage DROP COLUMN IF EXISTS team_seats;
ALTER TABLE nonprod_usage ADD COLUMN IF NOT EXISTS total_provisions INTEGER DEFAULT 0;
ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS platform TEXT;
ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS tdp1 TEXT;
ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS tdp2 TEXT;
ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS analysis_source_override TEXT;
ALTER TABLE babylon_items ADD COLUMN IF NOT EXISTS custom_description TEXT;
CREATE INDEX IF NOT EXISTS idx_sa_content_hash ON showroom_analysis(content_hash);

-- Catalog families (RHDPCD-2297). stage_key = CI name minus its stage suffix
-- (non-Babylon items: content_id). Backfilled by create_schema().
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS stage_key TEXT;
CREATE INDEX IF NOT EXISTS idx_content_entities_stage_key ON content_entities(stage_key);

-- Every component link of the per-stage graph, in declared order. Written at
-- catalog refresh. child_ci_name has no FK: reached components can lack a CatalogItem.
CREATE TABLE IF NOT EXISTS catalog_components (
    parent_content_id    TEXT NOT NULL,
    position             INTEGER NOT NULL,
    child_ci_name        TEXT NOT NULL,
    has_content_override BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (parent_content_id, position)
);
CREATE INDEX IF NOT EXISTS idx_catalog_components_child ON catalog_components(child_ci_name);

-- One family per virtual CI (published.*): the components on the path down to
-- its content anchor. A component can be a member of several virtual CIs.
-- role: 'anchor' | 'passthrough'. depth: hops below the virtual CI (1 = direct).
CREATE TABLE IF NOT EXISTS catalog_family_members (
    virtual_content_id TEXT NOT NULL,
    member_content_id  TEXT NOT NULL,
    role               TEXT NOT NULL,
    depth              INTEGER NOT NULL,
    PRIMARY KEY (virtual_content_id, member_content_id)
);
CREATE INDEX IF NOT EXISTS idx_catalog_family_members_member ON catalog_family_members(member_content_id);

-- Retirement history (RHDPCD-2331), step 1 of 2: a workflow that comes back
-- keeps its row. revived_at set = closed because the item returned; NULL = the
-- current workflow. Nothing reads these columns yet, so old code keeps working
-- and content_id stays unique among current rows. The primary-key swap to id
-- ships one deploy later.
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS revived_at TIMESTAMPTZ;
ALTER TABLE retirement_workflow ADD COLUMN IF NOT EXISTS revived_reason TEXT;
-- DO block, not "ADD COLUMN IF NOT EXISTS id BIGSERIAL": the IF NOT EXISTS form
-- can leave an orphan sequence behind on re-run.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = 'public' AND table_name = 'retirement_workflow'
                     AND column_name = 'id') THEN
        ALTER TABLE retirement_workflow ADD COLUMN id BIGSERIAL;
    END IF;
END $$;
CREATE UNIQUE INDEX IF NOT EXISTS uq_rw_id ON retirement_workflow(id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_rw_current_content
    ON retirement_workflow(content_id) WHERE revived_at IS NULL;

-- RHDPCD-2331 step 2: the primary key moves from content_id to id, so a
-- content_id can hold one current workflow plus any number of history rows.
-- uq_rw_current_content stays the "one current row" rule. Idempotent: after
-- the first run the constraint is no longer PRIMARY KEY (content_id), so the
-- block is skipped on every fresh install and every later deploy.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_constraint
               WHERE conrelid = 'retirement_workflow'::regclass
                 AND conname = 'retirement_workflow_pkey'
                 AND pg_get_constraintdef(oid) = 'PRIMARY KEY (content_id)') THEN
        ALTER TABLE retirement_workflow ALTER COLUMN content_id SET NOT NULL;
        ALTER TABLE retirement_workflow DROP CONSTRAINT retirement_workflow_pkey;
        ALTER TABLE retirement_workflow ADD CONSTRAINT retirement_workflow_pkey PRIMARY KEY (id);
    END IF;
END $$;
-- The primary key now supplies id uniqueness, so step 1's index is redundant.
DROP INDEX IF EXISTS uq_rw_id;
CREATE INDEX IF NOT EXISTS idx_rw_content ON retirement_workflow(content_id);

-- Curator "Hide from Advisor" flag (RHDPCD-2300). Advisor drops the item and
-- every member of its family; Browse and curator views still show it.
ALTER TABLE content_entities ADD COLUMN IF NOT EXISTS hidden_from_advisor
    BOOLEAN NOT NULL DEFAULT FALSE;

"""

# Approved retirement for an item or any stage sibling. Stages share one AgV
# description, so retiring one retires all; the workflow row lives only on the
# stage it was started from. Stage siblings share content_entities.stage_key
# (non-Babylon items: their content_id). Expects the `ce` alias; exposes
# `rw.status` and `rw.retirement_target_date`. Revived (history) rows are not
# current workflows and are ignored.
_SIBLING_RETIREMENT_JOIN = """
    LEFT JOIN (
        SELECT DISTINCT ON (family) family, status, retirement_target_date
        FROM (
            SELECT COALESCE(rw_ce.stage_key, rw.content_id) AS family,
                   rw.status, rw.retirement_target_date, rw.updated_at
            FROM retirement_workflow rw
            LEFT JOIN content_entities rw_ce ON rw_ce.content_id = rw.content_id
            WHERE rw.step_approved_at IS NOT NULL AND rw.revived_at IS NULL
        ) approved
        ORDER BY family, updated_at DESC
    ) rw ON rw.family = COALESCE(ce.stage_key, ce.content_id)
"""

# RHDPCD-2331: the one rule for closing a family's current retired workflow as
# revived. The catalog refresh and the backfill CLI both use it, so they cannot
# disagree. Stages share a family through content_entities.stage_key.
_WORKFLOW_REVIVED_BY_REFRESH = "CatalogItem returned (catalog refresh)"
_REVIVE_FAMILY_WORKFLOWS_SQL = """
    UPDATE retirement_workflow rw
    SET revived_at = NOW(), revived_reason = %(reason)s, updated_at = NOW()
    FROM content_entities ce
    WHERE ce.content_id = rw.content_id
      AND COALESCE(ce.stage_key, ce.content_id) = ANY(%(families)s)
      AND rw.revived_at IS NULL
      AND (rw.status = 'retired' OR rw.step_retired_at IS NOT NULL)
      {extra_filters}
    RETURNING rw.id, rw.content_id, rw.jira_key, rw.status, rw.step_retired_at,
              COALESCE(ce.stage_key, ce.content_id) AS family
"""

_FAMILY_WORKFLOWS_SQL = """
    SELECT rw.*, COALESCE(ce.stage_key, ce.content_id) AS family
    FROM retirement_workflow rw
    JOIN content_entities ce ON ce.content_id = rw.content_id
    WHERE COALESCE(ce.stage_key, ce.content_id) = ANY(%s)
    ORDER BY rw.id
"""

# Current workflow for one content_id plus the family's revived history, in one
# statement. One statement is one snapshot under READ COMMITTED, so a revive
# committed while the drawer loads cannot put the same row in both lists.
_CURRENT_AND_HISTORY_SQL = """
    WITH target AS (
        SELECT COALESCE(stage_key, content_id) AS family
        FROM content_entities
        WHERE content_id = %(content_id)s
    )
    SELECT rw.*, COALESCE(ce.stage_key, ce.content_id) AS family
    FROM retirement_workflow rw
    JOIN content_entities ce ON ce.content_id = rw.content_id
    JOIN target t ON COALESCE(ce.stage_key, ce.content_id) = t.family
    WHERE rw.revived_at IS NOT NULL
       OR (rw.content_id = %(content_id)s AND rw.revived_at IS NULL)
    ORDER BY rw.id
"""


def _prefix_overlap(query_words: set[str], name_words: set[str], min_prefix: int = 4) -> int:
    """Count keyword matches allowing prefix matching for words >= min_prefix chars."""
    count = 0
    for qw in query_words:
        for nw in name_words:
            if qw == nw or (len(qw) >= min_prefix and nw.startswith(qw)) or (len(nw) >= min_prefix and qw.startswith(nw)):
                count += 1
                break
    return count


class Database:
    def __init__(self, database_url: str):
        self._url = database_url
        self._pool = ConnectionPool(
            database_url,
            min_size=2,
            max_size=10,
            open=True,
            kwargs={"row_factory": dict_row, "autocommit": False},
        )

    @property
    def pool(self) -> ConnectionPool:
        return self._pool

    def close(self):
        self._pool.close()

    # ── Schema management ──

    @contextmanager
    def _artifact_connection(self, conn=None):
        """Join an existing write transaction, or commit a standalone write."""
        if conn is not None:
            yield conn
        else:
            with self._pool.connection() as connection:
                yield connection

    def lock_babylon_item(self, conn, content_id: str) -> dict | None:
        return conn.execute(
            "SELECT ce.*, bi.*, ce.scan_status, ce.scan_error_class FROM content_entities ce "
            "JOIN babylon_items bi USING (content_id) WHERE ce.content_id = %s FOR UPDATE OF ce, bi",
            (content_id,),
        ).fetchone()

    def create_schema(self):
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
                cur.execute(SCHEMA_SQL)
                for table in ("api_keys", "advisor_sessions", "token_usage",
                              "embeddings", "enrichment_tags", "analysis_log"):
                    cur.execute(
                        f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)")
                # Migrate workload_mapping → infrastructure (idempotent; skips if table gone)
                cur.execute("""
                    DO $$
                    BEGIN
                        IF EXISTS (SELECT FROM information_schema.tables
                                   WHERE table_schema = 'public' AND table_name = 'workload_mapping') THEN
                            INSERT INTO infrastructure (role_name, fqcn, collection, type, description,
                                products, capabilities, category, requires, source_sha, scanned_at)
                            SELECT wm.workload_role, NULL, wm.source_collection, 'workload', wm.description,
                                jsonb_build_array(wm.product_name), '[]'::jsonb, wm.category, '[]'::jsonb,
                                NULL, wm.added_at
                            FROM workload_mapping wm
                            WHERE NOT EXISTS (SELECT 1 FROM infrastructure i WHERE i.role_name = wm.workload_role);
                        END IF;
                    END $$
                """)
                # Drop replaced tables after migration has run
                cur.execute("DROP TABLE IF EXISTS workload_scan_state")
                cur.execute("DROP TABLE IF EXISTS workload_mapping CASCADE")
            conn.commit()
        self.backfill_stage_keys()

    def backfill_stage_keys(self) -> int:
        """Fill content_entities.stage_key where missing. Idempotent.

        Babylon: ci_name minus a known stage suffix (same rule as
        item_family_key). Everything else: content_id.
        """
        suffix = "\\.(" + "|".join(sorted(KNOWN_STAGES)) + ")$"
        with self._pool.connection() as conn:
            cur = conn.execute("""
                UPDATE content_entities ce
                SET stage_key = COALESCE(
                    (SELECT regexp_replace(bi.ci_name, %(suffix)s, '')
                     FROM babylon_items bi WHERE bi.content_id = ce.content_id),
                    ce.content_id)
                WHERE ce.stage_key IS NULL
            """, {"suffix": suffix})
            conn.commit()
            return cur.rowcount

    def replace_catalog_families(self, components: list[dict], members: list[dict]) -> None:
        """Replace catalog_components and catalog_family_members in one transaction."""
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM catalog_family_members")
                cur.execute("DELETE FROM catalog_components")
                cur.executemany(
                    "INSERT INTO catalog_components (parent_content_id, position, child_ci_name, "
                    "has_content_override) VALUES (%(parent_content_id)s, %(position)s, "
                    "%(child_ci_name)s, %(has_content_override)s)", components)
                cur.executemany(
                    "INSERT INTO catalog_family_members (virtual_content_id, member_content_id, role, depth) "
                    "VALUES (%(virtual_content_id)s, %(member_content_id)s, %(role)s, %(depth)s)", members)
            conn.commit()

    @contextmanager
    def advisory_lock(self, lock_id: int):
        """Session-level advisory lock. Yields True if acquired, False if held elsewhere.

        The connection stays checked out for the whole block on purpose:
        returning it to the pool would let a second sync reuse the same session
        and reentrantly acquire the same lock. Session-level locks survive
        commit, so the explicit commits here are safe.
        """
        with self._pool.connection() as conn:
            got = bool(conn.execute(
                "SELECT pg_try_advisory_lock(%s) AS locked", (lock_id,)).fetchone()["locked"])
            conn.commit()
            try:
                yield got
            finally:
                if got:
                    try:
                        conn.rollback()  # clear any aborted-transaction state before unlocking
                        conn.execute("SELECT pg_advisory_unlock(%s)", (lock_id,))
                        conn.commit()
                    except Exception:
                        logger.exception("advisory_unlock_failed")

    @contextmanager
    def wait_advisory_lock(self, lock_id: int, *, wait_seconds: int):
        """Blocking session-level advisory lock. Yields True if acquired within
        wait_seconds, False otherwise.

        Uses a dedicated connection, not the pool, so a block that spans Git/LLM
        requests never starves the pool, and a crashed process releases the lock
        when its connection drops.
        """
        with psycopg.connect(self._url, autocommit=True) as conn:
            conn.execute(f"SET lock_timeout = '{int(wait_seconds)}s'")
            try:
                conn.execute("SELECT pg_advisory_lock(%s)", (lock_id,))
                got = True
            except psycopg.errors.LockNotAvailable:
                got = False
            try:
                yield got
            finally:
                if got:
                    try:
                        conn.execute("SELECT pg_advisory_unlock(%s)", (lock_id,))
                    except Exception:
                        logger.exception("advisory_unlock_failed")

    def drop_schema(self):
        hostname = urlsplit(self._url).hostname or ""
        is_local = hostname in ("localhost", "127.0.0.1")
        allow_env = os.environ.get("RCARS_ALLOW_DROP", "").lower() == "true"
        if not is_local and not allow_env:
            raise RuntimeError(
                "drop_schema() refused: target is not localhost and "
                "RCARS_ALLOW_DROP=true is not set."
            )

        tables = [
            "retirement_jira_events",
            "retirement_workflow",
            "nonprod_usage",
            "overlap_candidates",
            "performance_scores", "performance_channels",
            "embeddings", "enrichment_tags", "showroom_analysis",
            "analysis_log", "jobs", "token_usage", "advisor_sessions",
            "api_keys", "role_assignments",
            "babylon_item_workloads", "babylon_item_acl_groups",
            "workload_aliases", "infrastructure",
            "vocabulary_unknown_terms",
            "architecture_analysis", "portfolio_architectures",
            "babylon_items", "content_entities",
            # Legacy tables (ensure clean drop if they exist from previous schema)
            "catalog_item_workloads", "catalog_item_acl_groups",
            "reporting_metrics", "catalog_items",
        ]
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                      AND pid != pg_backend_pid()
                """)
                for table in tables:
                    cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
            conn.commit()

    # ── Content entities + Babylon items ──

    @staticmethod
    def _babylon_content_type(item: dict, source: ResolvedShowroom) -> str:
        has_metadata = item.get("showroom_source_json") is not None or item.get("showroom_source") is not None
        if source.status == "excluded":
            return item.get("content_type") or "sandbox"
        has_content = source.status != "none" if has_metadata else bool(item.get("showroom_url_override") or item.get("showroom_url"))
        if not has_content:
            return "sandbox"
        return "demo" if (item.get("category") or "").lower() in ("demo", "demos") else "lab"

    def upsert_babylon_catalog_item(self, item: dict[str, Any]) -> str:
        """Upsert a Babylon catalog item across content_entities + babylon_items in one transaction.

        Returns the content_id that was written.
        """
        ci_name = item["ci_name"]
        content_id = f"babylon:{ci_name}"

        showroom_url = item.get("showroom_url")
        source = item.get("showroom_source")
        category = (item.get("category") or "").lower()
        if showroom_url or (source and source.get("status") in ("invalid", "ambiguous")):
            content_type = "demo" if category in ("demo", "demos") else "lab"
        else:
            content_type = "sandbox"

        ce_data = {
            "content_id": content_id,
            "source": "babylon",
            "content_type": content_type,
            "is_hands_on": True,
            "display_name": item.get("display_name") or ci_name,
            "status": item.get("stage"),
            "stage_key": item_family_key(ci_name, item.get("stage") or ""),
            "last_refreshed": datetime.now(timezone.utc),
            "retired_at": None,
            "retirement_reason": None,
            "updated_at": datetime.now(timezone.utc),
        }

        bi_fields = [
            "ci_name", "category", "stage", "catalog_namespace",
            "keywords", "description", "icon_url", "owners_json",
            "showroom_url", "showroom_ref",
            "last_crd_update", "is_prod", "is_published",
            "published_ci_name", "base_ci_name",
            "is_agd_v2", "agd_config", "cloud_provider", "ocp_version",
            "os_image", "worker_instance_count", "control_plane_instance_count",
            "instances_json",
            "platform", "tdp1", "tdp2",
        ]
        bi_data = {"content_id": content_id}
        if source is not None:
            bi_data["showroom_source_json"] = Jsonb(source)
        for k in bi_fields:
            if k in item:
                bi_data[k] = item[k]
        if "owners_json" in bi_data and bi_data["owners_json"] is not None:
            bi_data["owners_json"] = Jsonb(bi_data["owners_json"])
        if "instances_json" in bi_data and bi_data["instances_json"] is not None:
            bi_data["instances_json"] = Jsonb(bi_data["instances_json"])

        ce_cols = list(ce_data.keys())
        ce_ph = [f"%({k})s" for k in ce_cols]
        ce_updates = [f"{k} = EXCLUDED.{k}" for k in ce_cols
                      if k not in ("content_id", "source", "summary", "products_json",
                                   "topics_json", "audience_json", "difficulty")]
        ce_sql = f"""
            INSERT INTO content_entities ({', '.join(ce_cols)})
            VALUES ({', '.join(ce_ph)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(ce_updates)}
        """

        bi_cols = list(bi_data.keys())
        bi_ph = [f"%({k})s" for k in bi_cols]
        bi_updates = [f"{k} = EXCLUDED.{k}" for k in bi_cols
                      if k not in ("content_id", "showroom_url_override")]
        bi_sql = f"""
            INSERT INTO babylon_items ({', '.join(bi_cols)})
            VALUES ({', '.join(bi_ph)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(bi_updates)}
        """

        revived: list[dict] = []
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                previous = self.lock_babylon_item(conn, content_id)
                effective_item = {**(previous or {}), **item}
                if source is not None:
                    effective_item["showroom_source_json"] = source
                effective_source = effective_showroom_source(effective_item)
                content_type = self._babylon_content_type(effective_item, effective_source)
                ce_data["content_type"] = content_type
                prev_type = previous["content_type"] if previous else None

                cur.execute(ce_sql, ce_data)
                cur.execute(bi_sql, bi_data)

                if effective_source.status == "excluded":
                    # Disable future work without deleting existing identity/history/artifacts.
                    self.set_scan_status(content_id, "excluded", conn=conn)
                elif prev_type and prev_type != content_type:
                    self.clear_babylon_generated_artifacts([content_id], conn=conn)
                    logger.info("content_type_transition", component="rcars",
                                content_id=content_id, prev=prev_type, new=content_type,
                                action="cleared_artifacts")
                elif (effective_analysis_source(effective_item) == "showroom"
                      and previous and previous.get("showroom_source_json") is not None
                      and effective_showroom_source(previous) != effective_source):
                    self.clear_babylon_generated_artifacts([content_id], conn=conn)
                if (source and effective_source.status in ("invalid", "ambiguous")
                        and effective_analysis_source(effective_item) == "showroom"):
                    self.invalidate_babylon_scan_failure(content_id, f"{effective_source.status}_source", effective_source.error, conn=conn)
                # RHDPCD-2331: the item came back. This upsert is the only place
                # that clears retired_at for a returning CatalogItem (retire_missing_babylon
                # runs after the upserts, so its un-retire branch never sees one).
                # One returning stage revives the family's current retired workflow;
                # a workflow that is not retired is left alone.
                if previous and previous.get("retired_at") is not None:
                    revived = self.revive_family_workflows(
                        [ce_data["stage_key"]], _WORKFLOW_REVIVED_BY_REFRESH, conn=conn)
            conn.commit()
        for workflow in revived:
            logger.info("retirement_workflow_revived", component="rcars",
                        action="retirement_revived", content_id=workflow["content_id"],
                        jira_key=workflow["jira_key"], family=ce_data["stage_key"])
            self.log_action(ce_data["stage_key"], "retirement_revived", "pipeline",
                            f"Jira: {workflow['jira_key']}; workflow closed as revived")
        return content_id

    def get_content_entity(self, content_id: str) -> dict[str, Any] | None:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT * FROM content_entities WHERE content_id = %(content_id)s",
                {"content_id": content_id},
            )
            return cur.fetchone()

    def get_babylon_item(self, content_id: str) -> dict[str, Any] | None:
        sql = """
            SELECT ce.*, bi.*, ce.scan_status, ce.scan_error_class, ce.scan_error, ce.scan_failed_at
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            WHERE ce.content_id = %(content_id)s
        """
        with self._pool.connection() as conn:
            cur = conn.execute(sql, {"content_id": content_id})
            return cur.fetchone()

    def get_babylon_item_by_ci_name(self, ci_name: str) -> dict[str, Any] | None:
        sql = """
            SELECT ce.*, bi.*, ce.scan_status, ce.scan_error_class, ce.scan_error, ce.scan_failed_at
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            WHERE bi.ci_name = %(ci_name)s
        """
        with self._pool.connection() as conn:
            cur = conn.execute(sql, {"ci_name": ci_name})
            return cur.fetchone()

    # ── Portfolio architectures (OSSPA) ──

    # Seeded from CSV on INSERT, owned by analyze_architecture_item afterward.
    _OSSPA_CE_INSERT_ONLY = ("summary", "products_json", "topics_json", "audience_json", "difficulty")

    def upsert_osspa_item(self, row: dict[str, Any]) -> str:
        """Upsert one OSSPA row across content_entities + portfolio_architectures.

        Also upserts the CSV-owned asset_type onto architecture_analysis so the
        Browse badge is correct before the item has ever been analyzed.
        """
        content_id = row["content_id"]
        now = datetime.now(timezone.utc)

        ce_data = {
            "content_id": content_id,
            "source": "portfolio_arch",
            "content_type": "architecture",
            "is_hands_on": False,
            "display_name": row["display_name"],
            "status": row["status"],
            "summary": row.get("summary"),
            "products_json": Jsonb(row.get("products") or []),
            "topics_json": Jsonb(row.get("topics") or []),
            "audience_json": Jsonb(row.get("audience") or []),
            "difficulty": None,
            "stage_key": content_id,
            "retired_at": None,
            "retirement_reason": None,
            "updated_at": now,
        }
        ce_cols = list(ce_data)
        ce_updates = [f"{k} = EXCLUDED.{k}" for k in ce_cols
                      if k not in ("content_id", "source", *self._OSSPA_CE_INSERT_ONLY)]
        ce_sql = f"""
            INSERT INTO content_entities ({', '.join(ce_cols)})
            VALUES ({', '.join(f'%({k})s' for k in ce_cols)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(ce_updates)}
        """

        pa_data = {
            "content_id": content_id,
            "ppid": row["ppid"],
            "pa_name": row.get("pa_name"),
            "verticals": list(row.get("verticals") or []),
            "solutions": list(row.get("solutions") or []),
            "detail_page": row.get("detail_page"),
            "image_url": row.get("image_url"),
            "is_live": bool(row.get("is_live")),
            "show_in_catalog": bool(row.get("show_in_catalog")),
            "last_manifest_sync": now,
        }
        pa_cols = list(pa_data)
        pa_updates = [f"{k} = EXCLUDED.{k}" for k in pa_cols if k != "content_id"]
        pa_sql = f"""
            INSERT INTO portfolio_architectures ({', '.join(pa_cols)})
            VALUES ({', '.join(f'%({k})s' for k in pa_cols)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(pa_updates)}
        """

        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(ce_sql, ce_data)
                cur.execute(pa_sql, pa_data)
                cur.execute(
                    "INSERT INTO architecture_analysis (content_id, asset_type) VALUES (%s, %s) "
                    "ON CONFLICT (content_id) DO UPDATE SET asset_type = EXCLUDED.asset_type",
                    (content_id, row.get("asset_type")),
                )
            conn.commit()
        return content_id

    def get_portfolio_architecture(self, content_id: str) -> dict[str, Any] | None:
        sql = """
            SELECT ce.*, pa.*
            FROM content_entities ce
            JOIN portfolio_architectures pa ON pa.content_id = ce.content_id
            WHERE ce.content_id = %(content_id)s
        """
        with self._pool.connection() as conn:
            return conn.execute(sql, {"content_id": content_id}).fetchone()

    def count_active_osspa(self) -> int:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS count FROM content_entities "
                "WHERE source = 'portfolio_arch' AND retired_at IS NULL"
            ).fetchone()
            return row["count"]

    def retire_missing_osspa(self, active_content_ids: set[str], *,
                             allow_empty: bool = False) -> list[dict]:
        """Soft-retire portfolio_arch rows absent from the current in-scope set.

        An empty set retires every architecture at once, so it is refused
        unless the caller passes allow_empty=True (the confirmed
        empty-inventory path in run_osspa_sync).
        """
        if not active_content_ids and not allow_empty:
            logger.warning("retire_skipped_empty_scan",
                           component="rcars", action="retire_removed",
                           reason="Empty OSSPA scan result — refusing to retire all items")
            return []
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT content_id, display_name, retired_at FROM content_entities "
                "WHERE source = 'portfolio_arch'"
            ).fetchall()

            newly_retired = []
            for item in rows:
                cid = item["content_id"]
                if cid not in active_content_ids and item["retired_at"] is None:
                    conn.execute(
                        "UPDATE content_entities SET retired_at = NOW(), "
                        "retirement_reason = 'Removed from OSSPA PAList.csv' "
                        "WHERE content_id = %s", (cid,))
                    newly_retired.append(item)
            if newly_retired:
                conn.commit()
                logger.info("osspa_items_retired", component="rcars", action="retire_missing_osspa",
                            count=len(newly_retired),
                            items=[i["content_id"] for i in newly_retired])
            return newly_retired

    def find_catalog_item_by_display_name_prefix(
        self, pattern: str, stages: list[str] | None = None,
    ) -> dict[str, Any] | None:
        stage_list = stages or ["prod"]
        stage_placeholders = ",".join(["%s"] * len(stage_list))
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT ce.*, bi.* FROM content_entities ce "
                    f"JOIN babylon_items bi ON bi.content_id = ce.content_id "
                    f"WHERE ce.display_name ILIKE %s "
                    f"AND bi.stage IN ({stage_placeholders}) AND ce.retired_at IS NULL "
                    f"ORDER BY CASE bi.stage WHEN 'prod' THEN 0 WHEN 'event' THEN 1 ELSE 2 END, "
                    f"ce.content_id "
                    f"LIMIT 1",
                    (pattern, *stage_list),
                )
                return cur.fetchone()

    def get_embedding(self, content_id: str, embed_type: str = "summary") -> list[float] | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT embedding::text FROM embeddings WHERE content_id = %s AND embed_type = %s LIMIT 1",
                    (content_id, embed_type),
                )
                row = cur.fetchone()
                if not row:
                    return None
                raw = row["embedding"]
                return [float(x) for x in raw.strip("[]").split(",")]

    def find_catalog_item_by_name(
        self, name: str, stages: list[str] | None = None,
    ) -> dict[str, Any] | None:
        """Case-insensitive exact match on display_name."""
        stage_list = stages or ["prod"]
        stage_placeholders = ",".join(["%s"] * len(stage_list))
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT ce.content_id FROM content_entities ce "
                    f"WHERE lower(ce.display_name) = lower(%s) "
                    f"AND ce.status IN ({stage_placeholders}) AND ce.retired_at IS NULL "
                    f"LIMIT 1",
                    (name, *stage_list),
                )
                row = cur.fetchone()
                if row:
                    cid = row["content_id"]
                    return self.get_babylon_item(cid) or self.get_content_entity(cid)
                return None

    def find_catalog_item_by_keyword_overlap(
        self, keywords: set[str], stages: list[str] | None = None, min_overlap: int = 3,
    ) -> dict[str, Any] | None:
        stage_list = stages or ["prod"]
        stage_placeholders = ",".join(["%s"] * len(stage_list))
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT ce.content_id, ce.display_name "
                    f"FROM content_entities ce "
                    f"WHERE ce.status IN ({stage_placeholders}) AND ce.retired_at IS NULL "
                    f"ORDER BY ce.content_id",
                    (*stage_list,),
                )
                best_item = None
                best_overlap = 0
                for row in cur.fetchall():
                    name_words = {w.lower() for w in re.findall(r'[a-zA-Z]{3,}', row["display_name"] or "")}
                    overlap = _prefix_overlap(keywords, name_words)
                    if overlap >= min_overlap and overlap > best_overlap:
                        best_overlap = overlap
                        best_item = row
                if best_item:
                    cid = best_item["content_id"]
                    return self.get_babylon_item(cid) or self.get_content_entity(cid)
                return None

    def list_catalog_items(
        self, prod_only: bool = False, category: str | None = None,
        stage: str | None = None, include_retired: bool = False,
    ) -> list[dict[str, Any]]:
        conditions = []
        params: dict[str, Any] = {}
        if not include_retired:
            conditions.append("ce.retired_at IS NULL")
        if prod_only:
            conditions.append("bi.is_prod = TRUE")
        if category:
            conditions.append("bi.category = %(category)s")
            params["category"] = category
        if stage:
            conditions.append("bi.stage = %(stage)s")
            params["stage"] = stage
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""SELECT ce.*, bi.*, sa.is_stale, sa.enrichment_review_needed
                  FROM content_entities ce
                  JOIN babylon_items bi ON bi.content_id = ce.content_id
                  LEFT JOIN showroom_analysis sa ON sa.content_id = ce.content_id
                  {where} ORDER BY bi.ci_name"""
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    def list_content_entities_filtered(
        self,
        search: str | None = None,
        content_types: list[str] | None = None,
        stages: list[str] | None = None,
        cloud_provider: str | None = None,
        agd_config: str | None = None,
        workloads: list[str] | None = None,
        content_filter: str | None = None,
        category: str | None = None,
        solutions: list[str] | None = None,
        verticals: list[str] | None = None,
        audience: list[str] | None = None,
        difficulty: str | None = None,
        platforms: list[str] | None = None,
        tdps: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
        include_retired: str | bool = False,
    ) -> dict[str, Any]:
        conditions = []
        params: dict[str, Any] = {}
        joins = []

        retired_str = str(include_retired).lower()
        if retired_str == "only":
            conditions.append("ce.retired_at IS NOT NULL")
        elif retired_str not in ("true", "1"):
            conditions.append("ce.retired_at IS NULL")

        if content_types:
            conditions.append("ce.content_type = ANY(%(content_types)s)")
            params["content_types"] = content_types

        if category:
            conditions.append("bi.category = %(category)s")
            params["category"] = category

        # Platform and TDP filters. Kept out of `conditions` so label_counts can
        # count each group against every filter except its own.
        platform_conditions: list[str] = []
        tdp_conditions: list[str] = []
        if platforms:
            platform_none = "__none__" in platforms
            platform_values = [p for p in platforms if p != "__none__"]
            if platform_values and platform_none:
                platform_conditions.append(
                    "(bi.platform = ANY(%(platforms)s) OR "
                    "(bi.content_id IS NOT NULL AND bi.platform IS NULL))"
                )
                params["platforms"] = platform_values
            elif platform_values:
                platform_conditions.append("bi.platform = ANY(%(platforms)s)")
                params["platforms"] = platform_values
            elif platform_none:
                platform_conditions.append("bi.content_id IS NOT NULL AND bi.platform IS NULL")

        if tdps:
            tdp_none = "__none__" in tdps
            tdp_values = [t for t in tdps if t != "__none__"]
            if tdp_values and tdp_none:
                tdp_conditions.append(
                    "(bi.tdp1 = ANY(%(tdps)s) OR bi.tdp2 = ANY(%(tdps)s) OR "
                    "(bi.content_id IS NOT NULL AND bi.tdp1 IS NULL AND bi.tdp2 IS NULL))"
                )
                params["tdps"] = tdp_values
            elif tdp_values:
                tdp_conditions.append("(bi.tdp1 = ANY(%(tdps)s) OR bi.tdp2 = ANY(%(tdps)s))")
                params["tdps"] = tdp_values
            elif tdp_none:
                tdp_conditions.append(
                    "bi.content_id IS NOT NULL AND bi.tdp1 IS NULL AND bi.tdp2 IS NULL"
                )

        babylon_specific = any([stages, cloud_provider, agd_config, workloads, category, platforms, tdps])

        # Universal default-visibility gate. ce.status is written from bi.stage
        # for Babylon and from derive_osspa_status for OSSPA, so one predicate
        # serves every source — no LEFT JOIN and no bi.content_id IS NULL
        # fallthrough. bi.stage stays in the SELECT for curator stage badges.
        if stages:
            conditions.append("ce.status = ANY(%(stages)s)")
            params["stages"] = stages
        else:
            conditions.append("ce.status = 'prod'")

        if search:
            words = search.strip().split()
            if len(words) == 1:
                conditions.append(
                    "(ce.display_name ILIKE %(search)s OR bi.ci_name ILIKE %(search)s"
                    " OR pa.pa_name ILIKE %(search)s OR ce.content_id ILIKE %(search)s)"
                )
                params["search"] = f"%{search}%"
            else:
                word_conds = []
                for i, word in enumerate(words[:6]):
                    key = f"sw{i}"
                    word_conds.append(
                        f"(ce.display_name ILIKE %({key})s OR bi.ci_name ILIKE %({key})s"
                        f" OR pa.pa_name ILIKE %({key})s OR ce.content_id ILIKE %({key})s)"
                    )
                    params[key] = f"%{word}%"
                conditions.append(f"({' AND '.join(word_conds)})")

        if cloud_provider:
            conditions.append("bi.cloud_provider = %(cloud_provider)s")
            params["cloud_provider"] = cloud_provider
        if agd_config:
            conditions.append("bi.agd_config = %(agd_config)s")
            params["agd_config"] = agd_config

        # Solutions and verticals live on portfolio_architectures, so selecting
        # either narrows the result set to architecture items.
        if solutions:
            conditions.append("pa.solutions && %(solutions)s")
            params["solutions"] = solutions
        if verticals:
            conditions.append("pa.verticals && %(verticals)s")
            params["verticals"] = verticals
        # Audience is an open dimension on content_entities — every source has it.
        if audience:
            conditions.append("ce.audience_json ?| %(audience)s")
            params["audience"] = audience

        if workloads:
            import json as _json
            resolved = self._resolve_workload_aliases(workloads)
            for i, wl in enumerate(resolved):
                alias_w = f"w{i}"
                alias_i = f"i{i}"
                joins.append(
                    f"JOIN babylon_item_workloads {alias_w} "
                    f"ON {alias_w}.content_id = ce.content_id "
                    f"JOIN infrastructure {alias_i} "
                    f"ON {alias_i}.role_name = {alias_w}.workload_role "
                    f"AND {alias_i}.type = 'workload' "
                    f"AND {alias_i}.products @> %({alias_i}_name)s::jsonb"
                )
                params[f"{alias_i}_name"] = _json.dumps([wl])

        if content_filter == "unanalyzed":
            conditions.append("bi.showroom_url IS NOT NULL")
            conditions.append("bi.is_published IS NOT TRUE")
            conditions.append("ce.scan_status NOT IN ('success', 'failed')")
        elif content_filter == "scan_failures":
            conditions.append(
                "(ce.scan_status = 'failed' OR "
                "(ce.source = 'portfolio_arch' AND aa.summary IS NULL))"
            )

        if difficulty:
            # ce.difficulty covers pure stubs, whose card mirrors the owner's.
            conditions.append("COALESCE(sa.difficulty, aa.difficulty, ce.difficulty) = %(difficulty)s")
            params["difficulty"] = difficulty
        if content_filter == "stale":
            joins.append(
                "JOIN showroom_analysis sa_stale ON sa_stale.content_id = ce.content_id "
                "AND sa_stale.is_stale = TRUE"
            )
        elif content_filter == "needs_review":
            joins.append(
                "JOIN showroom_analysis sa_review ON sa_review.content_id = ce.content_id "
                "AND sa_review.enrichment_review_needed = TRUE"
            )

        join_sql = "\n".join(joins)
        all_conditions = conditions + platform_conditions + tdp_conditions
        where = f"WHERE {' AND '.join(all_conditions)}" if all_conditions else ""

        count_sql = f"""
            SELECT COUNT(DISTINCT ce.content_id)
            FROM content_entities ce
            LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id
            LEFT JOIN showroom_analysis sa ON sa.content_id = ce.content_id
            LEFT JOIN portfolio_architectures pa ON pa.content_id = ce.content_id
            LEFT JOIN architecture_analysis aa ON aa.content_id = ce.content_id
            {join_sql}
            {where}
        """

        data_sql = f"""
            SELECT DISTINCT ce.*, bi.ci_name, bi.category, bi.stage, bi.catalog_namespace,
                   bi.showroom_url, bi.showroom_ref, bi.showroom_url_override, bi.content_path,
                   bi.analysis_source_override, bi.custom_description,
                   bi.is_prod, bi.is_published, bi.published_ci_name, bi.base_ci_name,
                   bi.is_agd_v2, bi.agd_config, bi.cloud_provider, bi.ocp_version,
                   bi.os_image, bi.worker_instance_count, bi.control_plane_instance_count,
                   bi.instances_json, bi.keywords, bi.description AS bi_description,
                   bi.icon_url, bi.owners_json, ce.scan_status, ce.scan_error_class,
                   ce.scan_error, ce.scan_failed_at, bi.last_crd_update, ce.last_refreshed,
                   pa.pa_name, pa.solutions, pa.verticals, pa.detail_page, pa.image_url,
                   aa.asset_type,
                   COALESCE(sa.is_stale, sa_owner.is_stale, aa.is_stale) AS is_stale,
                   COALESCE(sa.enrichment_review_needed, sa_owner.enrichment_review_needed,
                            aa.enrichment_review_needed) AS enrichment_review_needed,
                   rw.status AS workflow_status, rw.retirement_target_date
            FROM content_entities ce
            LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id
            LEFT JOIN showroom_analysis sa ON sa.content_id = ce.content_id
            -- A pure stub has no analysis row; its badges come from its owner's.
            LEFT JOIN showroom_analysis sa_owner ON sa.content_id IS NULL
                AND sa_owner.content_id = 'babylon:' || (bi.showroom_source_json->>'owner_ci_name')
            LEFT JOIN portfolio_architectures pa ON pa.content_id = ce.content_id
            LEFT JOIN architecture_analysis aa ON aa.content_id = ce.content_id
            {_SIBLING_RETIREMENT_JOIN}
            {join_sql}
            {where}
            ORDER BY ce.content_id
            LIMIT %(limit)s OFFSET %(offset)s
        """
        params["limit"] = limit
        params["offset"] = offset

        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(count_sql, params)
                total = cur.fetchone()["count"]
                cur.execute(data_sql, params)
                items = cur.fetchall()

            label_counts = self._catalog_label_counts(
                conn, join_sql, conditions, platform_conditions, tdp_conditions, params,
            )

        for item in items:
            item["retirement_label"] = retirement_label(item["workflow_status"])
        return {"items": items, "total": total, "label_counts": label_counts}

    @staticmethod
    def _catalog_label_counts(
        conn, join_sql: str, conditions: list[str],
        platform_conditions: list[str], tdp_conditions: list[str], params: dict[str, Any],
    ) -> dict[str, list[list]]:
        """Count Browse items per Platform and per TDP value.

        Each group is counted against every active filter except its own, so a
        count shows how many items checking that value would add. Babylon items
        with no label count under ``__none__``, listed last; non-Babylon items are
        skipped.
        """
        from_sql = f"""
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            LEFT JOIN showroom_analysis sa ON sa.content_id = ce.content_id
            LEFT JOIN portfolio_architectures pa ON pa.content_id = ce.content_id
            LEFT JOIN architecture_analysis aa ON aa.content_id = ce.content_id
            {join_sql}
        """

        def where(extra: list[str]) -> str:
            conds = conditions + extra
            return f"WHERE {' AND '.join(conds)}" if conds else ""

        platform_sql = f"""
            SELECT COALESCE(bi.platform, '__none__') AS value, COUNT(DISTINCT ce.content_id) AS n
            {from_sql}
            {where(tdp_conditions)}
            GROUP BY 1 ORDER BY COALESCE(bi.platform, '__none__') = '__none__', n DESC, value
        """
        tdp_sql = f"""
            SELECT t.value, COUNT(DISTINCT ce.content_id) AS n
            {from_sql}
            CROSS JOIN LATERAL unnest(
                CASE WHEN bi.tdp1 IS NULL AND bi.tdp2 IS NULL THEN ARRAY['__none__']
                     ELSE array_remove(ARRAY[bi.tdp1, bi.tdp2], NULL) END
            ) AS t(value)
            {where(platform_conditions)}
            GROUP BY 1 ORDER BY t.value = '__none__', n DESC, t.value
        """
        with conn.cursor() as cur:
            cur.execute(platform_sql, params)
            platform_counts = [[r["value"], r["n"]] for r in cur.fetchall()]
            cur.execute(tdp_sql, params)
            tdp_counts = [[r["value"], r["n"]] for r in cur.fetchall()]
        return {"platforms": platform_counts, "tdps": tdp_counts}

    def retire_missing_babylon(self, current_content_ids: set[str]) -> list[dict]:
        """Mark Babylon content entities not in the current CRD scan as retired.

        Only touches source='babylon' rows — OSSPA lifecycle belongs to
        retire_missing_osspa().
        """
        if not current_content_ids:
            logger.warning("retire_skipped_empty_scan",
                           component="rcars", action="retire_removed",
                           reason="Empty scan result — refusing to retire all items")
            return []
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT ce.content_id, ce.display_name, ce.retired_at, bi.ci_name, bi.stage "
                "FROM content_entities ce "
                "JOIN babylon_items bi ON bi.content_id = ce.content_id "
                "WHERE ce.source = 'babylon'"
            )
            all_items = cur.fetchall()

            newly_retired = []
            unretired = []

            for item in all_items:
                cid = item["content_id"]
                was_retired = item.get("retired_at") is not None

                if cid not in current_content_ids and not was_retired:
                    conn.execute(
                        "UPDATE content_entities SET retired_at = NOW(), "
                        "retirement_reason = 'Disappeared from Babylon CRDs' "
                        "WHERE content_id = %s",
                        (cid,),
                    )
                    conn.execute(
                        "UPDATE performance_scores SET performance_score = 0, "
                        "score_breakdown = NULL, channel_scores = NULL "
                        "WHERE content_id = %s",
                        (cid,),
                    )
                    newly_retired.append(item)
                elif cid in current_content_ids and was_retired:
                    conn.execute(
                        "UPDATE content_entities SET retired_at = NULL, "
                        "retirement_reason = NULL WHERE content_id = %s",
                        (cid,),
                    )
                    unretired.append(item)

            if newly_retired or unretired:
                conn.commit()

            if newly_retired:
                retired_content_ids = set()
                for item in newly_retired:
                    cid = item["content_id"]
                    base = cid.removeprefix("babylon:")
                    for suffix in (".prod", ".dev", ".event", ".test"):
                        if base.endswith(suffix):
                            base = base[:-len(suffix)]
                            break
                    all_stage_cids = {
                        f"babylon:{base}{s}" for s in (".prod", ".dev", ".event", ".test")
                    }
                    unretired_siblings = conn.execute(
                        "SELECT content_id FROM content_entities "
                        "WHERE content_id = ANY(%s) AND retired_at IS NULL",
                        (list(all_stage_cids),),
                    ).fetchall()
                    if not unretired_siblings:
                        retired_content_ids.update(all_stage_cids)
                if retired_content_ids:
                    closed = self.auto_close_retired_workflows(retired_content_ids)
                    if closed:
                        logger.info("auto_closed_retirement_workflows",
                                    component="rcars", action="auto_close",
                                    count=closed)

            if unretired:
                logger.info("unretired_items",
                            component="rcars", action="unretire",
                            count=len(unretired),
                            items=[i["content_id"] for i in unretired])
            return newly_retired

    def set_content_path(self, content_id: str, path: str | None):
        self._set_showroom_override(content_id, "content_path", path)

    def _set_showroom_override(self, content_id: str, field: str, value: str | None):
        if field not in ("content_path", "showroom_url_override"):
            raise ValueError("Unsupported Showroom override")
        with self._pool.connection() as conn:
            item = self.lock_babylon_item(conn, content_id)
            if not item or item.get(field) == value:
                return
            old_source = effective_showroom_source(item)
            conn.execute(f"UPDATE babylon_items SET {field} = %s WHERE content_id = %s", (value, content_id))
            item[field] = value
            source = effective_showroom_source(item)
            kind = self._babylon_content_type(item, source)
            conn.execute("UPDATE content_entities SET content_type = %s WHERE content_id = %s", (kind, content_id))
            if old_source.status != "none" or source.status != "none":
                self.clear_babylon_generated_artifacts([content_id], conn=conn)
            if source.status in ("invalid", "ambiguous"):
                self.invalidate_babylon_scan_failure(content_id, f"{source.status}_source", source.error, conn=conn)

    def set_analysis_source(self, content_id: str, source: str,
                            custom_description: str | None = None) -> None:
        """Select the per-item analysis input; any change clears derived artifacts."""
        if source not in ("showroom", "agnosticv_description", "custom_description"):
            raise ValueError(f"Unknown analysis source: {source}")
        custom = custom_description if source == "custom_description" else None
        if source == "custom_description" and not (custom or "").strip():
            raise ValueError("Custom description is required for the custom_description source")
        with self._pool.connection() as conn:
            item = self.lock_babylon_item(conn, content_id)
            if not item:
                raise ValueError(f"Item not found: {content_id}")
            if source != "showroom":
                if content_owner(item) is not None:
                    raise ValueError(
                        "This item mirrors its owner's content; set the analysis source on the owner")
                if (item.get("content_type") or "") not in ("lab", "demo"):
                    raise ValueError("Description analysis applies to lab and demo items only")
            if source == "agnosticv_description" and not (item.get("description") or "").strip():
                raise ValueError("This item has no stored catalog description to analyze")
            override = None if source == "showroom" else source
            if (item.get("analysis_source_override") == override
                    and item.get("custom_description") == custom):
                return
            conn.execute(
                "UPDATE babylon_items SET analysis_source_override = %s, custom_description = %s "
                "WHERE content_id = %s",
                (override, custom, content_id),
            )
            self.clear_babylon_generated_artifacts([content_id], conn=conn)

    # ── Showroom analysis ──

    def upsert_showroom_analysis(self, analysis: dict[str, Any], conn=None):
        fields = [
            "content_id", "content_type", "summary",
            "products_json", "audience_json", "recommender_audience_json", "topics_json",
            "modules_json", "learning_objectives_json",
            "difficulty", "estimated_duration_min",
            "format_suitability_json", "use_cases_json",
            "last_repo_commit", "last_repo_updated",
            "last_analyzed", "is_stale", "stale_commit", "content_hash",
            "enrichment_review_needed", "review_reasons",
            "analysis_provenance_json",
        ]
        present = {k: analysis.get(k) for k in fields if k in analysis}
        if "last_analyzed" not in present:
            present["last_analyzed"] = datetime.now(timezone.utc)

        jsonb_fields = [
            "products_json", "audience_json", "recommender_audience_json", "topics_json",
            "modules_json", "learning_objectives_json",
            "format_suitability_json", "use_cases_json",
            "review_reasons",
            "analysis_provenance_json",
        ]
        for f in jsonb_fields:
            if f in present and present[f] is not None:
                present[f] = Jsonb(present[f])

        columns = list(present.keys())
        placeholders = [f"%({k})s" for k in columns]
        updates = [f"{k} = EXCLUDED.{k}" for k in columns if k != "content_id"]

        sql = f"""
            INSERT INTO showroom_analysis ({', '.join(columns)})
            VALUES ({', '.join(placeholders)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(updates)}
        """
        with self._artifact_connection(conn) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, present)

    # ── Controlled vocabulary — unknown terms queue ──

    def record_unknown_term(
        self, dimension: str, term: str, example_content_id: str | None = None
    ) -> None:
        """Upsert one row per distinct term. Re-seeing bumps occurrences.

        A term an admin has rejected is never re-surfaced: the counter is left
        alone and the status is preserved, so the queue actually drains.
        """
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO vocabulary_unknown_terms
                    (dimension, term, occurrences, example_content_id)
                VALUES (%(dimension)s, %(term)s, 1, %(example_content_id)s)
                ON CONFLICT (dimension, term) DO UPDATE SET
                    occurrences = CASE
                        WHEN vocabulary_unknown_terms.status = 'rejected'
                        THEN vocabulary_unknown_terms.occurrences
                        ELSE vocabulary_unknown_terms.occurrences + 1
                    END,
                    last_seen = CASE
                        WHEN vocabulary_unknown_terms.status = 'rejected'
                        THEN vocabulary_unknown_terms.last_seen
                        ELSE NOW()
                    END,
                    example_content_id = COALESCE(
                        vocabulary_unknown_terms.example_content_id,
                        EXCLUDED.example_content_id
                    )
                """,
                {"dimension": dimension, "term": term, "example_content_id": example_content_id},
            )
            conn.commit()

    def get_unknown_terms(
        self, status: str | None = "pending", dimension: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Queue rows, ranked by occurrences descending. status=None returns all."""
        clauses = []
        params: dict[str, Any] = {}
        if status:
            clauses.append("status = %(status)s")
            params["status"] = status
        if dimension:
            clauses.append("dimension = %(dimension)s")
            params["dimension"] = dimension
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        limit_clause = ""
        if limit:
            limit_clause = "LIMIT %(limit)s"
            params["limit"] = limit

        with self._pool.connection() as conn:
            cur = conn.execute(
                f"""
                SELECT dimension, term, occurrences, first_seen, last_seen,
                       example_content_id, status, resolved_to, resolved_by, resolved_at
                FROM vocabulary_unknown_terms
                {where}
                ORDER BY occurrences DESC, dimension, term
                {limit_clause}
                """,
                params,
            )
            return cur.fetchall()

    def resolve_unknown_term(
        self,
        dimension: str,
        term: str,
        action: str,
        resolved_to: str | None,
        resolved_by: str,
    ) -> dict[str, Any] | None:
        """Record an admin decision. Staged only — nothing about analysis changes
        until a regenerated vocabulary.yaml is committed and deployed.
        """
        status = {"alias": "aliased", "promote": "promoted", "reject": "rejected"}.get(action)
        if not status:
            raise ValueError(f"unknown vocabulary action: {action}")

        with self._pool.connection() as conn:
            cur = conn.execute(
                """
                UPDATE vocabulary_unknown_terms
                SET status = %(status)s,
                    resolved_to = %(resolved_to)s,
                    resolved_by = %(resolved_by)s,
                    resolved_at = NOW()
                WHERE dimension = %(dimension)s AND term = %(term)s
                RETURNING dimension, term, occurrences, first_seen, last_seen,
                          example_content_id, status, resolved_to, resolved_by, resolved_at
                """,
                {
                    "status": status,
                    "resolved_to": resolved_to if status == "aliased" else None,
                    "resolved_by": resolved_by,
                    "dimension": dimension,
                    "term": term,
                },
            )
            row = cur.fetchone()
            conn.commit()
            return row

    def update_content_entity_card(
        self, content_id: str,
        summary: str | None = None,
        products_json: Any = None,
        topics_json: Any = None,
        audience_json: Any = None,
        difficulty: str | None = None,
        conn=None,
    ) -> None:
        with self._artifact_connection(conn) as conn:
            conn.execute(
                """UPDATE content_entities
                   SET summary = %s, products_json = %s, topics_json = %s,
                       audience_json = %s, difficulty = %s, updated_at = NOW()
                   WHERE content_id = %s""",
                (summary,
                 Jsonb(products_json) if products_json is not None else None,
                 Jsonb(topics_json) if topics_json is not None else None,
                 Jsonb(audience_json) if audience_json is not None else None,
                 difficulty, content_id),
            )

    # ── Architecture analysis (OSSPA) ──

    def upsert_architecture_analysis(self, analysis: dict[str, Any]) -> None:
        fields = [
            "content_id", "summary", "products_json", "topics_json", "audience_json",
            "recommender_audience_json", "difficulty", "content_hash", "last_analyzed",
            "is_stale", "stale_commit",
            "solution_areas_json", "use_cases_json", "key_components_json",
            "detailed_topics_json", "asset_type",
            "enrichment_review_needed", "review_reasons", "notes",
        ]
        present = {k: analysis.get(k) for k in fields if k in analysis}
        if "last_analyzed" not in present:
            present["last_analyzed"] = datetime.now(timezone.utc)

        jsonb_fields = [
            "products_json", "topics_json", "audience_json", "recommender_audience_json",
            "solution_areas_json", "use_cases_json", "key_components_json",
            "detailed_topics_json", "review_reasons",
        ]
        for f in jsonb_fields:
            if f in present and present[f] is not None:
                present[f] = Jsonb(present[f])

        columns = list(present)
        updates = [f"{k} = EXCLUDED.{k}" for k in columns if k != "content_id"]
        sql = f"""
            INSERT INTO architecture_analysis ({', '.join(columns)})
            VALUES ({', '.join(f'%({k})s' for k in columns)})
            ON CONFLICT (content_id) DO UPDATE SET {', '.join(updates)}
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, present)
            conn.commit()

    def get_architecture_analysis(self, content_id: str) -> dict[str, Any] | None:
        with self._pool.connection() as conn:
            return conn.execute(
                "SELECT * FROM architecture_analysis WHERE content_id = %(content_id)s",
                {"content_id": content_id},
            ).fetchone()

    def ensure_architecture_analysis_row(self, content_id: str, asset_type: str | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO architecture_analysis (content_id, asset_type, is_stale) "
                "VALUES (%s, %s, TRUE) "
                "ON CONFLICT (content_id) DO UPDATE SET is_stale = TRUE",
                (content_id, asset_type),
            )
            conn.commit()

    def mark_architecture_stale(self, content_id: str, stale_commit: str | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO architecture_analysis (content_id, is_stale, stale_commit) "
                "VALUES (%s, TRUE, %s) "
                "ON CONFLICT (content_id) DO UPDATE SET is_stale = TRUE, stale_commit = EXCLUDED.stale_commit",
                (content_id, stale_commit),
            )
            conn.commit()

    def clear_architecture_stale(self, content_id: str) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "UPDATE architecture_analysis SET is_stale = FALSE, stale_commit = NULL "
                "WHERE content_id = %s", (content_id,))
            conn.commit()

    def get_showroom_analysis(self, content_id: str, conn=None, *, for_update: bool = False) -> dict[str, Any] | None:
        with self._artifact_connection(conn) as conn:
            cur = conn.execute(
                "SELECT * FROM showroom_analysis WHERE content_id = %(content_id)s" + (" FOR UPDATE" if for_update else ""),
                {"content_id": content_id},
            )
            return cur.fetchone()

    def get_display_analysis(self, content_id: str) -> dict | None:
        """What a viewer should see: a pure stub shows its owner's analysis."""
        item = self.get_babylon_item(content_id)
        owner = content_owner(item) if item else None
        if owner:
            return self.get_showroom_analysis_by_ci_name(owner)
        return self.get_showroom_analysis(content_id)

    def get_analysis(self, content_id: str) -> dict[str, Any] | None:
        """Get analysis for any content type — routes to the right table."""
        entity = self.get_content_entity(content_id)
        if not entity:
            return None
        ct = entity.get("content_type")
        if ct == "architecture":
            return self.get_architecture_analysis(content_id)
        return self.get_display_analysis(content_id)

    def get_showroom_analysis_by_ci_name(self, ci_name: str) -> dict[str, Any] | None:
        content_id = f"babylon:{ci_name}"
        return self.get_showroom_analysis(content_id)

    def _complete_showroom_donor(self, where: str, params: tuple, matches) -> dict | None:
        """First complete, current analysis from any CI and stage that passes ``matches``.

        ``where`` only narrows the candidates in SQL; ``matches`` (the analysis_identity
        matchers) is the rule. Complete means: not retired, scan succeeded, not stale, its
        signature is current for its own source, and all its embeddings exist.
        """
        with self._pool.connection() as conn:
            rows = conn.execute(f"""
                    SELECT sa.*, ce.content_type AS entity_content_type, bi.stage, bi.ci_name,
                           bi.showroom_source_json, bi.showroom_url_override, bi.content_path
                    FROM showroom_analysis sa
                    JOIN content_entities ce ON ce.content_id = sa.content_id
                    JOIN babylon_items bi ON bi.content_id = sa.content_id
                    WHERE sa.content_id != %s AND ce.retired_at IS NULL
                      AND ce.scan_status = 'success' AND sa.is_stale IS FALSE
                      AND sa.content_hash IS NOT NULL
                      AND {where}
                    ORDER BY CASE bi.stage WHEN 'prod' THEN 0 WHEN 'event' THEN 1 ELSE 2 END,
                             sa.last_analyzed DESC NULLS LAST, sa.content_id
                """, params).fetchall()
        for row in rows:
            source = effective_showroom_source(row)
            if (matches(row)
                    and signature_matches_source(row["analysis_provenance_json"]["signature"], source)
                    and row["analysis_provenance_json"].get("source") == source.to_dict()
                    and analysis_artifacts_complete(row, self.get_embeddings_for_content(row["content_id"]))):
                return row
        return None

    def find_showroom_donor_by_commit(self, *, repo: str, commit: str, content_path: str | None,
                                      analysis_config: str, entity_content_type: str,
                                      exclude_content_id: str) -> dict | None:
        """Pre-clone shortcut: same repo + commit + content_path + analysis_config."""
        return self._complete_showroom_donor(
            """sa.analysis_provenance_json->'signature'->>'repo' = %s
               AND sa.analysis_provenance_json->'signature'->>'commit' = %s
               AND sa.analysis_provenance_json->'signature'->>'content_path' IS NOT DISTINCT FROM %s
               AND sa.analysis_provenance_json->'signature'->>'context_hash' = %s
               AND ce.content_type = %s""",
            (exclude_content_id, repo, commit, content_path or None, analysis_config, entity_content_type),
            lambda row: donor_matches_commit(row, repo=repo, commit=commit, content_path=content_path,
                                             analysis_config=analysis_config,
                                             entity_content_type=entity_content_type))

    def find_showroom_donor_by_content(self, *, content_hash: str, analysis_config: str,
                                       entity_content_type: str, exclude_content_id: str) -> dict | None:
        """Post-clone lookup: same content_hash + analysis_config, any CI and stage."""
        return self._complete_showroom_donor(
            """sa.content_hash = %s
               AND sa.analysis_provenance_json->'signature'->>'context_hash' = %s
               AND ce.content_type = %s""",
            (exclude_content_id, content_hash, analysis_config, entity_content_type),
            lambda row: donor_matches_content(row, content_hash=content_hash, analysis_config=analysis_config,
                                              entity_content_type=entity_content_type))

    def get_scan_reuse_stats(self) -> dict[str, int]:
        """LLM runs vs distinct content over active Showroom analyses (nightly log line).

        An own run is an analysis that was not copied from a donor. ``extra_llm_runs`` is how
        many own runs repeated content (same content_hash + analysis_config) that another own
        run already covered. ``extra_llm_runs_hash_only`` is the same count once per-CI context
        has left analysis_config (the prompt-change PR).
        """
        with self._pool.connection() as conn:
            row = conn.execute("""
                WITH active AS (
                    SELECT sa.content_hash,
                           sa.analysis_provenance_json->'signature'->>'context_hash' AS analysis_config,
                           (sa.analysis_provenance_json->>'reused_from') IS NULL AS own_run
                    FROM showroom_analysis sa
                    JOIN content_entities ce ON ce.content_id = sa.content_id
                    WHERE ce.retired_at IS NULL AND sa.content_hash IS NOT NULL
                      AND sa.content_id NOT LIKE 'babylon:tests.%%'
                      AND COALESCE(sa.analysis_provenance_json->'signature'->>'repo', '') NOT LIKE 'description:%%'
                )
                SELECT COUNT(*) AS analyses,
                       COUNT(*) FILTER (WHERE own_run) AS llm_runs,
                       COUNT(*) FILTER (WHERE NOT own_run) AS reused,
                       COUNT(DISTINCT (content_hash, analysis_config)) AS distinct_content,
                       COUNT(DISTINCT (content_hash, analysis_config)) FILTER (WHERE own_run) AS distinct_own,
                       COUNT(DISTINCT content_hash) FILTER (WHERE own_run) AS distinct_own_hash_only
                FROM active
            """).fetchone()
        return {"analyses": row["analyses"], "llm_runs": row["llm_runs"], "reused": row["reused"],
                "distinct_content": row["distinct_content"],
                "extra_llm_runs": row["llm_runs"] - row["distinct_own"],
                "extra_llm_runs_hash_only": row["llm_runs"] - row["distinct_own_hash_only"]}

    def get_embeddings_for_content(self, content_id: str) -> list[dict[str, Any]]:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT embed_type, content_type, source, content_text, module_title, "
                    "embedding::text as embedding_text FROM embeddings WHERE content_id = %s",
                    (content_id,),
                )
                return cur.fetchall()

    def get_pure_stubs_for_owner(self, owner_ci_name: str, stages: list[str] | None = None,
                                 conn=None) -> list[dict]:
        """Non-retired Babylon items whose content owner is owner_ci_name."""
        sql = """
            SELECT ce.*, bi.*, ce.scan_status
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            WHERE ce.retired_at IS NULL
              AND bi.showroom_source_json->>'status' = 'resolved'
              AND bi.showroom_source_json->>'owner_ci_name' = %(owner)s
              AND ce.content_id != %(owner_id)s
        """
        params = {"owner": owner_ci_name, "owner_id": f"babylon:{owner_ci_name}"}
        if stages is not None:
            sql += " AND bi.stage = ANY(%(stages)s)"
            params["stages"] = stages
        sql += " ORDER BY bi.ci_name"
        with self._artifact_connection(conn) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [row for row in rows if content_owner(row) == owner_ci_name]

    def get_stub_reconciliation_candidates(self) -> list[dict]:
        """Every resolved lab/demo Babylon item; Python decides which are pure stubs."""
        with self._pool.connection() as conn:
            return conn.execute("""
                SELECT ce.*, bi.*, ce.scan_status
                FROM content_entities ce
                JOIN babylon_items bi ON bi.content_id = ce.content_id
                WHERE ce.content_type IN ('lab', 'demo')
                  AND ce.retired_at IS NULL
                  AND ce.content_id NOT LIKE 'babylon:tests.%%'
                  AND bi.showroom_source_json->>'status' = 'resolved'
            """).fetchall()

    def delete_stub_artifacts(self, content_id: str, owner_ci_name: str | None = None,
                              conn=None) -> dict[str, int]:
        """Delete a pure stub's own analysis, embeddings, and overlap pairs.

        Curator input on the stub row is merged into the owner's row first, so a
        curator's note or duration is not lost with the stub's analysis.
        """
        with self._artifact_connection(conn) as conn:
            if owner_ci_name:
                conn.execute("""
                    UPDATE showroom_analysis o
                    SET notes = COALESCE(o.notes, s.notes),
                        curated_duration_min = COALESCE(o.curated_duration_min, s.curated_duration_min),
                        enrichment_review_needed = COALESCE(o.enrichment_review_needed, FALSE)
                                                   OR COALESCE(s.enrichment_review_needed, FALSE)
                    FROM showroom_analysis s
                    WHERE s.content_id = %s AND o.content_id = %s
                """, (content_id, f"babylon:{owner_ci_name}"))
            analysis = conn.execute("DELETE FROM showroom_analysis WHERE content_id = %s",
                                    (content_id,)).rowcount
            embeddings = conn.execute("DELETE FROM embeddings WHERE content_id = %s",
                                      (content_id,)).rowcount
            overlaps = conn.execute(
                "DELETE FROM overlap_candidates WHERE content_id_a = %s OR content_id_b = %s",
                (content_id, content_id)).rowcount
        return {"analysis": analysis, "embeddings": embeddings, "overlaps": overlaps}

    def mirror_content_owner(self, stub_content_id: str, owner_ci_name: str, conn=None) -> None:
        """Copy the owner's card fields and scan_status onto its pure stub.

        No-op while the owner has no summary: copying NULL would blank a stub
        whose owner was never scanned.
        """
        with self._artifact_connection(conn) as conn:
            conn.execute("""
                UPDATE content_entities t
                SET summary = o.summary, products_json = o.products_json,
                    topics_json = o.topics_json, audience_json = o.audience_json,
                    difficulty = o.difficulty, scan_status = o.scan_status, updated_at = NOW()
                FROM content_entities o
                WHERE o.content_id = %s AND t.content_id = %s AND o.summary IS NOT NULL
            """, (f"babylon:{owner_ci_name}", stub_content_id))

    def mark_stale(self, content_id: str, new_commit: str | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "UPDATE showroom_analysis SET is_stale = TRUE, stale_commit = %s WHERE content_id = %s",
                (new_commit, content_id),
            )
            conn.commit()

    def mark_all_stale(self) -> int:
        with self._pool.connection() as conn:
            cur = conn.execute("UPDATE showroom_analysis SET is_stale = TRUE WHERE is_stale = FALSE")
            conn.commit()
            return cur.rowcount

    def clear_stale(self, content_id: str) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "UPDATE showroom_analysis SET is_stale = FALSE, stale_commit = NULL WHERE content_id = %s",
                (content_id,),
            )
            conn.commit()

    # ── Embeddings ──

    def clear_embeddings(self, content_id: str):
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM embeddings WHERE content_id = %s", (content_id,))
            conn.commit()

    def replace_embeddings(self, content_id: str, rows: list[dict], conn=None) -> None:
        """Delete all embeddings for content_id and insert rows atomically."""
        with self._artifact_connection(conn) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM embeddings WHERE content_id = %s", (content_id,))
                for r in rows:
                    cur.execute(
                        "INSERT INTO embeddings (content_id, content_type, source, embed_type,"
                        " module_title, content_text, embedding) VALUES (%s,%s,%s,%s,%s,%s,%s::vector)",
                        (r["content_id"], r["content_type"], r["source"], r["embed_type"],
                         r.get("module_title"), r["content_text"],
                         f"[{','.join(str(v) for v in r['embedding'])}]"),
                    )

    def store_embedding(
        self, content_id: str, content_type: str, source: str,
        embed_type: str, content_text: str,
        embedding: list[float], module_title: str | None = None,
    ):
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                if module_title:
                    cur.execute(
                        "DELETE FROM embeddings WHERE content_id = %s AND embed_type = %s AND module_title = %s",
                        (content_id, embed_type, module_title),
                    )
                else:
                    cur.execute(
                        "DELETE FROM embeddings WHERE content_id = %s AND embed_type = %s AND module_title IS NULL",
                        (content_id, embed_type),
                    )
                cur.execute(
                    """INSERT INTO embeddings (content_id, content_type, source, embed_type, module_title, content_text, embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s::vector)""",
                    (content_id, content_type, source, embed_type, module_title, content_text,
                     f"[{','.join(str(v) for v in embedding)}]"),
                )
            conn.commit()

    @staticmethod
    def _card_visibility_sql(
        *, content_types: list[str] | None, stages: list[str] | None, include_zt: bool,
        scope_content_ids: list[str] | None, exclude_retiring: bool,
    ) -> tuple[str, list]:
        """The ONE definition of "may this item show as an Advisor card".

        Used by search_embeddings and by get_eligible_card_rows (virtual CIs that
        might cover a hit), so a covering virtual CI is judged by the same rules
        as a card. Expects aliases ``e`` (content_id, content_type), ``ce``
        (content_entities) and ``cbi`` (babylon_items). Returns the AND-ed
        conditions (leading AND included) and their params in placeholder order.
        """
        zt_filter = ""
        if not include_zt:
            zt_filter = (
                "AND NOT EXISTS (SELECT 1 FROM babylon_items biz "
                "WHERE biz.content_id = e.content_id "
                "AND (biz.catalog_namespace LIKE 'zt-%%' OR biz.ci_name LIKE 'zt-%%'))"
            )

        stage_filter = ""
        stage_params: list = []
        if stages:
            stage_placeholders = ",".join(["%s"] * len(stages))
            # ce.status, not a babylon_items EXISTS subquery: architectures have
            # no babylon_items row and would be silently dropped.
            stage_filter = f"AND ce.status IN ({stage_placeholders})"
            stage_params = list(stages)

        ct_filter = ""
        ct_params: list = []
        if content_types:
            ct_placeholders = ",".join(["%s"] * len(content_types))
            ct_filter = f"AND e.content_type IN ({ct_placeholders})"
            ct_params = list(content_types)

        scope_filter = ""
        scope_params: list = []
        if scope_content_ids:
            scope_filter = "AND e.content_id = ANY(%s)"
            scope_params = [scope_content_ids]

        # Items whose retirement has started must not be recommended.
        # reviewed/approved/notified are still valid; 'retired' has retired_at set.
        retiring_filter = ""
        if exclude_retiring:
            # Stages share one AgV description, so a started retirement on any
            # stage sibling (same stage_key) hides them all.
            retiring_filter = (
                "AND NOT EXISTS (SELECT 1 FROM retirement_workflow rw "
                "LEFT JOIN content_entities rw_ce ON rw_ce.content_id = rw.content_id "
                "WHERE rw.status = 'started' AND rw.revived_at IS NULL "
                "AND COALESCE(rw_ce.stage_key, rw.content_id) "
                "= COALESCE(ce.stage_key, ce.content_id))"
            )

        sql = f"""
                  AND ce.retired_at IS NULL
                  AND ce.content_id NOT LIKE 'babylon:tests.%%'
                  {ct_filter}
                  {stage_filter}
                  {zt_filter}
                  {scope_filter}
                  {retiring_filter}"""
        return sql, [*ct_params, *stage_params, *scope_params]

    def search_embeddings(
        self, query_embedding: list[float], limit: int | None = 25,
        content_types: list[str] | None = None,
        stages: list[str] | None = None,
        include_zt: bool = True,
        quality_threshold: float = 0.45,
        retrieval_window: int = 200,
        scope_content_ids: list[str] | None = None,
        exclude_retiring: bool = True,
    ) -> list[dict[str, Any]]:
        visibility_sql, visibility_params = self._card_visibility_sql(
            content_types=content_types, stages=stages, include_zt=include_zt,
            scope_content_ids=scope_content_ids, exclude_retiring=exclude_retiring)

        vec_str = f"[{','.join(str(v) for v in query_embedding)}]"

        sql = f"""
            WITH candidates AS (
                SELECT e.content_id, e.embed_type, e.module_title, e.content_type, e.source,
                       1 - (e.embedding <=> %s::vector) AS similarity
                FROM embeddings e
                JOIN content_entities ce ON ce.content_id = e.content_id
                LEFT JOIN babylon_items cbi ON cbi.content_id = e.content_id
                WHERE TRUE
                  {visibility_sql}
                ORDER BY e.embedding <=> %s::vector
                LIMIT %s
            ),
            grouped AS (
                SELECT content_id, content_type, source,
                       MAX(similarity) AS best_similarity,
                       (ARRAY_AGG(embed_type ORDER BY similarity DESC))[1] AS best_match_type,
                       (ARRAY_AGG(module_title ORDER BY similarity DESC))[1] AS best_match_module
                FROM candidates
                WHERE similarity >= %s
                GROUP BY content_id, content_type, source
                ORDER BY best_similarity DESC
                LIMIT %s
            )
            SELECT g.*,
                   ce.display_name, ce.is_hands_on, ce.status, ce.stage_key,
                   bi.ci_name, bi.stage, bi.category, bi.showroom_url, bi.showroom_ref,
                   bi.is_published, bi.published_ci_name, bi.base_ci_name,
                   bi.catalog_namespace, sa.content_hash
            FROM grouped g
            JOIN content_entities ce ON ce.content_id = g.content_id
            LEFT JOIN babylon_items bi ON bi.content_id = g.content_id
            LEFT JOIN showroom_analysis sa ON sa.content_id = g.content_id
            ORDER BY g.best_similarity DESC
        """
        # limit=None: every item of the retrieval window that passes the quality bar
        # (LIMIT NULL is LIMIT ALL in Postgres).
        params = [vec_str, *visibility_params, vec_str, retrieval_window,
                  quality_threshold, limit]

        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    # Direct hide flags plus their family closure: a hidden item; the members of
    # a hidden virtual CI; a virtual CI covering a hidden member; and the
    # siblings of a hidden member. source_name is the item a curator hid.
    _ADVISOR_HIDDEN_CLOSURE_SQL = """
        WITH hidden AS (
            SELECT content_id, display_name FROM content_entities
            WHERE hidden_from_advisor
        ),
        closure AS (
            SELECT content_id AS hidden_id, content_id AS source_id,
                   display_name AS source_name
              FROM hidden
            UNION
            SELECT fm.member_content_id, h.content_id, h.display_name
              FROM hidden h
              JOIN catalog_family_members fm
                ON fm.virtual_content_id = h.content_id
            UNION
            SELECT fm.virtual_content_id, h.content_id, h.display_name
              FROM hidden h
              JOIN catalog_family_members fm
                ON fm.member_content_id = h.content_id
            UNION
            SELECT m2.member_content_id, h.content_id, h.display_name
              FROM hidden h
              JOIN catalog_family_members fm
                ON fm.member_content_id = h.content_id
              JOIN catalog_family_members m2
                ON m2.virtual_content_id = fm.virtual_content_id
        )
        SELECT DISTINCT hidden_id, source_id, source_name FROM closure
        ORDER BY hidden_id, source_name
    """

    def get_hidden_advisor_content_ids(self) -> set[str]:
        """Every content_id Advisor must not show as a card, from the direct flags."""
        with self._pool.connection() as conn:
            rows = conn.execute(self._ADVISOR_HIDDEN_CLOSURE_SQL).fetchall()
        return {row["hidden_id"] for row in rows}

    def get_advisor_hidden_sources(self, content_ids: list[str]) -> dict[str, str]:
        """content_id -> display_name of the item whose flag hides it.

        Effective visibility for Browse: an item can be hidden through another
        item's flag. Two sources for one item resolve to the first by name.
        """
        if not content_ids:
            return {}
        wanted = set(content_ids)
        with self._pool.connection() as conn:
            rows = conn.execute(self._ADVISOR_HIDDEN_CLOSURE_SQL).fetchall()
        sources: dict[str, str] = {}
        for row in rows:
            if row["hidden_id"] in wanted:
                sources.setdefault(row["hidden_id"], row["source_name"])
        return sources

    def get_family_covers(self, member_content_ids: list[str]) -> dict[str, list[str]]:
        """member content_id -> virtual CI content_ids whose family contains it.

        Empty before the first catalog refresh stores families; that means no
        family collapse, not an error.
        """
        if not member_content_ids:
            return {}
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT member_content_id, virtual_content_id FROM catalog_family_members "
                "WHERE member_content_id = ANY(%s) ORDER BY virtual_content_id",
                (list(member_content_ids),)).fetchall()
        covers: dict[str, list[str]] = {}
        for row in rows:
            covers.setdefault(row["member_content_id"], []).append(row["virtual_content_id"])
        return covers

    def get_family_rows(self, content_ids: list[str]) -> list[dict]:
        """catalog_family_members rows where any of content_ids is the virtual CI or a member."""
        with self._pool.connection() as conn:
            return conn.execute(
                "SELECT virtual_content_id, member_content_id FROM catalog_family_members "
                "WHERE virtual_content_id = ANY(%(ids)s) OR member_content_id = ANY(%(ids)s)",
                {"ids": list(content_ids)}).fetchall()

    def get_stage_copy_ids(self, content_ids: set[str] | list[str]) -> set[str]:
        """``content_ids`` plus every content_id sharing a stage_key with one of them."""
        ids = set(content_ids)
        if not ids:
            return ids
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT content_id FROM content_entities WHERE stage_key IN "
                "(SELECT stage_key FROM content_entities "
                " WHERE content_id = ANY(%s) AND stage_key IS NOT NULL)",
                (list(ids),)).fetchall()
        return ids | {row["content_id"] for row in rows}

    def count_family_members(self) -> int:
        with self._pool.connection() as conn:
            return conn.execute("SELECT COUNT(*) AS n FROM catalog_family_members").fetchone()["n"]

    def get_eligible_card_rows(
        self, content_ids: list[str], *, content_types: list[str] | None = None,
        stages: list[str] | None = None, include_zt: bool = True,
        scope_content_ids: list[str] | None = None, exclude_retiring: bool = True,
        exclude_content_ids: list[str] | None = None,
    ) -> dict[str, dict]:
        """Of ``content_ids``, those that pass the same filters as an Advisor card.

        Returns content_id -> row with the same columns search_embeddings gives
        a hit (no similarity). Judged by _card_visibility_sql, the same
        conditions as search_embeddings. ``exclude_content_ids`` also removes
        items the caller must not treat as eligible (hidden families).
        """
        if not content_ids:
            return {}
        visibility_sql, visibility_params = self._card_visibility_sql(
            content_types=content_types, stages=stages, include_zt=include_zt,
            scope_content_ids=scope_content_ids, exclude_retiring=exclude_retiring)
        exclude_sql = ""
        exclude_params: list = []
        if exclude_content_ids:
            exclude_sql = "AND NOT (e.content_id = ANY(%s))"
            exclude_params = [list(exclude_content_ids)]
        sql = f"""
            SELECT e.content_id, e.content_type, e.source,
                   ce.display_name, ce.is_hands_on, ce.status, ce.stage_key,
                   bi.ci_name, bi.stage, bi.category, bi.showroom_url, bi.showroom_ref,
                   bi.is_published, bi.published_ci_name, bi.base_ci_name,
                   bi.catalog_namespace, sa.content_hash
            FROM (SELECT content_id, content_type, source FROM content_entities
                  WHERE content_id = ANY(%s)) e
            JOIN content_entities ce ON ce.content_id = e.content_id
            LEFT JOIN babylon_items cbi ON cbi.content_id = e.content_id
            LEFT JOIN babylon_items bi ON bi.content_id = e.content_id
            LEFT JOIN showroom_analysis sa ON sa.content_id = e.content_id
            WHERE TRUE
              {visibility_sql}
              {exclude_sql}
        """
        with self._pool.connection() as conn:
            rows = conn.execute(
                sql, [list(content_ids), *visibility_params, *exclude_params]).fetchall()
        return {row["content_id"]: row for row in rows}

    def get_card_analysis(self, content_id: str) -> dict | None:
        """The analysis an Advisor card shows.

        The display analysis (a pure stub shows its owner's) when it has generated
        data (``summary`` set). A virtual CI with no usable analysis of its own (its
        Showroom did not resolve to an owner, for example a field-asset wrapper, or
        its row was cleared by a failed scan and keeps only NULLs) shows its family's
        content anchor instead. With no anchor, the own row is returned as before.
        """
        analysis = self.get_display_analysis(content_id)
        if analysis and analysis.get("summary") is not None:
            return analysis
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT sa.* FROM catalog_family_members fm "
                "JOIN showroom_analysis sa ON sa.content_id = fm.member_content_id "
                "WHERE fm.virtual_content_id = %s AND fm.role = 'anchor' "
                "ORDER BY fm.member_content_id LIMIT 1", (content_id,)).fetchone()
        return row or analysis

    def search_infrastructure_embeddings(
        self,
        query_embedding: list[float],
        limit: int = 10,
        quality_threshold: float = 0.45,
    ) -> list[dict]:
        vec_str = f"[{','.join(str(v) for v in query_embedding)}]"
        with self._pool.connection() as conn:
            rows = conn.execute(
                """
                SELECT content_id AS role_name,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM embeddings
                WHERE content_type = 'infrastructure'
                  AND 1 - (embedding <=> %s::vector) >= %s
                ORDER BY similarity DESC
                LIMIT %s
                """,
                (vec_str, vec_str, quality_threshold, limit),
            ).fetchall()
        return rows

    # ── Enrichment ──

    def add_enrichment_tag(self, content_id: str, tag_type: str, tag_value: str, added_by: str | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO enrichment_tags (content_id, tag_type, tag_value, added_by) VALUES (%s, %s, %s, %s) ON CONFLICT (content_id, tag_type, tag_value) DO NOTHING",
                (content_id, tag_type, tag_value, added_by),
            )
            conn.commit()

    def remove_enrichment_tag(self, content_id: str, tag_type: str, tag_value: str) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "DELETE FROM enrichment_tags WHERE content_id = %s AND tag_type = %s AND tag_value = %s",
                (content_id, tag_type, tag_value),
            )
            conn.commit()

    def remove_enrichment_tag_by_id(self, tag_id: int, content_id: str | None = None) -> None:
        if content_id is not None:
            sql = "DELETE FROM enrichment_tags WHERE id = %s AND content_id = %s"
            params = (tag_id, content_id)
        else:
            sql = "DELETE FROM enrichment_tags WHERE id = %s"
            params = (tag_id,)
        with self._pool.connection() as conn:
            conn.execute(sql, params)
            conn.commit()

    def get_enrichment_tags(self, content_id: str) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT id, tag_type, tag_value, added_by, added_at FROM enrichment_tags WHERE content_id = %s ORDER BY added_at",
                (content_id,),
            )
            return cur.fetchall()

    def get_enrichment_tags_for_items(self, content_ids: list[str]) -> dict[str, list[dict]]:
        if not content_ids:
            return {}
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT content_id, id, tag_type, tag_value, added_by FROM enrichment_tags WHERE content_id = ANY(%s) ORDER BY content_id, added_at",
                (content_ids,),
            )
            result: dict[str, list] = {cid: [] for cid in content_ids}
            for row in cur.fetchall():
                result[row["content_id"]].append(row)
            return result

    def _is_architecture(self, content_id: str) -> bool:
        entity = self.get_content_entity(content_id)
        return (entity or {}).get("source") == "portfolio_arch"

    def set_enrichment_note(self, content_id: str, note: str) -> None:
        with self._pool.connection() as conn:
            if self._is_architecture(content_id):
                conn.execute(
                    "INSERT INTO architecture_analysis (content_id, notes) VALUES (%s, %s) "
                    "ON CONFLICT (content_id) DO UPDATE SET notes = EXCLUDED.notes",
                    (content_id, note))
            else:
                conn.execute(
                    "UPDATE showroom_analysis SET notes = %s WHERE content_id = %s",
                    (note, content_id))
            conn.commit()

    def set_enrichment_review_flag(self, content_id: str, needed: bool) -> None:
        with self._pool.connection() as conn:
            if self._is_architecture(content_id):
                conn.execute(
                    "INSERT INTO architecture_analysis (content_id, enrichment_review_needed) "
                    "VALUES (%s, %s) "
                    "ON CONFLICT (content_id) DO UPDATE SET enrichment_review_needed = EXCLUDED.enrichment_review_needed",
                    (content_id, needed))
            else:
                conn.execute(
                    "UPDATE showroom_analysis SET enrichment_review_needed = %s WHERE content_id = %s",
                    (needed, content_id))
            conn.commit()

    def set_hidden_from_advisor(self, content_id: str, hidden: bool, *, conn=None) -> None:
        """Set the curator flag that removes an item and its family from Advisor.

        Joins the caller's transaction when ``conn`` is given, so the flag and
        its action-log row commit together.
        """
        sql = "UPDATE content_entities SET hidden_from_advisor = %s WHERE content_id = %s"
        if conn is not None:
            conn.execute(sql, (hidden, content_id))
            return
        with self._pool.connection() as own:
            own.execute(sql, (hidden, content_id))
            own.commit()

    def set_curated_duration(self, content_id: str, duration_min: int | None, updated_by: str | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "UPDATE showroom_analysis SET curated_duration_min = %s WHERE content_id = %s",
                (duration_min, content_id),
            )
            conn.commit()
        logger.info("curated_duration_set", component="rcars", action="set_curated_duration",
                    content_id=content_id, duration_min=duration_min, updated_by=updated_by)

    # ── Infrastructure metadata (workloads, ACL groups, mapping) ──

    def sync_workloads(self, content_id: str, workloads: list[dict]) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "DELETE FROM babylon_item_workloads WHERE content_id = %s", (content_id,)
            )
            for w in workloads:
                conn.execute(
                    "INSERT INTO babylon_item_workloads (content_id, workload_fqcn, workload_role, workload_collection) "
                    "VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (content_id, w["fqcn"], w["role"], w.get("collection")),
                )
            conn.commit()

    def sync_acl_groups(self, content_id: str, groups: list[str]) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "DELETE FROM babylon_item_acl_groups WHERE content_id = %s", (content_id,)
            )
            for g in groups:
                conn.execute(
                    "INSERT INTO babylon_item_acl_groups (content_id, group_name) "
                    "VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (content_id, g),
                )
            conn.commit()

    def get_workloads(self, content_id: str) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT biw.workload_fqcn, biw.workload_role, biw.workload_collection, "
                "       (i.role_name IS NOT NULL) AS has_infrastructure "
                "FROM babylon_item_workloads biw "
                "LEFT JOIN infrastructure i ON i.role_name = biw.workload_role "
                "WHERE biw.content_id = %s ORDER BY biw.workload_role",
                (content_id,),
            )
            return cur.fetchall()

    def get_acl_groups(self, content_id: str) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT group_name FROM babylon_item_acl_groups "
                "WHERE content_id = %s ORDER BY group_name",
                (content_id,),
            )
            return [{"group_name": row["group_name"]} for row in cur.fetchall()]

    def get_workload_classifications(self, content_id: str) -> list[dict]:
        sql = """
            SELECT p.product_name, i.description, i.category
            FROM babylon_item_workloads biw
            JOIN infrastructure i ON i.role_name = biw.workload_role AND i.type = 'workload'
            LEFT JOIN LATERAL jsonb_array_elements_text(COALESCE(i.products, '[]'::jsonb))
                AS p(product_name) ON true
            WHERE biw.content_id = %(content_id)s
        """
        with self._pool.connection() as conn:
            return conn.execute(sql, {"content_id": content_id}).fetchall()

    def upsert_workload_alias(self, product_name: str, alias: str) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO workload_aliases (product_name, alias) "
                "VALUES (%s, %s) ON CONFLICT (alias) DO NOTHING",
                (product_name, alias),
            )
            conn.commit()

    def list_workload_aliases(self) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT * FROM workload_aliases ORDER BY product_name, alias"
            )
            return cur.fetchall()

    def _resolve_workload_aliases(self, names: list[str]) -> list[str]:
        if not names:
            return names
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT alias, product_name FROM workload_aliases WHERE alias = ANY(%s)",
                (names,),
            )
            alias_map = {row["alias"]: row["product_name"] for row in cur.fetchall()}
        return [alias_map.get(n, n) for n in names]

    def get_infra_stats(self) -> dict:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) AS count FROM babylon_items bi "
                    "JOIN content_entities ce ON ce.content_id = bi.content_id "
                    "WHERE bi.is_agd_v2 = TRUE AND ce.retired_at IS NULL"
                )
                v2_items = cur.fetchone()["count"]
                cur.execute(
                    "SELECT COUNT(DISTINCT biw.content_id) AS count FROM babylon_item_workloads biw "
                    "JOIN content_entities ce ON ce.content_id = biw.content_id WHERE ce.retired_at IS NULL"
                )
                with_workloads = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) AS count FROM infrastructure WHERE type = 'workload'")
                workload_count = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) AS count FROM infrastructure WHERE type = 'config'")
                config_count = cur.fetchone()["count"]
        return {
            "v2_items": v2_items,
            "with_workloads": with_workloads,
            "infrastructure_workloads": workload_count,
            "infrastructure_configs": config_count,
        }

    def get_catalog_facets(self) -> dict:
        with self._pool.connection() as conn:
            cur = conn.execute("""
                SELECT i.role_name, i.products, i.category, COUNT(DISTINCT biw.content_id) AS ci_count
                FROM infrastructure i
                JOIN babylon_item_workloads biw ON biw.workload_role = i.role_name
                JOIN babylon_items bi ON bi.content_id = biw.content_id AND bi.is_prod = TRUE
                JOIN content_entities ce ON ce.content_id = bi.content_id AND ce.retired_at IS NULL
                WHERE i.type = 'workload'
                GROUP BY i.role_name, i.products, i.category
                ORDER BY ci_count DESC
            """)
            workloads = cur.fetchall()

            cur = conn.execute("""
                SELECT bi.agd_config, COUNT(*) AS ci_count
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                WHERE bi.is_agd_v2 = TRUE AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                GROUP BY bi.agd_config ORDER BY ci_count DESC
            """)
            configs = cur.fetchall()

            cur = conn.execute("""
                SELECT bi.cloud_provider, COUNT(*) AS ci_count
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                WHERE bi.is_agd_v2 = TRUE AND bi.cloud_provider IS NOT NULL
                  AND bi.cloud_provider != 'none' AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                GROUP BY bi.cloud_provider ORDER BY ci_count DESC
            """)
            cloud_providers = cur.fetchall()

            cur = conn.execute("""
                SELECT bi.os_image, COUNT(*) AS ci_count
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                WHERE bi.is_agd_v2 = TRUE AND bi.os_image IS NOT NULL
                  AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                GROUP BY bi.os_image ORDER BY ci_count DESC
            """)
            os_images = cur.fetchall()

        # Flatten products JSONB arrays from infrastructure rows into a deduped ordered list
        seen: set[str] = set()
        product_names: list[str] = []
        for row in workloads:
            for p in (row["products"] or []):
                if p not in seen:
                    seen.add(p)
                    product_names.append(p)
        with self._pool.connection() as conn:
            cur = conn.execute("""
                SELECT DISTINCT unnest(pa.solutions) AS value
                FROM portfolio_architectures pa
                JOIN content_entities ce ON ce.content_id = pa.content_id
                WHERE ce.retired_at IS NULL AND ce.status = 'prod'
                ORDER BY value
            """)
            solutions_list = [row["value"] for row in cur.fetchall() if row["value"]]

            cur = conn.execute("""
                SELECT DISTINCT unnest(pa.verticals) AS value
                FROM portfolio_architectures pa
                JOIN content_entities ce ON ce.content_id = pa.content_id
                WHERE ce.retired_at IS NULL AND ce.status = 'prod'
                ORDER BY value
            """)
            verticals_list = [row["value"] for row in cur.fetchall() if row["value"]]

            cur = conn.execute("""
                SELECT DISTINCT jsonb_array_elements_text(ce.audience_json) AS value
                FROM content_entities ce
                WHERE ce.retired_at IS NULL AND ce.status = 'prod'
                  AND jsonb_typeof(ce.audience_json) = 'array'
                ORDER BY value
            """)
            audience_list = [row["value"] for row in cur.fetchall() if row["value"]]

            cur = conn.execute("""
                SELECT DISTINCT bi.platform AS value
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                WHERE bi.platform IS NOT NULL AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                ORDER BY value
            """)
            platforms_list = [row["value"] for row in cur.fetchall() if row["value"]]

            cur = conn.execute("""
                SELECT DISTINCT value
                FROM (
                    SELECT bi.tdp1 AS value
                    FROM babylon_items bi
                    JOIN content_entities ce ON ce.content_id = bi.content_id
                    WHERE bi.tdp1 IS NOT NULL AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                    UNION
                    SELECT bi.tdp2 AS value
                    FROM babylon_items bi
                    JOIN content_entities ce ON ce.content_id = bi.content_id
                    WHERE bi.tdp2 IS NOT NULL AND bi.is_prod = TRUE AND ce.retired_at IS NULL
                ) AS tdp_union
                ORDER BY value
            """)
            tdps_list = [row["value"] for row in cur.fetchall() if row["value"]]

        return {
            "workloads": product_names,
            "agd_configs": [row["agd_config"] for row in configs],
            "cloud_providers": [row["cloud_provider"] for row in cloud_providers],
            "os_images": [row["os_image"] for row in os_images],
            "solutions": solutions_list,
            "verticals": verticals_list,
            "audience": audience_list,
            "platforms": platforms_list,
            "tdps": tdps_list,
        }

    # ── Infrastructure catalog ──

    def upsert_infrastructure(
        self, role_name: str, fqcn: str | None, collection: str | None,
        type: str, description: str | None, products: list, capabilities: list,
        category: str | None, requires: list, source_sha: str | None,
    ) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO infrastructure "
                "(role_name, fqcn, collection, type, description, products, capabilities, "
                "category, requires, source_sha, scanned_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()) "
                "ON CONFLICT (role_name) DO UPDATE SET "
                "fqcn = EXCLUDED.fqcn, collection = EXCLUDED.collection, type = EXCLUDED.type, "
                "description = EXCLUDED.description, products = EXCLUDED.products, "
                "capabilities = EXCLUDED.capabilities, category = EXCLUDED.category, "
                "requires = EXCLUDED.requires, source_sha = EXCLUDED.source_sha, "
                "scanned_at = EXCLUDED.scanned_at",
                (role_name, fqcn, collection, type, description,
                 Jsonb(products), Jsonb(capabilities), category, Jsonb(requires), source_sha),
            )
            conn.commit()

    def get_infrastructure_scan_sha(self, collection: str) -> str | None:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT DISTINCT source_sha FROM infrastructure WHERE collection = %s AND source_sha IS NOT NULL",
                (collection,),
            )
            rows = cur.fetchall()
            if len(rows) == 1:
                return rows[0]["source_sha"]
            return None

    def delete_infrastructure_absent(
        self, collection: str, infra_type: str, present: set[str]
    ) -> int:
        """Hard-delete infrastructure rows (and their embeddings) for entries no longer in the scanned set."""
        if not present:
            return 0
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM embeddings WHERE content_type = 'infrastructure' AND content_id IN ("
                    "  SELECT role_name FROM infrastructure"
                    "  WHERE collection = %s AND type = %s AND role_name != ALL(%s)"
                    ")",
                    (collection, infra_type, list(present)),
                )
                cur.execute(
                    "DELETE FROM infrastructure WHERE collection = %s AND type = %s AND role_name != ALL(%s)",
                    (collection, infra_type, list(present)),
                )
                deleted = cur.rowcount
            conn.commit()
        return deleted

    def get_infrastructure(self, role_name: str) -> dict | None:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT * FROM infrastructure WHERE role_name = %s", (role_name,)
            )
            return cur.fetchone()

    def list_infrastructure(
        self, type_filter: str | None = None, category_filter: str | None = None,
        collection_filter: str | None = None, search: str | None = None,
        limit: int = 500,
    ) -> list[dict]:
        conditions = []
        params: dict[str, Any] = {}
        if type_filter:
            conditions.append("i.type = %(type)s")
            params["type"] = type_filter
        if category_filter:
            conditions.append("i.category = %(category)s")
            params["category"] = category_filter
        if collection_filter:
            conditions.append("i.collection = %(collection)s")
            params["collection"] = collection_filter
        if search:
            conditions.append(
                "(i.role_name ILIKE %(search)s OR i.description ILIKE %(search)s "
                "OR i.products::text ILIKE %(search)s OR i.capabilities::text ILIKE %(search)s)"
            )
            params["search"] = f"%{search}%"
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"SELECT * FROM infrastructure i {where} ORDER BY i.role_name LIMIT %(limit)s"
        params["limit"] = limit
        with self._pool.connection() as conn:
            return conn.execute(sql, params).fetchall()

    def get_infrastructure_with_item_counts(
        self, type_filter: str | None = None, category_filter: str | None = None,
        collection_filter: str | None = None, search: str | None = None,
        has_mappings: bool | None = None, limit: int = 500,
    ) -> list[dict]:
        conditions = []
        params: dict[str, Any] = {}
        if type_filter:
            conditions.append("i.type = %(type)s")
            params["type"] = type_filter
        if category_filter:
            conditions.append("i.category = %(category)s")
            params["category"] = category_filter
        if collection_filter:
            conditions.append("i.collection = %(collection)s")
            params["collection"] = collection_filter
        if search:
            conditions.append(
                "(i.role_name ILIKE %(search)s OR i.description ILIKE %(search)s "
                "OR i.products::text ILIKE %(search)s OR i.capabilities::text ILIKE %(search)s)"
            )
            params["search"] = f"%{search}%"
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        # Count linked CIs: workloads via babylon_item_workloads, configs via babylon_items.agd_config
        base_sql = f"""
            SELECT i.*,
                COALESCE(wc.cnt, 0) + COALESCE(cc.cnt, 0) AS item_count
            FROM infrastructure i
            LEFT JOIN (
                SELECT biw.workload_role AS role_name, COUNT(DISTINCT ce.display_name) AS cnt
                FROM babylon_item_workloads biw
                JOIN content_entities ce ON ce.content_id = biw.content_id AND ce.retired_at IS NULL
                GROUP BY biw.workload_role
            ) wc ON wc.role_name = i.role_name AND i.type = 'workload'
            LEFT JOIN (
                SELECT bi.agd_config AS role_name, COUNT(DISTINCT ce.display_name) AS cnt
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id AND ce.retired_at IS NULL
                WHERE bi.agd_config IS NOT NULL
                GROUP BY bi.agd_config
            ) cc ON cc.role_name = i.role_name AND i.type = 'config'
            {where}
        """
        params["limit"] = limit

        if has_mappings is not None:
            having = "> 0" if has_mappings else "= 0"
            sql = f"WITH infra AS ({base_sql}) SELECT * FROM infra WHERE item_count {having} ORDER BY role_name LIMIT %(limit)s"
        else:
            sql = f"{base_sql} ORDER BY i.role_name LIMIT %(limit)s"

        with self._pool.connection() as conn:
            return conn.execute(sql, params).fetchall()

    def get_infrastructure_linked_items(self, role_name: str, infra_type: str) -> list[dict]:
        with self._pool.connection() as conn:
            if infra_type == "config":
                return conn.execute("""
                    SELECT ce.content_id, ce.display_name, ce.content_type, bi.ci_name, bi.stage
                    FROM babylon_items bi
                    JOIN content_entities ce ON ce.content_id = bi.content_id AND ce.retired_at IS NULL
                    WHERE bi.agd_config = %(rn)s ORDER BY ce.display_name
                """, {"rn": role_name}).fetchall()
            return conn.execute("""
                SELECT ce.content_id, ce.display_name, ce.content_type, bi.ci_name, bi.stage
                FROM babylon_item_workloads biw
                JOIN babylon_items bi ON bi.content_id = biw.content_id
                JOIN content_entities ce ON ce.content_id = bi.content_id AND ce.retired_at IS NULL
                WHERE biw.workload_role = %(rn)s ORDER BY ce.display_name
            """, {"rn": role_name}).fetchall()

    # ── Token usage ──

    def log_token_usage(
        self, operation: str, model: str, input_tokens: int, output_tokens: int,
        ci_name: str | None = None, query_text: str | None = None,
        provider: str = "anthropic",
    ) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """INSERT INTO token_usage (operation, model, input_tokens, output_tokens, ci_name, query_text, provider)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (operation, model, input_tokens, output_tokens, ci_name, query_text, provider),
            )
            conn.commit()

    def get_token_stats(self, days: int | None = 30) -> list[dict[str, Any]]:
        where = "WHERE created_at >= NOW() - %(days)s * INTERVAL '1 day'" if days else ""
        params: dict[str, Any] = {"days": days} if days else {}
        sql = f"""
            SELECT operation, model, COALESCE(provider, 'anthropic') AS provider,
                   COUNT(*) AS calls,
                   SUM(input_tokens) AS input_tokens,
                   SUM(output_tokens) AS output_tokens,
                   SUM(input_tokens + output_tokens) AS total_tokens
            FROM token_usage {where}
            GROUP BY operation, model, COALESCE(provider, 'anthropic') ORDER BY total_tokens DESC
        """
        with self._pool.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    def get_recent_queries(self, days: int | None = 30, limit: int = 50) -> list[dict[str, Any]]:
        time_filter = "AND created_at >= NOW() - %(days)s * INTERVAL '1 day'" if days else ""
        params: dict[str, Any] = {"days": days, "limit": limit} if days else {"limit": limit}
        sql = f"""
            SELECT query_text, date_trunc('minute', created_at) AS query_time,
                   SUM(CASE WHEN operation = 'triage' THEN input_tokens ELSE 0 END) AS triage_input,
                   SUM(CASE WHEN operation = 'triage' THEN output_tokens ELSE 0 END) AS triage_output,
                   SUM(CASE WHEN operation = 'rationale' THEN input_tokens ELSE 0 END) AS rationale_input,
                   SUM(CASE WHEN operation = 'rationale' THEN output_tokens ELSE 0 END) AS rationale_output,
                   SUM(input_tokens + output_tokens) AS total_tokens
            FROM token_usage
            WHERE operation IN ('triage', 'rationale') AND query_text IS NOT NULL {time_filter}
            GROUP BY query_text, date_trunc('minute', created_at)
            ORDER BY query_time DESC LIMIT %(limit)s
        """
        with self._pool.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    # ── Scan management ──

    def clear_babylon_generated_artifacts(self, content_ids: list[str], *, conn) -> dict[str, int]:
        """Internal target-only invalidation; caller owns validation and locks.

        No human fields, identity/source metadata, or operational histories are
        changed. Shared by failure handling, source transitions, and opt-in reset.
        """
        analysis = conn.execute(
            "UPDATE showroom_analysis SET summary = NULL, products_json = NULL, topics_json = NULL, "
            "audience_json = NULL, recommender_audience_json = NULL, difficulty = NULL, content_hash = NULL, "
            "last_analyzed = NULL, is_stale = TRUE, stale_commit = NULL, content_type = NULL, modules_json = NULL, "
            "learning_objectives_json = NULL, estimated_duration_min = NULL, format_suitability_json = NULL, "
            "use_cases_json = NULL, last_repo_commit = NULL, last_repo_updated = NULL, analysis_provenance_json = NULL "
            "WHERE content_id = ANY(%s)", (content_ids,),
        ).rowcount
        items = conn.execute(
            "UPDATE content_entities SET summary = NULL, products_json = NULL, topics_json = NULL, audience_json = NULL, "
            "difficulty = NULL, scan_status = 'not_scanned', scan_error_class = NULL, scan_error = NULL, scan_failed_at = NULL "
            "WHERE content_id = ANY(%s)", (content_ids,),
        ).rowcount
        embeddings = conn.execute(
            "DELETE FROM embeddings WHERE content_id = ANY(%s) AND source = 'babylon' AND embed_type IN ('summary', 'module')", (content_ids,),
        ).rowcount
        overlaps = conn.execute(
            "DELETE FROM overlap_candidates WHERE content_id_a = ANY(%s) OR content_id_b = ANY(%s)", (content_ids, content_ids),
        ).rowcount
        return {"items": items, "analysis": analysis, "embeddings": embeddings, "overlaps": overlaps}

    def invalidate_babylon_scan_failure(self, content_id: str, error_class: str, message: str | None, *, conn):
        self.clear_babylon_generated_artifacts([content_id], conn=conn)
        self.set_scan_status(content_id, "failed", error_class, message, conn=conn)

    def _showroom_reset_ids(self, conn, ids):
        # Sandbox cards are generated by the separate infrastructure-summary
        # workflow, not rcars scan. A Showroom reset must leave them intact.
        return [row["content_id"] for row in conn.execute(
            "SELECT content_id FROM content_entities WHERE content_id = ANY(%s) "
            "AND content_type IN ('lab', 'demo') ORDER BY content_id", (ids,),
        ).fetchall()]

    def _validate_babylon_reset_targets(self, conn, content_ids: list[str]) -> list[str]:
        ids = sorted(set(content_ids))
        if any(not cid.startswith("babylon:") for cid in ids):
            raise ValueError("Reset accepts only explicit Babylon content IDs")
        actual = conn.execute(
            "SELECT ce.content_id FROM content_entities ce JOIN babylon_items bi USING (content_id) "
            "WHERE ce.source = 'babylon' AND ce.content_id = ANY(%s)", (ids,),
        ).fetchall()
        if {row["content_id"] for row in actual} != set(ids):
            raise ValueError("Reset includes missing or non-Babylon content IDs")
        return ids

    def preview_babylon_scan_artifacts(self, content_ids: list[str]) -> dict[str, int]:
        with self._pool.connection() as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            ids = self._validate_babylon_reset_targets(conn, content_ids)
            ids = self._showroom_reset_ids(conn, ids)
            counts = {"items": len(ids)}
            for key, table, where in (
                ("analysis", "showroom_analysis", "content_id = ANY(%s)"),
                ("embeddings", "embeddings", "content_id = ANY(%s) AND source = 'babylon' AND embed_type IN ('summary', 'module')"),
                ("overlaps", "overlap_candidates", "content_id_a = ANY(%s) OR content_id_b = ANY(%s)"),
            ):
                counts[key] = conn.execute(f"SELECT count(*) AS n FROM {table} WHERE {where}",
                    (ids, ids) if key == "overlaps" else (ids,)).fetchone()["n"]
            return counts

    def reset_babylon_scan_artifacts(self, content_ids: list[str]) -> dict[str, int]:
        """Opt-in maintenance operation; callers MUST stop/drain all scan producers.

        The job check is a guard, not race safety against active CLI/queue producers.
        Preserve identity, source/curator overrides, human review fields and history.
        """
        with self._pool.connection() as conn:
            ids = self._validate_babylon_reset_targets(conn, content_ids)
            conn.execute("SELECT content_id FROM content_entities WHERE content_id = ANY(%s) ORDER BY content_id FOR UPDATE", (ids,)).fetchall()
            ids = self._showroom_reset_ids(conn, ids)
            outstanding = conn.execute(
                "SELECT id FROM jobs WHERE status IN ('queued', 'running') AND "
                "(queue IN ('scan', 'analyze') OR job_type IN ('analyze', 'scan', 'rescan_all', 'check_stale', "
                "'refresh', 'maintenance', 'sandbox_summary', 'workload_scan')) LIMIT 1"
            ).fetchone()
            if outstanding:
                raise RuntimeError("Reset refused: outstanding scan-related jobs; stop producers/workers and drain old work first")
            return self.clear_babylon_generated_artifacts(ids, conn=conn)

    def get_items_needing_analysis(self, settings=None, *, force: bool = False) -> list[dict[str, Any]]:
        from rcars.config import Settings
        from rcars.services.analyzer import description_work_needed, showroom_work_needed
        settings = settings or Settings(database_url=self._url)
        with self._pool.connection() as conn:
            cur = conn.execute("""
                SELECT ce.*, bi.*, ce.scan_status,
                       sa.content_hash, sa.last_repo_commit, sa.is_stale,
                       sa.analysis_provenance_json
                FROM content_entities ce
                JOIN babylon_items bi ON bi.content_id = ce.content_id
                LEFT JOIN showroom_analysis sa ON sa.content_id = ce.content_id
                WHERE ce.content_type IN ('lab', 'demo')
                  AND ce.retired_at IS NULL
                  AND ce.content_id NOT LIKE 'babylon:tests.%%'
                ORDER BY bi.ci_name
            """)
            all_needing = cur.fetchall()

        selected = []
        for item in all_needing:
            if content_owner(item) is not None:
                continue
            analysis = self.get_showroom_analysis(item["content_id"]) or {}
            embeddings = self.get_embeddings_for_content(item["content_id"])
            if effective_analysis_source(item) != "showroom":
                if force or description_work_needed(item, analysis, embeddings, settings):
                    selected.append(item)
                continue
            source = effective_showroom_source(item)
            if source.status != "resolved":
                continue
            if force or showroom_work_needed(item, analysis, embeddings, settings):
                selected.append(item)
        return selected

    def get_stale_check_candidates(self) -> list[dict]:
        sql = """
            SELECT ce.*, bi.*, ce.scan_status, sa.content_hash, sa.last_repo_commit,
                   sa.analysis_provenance_json
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            JOIN showroom_analysis sa ON sa.content_id = ce.content_id
            WHERE ce.content_type IN ('lab', 'demo')
              AND ce.retired_at IS NULL
              AND ce.content_id NOT LIKE 'babylon:tests.%%'
        """
        with self._pool.connection() as conn:
            rows = conn.execute(sql).fetchall()
        return [row for row in rows
                if content_owner(row) is None and effective_analysis_source(row) == "showroom"]

    def get_sandboxes_needing_summary(self) -> list[dict]:
        sql = """
            SELECT ce.content_id, ce.display_name, ce.summary,
                   ce.audience_json, ce.difficulty,
                   bi.ci_name, bi.description, bi.cloud_provider,
                   bi.ocp_version, bi.agd_config
            FROM content_entities ce
            JOIN babylon_items bi ON bi.content_id = ce.content_id
            WHERE ce.content_type = 'sandbox'
              AND ce.retired_at IS NULL
              AND ce.content_id NOT LIKE 'babylon:tests.%%'
              AND ce.summary IS NULL
        """
        with self._pool.connection() as conn:
            return conn.execute(sql).fetchall()

    def get_scan_dedup_stats(self) -> dict[str, int]:
        count = len(self.get_items_needing_analysis())
        return {"total_scannable": count, "stage_jobs": count, "unique_pairs": count, "will_propagate": 0}

    def set_scan_status(self, content_id: str, status: str, error_class: str | None = None, error_message: str | None = None, conn=None):
        def _do(c):
            if status in ("success", "excluded"):
                c.execute(
                    "UPDATE content_entities SET scan_status = %s, scan_error_class = NULL, scan_error = NULL, scan_failed_at = NULL WHERE content_id = %s",
                    (status, content_id),
                )
            else:
                c.execute(
                    "UPDATE content_entities SET scan_status = %s, scan_error_class = %s, scan_error = %s, scan_failed_at = %s WHERE content_id = %s",
                    (status, error_class, error_message, datetime.now(timezone.utc), content_id),
                )
        if conn:
            _do(conn)
        else:
            with self._pool.connection() as conn:
                _do(conn)
                conn.commit()

    def get_scan_failures(self) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute("""
                SELECT ce.content_id, bi.ci_name, ce.display_name, bi.stage,
                       ce.scan_error_class, ce.scan_error, ce.scan_failed_at,
                       bi.showroom_url, bi.showroom_url_override
                FROM content_entities ce
                LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id
                WHERE ce.scan_status = 'failed' AND ce.retired_at IS NULL
                  AND ce.content_id NOT LIKE 'babylon:tests.%%'
                ORDER BY ce.scan_failed_at DESC
            """)
            return cur.fetchall()

    def set_showroom_url_override(self, content_id: str, override_url: str | None):
        self._set_showroom_override(content_id, "showroom_url_override", override_url)

    # ── Status / currency ──

    def get_status_summary(self) -> dict[str, int]:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) as count FROM content_entities WHERE retired_at IS NULL")
                total = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.is_prod = TRUE AND ce.retired_at IS NULL")
                prod = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.showroom_url IS NOT NULL AND bi.showroom_url != '' AND (bi.is_published IS NULL OR bi.is_published = FALSE) AND ce.retired_at IS NULL")
                with_showroom = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM showroom_analysis sa JOIN content_entities ce ON ce.content_id = sa.content_id WHERE ce.retired_at IS NULL")
                analyzed = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM showroom_analysis sa JOIN content_entities ce ON ce.content_id = sa.content_id WHERE sa.is_stale = TRUE AND ce.retired_at IS NULL")
                stale = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM content_entities ce WHERE ce.scan_status = 'failed' AND ce.retired_at IS NULL")
                scan_failures = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM content_entities WHERE retired_at IS NOT NULL")
                retired = cur.fetchone()["count"]
        return {"total": total, "prod": prod, "with_showroom": with_showroom, "analyzed": analyzed, "stale": stale, "scan_failures": scan_failures, "retired": retired}

    def get_db_currency(self, stale_days: int = 3) -> dict:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT MAX(ce.last_refreshed) as max_refreshed FROM content_entities ce WHERE ce.retired_at IS NULL")
                row = cur.fetchone()
                last_refresh = row["max_refreshed"] if row else None
                catalog_stale = True
                catalog_date = "never"
                if last_refresh:
                    catalog_stale = (datetime.now(timezone.utc) - last_refresh) > timedelta(days=stale_days)
                    catalog_date = last_refresh.strftime("%Y.%m.%d")
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.showroom_url IS NOT NULL AND bi.showroom_url != '' AND (bi.is_published IS NULL OR bi.is_published = FALSE) AND ce.retired_at IS NULL")
                scannable = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM showroom_analysis sa JOIN content_entities ce ON ce.content_id = sa.content_id WHERE ce.retired_at IS NULL")
                analyzed = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM showroom_analysis sa JOIN content_entities ce ON ce.content_id = sa.content_id WHERE sa.is_stale = TRUE AND ce.retired_at IS NULL")
                stale_count = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM content_entities ce WHERE ce.scan_status = 'failed' AND ce.retired_at IS NULL")
                failed_count = cur.fetchone()["count"]
                cur.execute(
                    "SELECT MAX(completed_at) as last_run FROM jobs "
                    "WHERE job_type = 'maintenance' AND status = 'complete'"
                )
                row = cur.fetchone()
                last_pipeline_run = row["last_run"] if row else None
        unanalyzed = max(0, scannable - analyzed - failed_count)
        incomplete = stale_count + unanalyzed + failed_count
        analysis_stale = (incomplete / scannable > 0.10) if scannable > 0 else True
        analysis_date = last_pipeline_run.strftime("%Y.%m.%d") if last_pipeline_run else "never"
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) as count FROM content_entities WHERE retired_at IS NULL")
                total = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.is_prod = TRUE AND ce.retired_at IS NULL")
                prod = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.stage = 'dev' AND ce.retired_at IS NULL")
                dev = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM babylon_items bi JOIN content_entities ce ON ce.content_id = bi.content_id WHERE bi.stage = 'event' AND ce.retired_at IS NULL")
                event = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) as count FROM content_entities WHERE retired_at IS NOT NULL")
                retired = cur.fetchone()["count"]
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT COUNT(*) as cnt FROM (
                        SELECT DISTINCT COALESCE(bi.showroom_url_override, bi.showroom_url), COALESCE(bi.showroom_ref, '')
                        FROM babylon_items bi
                        JOIN content_entities ce ON ce.content_id = bi.content_id
                        WHERE bi.showroom_url IS NOT NULL AND bi.showroom_url != ''
                          AND (bi.is_published IS NULL OR bi.is_published = FALSE)
                          AND ce.retired_at IS NULL
                    ) sub
                """)
                unique_showrooms = cur.fetchone()["cnt"]
        return {
            "total": total, "prod": prod, "dev": dev, "event": event, "retired": retired,
            "scannable": scannable, "unique_showrooms": unique_showrooms, "analyzed": analyzed,
            "last_refresh": catalog_date, "is_stale": catalog_stale,
            "catalog_stale": catalog_stale, "catalog_date": catalog_date,
            "analysis_stale": analysis_stale, "analysis_date": analysis_date,
            "unanalyzed": unanalyzed, "stale_count": stale_count, "failed_count": failed_count,
        }

    # ── Advisor sessions ──

    def log_advisor_session(
        self, session_id: str, turn_index: int, user_email: str | None,
        query_text: str | None, event_url: str | None,
        results: list[dict], overall_assessment: str | None,
        duration_ms: int | None = None,
    ) -> int:
        """Insert an advisor session turn, including its processing duration, and return the new row id."""
        with self._pool.connection() as conn:
            cur = conn.execute("""
                INSERT INTO advisor_sessions (session_id, turn_index, user_email, query_text, event_url, results_json, overall_assessment, duration_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
            """, (session_id, turn_index, user_email, query_text, event_url,
                  Jsonb(results) if results is not None else None, overall_assessment, duration_ms))
            row_id = cur.fetchone()["id"]
            conn.commit()
        return row_id

    def update_advisor_session_choice(
        self, session_id: str, turn_index: int,
        chosen_ci_name: str | None = None,
        chosen_content_id: str | None = None,
        user_email: str | None = None,
    ) -> None:
        if user_email is not None:
            sql = "UPDATE advisor_sessions SET chosen_ci_name = %s, chosen_content_id = %s, chosen_at = NOW() WHERE session_id = %s AND turn_index = %s AND user_email = %s"
            params = (chosen_ci_name, chosen_content_id, session_id, turn_index, user_email)
        else:
            sql = "UPDATE advisor_sessions SET chosen_ci_name = %s, chosen_content_id = %s, chosen_at = NOW() WHERE session_id = %s AND turn_index = %s"
            params = (chosen_ci_name, chosen_content_id, session_id, turn_index)
        with self._pool.connection() as conn:
            conn.execute(sql, params)
            conn.commit()

    def list_advisor_sessions(self, user_email: str | None = None, limit: int = 50) -> list[dict]:
        """List distinct advisor sessions with per-session turn count and summed duration_ms."""
        inner = """
            SELECT DISTINCT ON (s.session_id)
                   s.session_id, s.created_at AS started_at,
                   s.query_text, s.chosen_ci_name, s.user_email,
                   CASE
                       WHEN COUNT(*) FILTER (WHERE s.duration_ms IS NULL)
                            OVER (PARTITION BY s.session_id) = 0
                       THEN SUM(s.duration_ms) OVER (PARTITION BY s.session_id)
                       ELSE NULL
                   END AS duration_ms,
                   COUNT(*) OVER (PARTITION BY s.session_id) AS turns
            FROM advisor_sessions s
        """
        conditions = []
        params: list = []
        if user_email:
            conditions.append("s.user_email = %s")
            params.append(user_email)
        if conditions:
            inner += " WHERE " + " AND ".join(conditions)
        inner += " ORDER BY s.session_id, s.turn_index"
        sql = f"SELECT * FROM ({inner}) s ORDER BY started_at DESC LIMIT %s"
        params.append(limit)
        with self._pool.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    def get_advisor_session(self, session_id: str, user_email: str | None = None) -> list[dict]:
        if user_email is not None:
            sql = "SELECT * FROM advisor_sessions WHERE session_id = %s AND user_email = %s ORDER BY turn_index"
            params = (session_id, user_email)
        else:
            sql = "SELECT * FROM advisor_sessions WHERE session_id = %s ORDER BY turn_index"
            params = (session_id,)
        with self._pool.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    # ── Audit log ──

    def log_action(self, ci_name: str, action: str, user_id: str | None = None, details: str | None = None,
                   *, conn=None):
        """Write an analysis_log row, joining the caller's transaction when given."""
        if conn is not None:
            conn.execute(
                "INSERT INTO analysis_log (ci_name, action, user_id, details) VALUES (%s, %s, %s, %s)",
                (ci_name, action, user_id, details),
            )
            return
        with self._pool.connection() as own:
            own.execute(
                "INSERT INTO analysis_log (ci_name, action, user_id, details) VALUES (%s, %s, %s, %s)",
                (ci_name, action, user_id, details),
            )
            own.commit()

    # ── Jobs ──

    def create_job(self, job_type: str, queue: str, created_by: str | None = None,
                   limit_active: bool = False, progress_json: dict | None = None) -> str | None:
        job_id = str(uuid.uuid4())
        with self._pool.connection() as conn:
            if limit_active and created_by:
                cur = conn.execute(
                    "SELECT 1 FROM jobs WHERE job_type IN ('recommend', 'chat') "
                    "AND created_by = %s AND status IN ('queued', 'running') LIMIT 1",
                    (created_by,))
                if cur.fetchone() is not None:
                    return None
            conn.execute(
                "INSERT INTO jobs (id, job_type, status, queue, created_by, created_at, progress_json) "
                "VALUES (%s, %s, 'queued', %s, %s, %s, %s)",
                (job_id, job_type, queue, created_by, datetime.now(timezone.utc),
                 Jsonb(progress_json) if progress_json else None),
            )
            conn.commit()
        return job_id

    def get_job(self, job_id: str) -> dict | None:
        with self._pool.connection() as conn:
            cur = conn.execute("SELECT * FROM jobs WHERE id = %s", (job_id,))
            return cur.fetchone()

    def update_job_status(self, job_id: str, status: str, progress_json: dict | None = None) -> None:
        with self._pool.connection() as conn:
            if status == "running":
                conn.execute(
                    "UPDATE jobs SET status = %s, started_at = %s, progress_json = %s WHERE id = %s",
                    (status, datetime.now(timezone.utc), Jsonb(progress_json) if progress_json else None, job_id),
                )
            else:
                conn.execute(
                    "UPDATE jobs SET status = %s, progress_json = %s WHERE id = %s",
                    (status, Jsonb(progress_json) if progress_json else None, job_id),
                )
            conn.commit()

    def append_job_progress(self, job_id: str, progress: dict) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """UPDATE jobs
                   SET status = CASE WHEN status IN ('complete', 'failed') THEN status ELSE 'running' END,
                       started_at = COALESCE(started_at, %s),
                       progress_json = jsonb_set(
                           COALESCE(progress_json, '{"messages":[]}'),
                           '{messages}',
                           COALESCE(progress_json->'messages', '[]'::jsonb) || %s::jsonb
                       )
                   WHERE id = %s""",
                (datetime.now(timezone.utc), Jsonb(progress), job_id),
            )
            conn.commit()

    def complete_job(self, job_id: str, result_json: dict | None = None, error: str | None = None, conn=None) -> None:
        status = "failed" if error else "complete"
        def _do(c):
            c.execute(
                "UPDATE jobs SET status = %s, result_json = %s, error = %s, completed_at = %s WHERE id = %s",
                (status, Jsonb(result_json) if result_json else None, error, datetime.now(timezone.utc), job_id),
            )
        if conn:
            _do(conn)
        else:
            with self._pool.connection() as conn:
                _do(conn)
                conn.commit()

    def complete_scan(self, content_id: str, job_id: str, scan_status: str,
                      result_json: dict | None = None, error: str | None = None,
                      error_class: str | None = None, error_message: str | None = None) -> None:
        with self._pool.connection() as conn:
            self.set_scan_status(content_id, scan_status, error_class=error_class, error_message=error_message, conn=conn)
            self.complete_job(job_id, result_json=result_json, error=error, conn=conn)
            conn.commit()

    def fail_job(self, job_id: str, error: str) -> None:
        self.complete_job(job_id, error=error)

    def cleanup_orphaned_jobs(self, max_age_seconds: int = 1800, maintenance_max_age_seconds: int = 7200) -> int:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE jobs SET status = 'failed', error = 'Orphaned: exceeded max running time' "
                "WHERE status = 'running' AND ("
                "  (job_type != 'maintenance' AND COALESCE(started_at, created_at) < NOW() - make_interval(secs => %s)) OR "
                "  (job_type = 'maintenance' AND COALESCE(started_at, created_at) < NOW() - make_interval(secs => %s))"
                ") RETURNING id, job_type",
                (max_age_seconds, maintenance_max_age_seconds),
            )
            count = len(cur.fetchall())
            conn.commit()
        return count

    def get_queued_job_ids(self) -> list[dict]:
        """Return queued jobs that are backed by an arq queue.

        Excludes aggregate parent jobs (scan, rescan_all) and inline pipeline
        sub-jobs that are never dispatched to arq. Applies a 60-second grace
        period so jobs in the create_job→enqueue_job window are not mistaken
        for orphans.
        """
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT id, queue FROM jobs"
                " WHERE status = 'queued'"
                "   AND created_at < NOW() - INTERVAL '10 seconds'"
                "   AND ("
                "     (queue = 'analyze' AND job_type NOT IN ('scan', 'rescan_all'))"
                "     OR queue = 'recommend'"
                "   )"
            )
            return cur.fetchall()

    def fail_queued_orphans(self, job_ids: list[str]) -> int:
        if not job_ids:
            return 0
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE jobs SET status = 'failed', error = 'Orphaned: not found in arq queue' "
                "WHERE id = ANY(%s) AND status = 'queued' RETURNING id",
                (job_ids,),
            )
            count = len(cur.fetchall())
            conn.commit()
        return count

    def prune_old_jobs(self, retain_days: int = 30) -> int:
        """Delete completed/failed jobs older than retain_days, except advisor queries and maintenance.

        The 'recommend' queue jobs are retained indefinitely — they represent real
        user searches and are intended for future recommendation quality analysis.
        Maintenance jobs are retained — their completion timestamps drive the
        analysis status display in the masthead.
        """
        with self._pool.connection() as conn:
            cur = conn.execute(
                """DELETE FROM jobs
                   WHERE queue != 'recommend'
                     AND job_type != 'maintenance'
                     AND created_at < NOW() - make_interval(days => %s)
                     AND status IN ('complete', 'completed', 'failed')
                   RETURNING id""",
                (retain_days,),
            )
            count = len(cur.fetchall())
            conn.commit()
        return count

    def list_jobs(self, limit: int = 50, job_type: str | None = None) -> list[dict]:
        # Running jobs first so a large queued backlog cannot push them past the limit.
        order = "ORDER BY (status = 'running') DESC, created_at DESC LIMIT %s"
        if job_type:
            sql = f"SELECT * FROM jobs WHERE job_type = %s {order}"
            params = (job_type, limit)
        else:
            sql = f"SELECT * FROM jobs {order}"
            params = (limit,)
        with self._pool.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    # ── Performance metrics (replaces reporting_metrics) ──

    def upsert_performance_channels(self, rows: list[dict]) -> int:
        if not rows:
            return 0
        sql = """
            INSERT INTO performance_channels (
                content_id, channel,
                provisions, unique_users, requests, experiences,
                pipeline_touched, closed_amount, total_cost, avg_cost_per_provision,
                success_ratio, first_activity, last_activity,
                windowed_metrics, synced_at
            ) VALUES (
                %(content_id)s, %(channel)s,
                %(provisions)s, %(unique_users)s, %(requests)s, %(experiences)s,
                %(pipeline_touched)s, %(closed_amount)s, %(total_cost)s, %(avg_cost_per_provision)s,
                %(success_ratio)s, %(first_activity)s, %(last_activity)s,
                %(windowed_metrics)s::jsonb, NOW()
            )
            ON CONFLICT (content_id, channel) DO UPDATE SET
                provisions = EXCLUDED.provisions,
                unique_users = EXCLUDED.unique_users,
                requests = EXCLUDED.requests,
                experiences = EXCLUDED.experiences,
                pipeline_touched = EXCLUDED.pipeline_touched,
                closed_amount = EXCLUDED.closed_amount,
                total_cost = EXCLUDED.total_cost,
                avg_cost_per_provision = EXCLUDED.avg_cost_per_provision,
                success_ratio = EXCLUDED.success_ratio,
                first_activity = EXCLUDED.first_activity,
                last_activity = EXCLUDED.last_activity,
                windowed_metrics = EXCLUDED.windowed_metrics,
                synced_at = NOW()
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                for row in rows:
                    cur.execute(sql, row)
            conn.commit()
        return len(rows)

    def upsert_performance_score(self, content_id: str, score: int,
                                  breakdown: dict | None = None,
                                  channel_scores: dict | None = None) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """INSERT INTO performance_scores (content_id, performance_score, score_breakdown, channel_scores, computed_at)
                   VALUES (%s, %s, %s, %s, NOW())
                   ON CONFLICT (content_id) DO UPDATE SET
                       performance_score = EXCLUDED.performance_score,
                       score_breakdown = EXCLUDED.score_breakdown,
                       channel_scores = EXCLUDED.channel_scores,
                       computed_at = NOW()""",
                (content_id, score,
                 Jsonb(breakdown) if breakdown else None,
                 Jsonb(channel_scores) if channel_scores else None),
            )
            conn.commit()

    def get_performance_channels(self, content_id: str) -> list[dict]:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT * FROM performance_channels WHERE content_id = %s ORDER BY channel",
                (content_id,),
            )
            return cur.fetchall()

    def get_channel_metrics_map(self, content_ids: list[str], channel: str) -> dict[str, dict]:
        """Return {content_id: performance_channels row} for one channel."""
        if not content_ids:
            return {}
        sql = """
            SELECT * FROM performance_channels
            WHERE channel = %s AND content_id = ANY(%s)
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, (channel, content_ids))
                return {r["content_id"]: r for r in cur.fetchall()}

    def get_performance_score(self, content_id: str) -> dict | None:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "SELECT * FROM performance_scores WHERE content_id = %s",
                (content_id,),
            )
            return cur.fetchone()

    def set_ignored_until(self, content_id: str, until_date: str) -> bool:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE performance_scores SET ignored_until = %s WHERE content_id = %s",
                (until_date, content_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def clear_ignored(self, content_id: str) -> bool:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE performance_scores SET ignored_until = NULL WHERE content_id = %s",
                (content_id,),
            )
            conn.commit()
            return cur.rowcount > 0

    def get_catalog_base_names(self, include_retired: bool = False, require_prod_stage: bool = False) -> dict[str, str]:
        retired_filter = "" if include_retired else "AND ce.retired_at IS NULL"
        prod_filter = "AND bi.stage = 'prod'" if require_prod_stage else ""
        sql = f"""
            SELECT DISTINCT ON (base)
                substring(bi.ci_name FROM '^(.+)\\.[^.]+$') AS base,
                ce.display_name
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE 1=1 {retired_filter} {prod_filter}
            ORDER BY base, CASE bi.stage WHEN 'prod' THEN 0 WHEN 'event' THEN 1 ELSE 2 END
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                return {r["base"]: r["display_name"] for r in cur.fetchall() if r["base"]}

    def get_published_base_mapping(self) -> dict[str, str]:
        sql = """
            SELECT DISTINCT ON (base_base_name)
                substring(base_bi.ci_name FROM '^(.+)\\.[^.]+$') AS base_base_name,
                substring(base_bi.published_ci_name FROM '^(.+)\\.[^.]+$') AS published_base_name
            FROM babylon_items base_bi
            JOIN content_entities base_ce ON base_ce.content_id = base_bi.content_id
            WHERE base_bi.published_ci_name IS NOT NULL
              AND base_ce.retired_at IS NULL
              AND EXISTS (
                  SELECT 1 FROM babylon_items pub_bi
                  JOIN content_entities pub_ce ON pub_ce.content_id = pub_bi.content_id
                  WHERE pub_bi.ci_name = base_bi.published_ci_name
                    AND pub_ce.retired_at IS NULL
              )
            ORDER BY base_base_name,
                     CASE base_bi.stage WHEN 'prod' THEN 0 WHEN 'event' THEN 1 ELSE 2 END
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                return {
                    r["base_base_name"]: r["published_base_name"]
                    for r in cur.fetchall()
                    if r["base_base_name"] and r["published_base_name"]
                }

    def delete_orphan_performance_data(self, synced_content_ids: set[str] | None = None) -> int:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                deleted = 0
                if synced_content_ids:
                    id_list = list(synced_content_ids)
                    cur.execute(
                        """DELETE FROM performance_channels pc
                           USING content_entities ce
                           WHERE pc.content_id = ce.content_id
                             AND ce.retired_at IS NULL
                             AND pc.content_id != ALL(%s)""",
                        (id_list,),
                    )
                    deleted += cur.rowcount
                    cur.execute(
                        """DELETE FROM performance_scores ps
                           USING content_entities ce
                           WHERE ps.content_id = ce.content_id
                             AND ce.retired_at IS NULL
                             AND ps.content_id != ALL(%s)""",
                        (id_list,),
                    )
                    deleted += cur.rowcount
                else:
                    cur.execute("DELETE FROM performance_channels WHERE content_id NOT IN (SELECT content_id FROM content_entities)")
                    deleted += cur.rowcount
                    cur.execute("DELETE FROM performance_scores WHERE content_id NOT IN (SELECT content_id FROM content_entities)")
                    deleted += cur.rowcount
            conn.commit()
        return deleted

    def resolve_base_names_to_content_ids(self, base_names: set[str], *, include_retired: bool = False) -> dict[str, str]:
        if not base_names:
            return {}
        STAGE_SUFFIXES = [".prod", ".event", ".dev", ".test"]
        candidates = []
        for bn in base_names:
            for suffix in STAGE_SUFFIXES:
                candidates.append(bn + suffix)
        retired_clause = "" if include_retired else "AND ce.retired_at IS NULL"
        sql = f"""
            SELECT bi.ci_name, bi.content_id, ce.retired_at,
                   CASE bi.stage
                       WHEN 'prod' THEN 1 WHEN 'event' THEN 2
                       WHEN 'dev' THEN 3 WHEN 'test' THEN 4
                       ELSE 5
                   END AS stage_priority
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE bi.ci_name = ANY(%s) {retired_clause}
            ORDER BY stage_priority
        """
        result = {}
        with self._pool.connection() as conn:
            rows = conn.execute(sql, (candidates,)).fetchall()
        for row in rows:
            ci_name = row["ci_name"]
            for suffix in STAGE_SUFFIXES:
                if ci_name.endswith(suffix):
                    base = ci_name[:-len(suffix)]
                    if base in base_names and base not in result:
                        result[base] = row["content_id"]
                    break
        return result

    def list_performance_data(
        self,
        sort_by: str = "performance_score",
        sort_dir: str = "desc",
        category: str | None = None,
        has_prod: bool | None = None,
        search: str | None = None,
        workflow_status: str | None = None,
        channel: str = "rhdp",
        include_retired: str | bool = False,
    ) -> list[dict]:
        allowed_sorts = {
            "performance_score", "provisions", "total_cost",
            "closed_amount", "pipeline_touched", "display_name",
            "touched_roi", "closed_roi",
        }
        if sort_by not in allowed_sorts:
            sort_by = "performance_score"
        direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

        retired_str = str(include_retired).lower()
        conditions = []
        if retired_str == "only":
            conditions.append("ce.retired_at IS NOT NULL")
        elif retired_str not in ("true", "1"):
            conditions.append("ce.retired_at IS NULL")
        params: dict = {}
        params["channel"] = channel


        if search:
            words = search.strip().split()
            if len(words) == 1:
                conditions.append(
                    "(ce.display_name ILIKE %(search)s OR bi.ci_name ILIKE %(search)s)"
                )
                params["search"] = f"%{search}%"
            else:
                word_conds = []
                for i, word in enumerate(words[:6]):
                    key = f"rsw{i}"
                    word_conds.append(f"(ce.display_name ILIKE %({key})s OR bi.ci_name ILIKE %({key})s)")
                    params[key] = f"%{word}%"
                conditions.append(f"({' AND '.join(word_conds)})")

        if category:
            conditions.append("bi.category = %(category)s")
            params["category"] = category

        if has_prod is True:
            conditions.append("bi.is_prod = TRUE")
        elif has_prod is False:
            conditions.append("(bi.is_prod IS NULL OR bi.is_prod = FALSE)")

        if workflow_status == "none":
            conditions.append("rw.content_id IS NULL")
        elif workflow_status == "in_process":
            conditions.append("rw.step_approved_at IS NOT NULL AND rw.status IN ('approved', 'notified')")
        elif workflow_status:
            conditions.append("rw.status = %(workflow_status)s")
            params["workflow_status"] = workflow_status

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        roi_sorts = {
            "touched_roi": "pc.pipeline_touched / NULLIF(pc.total_cost, 0)",
            "closed_roi": "pc.closed_amount / NULLIF(pc.total_cost, 0)",
        }
        sort_col = sort_by
        if sort_by == "performance_score":
            order_expr = "ps.performance_score"
        elif sort_by in roi_sorts:
            order_expr = roi_sorts[sort_by]
        elif sort_by == "display_name":
            order_expr = "ce.display_name"
        else:
            order_expr = f"pc.{sort_by}"

        sql = f"""
            SELECT ps.content_id, ps.performance_score, ps.score_breakdown,
                   ps.channel_scores, ps.ignored_until,
                   ce.display_name, ce.content_type,
                   bi.ci_name, bi.category, bi.stage, bi.is_prod,
                   pc.provisions, pc.unique_users, pc.requests, pc.experiences,
                   pc.pipeline_touched, pc.closed_amount, pc.total_cost,
                   pc.avg_cost_per_provision, pc.success_ratio,
                   pc.first_activity, pc.last_activity,
                   pc.windowed_metrics, pc.synced_at,
                   (SELECT COALESCE(array_agg(DISTINCT pc2.channel), '{{}}')
                      FROM performance_channels pc2
                     WHERE pc2.content_id = ps.content_id) AS channels_present,
                   CASE WHEN rw.step_approved_at IS NOT NULL THEN rw.status END AS workflow_status,
                   rw.jira_key, rw.retirement_target_date
            FROM performance_scores ps
            JOIN content_entities ce ON ce.content_id = ps.content_id
            LEFT JOIN babylon_items bi ON bi.content_id = ps.content_id
            LEFT JOIN performance_channels pc ON pc.content_id = ps.content_id AND pc.channel = %(channel)s
            LEFT JOIN retirement_workflow rw ON rw.content_id = ps.content_id AND rw.revived_at IS NULL
            {where}
            ORDER BY {order_expr} {direction} NULLS LAST
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    def get_stages_for_base_names(self, base_names: list[str], include_retired: bool = False) -> dict[str, list[dict]]:
        if not base_names:
            return {}
        from rcars.services.reporting_sync import extract_base_name
        placeholders = ",".join(["%s"] * len(base_names))
        retired_filter = "" if include_retired else "AND ce.retired_at IS NULL"
        sql = f"""
            SELECT bi.ci_name, bi.catalog_namespace, bi.stage, ce.retired_at,
                   (bi.showroom_url IS NOT NULL AND bi.showroom_url != '') AS has_showroom
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE substring(bi.ci_name FROM '^(.+)\\.[^.]+$') IN ({placeholders})
              {retired_filter}
            ORDER BY bi.ci_name
        """
        result: dict[str, list[dict]] = {}
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, base_names)
                for row in cur.fetchall():
                    base = extract_base_name(row["ci_name"])
                    stage_info = {
                        "stage": row["stage"],
                        "ci_name": row["ci_name"],
                        "catalog_url": f"https://catalog.demo.redhat.com/catalog?item={row['catalog_namespace']}/{row['ci_name']}",
                        "has_showroom": row["has_showroom"],
                    }
                    result.setdefault(base, []).append(stage_info)
        return result

    def get_labels_for_base_names(self, base_names: list[str]) -> dict[str, dict[str, list[str]]]:
        if not base_names:
            return {}
        from rcars.services.reporting_sync import extract_base_name
        placeholders = ",".join(["%s"] * len(base_names))
        sql = f"""
            SELECT bi.ci_name, bi.platform, bi.tdp1, bi.tdp2
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE substring(bi.ci_name FROM '^(.+)\\.[^.]+$') IN ({placeholders})
            ORDER BY bi.ci_name
        """
        result: dict[str, dict[str, list[str]]] = {}
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, base_names)
                for row in cur.fetchall():
                    base = extract_base_name(row["ci_name"])
                    if base not in result:
                        result[base] = {"platforms": set(), "tdps": set()}

                    # Add platform if not NULL
                    if row["platform"]:
                        result[base]["platforms"].add(row["platform"])

                    # Add tdp1 if not NULL
                    if row["tdp1"]:
                        result[base]["tdps"].add(row["tdp1"])

                    # Add tdp2 if not NULL
                    if row["tdp2"]:
                        result[base]["tdps"].add(row["tdp2"])

        # Convert sets to sorted lists
        for base in result:
            result[base]["platforms"] = sorted(result[base]["platforms"])
            result[base]["tdps"] = sorted(result[base]["tdps"])

        return result

    def get_owners_for_base_names(self, base_names: list[str]) -> dict[str, list[dict]]:
        if not base_names:
            return {}
        from rcars.services.reporting_sync import extract_base_name
        placeholders = ",".join(["%s"] * len(base_names))
        sql = f"""
            SELECT bi.ci_name, bi.owners_json
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE substring(bi.ci_name FROM '^(.+)\\.[^.]+$') IN ({placeholders})
              AND bi.owners_json IS NOT NULL
              AND ce.retired_at IS NULL
            ORDER BY CASE WHEN bi.stage = 'prod' THEN 0 ELSE 1 END
        """
        result: dict[str, list[dict]] = {}
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, base_names)
                for row in cur.fetchall():
                    base = extract_base_name(row["ci_name"])
                    if base in result:
                        continue
                    oj = row["owners_json"]
                    if isinstance(oj, dict):
                        maintainers = oj.get("maintainer", [])
                        owners = []
                        for m in (maintainers if isinstance(maintainers, list) else []):
                            if isinstance(m, dict) and m.get("email"):
                                owners.append({"name": m.get("name", ""), "email": m["email"]})
                        if owners:
                            result[base] = owners
        return result

    def get_reporting_sync_status(self) -> dict:
        sql = """
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE pc.provisions > 0) AS with_provisions,
                COUNT(*) FILTER (WHERE pc.total_cost > 0) AS with_cost,
                COUNT(*) FILTER (WHERE pc.closed_amount > 0) AS with_sales,
                COUNT(*) FILTER (WHERE ps.performance_score >= 55) AS strong,
                COUNT(*) FILTER (WHERE ps.performance_score >= 35 AND ps.performance_score < 55) AS moderate,
                COUNT(*) FILTER (WHERE ps.performance_score < 35) AS low,
                MAX(pc.synced_at) AS last_synced
            FROM performance_scores ps
            LEFT JOIN performance_channels pc ON pc.content_id = ps.content_id AND pc.channel = 'rhdp'
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql)
                return cur.fetchone()

    def has_prod_stage(self, base_name: str) -> bool:
        sql = """
            SELECT 1 FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE bi.ci_name = %s AND ce.retired_at IS NULL LIMIT 1
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (f"{base_name}.prod",))
                return cur.fetchone() is not None

    def get_all_base_names_with_prod(self) -> set[str]:
        sql = """
            SELECT DISTINCT substring(bi.ci_name FROM '^(.+)\\.prod$') AS base_name
            FROM babylon_items bi
            JOIN content_entities ce ON ce.content_id = bi.content_id
            WHERE bi.ci_name LIKE '%%.prod' AND ce.retired_at IS NULL
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql)
                return {row["base_name"] for row in cur.fetchall() if row["base_name"]}

    def get_fully_retired_base_names(self) -> set[str]:
        sql = """
            SELECT base FROM (
                SELECT substring(bi.ci_name FROM '^(.+)\\.[^.]+$') AS base,
                       COUNT(*) FILTER (WHERE ce.retired_at IS NULL) AS active_count
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                GROUP BY substring(bi.ci_name FROM '^(.+)\\.[^.]+$')
            ) grouped
            WHERE base IS NOT NULL AND active_count = 0
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql)
                return {row["base"] for row in cur.fetchall()}

    # ── Non-Prod Usage ──

    def get_nonprod_windowed_metrics(self, base_name: str) -> dict | None:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT windowed_metrics FROM nonprod_usage WHERE catalog_base_name = %s",
                (base_name,),
            ).fetchone()
        return row["windowed_metrics"] if row else None

    def get_nonprod_base_names(self) -> dict[str, str]:
        """Return {base_name: content_id} for items with no active prod-stage variant."""
        sql = """
            WITH base_stages AS (
                SELECT
                    substring(bi.ci_name FROM '^(.+)\\.[^.]+$') AS base_name,
                    bi.content_id,
                    bi.stage,
                    ce.retired_at,
                    ROW_NUMBER() OVER (
                        PARTITION BY substring(bi.ci_name FROM '^(.+)\\.[^.]+$')
                        ORDER BY CASE bi.stage WHEN 'event' THEN 0 WHEN 'dev' THEN 1 WHEN 'test' THEN 2 ELSE 3 END
                    ) AS rn
                FROM babylon_items bi
                JOIN content_entities ce ON ce.content_id = bi.content_id
                WHERE ce.retired_at IS NULL
            )
            SELECT base_name, content_id
            FROM base_stages
            WHERE rn = 1
              AND base_name NOT IN (
                  SELECT DISTINCT substring(bi2.ci_name FROM '^(.+)\\.[^.]+$')
                  FROM babylon_items bi2
                  JOIN content_entities ce2 ON ce2.content_id = bi2.content_id
                  WHERE bi2.stage = 'prod' AND ce2.retired_at IS NULL
              )
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql)
                return {r["base_name"]: r["content_id"] for r in cur.fetchall() if r["base_name"]}

    def upsert_nonprod_usage(self, rows: list[dict]) -> int:
        """Upsert rows into nonprod_usage. Returns count of rows upserted."""
        if not rows:
            return 0
        sql = """
            INSERT INTO nonprod_usage (
                content_id, catalog_base_name,
                provisions, total_provisions, requests, experiences, unique_users,
                success_ratio, failure_ratio,
                first_provision, last_provision,
                windowed_metrics, synced_at
            ) VALUES (
                %(content_id)s, %(catalog_base_name)s,
                %(provisions)s, %(total_provisions)s, %(requests)s, %(experiences)s, %(unique_users)s,
                %(success_ratio)s, %(failure_ratio)s,
                %(first_provision)s, %(last_provision)s,
                %(windowed_metrics)s::jsonb, NOW()
            )
            ON CONFLICT (content_id) DO UPDATE SET
                catalog_base_name = EXCLUDED.catalog_base_name,
                provisions = EXCLUDED.provisions,
                total_provisions = EXCLUDED.total_provisions,
                requests = EXCLUDED.requests,
                experiences = EXCLUDED.experiences,
                unique_users = EXCLUDED.unique_users,
                success_ratio = EXCLUDED.success_ratio,
                failure_ratio = EXCLUDED.failure_ratio,
                first_provision = EXCLUDED.first_provision,
                last_provision = EXCLUDED.last_provision,
                windowed_metrics = EXCLUDED.windowed_metrics,
                synced_at = NOW()
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                for row in rows:
                    cur.execute(sql, row)
            conn.commit()
        return len(rows)

    def list_nonprod_items(
        self,
        sort_by: str = "provisions",
        sort_dir: str = "desc",
        content_type: str | None = None,
        stage: str | None = None,
        search: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        """List non-prod items with joined entity/babylon data."""
        # Usage rows are pruned only by the reporting sync; hide a base name as
        # soon as a catalog refresh retires all of its stages. The row may point
        # at a retired stage while a sibling stage is still active.
        conditions = ["""EXISTS (
            SELECT 1 FROM babylon_items sib
            JOIN content_entities sce ON sce.content_id = sib.content_id
            WHERE substring(sib.ci_name FROM '^(.+)\\.[^.]+$') = nu.catalog_base_name
              AND sce.retired_at IS NULL
        )""", """NOT EXISTS (
            SELECT 1 FROM retirement_workflow rrw
            JOIN babylon_items rbi ON rbi.content_id = rrw.content_id
            WHERE substring(rbi.ci_name FROM '^(.+)\\.[^.]+$') = nu.catalog_base_name
              AND rrw.revived_at IS NULL
              AND (rrw.status = 'retired' OR rrw.step_retired_at IS NOT NULL)
        )"""]
        params: dict = {}

        if content_type:
            conditions.append("ce.content_type = %(content_type)s")
            params["content_type"] = content_type
        if stage:
            conditions.append("bi.stage = %(stage)s")
            params["stage"] = stage
        if search:
            conditions.append("(ce.display_name ILIKE %(search)s OR nu.catalog_base_name ILIKE %(search)s)")
            params["search"] = f"%{search}%"
        if status == "muted":
            conditions.append("nu.ignored_until IS NOT NULL AND nu.ignored_until >= CURRENT_DATE")
        elif status == "active":
            conditions.append("(nu.ignored_until IS NULL OR nu.ignored_until < CURRENT_DATE)")

        where = f"WHERE {' AND '.join(conditions)}"
        direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

        allowed_sorts = {"provisions", "total_provisions", "unique_users", "success_ratio", "failure_ratio", "display_name"}
        if sort_by == "display_name":
            order_expr = "ce.display_name"
        elif sort_by in allowed_sorts:
            order_expr = f"nu.{sort_by}"
        else:
            order_expr = "nu.provisions"

        sql = f"""
            SELECT nu.content_id, nu.catalog_base_name,
                   nu.provisions, nu.total_provisions, nu.requests, nu.experiences, nu.unique_users,
                   nu.success_ratio, nu.failure_ratio,
                   nu.first_provision, nu.last_provision,
                   nu.windowed_metrics, nu.ignored_until, nu.synced_at,
                   ce.display_name, ce.content_type,
                   bi.stage, bi.catalog_namespace, bi.ci_name,
                   CASE WHEN rw.step_approved_at IS NOT NULL THEN rw.status END AS workflow_status,
                   rw.jira_key, rw.retirement_target_date
            FROM nonprod_usage nu
            JOIN content_entities ce ON ce.content_id = nu.content_id
            LEFT JOIN babylon_items bi ON bi.content_id = nu.content_id
            LEFT JOIN retirement_workflow rw ON rw.content_id = nu.content_id AND rw.revived_at IS NULL
            {where}
            ORDER BY {order_expr} {direction} NULLS LAST
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    def set_nonprod_ignored(self, content_id: str, until: str) -> bool:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE nonprod_usage SET ignored_until = %s WHERE content_id = %s",
                    (until, content_id),
                )
                ok = cur.rowcount > 0
            conn.commit()
        return ok

    def clear_nonprod_ignored(self, content_id: str) -> bool:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE nonprod_usage SET ignored_until = NULL WHERE content_id = %s",
                    (content_id,),
                )
                ok = cur.rowcount > 0
            conn.commit()
        return ok

    def delete_orphan_nonprod_data(self, valid_content_ids: set[str]) -> int:
        if not valid_content_ids:
            return 0
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM nonprod_usage WHERE content_id != ALL(%s)",
                    (list(valid_content_ids),),
                )
                deleted = cur.rowcount
            conn.commit()
        return deleted

    # ── Retirement Workflow ──

    def revive_family_workflows(self, families: list[str], reason: str, *,
                                conn=None, dry_run: bool = False,
                                workflow_ids: list[int] | None = None,
                                allow_retirement_pr: bool = True) -> list[dict]:
        """Close each family's current retired workflow because its item came back.

        Joins the caller's transaction when `conn` is given. With dry_run the
        update is rolled back, so the caller sees what would change and nothing
        is written.

        The catalog refresh calls this with families only and allows a removal
        PR: a soft-deleted entity that is active again is proof the item came
        back, whatever retirement path opened the workflow. The backfill CLI
        passes the workflow ids it validated so no other row of the family is
        touched, and sets allow_retirement_pr from --force.
        """
        families = sorted(set(families))
        if not families:
            return []
        params: dict = {"families": families, "reason": reason}
        extra = []
        if workflow_ids is not None:
            extra.append("AND rw.id = ANY(%(workflow_ids)s)")
            params["workflow_ids"] = sorted(set(workflow_ids))
        if not allow_retirement_pr:
            extra.append("AND rw.agv_retire_pr_url IS NULL")
        sql = _REVIVE_FAMILY_WORKFLOWS_SQL.format(extra_filters=" ".join(extra))
        if conn is not None:
            return conn.execute(sql, params).fetchall()
        with self._pool.connection() as own:
            rows = own.execute(sql, params).fetchall()
            own.rollback() if dry_run else own.commit()
            return rows

    def backfill_revived_workflows(self, families: list[str], reason: str, *,
                                   workflow_ids: list[int],
                                   allow_retirement_pr: bool = False,
                                   actor: str = "cli") -> list[dict]:
        """Revive the workflows and write their audit rows in one transaction.

        Nothing commits unless both halves succeed, so a failed audit insert
        leaves the workflow current and the command can be retried.
        """
        with self._pool.connection() as conn:
            rows = self.revive_family_workflows(
                families, reason, conn=conn, workflow_ids=workflow_ids,
                allow_retirement_pr=allow_retirement_pr)
            for row in rows:
                self.log_action(
                    row["family"], "retirement_revived", actor,
                    f"Backfill: Jira: {row['jira_key'] or 'none'}; workflow closed as revived",
                    conn=conn)
            conn.commit()
            return rows

    def list_family_workflows(self, families: list[str]) -> list[dict]:
        """All workflows of these families, current and revived."""
        families = sorted(set(families))
        if not families:
            return []
        with self._pool.connection() as conn:
            return conn.execute(_FAMILY_WORKFLOWS_SQL, (families,)).fetchall()

    def get_retirement_workflow(self, content_id: str) -> dict | None:
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    "SELECT * FROM retirement_workflow WHERE content_id = %s AND revived_at IS NULL",
                    (content_id,),
                )
                return cur.fetchone()

    def get_retirement_workflow_with_history(
            self, content_id: str) -> tuple[dict | None, list[dict]]:
        """Current workflow for content_id plus the family's revived history.

        Both lists come from one statement, so they share one snapshot. A
        revive committed while the caller reads cannot make a workflow appear
        as current and as history at the same time.
        """
        with self._pool.connection() as conn:
            rows = conn.execute(
                _CURRENT_AND_HISTORY_SQL, {"content_id": content_id}).fetchall()
        current = next((row for row in rows if row["revived_at"] is None), None)
        history = [row for row in rows if row["revived_at"] is not None]
        return current, history

    def get_sibling_retirement_status(self, content_id: str) -> dict:
        """Approved retirement for an item or its stage siblings (see _SIBLING_RETIREMENT_JOIN)."""
        sql = f"""
            SELECT rw.status AS workflow_status, rw.retirement_target_date
            FROM content_entities ce
            LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id
            {_SIBLING_RETIREMENT_JOIN}
            WHERE ce.content_id = %s
        """
        with self._pool.connection() as conn:
            row = conn.execute(sql, (content_id,)).fetchone()
        status = row["workflow_status"] if row else None
        return {
            "workflow_status": status,
            "retirement_target_date": row["retirement_target_date"] if row else None,
            "retirement_label": retirement_label(status),
        }

    def upsert_retirement_workflow(self, content_id: str, fields: dict) -> dict:
        all_fields = dict(fields)
        all_fields["content_id"] = content_id

        step_fields = {"step_approved_at", "step_notified_at", "step_started_at", "step_retired_at"}
        if "status" not in all_fields and step_fields & all_fields.keys():
            from rcars.services.retirement import derive_status
            all_fields["status"] = derive_status(all_fields)

        columns = []
        placeholders = []
        params = []
        update_parts = []

        for col, val in all_fields.items():
            columns.append(col)
            if val == "NOW()":
                placeholders.append("NOW()")
                update_parts.append(f"{col} = NOW()")
            elif col == "approval_snapshot" and isinstance(val, dict):
                placeholders.append("%s::jsonb")
                params.append(json.dumps(val))
                update_parts.append(f"{col} = %s::jsonb")
            else:
                placeholders.append("%s")
                params.append(val)
                update_parts.append(f"{col} = %s")

        if "updated_at" not in all_fields:
            columns.append("updated_at")
            placeholders.append("NOW()")
            update_parts.append("updated_at = NOW()")

        update_params = []
        for col, val in all_fields.items():
            if col == "content_id":
                continue
            if val == "NOW()":
                continue
            elif col == "approval_snapshot" and isinstance(val, dict):
                update_params.append(json.dumps(val))
            else:
                update_params.append(val)

        sql = (
            f"INSERT INTO retirement_workflow ({', '.join(columns)}) "
            f"VALUES ({', '.join(placeholders)}) "
            f"ON CONFLICT (content_id) WHERE revived_at IS NULL DO UPDATE SET "
            f"{', '.join(p for p in update_parts if not p.startswith('content_id'))} "
            # Guard for the deploy window where this code runs before init-db
            # swaps the primary key off content_id: without it PostgreSQL can
            # match a revived history row through the old primary key and
            # overwrite it in place.
            f"WHERE retirement_workflow.revived_at IS NULL "
            f"RETURNING *"
        )

        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params + update_params)
                row = cur.fetchone()
            conn.commit()
        if row is None:
            raise RuntimeError(
                f"Retirement workflow for {content_id} changed concurrently; update not applied")
        return row

    def edit_retirement_workflow(self, content_id: str, fields: dict, *, event_message: str | None = None) -> dict | None:
        """Update editable workflow fields atomically; record a durable Jira edit event when given.

        The update is conditional on the workflow staying active, so a cancellation
        or retirement that commits after the route's check wins the race and this
        returns None instead of editing a row being torn down.
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                set_sql = ", ".join(f"{col} = %s" for col in fields)
                row = cur.execute(
                    f"UPDATE retirement_workflow SET {set_sql}, updated_at = NOW() "
                    "WHERE content_id = %s AND revived_at IS NULL "
                    "AND cancellation_requested_at IS NULL AND agv_revert_pr_url IS NULL "
                    "AND step_retired_at IS NULL "
                    "RETURNING *, CURRENT_TIMESTAMP AS event_recorded_at",
                    (*fields.values(), content_id),
                ).fetchone()
                if row and event_message:
                    self._insert_retirement_jira_event(conn, row, "workflow_edited", row["event_recorded_at"], message=event_message)
            conn.commit()
            return row

    @staticmethod
    def _insert_retirement_jira_event(conn, wf: dict, event_type: str, event_at, pr_url: str | None = None, message: str | None = None) -> None:
        from rcars.services.retirement_jira_events import build_jira_event
        event = build_jira_event(wf, event_type, event_at, pr_url, message)
        if event:
            conn.execute(
                "INSERT INTO retirement_jira_events "
                "(event_key, content_id, workflow_created_at, jira_key, event_type, event_at, pr_url, message) "
                "VALUES (%(event_key)s, %(content_id)s, %(workflow_created_at)s, %(jira_key)s, %(event_type)s, "
                "%(event_at)s, %(pr_url)s, %(message)s) ON CONFLICT (event_key) DO NOTHING", event,
            )

    def record_retirement_pr(self, content_id: str, pr_field: str, pr: dict) -> dict | None:
        from rcars.services.retirement_jira_events import PR_KINDS
        if pr_field not in PR_KINDS:
            raise ValueError("Invalid retirement PR field")
        with self._pool.connection() as conn:
            wf = conn.execute(
                "SELECT * FROM retirement_workflow WHERE content_id = %s AND revived_at IS NULL FOR UPDATE",
                (content_id,),
            ).fetchone()
            if not wf:
                return None
            if wf.get(pr_field) and wf[pr_field] != pr["pr_url"]:
                raise ValueError("Retirement PR is already recorded")
            wf = conn.execute(
                f"UPDATE retirement_workflow SET {pr_field} = %s, updated_at = NOW() "
                f"WHERE content_id = %s AND revived_at IS NULL RETURNING *",
                (pr["pr_url"], content_id),
            ).fetchone()
            self._insert_retirement_jira_event(conn, wf, f"{PR_KINDS[pr_field]}_pr_opened", pr.get("created_at"), pr["pr_url"])
            conn.commit()
            return wf

    def record_retirement_pr_state(self, content_id: str, pr_field: str, state: dict) -> None:
        from rcars.services.retirement_jira_events import PR_KINDS
        if pr_field not in PR_KINDS:
            raise ValueError("Invalid retirement PR field")
        if not state.get("merged") and state.get("state") != "closed":
            return
        with self._pool.connection() as conn:
            wf = conn.execute(
                "SELECT * FROM retirement_workflow WHERE content_id = %s AND revived_at IS NULL FOR UPDATE",
                (content_id,),
            ).fetchone()
            if wf and wf.get(pr_field) and (not state.get("url") or state["url"] == wf[pr_field]):
                outcome = "merged" if state.get("merged") else "closed"
                at = state.get("merged_at") if outcome == "merged" else state.get("closed_at")
                self._insert_retirement_jira_event(conn, wf, f"{PR_KINDS[pr_field]}_pr_{outcome}", at, wf[pr_field])
            conn.commit()

    def record_retirement_jira_closure(self, content_id: str, workflow_id: int, *, cancelled: bool) -> dict | None:
        """Record the closure on the workflow whose Jira issue was closed.

        The Jira call runs outside this transaction, so a revive plus a new
        current row can land in between. The id keeps the closure off that new row.
        """
        with self._pool.connection() as conn:
            wf = conn.execute(
                "UPDATE retirement_workflow SET jira_closed_at = COALESCE(jira_closed_at, NOW()), updated_at = NOW() "
                "WHERE id = %s AND content_id = %s AND revived_at IS NULL RETURNING *",
                (workflow_id, content_id),
            ).fetchone()
            if wf and not cancelled and wf.get("step_retired_at") and not wf.get("cancellation_requested_at") and not wf.get("agv_revert_pr_url"):
                self._insert_retirement_jira_event(conn, wf, "workflow_completed", wf["jira_closed_at"])
            conn.commit()
            return wf

    def finalize_retirement_cancellation(self, content_id: str) -> bool:
        with self._pool.connection() as conn:
            wf = conn.execute(
                "SELECT *, CURRENT_TIMESTAMP AS event_recorded_at FROM retirement_workflow "
                "WHERE content_id = %s AND revived_at IS NULL FOR UPDATE",
                (content_id,),
            ).fetchone()
            if not wf:
                return False
            self._insert_retirement_jira_event(conn, wf, "workflow_cancelled", wf["event_recorded_at"])
            # Delete by id: a content_id can also hold revived history rows.
            conn.execute("DELETE FROM retirement_workflow WHERE id = %s", (wf["id"],))
            conn.commit()
            return True

    def list_pending_retirement_jira_events(self, *, content_id: str | None = None) -> list[dict]:
        with self._pool.connection() as conn:
            return conn.execute(
                "SELECT * FROM retirement_jira_events WHERE delivered_at IS NULL "
                + ("AND content_id = %s " if content_id is not None else "") + "ORDER BY id",
                (content_id,) if content_id is not None else (),
            ).fetchall()

    def update_retirement_jira_event(self, event_key: str, *, comment_id: str | None = None, error: str | None = None) -> None:
        with self._pool.connection() as conn:
            if comment_id is not None:
                conn.execute(
                    "UPDATE retirement_jira_events SET delivered_at = NOW(), comment_id = %s, last_error = NULL "
                    "WHERE event_key = %s AND delivered_at IS NULL", (comment_id, event_key),
                )
            else:
                conn.execute(
                    "UPDATE retirement_jira_events SET last_error = %s WHERE event_key = %s AND delivered_at IS NULL",
                    (error, event_key),
                )
            conn.commit()

    def delete_retirement_workflow(self, content_id: str) -> bool:
        """Delete the current workflow only; revived history rows are kept."""
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM retirement_workflow WHERE content_id = %s AND revived_at IS NULL",
                    (content_id,),
                )
                deleted = cur.rowcount > 0
            conn.commit()
        return deleted

    def request_retirement_cancellation(self, content_id: str) -> dict | None:
        """Record intent only while both catalog and workflow remain unretired."""
        with self._pool.connection() as conn:
            entity = conn.execute(
                "SELECT retired_at FROM content_entities WHERE content_id = %s FOR UPDATE",
                (content_id,),
            ).fetchone()
            row = None
            if entity and not entity["retired_at"]:
                row = conn.execute(
                    "UPDATE retirement_workflow "
                    "SET cancellation_requested_at = COALESCE(cancellation_requested_at, NOW()), updated_at = NOW() "
                    "WHERE content_id = %s AND revived_at IS NULL "
                    "AND step_retired_at IS NULL AND status IS DISTINCT FROM 'retired' "
                    "RETURNING *",
                    (content_id,),
                ).fetchone()
            conn.commit()
        return row

    def update_retirement_cleanup(self, content_id: str, fields: dict) -> dict | None:
        """Update cleanup tracking without recreating a concurrently deleted workflow."""
        allowed = {"cancellation_requested_at", "jira_closed_at", "cleanup_error", "agv_revert_pr_url"}
        if not fields or not set(fields) <= allowed:
            raise ValueError("Invalid retirement cleanup fields")
        assignments = ", ".join(f"{column} = %s" for column in fields)
        with self._pool.connection() as conn:
            row = conn.execute(
                f"UPDATE retirement_workflow SET {assignments}, updated_at = NOW() "
                "WHERE content_id = %s AND revived_at IS NULL RETURNING *",
                [*fields.values(), content_id],
            ).fetchone()
            conn.commit()
        return row

    def list_retirement_items(self, search: str | None = None) -> list[dict]:
        """Items with an approved retirement workflow or soft-retired."""
        params: dict = {}
        conditions = ["(rw.step_approved_at IS NOT NULL OR ce.retired_at IS NOT NULL)"]
        if search:
            conditions.append("ce.display_name ILIKE %(search)s")
            params["search"] = f"%{search}%"

        where = f"WHERE {' AND '.join(conditions)}"

        sql = f"""
            SELECT ce.content_id, ce.display_name, ce.content_type, ce.retired_at,
                   bi.stage, bi.catalog_namespace, bi.ci_name, bi.category,
                   pc.provisions, pc.unique_users, pc.experiences,
                   pc.success_ratio,
                   pc.first_activity, pc.last_activity,
                   pc.windowed_metrics AS perf_windowed_metrics,
                   nu.provisions AS np_provisions, nu.unique_users AS np_unique_users,
                   nu.experiences AS np_experiences, nu.success_ratio AS np_success_ratio,
                   nu.first_provision, nu.last_provision,
                   nu.windowed_metrics AS np_windowed_metrics,
                   ps.performance_score, ps.score_breakdown,
                   rw.status AS workflow_raw_status,
                   rw.step_reviewed_at, rw.step_reviewed_by,
                   rw.step_approved_at, rw.step_approved_by,
                   rw.step_notified_at, rw.step_notified_by,
                   rw.step_started_at, rw.step_started_by,
                   rw.step_retired_at,
                   rw.retirement_target_date,
                   rw.jira_key, rw.jira_project,
                   rw.approval_reason, rw.replacement_ci, rw.replacement_name,
                   rw.curator_notes, rw.approval_snapshot,
                   rw.created_at AS workflow_created_at, rw.updated_at AS workflow_updated_at
            FROM content_entities ce
            LEFT JOIN retirement_workflow rw ON rw.content_id = ce.content_id AND rw.revived_at IS NULL
            LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id
            LEFT JOIN performance_scores ps ON ps.content_id = ce.content_id
            LEFT JOIN performance_channels pc ON pc.content_id = ce.content_id AND pc.channel = 'rhdp'
            LEFT JOIN nonprod_usage nu ON nu.content_id = ce.content_id
            {where}
            ORDER BY ce.display_name ASC
        """
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    def get_earliest_retired_at(self) -> str | None:
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SELECT MIN(retired_at) AS earliest FROM content_entities WHERE retired_at IS NOT NULL")
                row = cur.fetchone()
                return str(row["earliest"]) if row and row["earliest"] else None

    def list_retirement_workflows(self, status: str | None = None) -> list[dict]:
        """Current workflows only; revived history rows are not swept."""
        if status:
            sql = ("SELECT * FROM retirement_workflow "
                   "WHERE status = %s AND revived_at IS NULL ORDER BY updated_at DESC")
            params = (status,)
        else:
            sql = "SELECT * FROM retirement_workflow WHERE revived_at IS NULL ORDER BY updated_at DESC"
            params = ()
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return cur.fetchall()

    def list_retirement_ready_for_removal(self) -> list[dict]:
        """Return workflows where the target date has passed and no removal PR exists."""
        sql = (
            "SELECT * FROM retirement_workflow "
            "WHERE revived_at IS NULL "
            "AND step_started_at IS NOT NULL "
            "AND retirement_target_date <= CURRENT_DATE "
            "AND agv_retire_pr_url IS NULL "
            "AND agv_revert_pr_url IS NULL "
            "AND cancellation_requested_at IS NULL "
            "AND step_retired_at IS NULL "
            "ORDER BY retirement_target_date ASC"
        )
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql)
                return cur.fetchall()

    def auto_close_retired_workflows(self, retired_content_ids: set[str]) -> int:
        if not retired_content_ids:
            return 0
        placeholders = ",".join(["%s"] * len(retired_content_ids))
        sql = (
            f"UPDATE retirement_workflow "
            f"SET step_retired_at = NOW(), status = 'retired', updated_at = NOW() "
            f"WHERE content_id IN ({placeholders}) AND revived_at IS NULL "
            f"AND step_retired_at IS NULL AND cancellation_requested_at IS NULL AND agv_revert_pr_url IS NULL"
        )
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, list(retired_content_ids))
                count = cur.rowcount
            conn.commit()
        return count

    # ── API Keys ──

    def create_api_key(
        self,
        key_hash: str,
        key_prefix: str,
        name: str,
        created_by: str,
        role: str,
        expires_at: datetime | None,
    ) -> int:
        with self.pool.connection() as conn:
            row = conn.execute(
                """INSERT INTO api_keys (key_hash, key_prefix, name, created_by, role, expires_at)
                   VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
                (key_hash, key_prefix, name, created_by, role, expires_at),
            ).fetchone()
            conn.commit()
            return row["id"]

    def revoke_user_cli_keys(self, user_email: str) -> int:
        """Revoke all active CLI session keys for a user."""
        with self.pool.connection() as conn:
            rows = conn.execute(
                """UPDATE api_keys SET revoked_at = NOW()
                   WHERE created_by = %s
                     AND expires_at IS NOT NULL
                     AND revoked_at IS NULL
                     AND expires_at > NOW()
                   RETURNING id""",
                (user_email,),
            ).fetchall()
            conn.commit()
        return len(rows)

    def prune_expired_api_keys(self, retain_days: int = 30) -> int:
        """Hard-delete API keys that expired or were revoked more than retain_days ago."""
        with self.pool.connection() as conn:
            cur = conn.execute(
                """DELETE FROM api_keys
                   WHERE (expires_at IS NOT NULL AND expires_at < NOW() - %s * INTERVAL '1 day')
                      OR (revoked_at IS NOT NULL AND revoked_at < NOW() - %s * INTERVAL '1 day')""",
                (retain_days, retain_days),
            )
            count = cur.rowcount
            conn.commit()
        return count

    def get_api_key_by_hash(self, key_hash: str) -> dict | None:
        with self.pool.connection() as conn:
            row = conn.execute(
                """SELECT * FROM api_keys
                   WHERE key_hash = %s
                     AND revoked_at IS NULL
                     AND (expires_at IS NULL OR expires_at > NOW())""",
                (key_hash,),
            ).fetchone()
            return dict(row) if row else None

    def list_api_keys(self, active_only: bool = True) -> list[dict]:
        with self.pool.connection() as conn:
            if active_only:
                rows = conn.execute(
                    """SELECT id, key_prefix, name, created_by, role, scopes,
                              created_at, expires_at, last_used_at, revoked_at
                       FROM api_keys
                       WHERE revoked_at IS NULL
                         AND (expires_at IS NULL OR expires_at > NOW())
                       ORDER BY created_at DESC"""
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT id, key_prefix, name, created_by, role, scopes,
                              created_at, expires_at, last_used_at, revoked_at
                       FROM api_keys ORDER BY created_at DESC"""
                ).fetchall()
            return [dict(r) for r in rows]

    def revoke_api_key(self, key_id: int) -> dict | None:
        with self.pool.connection() as conn:
            row = conn.execute(
                """UPDATE api_keys SET revoked_at = NOW()
                   WHERE id = %s AND revoked_at IS NULL
                   RETURNING id, key_hash, revoked_at""",
                (key_id,),
            ).fetchone()
            conn.commit()
            return dict(row) if row else None

    def touch_api_key(self, key_id: int) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                "UPDATE api_keys SET last_used_at = NOW() WHERE id = %s",
                (key_id,),
            )
            conn.commit()

    # ── Role assignments ──

    def get_role_assignments(self) -> list[dict]:
        with self.pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, type, value, role, added_by, added_at FROM role_assignments ORDER BY added_at DESC"
                )
                return cur.fetchall()

    def add_role_assignment(self, type: str, value: str, role: str, added_by: str) -> dict:
        with self.pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO role_assignments (type, value, role, added_by)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, type, value, role, added_by, added_at
                    """,
                    (type, value, role, added_by),
                )
                conn.commit()
                return cur.fetchone()

    def delete_role_assignment(self, id: int) -> bool:
        with self.pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM role_assignments WHERE id = %s", (id,))
                conn.commit()
                return cur.rowcount > 0

    # ── Field source provisions — RHDPCD-2028 ──

    def upsert_field_source_provisions(self, rows: list[dict]) -> int:
        """Insert or update field source provision rows. Returns number of rows processed."""
        if not rows:
            return 0
        sql = """
            INSERT INTO field_source_provisions
                (catalog_item, git_repo, git_ref, provisioned_at, retired_at, provision_uuid, cloud_provider, cluster_size, node_size, user_email, synced_at)
            VALUES
                (%(catalog_item)s, %(git_repo)s, %(git_ref)s, %(provisioned_at)s, %(retired_at)s, %(provision_uuid)s, %(cloud_provider)s, %(cluster_size)s, %(node_size)s, %(user_email)s, NOW())
            ON CONFLICT (provision_uuid) DO UPDATE SET
                retired_at = EXCLUDED.retired_at,
                cloud_provider = EXCLUDED.cloud_provider,
                cluster_size = EXCLUDED.cluster_size,
                node_size = EXCLUDED.node_size,
                user_email = EXCLUDED.user_email,
                synced_at = NOW()
        """
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                for row in rows:
                    cur.execute(sql, row)
            conn.commit()
        return len(rows)

    def delete_field_source_provisions(self) -> int:
        """Delete all field source provisions (for full-replace sync). Returns deleted count."""
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM field_source_provisions")
                count = cur.rowcount
            conn.commit()
        return count

    def get_field_source_summary(self, catalog_item: str | None = None, months: int = 12) -> list[dict]:
        """Return provision rows within the given month window, optionally filtered by catalog_item."""
        sql = """
            SELECT catalog_item, git_repo, git_ref, provisioned_at, retired_at, provision_uuid, cloud_provider, cluster_size, node_size, user_email
            FROM field_source_provisions
            WHERE provisioned_at >= NOW() - make_interval(months => %s)
        """
        params: list = [months]
        if catalog_item:
            sql += " AND catalog_item = %s"
            params.append(catalog_item)
        sql += " ORDER BY git_repo, git_ref, provisioned_at DESC"
        with self._pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return cur.fetchall()
