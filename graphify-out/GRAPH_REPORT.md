# Graph Report - feat-rhdpcd-2331-retire-history-ui  (2026-11-30)

## Corpus Check
- 309 files · ~342,245 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .css 5, .example 2)

## Summary
- 4643 nodes · 11735 edges · 247 communities (158 shown, 89 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 1208 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f228f3bf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _jira_request
- Database
- react
- Portfolio Architecture Ingest Design Spec
- common.yml
- devDependencies
- test_advisor_families.py
- TestStepOrder
- routes/catalog.py
- schemas.py
- test_retirement_jira_events.py
- .create_schema
- BrowsePage.tsx
- test_overlap_assessment.py
- derive_status
- Generalized Content Model Design
- test_showroom_reuse.py
- test_description_analysis.py
- services/catalog.py
- handlers.py
- test_catalog_families.py
- _jira_event_messages
- orchestrator.py
- test_osspa_adoc.py
- react
- Settings
- test_drivers.py
- test_showroom_source.py
- Any
- seed
- App.tsx
- catalog_identity.py
- test_agv_access.py
- test_catalog_identity.py
- test_content_owner.py
- normalize_row
- Controlled Vocabulary
- load_vocabulary
- ._artifact_connection
- test_test_content_exclusion.py
- compilerOptions
- test_jira_service.py
- pipeline.py
- extract_catalog_item
- analyzer.py
- item
- compute_sales_impact
- api.ts
- normalize_analysis
- dev-services.sh
- effective_analysis_source
- structlog
- Candidate
- test_analysis_identity.py
- settings.py
- test_osspa_analysis.py
- test_osspa_csv.py
- run_osspa_sync
- loader.py
- Retirement System
- re
- test_llm_provider_status.py
- test_catalog_osspa_routes.py
- SyncPage.tsx
- with
- test_overlap_chat_families.py
- test_field_source_sync.py
- reporting_sync.py
- build_analysis_prompt
- api.ts
- ECA Production Redesign Spec
- ResolvedShowroom
- json
- analysis.py
- Advisor v2 — Content-Type Drivers
- routes/auth.py
- generate_overlap_candidates
- osspa_sync.py
- cli.py
- showroom_source.py
- chat/models.py
- Content Owner Model for Virtual CIs — Design
- test_nonprod.py
- run_retirement_sweep
- services/catalog.py
- test_auth_middleware.py
- ops.py
- middleware/auth.py
- build_retirement_description
- mcp_query
- pytest
- test_workers.py
- test_showroom_scan.py
- recommendations.py
- Showroom analysis isolation
- Scan Pipeline
- chat/models.py
- Infrastructure-Aware Catalog Metadata
- API Authentication Design
- seed
- seed_chat_fixtures
- TestVocabularyEndpoints
- rcars-login.sh
- CLAUDE.md — Project Instructions
- AdocRead
- test_db.py
- RCARS OCP Deployment Playbook
- test_vocabulary.py
- workers/base.py
- Rec Card Duration and Best Fit Spec
- retirement_jira_events.py
- workers/base.py
- jira.py
- content_entities Table
- workload_scanner.py
- Deploy Docs GitHub Actions Workflow
- Change Detection
- test_reporting.py
- Overlap Detection Redesign
- HandsOnDriver
- LLMResult
- _expand_query_terms
- scan_configs
- set_analysis_source
- retirement_cleanup.py
- _reset_token_cache
- _generate_key
- test_retirement_history_route.py
- vocabulary.yaml
- pre_tasks
- test_retirement_history_schema.py
- ArchitectureDriver
- cli.py
- _reference_context
- .upsert_retirement_workflow
- test_llm_routing.py
- docker-entrypoint.sh
- RCARS — Agent Instructions
- .upsert_babylon_catalog_item
- OpenShift OAuth Proxy (Red Hat SSO)
- Follow-up Chips
- Item Facts Intent
- retirement-system.md
- advisor_sessions Table
- Base Config Type
- Workload Role Type
- Time Windows
- CI Name Resolution
- Duration-Aware Reranking
- Event URL Mode
- Phase 2 Haiku Triage
- Phase 3 Sonnet Rationale
- Scan Deduplication and Propagation
- block
- post_tasks
- action_verbs
- .upsert_infrastructure
- Python Dependency Manifest (requirements.lock)
- _extrapolate_count
- Infrastructure Catalog
- deploy.yml
- LLM Overlap Assessment Design
- rcars
- rcars
- tasks
- test_retirement_mark_revived.py
- Match Event Prompt Template
- extract_base_name
- run_stale_check
- generate_vocabulary_yaml
- dedup_topics
- Python Requirements Entry Point
- render_vocabulary_block
- RequestLoggingMiddleware
- build_embedding_text
- showroom_source.py
- test_edit_rejected_for_retired_item
- ignored_terms
- Retirement History
- _sync_nonprod_usage
- TestGetNonprodBaseNames
- test_chat_handlers.py
- content_modes
- .get_unknown_terms
- kubernetes.core.k8s_exec
- collections
- TestRevokeApiKey
- solutions
- ansible.builtin.assert
- TestRoleCeiling
- _resolve_item_by_name
- TestUnknownTermsSchema
- test_edit_rejects_name_without_replacement_ci
- Browse Page Redesign Spec
- test_cancel_stops_removal_before_creating_revert
- TestTokenExchange
- TestSpoofedProxyHeaders
- MemoryArtifacts
- analyzer.py
- test_orphan_cleanup.py
- test_showroom_rebuild.py
- Field Source Content
- test_api_infrastructure.py
- test_vocabulary_admin.py
- ._complete_showroom_donor
- cards_sharing_a_family
- TestRetirementDashboardMetrics
- test_already_closed_issue_needs_no_transition
- request_with_references
- test_edit_rejected_while_cancellation_pending

## God Nodes (most connected - your core abstractions)
1. `Database` - 331 edges
2. `Settings` - 179 edges
3. `load_vocabulary()` - 66 edges
4. `Candidate` - 50 edges
5. `seed()` - 50 edges
6. `item()` - 50 edges
7. `scan_babylon_item()` - 48 edges
8. `create_app()` - 45 edges
9. `RouterOutput` - 41 edges
10. `run_retirement_sweep()` - 39 edges

## Surprising Connections (you probably didn't know these)
- `Root cause` --references--> `AnalysisSignature`  [INFERRED]
  docs/superpowers/specs/2026-11-04-content-owner-model-design.md → src/api/rcars/services/showroom_source.py
- `Catalog family` --references--> `build_catalog_families()`  [INFERRED]
  docs/architecture/catalog-identity.md → src/api/rcars/services/catalog.py
- `Entry Points` --references--> `run_category()`  [INFERRED]
  docs/superpowers/specs/2026-09-25-advisor-v2-content-type-drivers-design.md → src/api/rcars/services/recommender/pipeline.py
- `Advisor` --references--> `search()`  [INFERRED]
  docs/superpowers/specs/2026-11-04-content-owner-model-design.md → src/api/rcars/services/recommender/vector_search.py
- `Curator edits` --references--> `content_owner()`  [INFERRED]
  docs/superpowers/specs/2026-11-04-content-owner-model-design.md → src/api/rcars/services/showroom_source.py

## Import Cycles
- 2-file cycle: `src/api/rcars/services/analysis_identity.py -> src/api/rcars/services/analyzer.py -> src/api/rcars/services/analysis_identity.py`

## Hyperedges (group relationships)
- **Content Analysis Pipeline (Vocabulary + Showroom Analysis + Overlap Assessment)** — src_api_rcars_data_vocabulary_controlled_vocabulary, src_api_rcars_prompts_analyze_showroom_analysis_prompt, src_api_rcars_prompts_overlap_assessment_overlap_prompt, src_api_rcars_prompts_analyze_showroom_learning_objectives [EXTRACTED 0.95]
- **System Evolution from Monolith to Multi-Tier** — docs_superpowers_specs_2026-04-07-eca-production-redesign-design, docs_superpowers_specs_2026-04-08-rcars-plan3a-web-ui-design, docs_superpowers_specs_2026-04-25-rearchitecture-api-design, concept_rearchitecture [EXTRACTED 0.95]
- **OSSPA Ingest Stack — CSV + Clone + Upsert + Analyze + Embed** — claude_md_osspa_sync_pipeline, claude_md_palist_csv, claude_md_osspa_gitlab_repos, claude_md_portfolio_architectures_table, claude_md_architecture_analysis_table, claude_md_content_entities_table, claude_md_llm_architecture_analysis, claude_md_embedding_model_nomic [EXTRACTED 0.95]
- **Multi-Intent Chat System** — docs_architecture_advisor_chat_router, docs_architecture_advisor_chat_intent_recommend, docs_architecture_advisor_chat_intent_overlap, docs_architecture_advisor_chat_intent_performance, docs_architecture_advisor_chat_intent_infrastructure, docs_architecture_advisor_chat_intent_item_facts [EXTRACTED 1.00]
- **Ansible Deployment Pipeline** — ansible_deploy_playbook, ansible_tasks_apply_infra, ansible_tasks_apply_manifests, ansible_tasks_build_api, ansible_tasks_build_frontend, ansible_tasks_smoke_test, ansible_tasks_namespace, ansible_vars_common [EXTRACTED 1.00]
- **Generalized Content Model Core Tables** — docs_superpowers_specs_2026_07_20_generalized_content_model_design_content_entities, docs_superpowers_specs_2026_07_20_generalized_content_model_design_babylon_items, docs_superpowers_specs_2026_07_20_generalized_content_model_design_embeddings, docs_superpowers_specs_2026_07_20_generalized_content_model_design_performance_channels [EXTRACTED 1.00]
- **RCARS Core Four Deployments on OpenShift** — claude_md_rcars_react_spa, claude_md_rcars_fastapi_api, claude_md_rcars_scan_worker, claude_md_rcars_recommend_worker, claude_md_rcars_postgresql, claude_md_rcars_redis [EXTRACTED 1.00]
- **Three-Phase Recommendation Pipeline** — docs_architecture_recommendation_engine_vector_search, docs_architecture_recommendation_engine_haiku_triage, docs_architecture_recommendation_engine_sonnet_rationale [EXTRACTED 1.00]
- **RCARS Taxonomy System (Products, Solutions, Verticals, Platforms, Difficulty)** — src_api_rcars_data_vocabulary_products_taxonomy, src_api_rcars_data_vocabulary_solutions_taxonomy, src_api_rcars_data_vocabulary_verticals_taxonomy, src_api_rcars_data_vocabulary_platforms_taxonomy, src_api_rcars_data_vocabulary_difficulty_levels [EXTRACTED 1.00]
- **Content Visibility Gate — Status + Vector Search + Browse** — claude_md_content_entities_status, claude_md_vector_similarity_search, claude_md_browse_integration, claude_md_content_entities_table [INFERRED 0.85]
- **LLM Infrastructure (Anthropic + OpenAI SDKs + Prompt Templates)** — src_api_requirements_lock_anthropic, src_api_requirements_lock_openai, src_api_rcars_prompts_analyze_showroom_analysis_prompt, src_api_rcars_prompts_overlap_assessment_overlap_prompt [INFERRED 0.85]
- **Authentication and Access Control System** — docs_superpowers_specs_2026_07_03_api_authentication_design_api_keys, docs_superpowers_specs_2026_07_03_api_authentication_design_oauth_login, docs_superpowers_specs_2026_07_03_api_authentication_design_proxy_verification, docs_superpowers_specs_2026_08_05_role_assignments_design_role_assignments_table [INFERRED 0.95]
- **Recommendation Pipeline LLM Prompts** — src_api_rcars_prompts_triage, src_api_rcars_prompts_rationale, src_api_rcars_prompts_rationale_single, src_api_rcars_prompts_rationale_synthesis [INFERRED 0.95]

## Communities (247 total, 89 thin omitted)

### Community 0 - "_jira_request"
Cohesion: 0.10
Nodes (16): _FakeResponse, _header(), _oauth_settings(), test_jira_auth_configured_requires_all_oauth_fields(), test_oauth_token_fetched_on_first_call_and_cached(), fake_urlopen(), test_oauth_token_refreshed_near_or_past_expiry(), fake_urlopen() (+8 more)

### Community 1 - "Database"
Cohesion: 0.02
Nodes (10): Database, _do(), main(), test_advisor_session(), test_content_path(), test_enrichment_tags(), test_advisory_lock_is_not_reentrant_across_sessions(), test_database_explicit_test_schema_reset_includes_delivery_queue() (+2 more)

### Community 2 - "react"
Cohesion: 0.14
Nodes (21): InfraDetailBlock(), InfraDetailBlockProps, catalogUrl(), ItemCardBlock(), ItemCardBlockProps, ItemNeighbor, NoticeBlock(), NoticeBlockProps (+13 more)

### Community 3 - "Portfolio Architecture Ingest Design Spec"
Cohesion: 0.16
Nodes (20): architecture_analysis DB Table, OSSPA Asset Type Vocabulary (PA/VP/SP), Babylon CRD Catalog Pipeline, Browse Catalog Integration for Architecture Items, content_entities Universal Entity Registry Table, nomic-embed-text-v1.5 Embedding Model, Jira RHDPCD-28 Portfolio Architecture Ingest, LLM Architecture Analysis (+12 more)

### Community 4 - "common.yml"
Cohesion: 0.03
Nodes (58): admin_emails, api_cpu_limit, api_cpu_request, api_memory_limit, api_memory_request, api_replicas, app_name, app_port (+50 more)

### Community 5 - "devDependencies"
Cohesion: 0.05
Nodes (53): eslint, @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, globals, @patternfly/react-icons, @patternfly/react-table, react-dom (+45 more)

### Community 6 - "test_advisor_families.py"
Cohesion: 0.16
Nodes (31): assert_invariant(), card_ids(), _clear_own_analysis(), link(), _not_eligible(), run(), _set_hash(), test_card_analysis_keeps_the_cleared_own_row_when_there_is_no_anchor() (+23 more)

### Community 8 - "routes/catalog.py"
Cohesion: 0.11
Nodes (30): add_tag(), catalog_facets(), catalog_stats(), ContentPathRequest, _curation_target(), DurationRequest, flag_item(), get_analysis() (+22 more)

### Community 9 - "schemas.py"
Cohesion: 0.06
Nodes (56): invalidate_role_assignments_cache(), add_role_assignment(), delete_role_assignment(), resolve_vocabulary_unknown(), sync_osspa(), SyncOsspaRequest, field_source_report(), health() (+48 more)

### Community 10 - "test_retirement_jira_events.py"
Cohesion: 0.06
Nodes (41): ensure_issue_event_comment(), TestUnauthenticatedAccess, comments(), event_time(), settings(), test_comment_existing_event_on_later_page_prevents_post(), request(), test_comment_failed_lookup_does_not_post() (+33 more)

### Community 11 - ".create_schema"
Cohesion: 0.05
Nodes (33): db(), db(), seed_infrastructure(), db(), db(), db(), db(), db() (+25 more)

### Community 12 - "BrowsePage.tsx"
Cohesion: 0.10
Nodes (37): Summary, getPageNumbers(), Pagination(), PaginationProps, WorkloadMultiSelect(), WorkloadMultiSelectProps, architectureDetailUrl(), architectureSubline() (+29 more)

### Community 13 - "test_overlap_assessment.py"
Cohesion: 0.08
Nodes (23): assess_overlap(), batch_assess_overlaps(), _build_assessment_prompt(), _coerce_list(), _fmt_json_field(), _load_analysis_pair(), _validate_assessment(), _make_vector() (+15 more)

### Community 15 - "Generalized Content Model Design"
Cohesion: 0.08
Nodes (25): Retirement Analysis Integration Design, Nightly Reporting Sync Pipeline, Reporting Metrics Table, PatternFly 6 Migration Design, Retirement Workflow Actions Design, Jira Ticket Creation for Retirement, Retirement Workflow Five Stages (Reviewed to Retired), Generalized Content Model Design (+17 more)

### Community 16 - "test_showroom_reuse.py"
Cohesion: 0.15
Nodes (20): as_donor(), donor_row(), prime(), test_changed_prompt_context_invalidates_unchanged_git_revision(), test_curator_url_or_path_override_is_target_scoped(), test_description_analysis_is_never_a_showroom_donor(), test_different_ci_with_the_same_files_reuses_because_context_is_out_of_the_config(), test_different_content_path_in_one_repo_is_not_reused() (+12 more)

### Community 17 - "test_description_analysis.py"
Cohesion: 0.12
Nodes (41): analyze_description(), effective_analysis_source(), add_description_item(), add_item(), analyzed_description_item(), mock_analysis(), persist_result(), refresh_item() (+33 more)

### Community 18 - "services/catalog.py"
Cohesion: 0.10
Nodes (15): Decisions (Nate, 2026-11-19), refresh(), CatalogReader, collect(), load(), extract_base_ci_refs(), extract_infrastructure_metadata(), is_agnosticd_v2() (+7 more)

### Community 19 - "handlers.py"
Cohesion: 0.13
Nodes (27): get_item_workloads(), get_performance_scores(), _analysis(), _detect_type_hint(), handle_help(), handle_infrastructure(), handle_item_chat(), handle_item_facts() (+19 more)

### Community 20 - "test_catalog_families.py"
Cohesion: 0.16
Nodes (30): build_catalog_families(), _clean(), four_level(), graph(), _item(), members(), node(), _rows() (+22 more)

### Community 21 - "_jira_event_messages"
Cohesion: 0.10
Nodes (9): _jira_event_messages(), test_edit_changes_replacement_ci(), test_edit_changes_replacement_name_only(), test_edit_clears_replacement_ci(), test_edit_moves_target_date(), test_edit_requires_admin(), test_edit_update_skips_cancelled_workflows(), test_edit_without_change_records_no_event() (+1 more)

### Community 22 - "orchestrator.py"
Cohesion: 0.10
Nodes (20): get_session_context(), log_chat_turn(), next_turn_index(), session_owner_ok(), build_scaffold(), compose_answer(), _strip_formatting(), _help_answer() (+12 more)

### Community 23 - "test_osspa_adoc.py"
Cohesion: 0.11
Nodes (23): compute_content_hash(), expand_includes(), _expand(), is_tracked_at_head(), read_detail_adoc(), resolve_repo_path(), strip_passthrough(), _git() (+15 more)

### Community 24 - "react"
Cohesion: 0.07
Nodes (40): react, BlockErrorBoundary, Props, State, CATEGORY_LABELS, RecCardsBlock(), resolveBlockRenderer(), ChatChip (+32 more)

### Community 25 - "Settings"
Cohesion: 0.05
Nodes (40): create_app(), list_role_assignments(), _parse_csv(), Settings, client(), client(), test_auth_me_unauthenticated(), client() (+32 more)

### Community 26 - "test_drivers.py"
Cohesion: 0.09
Nodes (16): ContentTypeDriver, _extract_duration_target(), get_driver(), get_drivers_for_types(), _init_drivers(), _register(), format_triage_candidates(), test_format_triage_candidates_architecture() (+8 more)

### Community 27 - "test_showroom_source.py"
Cohesion: 0.20
Nodes (24): ComponentLink, content_owner(), item_family_key(), node(), resolve(), test_branch_with_two_sources_is_ambiguous(), test_component_reference_honors_explicit_stage(), test_converging_paths_to_one_owner_are_unambiguous() (+16 more)

### Community 28 - "Any"
Cohesion: 0.09
Nodes (15): db(), test_curator_actions_work_on_a_pa_identifier(), test_analyze_leaves_item_stale_when_the_embedding_write_fails(), test_analyze_writes_analysis_card_and_one_embedding(), _row(), test_architecture_analysis_staleness_round_trip(), test_babylon_upsert_writes_status_from_stage(), test_curator_note_and_flag_are_source_aware() (+7 more)

### Community 29 - "seed"
Cohesion: 0.21
Nodes (18): add_stub(), link(), search(), test_a_stage_copy_is_never_swapped_in_when_it_was_not_a_hit(), test_ci_reference_to_a_stub_resolves_through_its_owner(), test_each_owner_promotes_to_its_own_stub(), test_independent_ids_keep_their_own_scores(), test_owner_hit_is_shown_as_its_only_stub() (+10 more)

### Community 30 - "App.tsx"
Cohesion: 0.06
Nodes (51): @patternfly/react-core, react-router-dom, App(), ApiKeyRow, ApiKeysPanel(), expiryLabel(), timeAgo(), API_DOCS_URL (+43 more)

### Community 31 - "catalog_identity.py"
Cohesion: 0.07
Nodes (24): Catalog family, Catalog Identity, Deploy smoke check, Invariant, One owner, Rules for new code, Same content, Stage key (+16 more)

### Community 32 - "test_agv_access.py"
Cohesion: 0.06
Nodes (69): AgVPathAbsent, _branch_name(), close_pr(), _create_branch(), create_notice_pr(), _create_pr(), create_retire_pr(), _delete_directory_tree() (+61 more)

### Community 33 - "test_catalog_identity.py"
Cohesion: 0.24
Nodes (24): collapse(), hit(), ids(), row(), test_dev_and_event_only_keep_the_event_copy(), test_different_stage_keys_with_equal_hash_never_merge(), test_field_asset_no_virtual_ci_eligible_member_shows(), test_field_asset_one_component_two_eligible_virtual_cis_gives_two_cards() (+16 more)

### Community 34 - "test_content_owner.py"
Cohesion: 0.14
Nodes (31): analyze_single(), rescan_all(), reconcile_pure_stubs(), scan_candidates(), add_item(), _browse_row(), seed_stub_artifacts(), test_analyze_single_on_a_stub_analyzes_its_owner() (+23 more)

### Community 35 - "normalize_row"
Cohesion: 0.36
Nodes (4): _as_bool(), derive_osspa_status(), normalize_row(), _split_list()

### Community 36 - "Controlled Vocabulary"
Cohesion: 0.23
Nodes (10): Controlled Vocabulary, Difficulty Levels Taxonomy, Platforms Taxonomy, Products Taxonomy, Solutions Taxonomy, Verticals Taxonomy, Learning Objectives Extraction (Stated + Inferred), Module-Level Analysis Output (+2 more)

### Community 37 - "load_vocabulary"
Cohesion: 0.12
Nodes (6): _expand_vocab_aliases(), load_vocabulary(), _noise_variants(), snap_term(), TestLoadPackagedDefault, TestMatchLadder

### Community 39 - "test_test_content_exclusion.py"
Cohesion: 0.11
Nodes (19): resolve_showroom_source(), unresolved(), walk(), SourceNode, legacy_test_item(), node(), test_already_queued_or_forced_test_scan_is_excluded_without_artifact_changes(), test_cached_overlap_cannot_bypass_test_content_exclusion() (+11 more)

### Community 40 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+10 more)

### Community 41 - "test_jira_service.py"
Cohesion: 0.18
Nodes (19): create_retirement_ticket(), _create_body(), _fake_jira(), fake(), _make_metrics(), _make_workflow(), _settings(), test_basic_description() (+11 more)

### Community 42 - "pipeline.py"
Cohesion: 0.08
Nodes (21): 2. Orchestrator and Pipeline, What Gets Deleted, registered_content_types(), QueryState, extract_urls(), run_category(), serialize_candidates(), run_query() (+13 more)

### Community 43 - "extract_catalog_item"
Cohesion: 0.16
Nodes (11): Anti-goals, Constraints, Decisions, Goals, Left to the builder, Non-goals, Platform and Technical Decision Point filters — design, Rollout (+3 more)

### Community 44 - "analyzer.py"
Cohesion: 0.10
Nodes (25): check_showroom_stale(), clone_showroom(), filter_boilerplate_files(), get_repo_head(), parse_analysis_response(), _parse_nav_includes(), read_showroom_content(), test_content_path_antora_start_path_resolves_pages_and_nav() (+17 more)

### Community 45 - "item"
Cohesion: 0.18
Nodes (23): item(), test_search_embeddings_without_a_limit_returns_every_item_that_passes_the_bar(), ref(), run_similar(), test_component_covered_by_two_virtual_cis_excludes_both(), test_dev_copy_is_excluded_even_when_dev_is_not_selected_or_is_selected(), test_empty_family_tables_exclude_the_item_and_its_stage_copies_only(), test_exclusion_leaves_no_empty_slot() (+15 more)

### Community 46 - "compute_sales_impact"
Cohesion: 0.10
Nodes (7): _build_windowed_metrics(), compute_performance_score(), compute_performance_score_breakdown(), _compute_performance_score_with_breakdown(), compute_sales_impact(), TestBuildWindowedMetrics, TestComputePerformanceScore

### Community 47 - "api.ts"
Cohesion: 0.09
Nodes (55): CollapsibleFilterGroup(), CollapsibleFilterGroupProps, render(), LabelFilterGroup(), LabelFilterGroupProps, fmtTargetDate(), isInProgress(), isRecommended() (+47 more)

### Community 48 - "normalize_analysis"
Cohesion: 0.12
Nodes (4): normalize_analysis(), _record_unknowns(), TestIgnoredTermsSuppression, TestNormalizeAnalysis

### Community 49 - "dev-services.sh"
Cohesion: 0.20
Nodes (17): db_pull(), frontend_only(), init_db(), RCARS_DATABASE_URL, RCARS_DEV_USER, RCARS_EMBEDDING_URL, RCARS_REDIS_URL, dev-services.sh script (+9 more)

### Community 50 - "effective_analysis_source"
Cohesion: 0.09
Nodes (20): 1. Storage, 2. Source resolution, 3. Scan pipeline branch, 4. Candidate selection and stale check, 5. API, 6. Frontend, 7. Coverage math, Constraints (+12 more)

### Community 51 - "structlog"
Cohesion: 0.16
Nodes (14): _add_component(), get_logger(), _reorder_keys(), setup_logging(), test_logger_outputs_json(), test_logger_with_job_id(), _clean(), _lines() (+6 more)

### Community 52 - "Candidate"
Cohesion: 0.07
Nodes (16): Candidate, _call_rationale_single(), _format_single_candidate(), test_candidate_universal_fields(), test_candidate_with_type_data(), _run_catalog_second_pass(), test_candidate_similarity_pct(), test_candidate_tier_defaults() (+8 more)

### Community 53 - "test_analysis_identity.py"
Cohesion: 0.09
Nodes (20): compute_content_hash(), donor_matches_commit(), donor_matches_content(), _donor_signature(), _signature(), config(), donor_row(), test_commit_donor_needs_repo_commit_path_and_config() (+12 more)

### Community 54 - "settings.py"
Cohesion: 0.11
Nodes (11): fetch_litemaas_models(), WorkerContext, run_recommendation(), cleanup_orphaned_jobs(), recommend_startup(), RecommendWorkerSettings, _redis_settings_from_url(), scan_startup() (+3 more)

### Community 55 - "test_osspa_analysis.py"
Cohesion: 0.18
Nodes (9): analyze_architecture_item(), build_architecture_embedding_text(), build_architecture_prompt(), stub_llm(), test_analyze_flags_review_when_the_adoc_was_truncated(), test_analyze_normalizes_vocabulary_and_queues_unknown_terms(), test_analyze_uses_the_dedicated_model_when_configured(), test_embedding_text_uses_the_portfolio_architecture_prefix() (+1 more)

### Community 56 - "test_osspa_csv.py"
Cohesion: 0.22
Nodes (18): asset_type_tokens(), content_id_for(), parse_palist_csv(), scope_rows(), _csv_row(), test_asset_type_tokens_splits_and_uppercases(), test_content_id_format(), test_derive_osspa_status() (+10 more)

### Community 57 - "run_osspa_sync"
Cohesion: 0.33
Nodes (16): run_osspa_sync(), _csv(), _stub_csv(), test_clone_failure_aborts_before_any_db_write(), test_empty_active_set_aborts_without_retiring(), test_empty_active_set_with_confirmation_retires_everything(), test_force_reanalyzes_unchanged_items(), test_missing_detail_page_marks_stale_and_skips() (+8 more)

### Community 58 - "loader.py"
Cohesion: 0.12
Nodes (12): _entries_to_dicts(), _as_tuple(), _build_lookups(), _parse_entries(), _validate(), squash_key(), VocabEntry, Vocabulary (+4 more)

### Community 59 - "Retirement System"
Cohesion: 0.08
Nodes (26): AgV Access Layer, Architecture, Authentication and Scope, Automatic Removal Eligibility, Cancellation and Recovery, Catalog Soft-Delete, Checking Merges, Code Organization (+18 more)

### Community 60 - "re"
Cohesion: 0.15
Nodes (7): _extract_links(), fetch_event_content(), _fetch_html(), _find_content_pages(), parse_event_url(), _strip_html(), _validate_url()

### Community 61 - "test_llm_provider_status.py"
Cohesion: 0.28
Nodes (4): _make_client(), no_litemaas_fetch(), test_lists_model_for_every_llm_use(), test_litemaas_active_with_models()

### Community 62 - "test_catalog_osspa_routes.py"
Cohesion: 0.16
Nodes (7): client(), _second_architecture(), settings(), test_detail_route_reports_sibling_stage_retirement(), test_facets_include_solutions_verticals_and_audience(), test_solutions_filter_narrows_to_matching_architectures(), test_verticals_filter_narrows_to_matching_architectures()

### Community 63 - "SyncPage.tsx"
Cohesion: 0.33
Nodes (10): LogWindow(), LogWindowProps, ActionState, AdminAction(), RescanAllSection(), ScanMonitor(), ScheduledMaintenance(), ScheduleInfo (+2 more)

### Community 64 - "with"
Cohesion: 0.07
Nodes (31): runs-on, steps, environment, needs, runs-on, steps, name, url (+23 more)

### Community 65 - "test_overlap_chat_families.py"
Cohesion: 0.12
Nodes (30): lift_to_covering(), pattern_check(), resolve_item(), test_pattern_check_url_and_lb(), add(), _family_with_pairs_on_the_member(), link(), pairs() (+22 more)

### Community 66 - "test_field_source_sync.py"
Cohesion: 0.09
Nodes (16): test_field_source_endpoint(), test_field_source_filter(), test_field_source_filter_shared_and_cloud(), test_delete_field_source(), test_empty_upsert(), test_upsert_and_query_field_source(), test_upsert_updates_retired_at(), FakeSettings (+8 more)

### Community 67 - "reporting_sync.py"
Cohesion: 0.12
Nodes (12): _build_closed_sql(), _build_cost_sql(), _build_field_source_sql(), _build_provisions_quarter_sql(), _build_provisions_sql(), _build_touched_sql(), _build_unique_users_window_sql(), _mcp_call() (+4 more)

### Community 68 - "build_analysis_prompt"
Cohesion: 0.13
Nodes (6): canonical_content(), build_analysis_prompt(), build_description_prompt(), truncate_content(), test_prompt_carries_only_content_and_entity_content_type(), TestPromptInjection

### Community 70 - "api.ts"
Cohesion: 0.07
Nodes (30): findButton(), findLink(), hasText(), hooks, PAST_RETIREMENT, FieldSourcePage(), formatDate(), repoDisplayName() (+22 more)

### Community 71 - "ECA Production Redesign Spec"
Cohesion: 0.15
Nodes (10): ECA Production Redesign Spec, RCARS Web UI Design Spec, OpenShift Deployment Spec, Catalog Refresh Feedback Spec, Async Advisor Query Spec, Recommender Three-Phase Pipeline Spec, Token Usage Tracking Spec, Advisor List Persistence and Feedback Spec (+2 more)

### Community 72 - "ResolvedShowroom"
Cohesion: 0.13
Nodes (9): commit_for_ref(), ls_remote_refs(), resolve_commits(), resolve(), effective_showroom_source(), ResolvedShowroom, scan(), run() (+1 more)

### Community 73 - "json"
Cohesion: 0.10
Nodes (19): cmd_logout(), _load_credentials(), main(), cmd_login(), cmd_status(), cmd_token(), _save_credentials(), build_product_entry() (+11 more)

### Community 74 - "analysis.py"
Cohesion: 0.06
Nodes (60): generate_vocabulary(), get_job(), get_vocabulary(), get_vocabulary_unknowns(), list_jobs(), llm_provider_status(), query_history(), query_session_detail() (+52 more)

### Community 75 - "Advisor v2 — Content-Type Drivers"
Cohesion: 0.09
Nodes (22): 1. Content-Type Drivers, 3. Candidate Model, 4. SSE Streaming, 5. Frontend Card Rendering, 6. Unified Serialization, Adding a New Content Type, Advisor v2 — Content-Type Drivers, Approach Decision (+14 more)

### Community 76 - "routes/auth.py"
Cohesion: 0.16
Nodes (15): invalidate_api_key_cache(), create_api_key(), exchange_token(), _generate_api_key(), list_api_keys(), revoke_api_key(), revoke_own_token(), ApiKeyInfo (+7 more)

### Community 77 - "generate_overlap_candidates"
Cohesion: 0.11
Nodes (13): generate_overlap_candidates(), get_overlap_items(), get_overlap_stats(), prune_stale_candidates(), seed_items(), test_generates_candidates_above_threshold(), test_get_overlap_items_groups_by_item(), test_get_overlap_stats() (+5 more)

### Community 78 - "osspa_sync.py"
Cohesion: 0.15
Nodes (7): clone_examples_repo(), fetch_palist_csv(), file_commit_sha(), get_head_sha(), OsspaSyncError, _run_git(), _boom()

### Community 79 - "cli.py"
Cohesion: 0.07
Nodes (27): command, check_card_families(), cli(), flag(), get_db(), infra_stats(), init_db(), note() (+19 more)

### Community 80 - "showroom_source.py"
Cohesion: 0.18
Nodes (9): Anti-goals, Approaches considered, Deployment, Description-Based Analysis for Items With No Showroom — Design, Goals, Intent, Non-goals, Open items for the builder (+1 more)

### Community 81 - "chat/models.py"
Cohesion: 0.14
Nodes (17): Envelope, HelpArgs, InfrastructureArgs, ItemChatArgs, ItemFactsArgs, OverlapArgs, PerformanceArgs, RecommendArgs (+9 more)

### Community 82 - "Content Owner Model for Virtual CIs — Design"
Cohesion: 0.14
Nodes (13): Advisor, Browse, Content Owner Model for Virtual CIs — Design, Curator edits, Model, Overlap, Problem, Pure stub (+5 more)

### Community 83 - "test_nonprod.py"
Cohesion: 0.07
Nodes (13): _nonprod_retirement_metrics(), _retirement_metrics(), _sort_empty_last(), _build_nonprod_provisions_sql(), TestListNonprodItems, TestNonprodIgnore, TestNonprodProvisionsSql, TestNonprodRouteExists (+5 more)

### Community 84 - "run_retirement_sweep"
Cohesion: 0.08
Nodes (43): run_retirement_sweep(), test_get_workflow_returns_empty_history_without_revives(), _approved_unstarted(), _sweep_context(), test_cancel_audit_reports_jira_outcome(), test_cancel_cannot_delete_tracking_during_manual_pr_creation(), test_cancel_preserves_tracking_on_github_failure(), close() (+35 more)

### Community 85 - "services/catalog.py"
Cohesion: 0.12
Nodes (11): _apply_component_inheritance(), CatalogFamilies, _collect_bases(), component_item_to_ci_name(), _content_fields(), extract_showroom_url(), log_catalog_families(), _resolve_template_var() (+3 more)

### Community 86 - "test_auth_middleware.py"
Cohesion: 0.07
Nodes (19): _fetch_group_members(), get_current_user(), _parse_sa_allowlist(), _user_in_groups(), _validate_sa_token(), _make_request(), _mock_async_client(), _mock_async_client_get() (+11 more)

### Community 87 - "ops.py"
Cohesion: 0.07
Nodes (21): jira_auth_configured(), emit(), run_field_source_sync(), build_sandbox_summary(), log_scan_reuse_summary(), scan_all_collections(), publish_progress(), run_chat_turn() (+13 more)

### Community 88 - "middleware/auth.py"
Cohesion: 0.10
Nodes (23): Key Patterns, _check_api_key_role_ceiling(), _get_cached_role_assignments(), _log_auth_decision(), require_admin(), require_auth(), require_curator(), require_performance_view() (+15 more)

### Community 89 - "build_retirement_description"
Cohesion: 0.08
Nodes (20): AgV access layer (Python module), Credential strategy, Current RCARS Workflow Steps, Dev Testing Requirements, Documentation Updates Required, New API endpoints, New DB fields (retirement_workflow table), Open Questions / Risks (+12 more)

### Community 90 - "mcp_query"
Cohesion: 0.27
Nodes (3): mcp_query(), TestMcpQueryOrdering, TestMcpPagination

### Community 91 - "pytest"
Cohesion: 0.05
Nodes (14): lifespan(), retirement_label(), test_nonprod_rows_have_labels(), test_performance_rows_have_labels(), test_retirement_rows_have_labels(), test_rows_without_labels_get_empty_lists(), TestCreateApiKey, TestListApiKeys (+6 more)

### Community 92 - "test_workers.py"
Cohesion: 0.19
Nodes (8): Rescan after a prompt change, run_nightly_pipeline(), test_nightly_pipeline_runs_osspa_after_babylon(), _babylon(), _osspa(), test_osspa_pipeline_respects_the_enable_flag(), test_osspa_pipeline_runs_even_when_babylon_fails(), test_run_osspa_sync_job_completes()

### Community 93 - "test_showroom_scan.py"
Cohesion: 0.08
Nodes (45): start_scan(), pre_clone_key(), ls_remote_sha(), order_for_reuse(), showroom_reuse_key(), item_reuse_key(), reuse_lock_id(), scan_babylon_item() (+37 more)

### Community 94 - "recommendations.py"
Cohesion: 0.11
Nodes (7): _get_user_key(), get_recommendations(), RecommendationRequest, _run_low(), _run_medium(), RecommendationLowResponse, RecommendationMediumResponse

### Community 95 - "Showroom analysis isolation"
Cohesion: 0.17
Nodes (11): Acceptance, Content source resolution, Engineering choices to review with the plan, Incremental maintenance: unchanged means no work, Intent and approval, Rebuild and preservation, Recommendation behavior, Required boundaries (+3 more)

### Community 96 - "Scan Pipeline"
Cohesion: 0.33
Nodes (5): Dry run, review, then execute, Maintenance prerequisites, Rebuild and verify, Rebuild Babylon Showroom analysis, What changes

### Community 97 - "chat/models.py"
Cohesion: 0.14
Nodes (27): Chip, Clarify, RouterOutput, Scope, _guess_clarification(), _parse_catalog_url(), resolve_and_verify(), _result_turns() (+19 more)

### Community 99 - "API Authentication Design"
Cohesion: 0.38
Nodes (5): API Authentication Design, API Key Authentication (X-API-Key Header), Role Assignments Design, Role Assignments Table (DB-Backed Role Elevation), External API Tools Documentation

### Community 100 - "seed"
Cohesion: 0.23
Nodes (19): by_commit(), by_content(), CONFIG_FOR_EXAMPLE(), seed(), test_another_ci_is_a_donor_when_it_has_the_same_analysis_config(), test_description_analysis_is_never_a_showroom_donor(), test_independent_items_and_virtual_stages_are_not_deduplicated(), test_missing_embedding_is_selected_for_repair() (+11 more)

### Community 101 - "seed_chat_fixtures"
Cohesion: 0.10
Nodes (20): build_evidence_pack(), fake_embedding(), seed_chat_fixtures(), _settings(), test_depth_low_stops_before_triage(), test_scope_filter_restricts_pool(), test_empty_anchor_empty_pack(), test_pack_bounded_and_sorted() (+12 more)

### Community 103 - "rcars-login.sh"
Cohesion: 0.57
Nodes (6): json_get(), rcars-login.sh script, cmd_login(), cmd_status(), cmd_token(), urlencode()

### Community 104 - "CLAUDE.md — Project Instructions"
Cohesion: 0.20
Nodes (16): CLAUDE.md — Project Instructions, Ansible OpenShift Deployment, API Key Authentication via OAuth, RCARS Authentication Model, LLM Provider Routing (LiteMaaS / Vertex AI), Performance Scoring System, RCARS CLI Entry Point (rcars command), RCARS FastAPI API (+8 more)

### Community 105 - "AdocRead"
Cohesion: 0.25
Nodes (4): AdocRead, fake_analyze(), fake_repo(), settings()

### Community 106 - "test_db.py"
Cohesion: 0.09
Nodes (19): _do(), _seed_items(), test_filtered_catalog_agd_config(), test_filtered_catalog_cloud_provider(), test_filtered_catalog_content_filter_failures(), test_filtered_catalog_content_filter_stale(), test_filtered_catalog_default(), test_filtered_catalog_pagination() (+11 more)

### Community 107 - "RCARS OCP Deployment Playbook"
Cohesion: 0.20
Nodes (10): RCARS OCP Deployment Playbook, Ansible kubernetes.core Collection Requirement, Apply Infra Manifests Task, Apply App Manifests Task, Build API Task, Build Frontend Task, Management RBAC Bootstrap Task, Namespace Creation Task (+2 more)

### Community 108 - "test_vocabulary.py"
Cohesion: 0.15
Nodes (5): clear_vocabulary_cache(), TestPathOverride, TestSquashKey, TestValidation, write_vocab()

### Community 111 - "retirement_jira_events.py"
Cohesion: 0.33
Nodes (3): _deliver_pending_events(), event_timestamp(), observe_pr_events()

### Community 112 - "workers/base.py"
Cohesion: 0.13
Nodes (15): Frontend Progress Display, What Stays Unchanged, stream_job(), create_sse_response(), JobProgressRelay, sse_stream(), translate_to_user_message(), test_relay_publishes_and_receives() (+7 more)

### Community 113 - "jira.py"
Cohesion: 0.11
Nodes (13): _close_issue(), close_issue_done(), close_issue_wont_do(), _fetch_oauth_token(), _get_access_token(), get_issue_status(), _issue_is_closed(), _jira_request() (+5 more)

### Community 114 - "content_entities Table"
Cohesion: 0.25
Nodes (7): babylon_items Table, content_entities Table, performance_channels Table, performance_scores Table, retirement_workflow Table, showroom_analysis Table, Retirement Workflow

### Community 115 - "workload_scanner.py"
Cohesion: 0.08
Nodes (17): call_llm(), build_infrastructure_embedding_text(), generate_embedding(), _extract_json(), analyze_config(), analyze_role(), discover_roles(), _follow_task_includes() (+9 more)

### Community 120 - "HandsOnDriver"
Cohesion: 0.18
Nodes (7): HandsOnDriver, _make_hands_on_candidate(), test_hands_on_display_config(), test_hands_on_format_for_rationale(), test_hands_on_serialize_streaming(), test_hands_on_serialize_with_performance(), test_hands_on_triage_guidance()

### Community 121 - "LLMResult"
Cohesion: 0.17
Nodes (12): _call_litemaas_inner(), LLMResult, route(), _fake(), llm_call(), test_call_error_falls_back(), test_hallucinated_intent_falls_back_to_recommend(), test_malformed_then_valid_retries_once() (+4 more)

### Community 122 - "_expand_query_terms"
Cohesion: 0.09
Nodes (7): _build_expansion_map(), _expand_query_terms(), clear_vocabulary_cache(), TestExpansionReadsVocabulary, TestMigrationCoverage, TestOldFileGone, TestSearchTerms

### Community 124 - "set_analysis_source"
Cohesion: 0.54
Nodes (7): AnalysisSourceRequest, set_analysis_source(), route_request(), test_analysis_source_endpoint_curator_ok(), test_analysis_source_endpoint_custom_without_text_400(), test_analysis_source_endpoint_empty_description_400(), test_catalog_detail_includes_analysis_source_fields()

### Community 125 - "retirement_cleanup.py"
Cohesion: 0.10
Nodes (20): check_pr_statuses(), retirement_sweep_cmd(), _sweep(), _base_name(), cancel_retirement(), CleanupBusy, CleanupError, _close_jira() (+12 more)

### Community 127 - "_generate_key"
Cohesion: 0.11
Nodes (6): _generate_key(), TestCreateApiKey, TestGetApiKeyByHash, TestListApiKeys, TestRevokeApiKey, TestTouchApiKey

### Community 128 - "test_retirement_history_route.py"
Cohesion: 0.16
Nodes (11): client(), curator_client(), _insert_history_row(), _make_client(), test_concurrent_revive_never_puts_a_workflow_in_both_lists(), test_curator_and_admin_read_history(), test_get_workflow_returns_current_and_history(), test_get_workflow_returns_history_when_the_item_is_active_again() (+3 more)

### Community 129 - "vocabulary.yaml"
Cohesion: 0.14
Nodes (13): difficulty, aliases, name, platforms, aliases, name, products, aliases (+5 more)

### Community 130 - "pre_tasks"
Cohesion: 0.15
Nodes (13): msg, babylon_kubeconfig_content, path, kubeconfig, pre_tasks, ansible.builtin.fail, ansible.builtin.set_fact, ansible.builtin.stat (+5 more)

### Community 131 - "test_retirement_history_schema.py"
Cohesion: 0.19
Nodes (11): _columns(), _index_keys(), _indexes(), _primary_key(), _require_test_database(), _rows(), _scratch_schema_dsn(), test_current_row_index_keeps_history_rows_out_of_the_upsert() (+3 more)

### Community 132 - "ArchitectureDriver"
Cohesion: 0.20
Nodes (8): ArchitectureDriver, _primary_asset_type(), _make_arch_candidate(), test_arch_format_for_rationale(), test_arch_post_triage_is_passthrough(), test_arch_serialize_no_performance(), test_arch_serialize_with_performance_no_crash(), test_arch_triage_guidance()

### Community 133 - "cli.py"
Cohesion: 0.13
Nodes (9): concurrency, cancel-in-progress, group, infra_group(), osspa_group(), reporting_db_group(), retirement_group(), vocab_group() (+1 more)

### Community 134 - "_reference_context"
Cohesion: 0.12
Nodes (7): _embedding_owner_id(), _neighbor_rows(), _reference_context(), _reference_summary(), _resolve_ci_references(), test_architecture_reference_summary_comes_from_architecture_analysis(), test_test_item_cannot_seed_recommendation_neighbor_expansion()

### Community 135 - ".upsert_retirement_workflow"
Cohesion: 0.09
Nodes (22): build_jira_event(), _current_id(), _insert_history_row(), _other_babylon_ids(), _seed_family(), _seed_item(), test_cancelling_the_new_workflow_keeps_history(), test_current_row_lists_skip_history_rows() (+14 more)

### Community 136 - "test_llm_routing.py"
Cohesion: 0.21
Nodes (10): _call_litemaas(), FakeCompletions, reset_temperature_cache(), _settings(), test_logs_model_and_usage_on_success(), test_logs_model_on_failure(), test_reraises_unrelated_errors(), test_retries_without_temperature_when_model_rejects_it() (+2 more)

### Community 138 - "RCARS — Agent Instructions"
Cohesion: 0.17
Nodes (11): Architecture, Backlog and Docs, Build and Deploy, CLI, Database, Git Workflow, graphify, RCARS — Agent Instructions (+3 more)

### Community 139 - ".upsert_babylon_catalog_item"
Cohesion: 0.04
Nodes (41): _seed_label_count_items(), test_extract_keys_are_case_sensitive(), test_extract_missing_labels_are_none(), test_extract_reads_platform_and_tdps(), test_facets_platforms_and_tdps(), test_filter_groups_and(), test_filter_platform_none_excludes_architectures(), test_filter_platform_none_or_value() (+33 more)

### Community 143 - "retirement-system.md"
Cohesion: 0.17
Nodes (20): dev-services.sh Local Development Launcher, Token Usage Tracking (5 Operation Types), CLI Admin Guide, Deployment Guide, Worker Management, Token Usage Tracking Guide, Advisor Chat System, API Reference (+12 more)

### Community 155 - "block"
Cohesion: 0.18
Nodes (11): cmd, migrate_pod, ansible.builtin.command, ansible.builtin.set_fact, changed_when, delay, name, register (+3 more)

### Community 156 - "post_tasks"
Cohesion: 0.18
Nodes (11): msg, kind, kubeconfig, label_selectors, namespace, post_tasks, ansible.builtin.debug, kubernetes.core.k8s_info (+3 more)

### Community 157 - "action_verbs"
Cohesion: 0.20
Nodes (10): action_verbs, hands_on, interactive, read_through, rejected, valid, rejected, valid (+2 more)

### Community 158 - ".upsert_infrastructure"
Cohesion: 0.22
Nodes (6): clean_infra(), db(), test_get_infrastructure_with_item_counts(), test_list_infrastructure_with_type_filter(), test_upsert_infrastructure_insert(), test_upsert_infrastructure_update()

### Community 160 - "Python Dependency Manifest (requirements.lock)"
Cohesion: 0.22
Nodes (9): Anthropic SDK Dependency (v0.120.0), arq Dependency (v0.28.0), Python Dependency Manifest (requirements.lock), FastAPI Dependency (v0.140.7), OpenAI SDK Dependency (v2.49.0), psycopg Dependency (v3.3.4), Pydantic Dependency (v2.13.4), Redis Client Dependency (v5.3.1) (+1 more)

### Community 162 - "Infrastructure Catalog"
Cohesion: 0.17
Nodes (13): Evidence Pack, Infrastructure Intent, Overlap Intent, Performance Intent, Recommend Intent, Chat Router LLM, content_similarity Table, embeddings Table (+5 more)

### Community 163 - "deploy.yml"
Cohesion: 0.29
Nodes (6): collections, connection, gather_facts, hosts, name, vars_files

### Community 169 - "tasks"
Cohesion: 0.29
Nodes (7): apply, file, tags, tasks, ansible.builtin.include_tasks, name, tags

### Community 170 - "test_retirement_mark_revived.py"
Cohesion: 0.17
Nodes (19): _clean(), _item_returns(), _other_babylon_ids(), _retire_everything(), _run(), test_ambiguous_family_is_refused(), test_apply_leaves_other_families_alone(), test_apply_marks_the_family_once() (+11 more)

### Community 173 - "run_stale_check"
Cohesion: 0.27
Nodes (11): InvalidShowroomRef, run_stale_check(), test_missing_repo_stale_lookup_invalidates_artifacts(), test_stale_check_never_clears_unrelated_stale_item(), test_stale_check_validates_source_and_context_before_reporting_unchanged(), test_stale_lookup_failure_cannot_fail_newer_source(), repaired_while_checking(), test_stale_lookup_failure_invalidates_unchanged_targets_old_vectors() (+3 more)

### Community 174 - "generate_vocabulary_yaml"
Cohesion: 0.18
Nodes (4): generate_vocabulary_yaml(), _header_comment(), _resolve_path(), TestGenerator

### Community 182 - "showroom_source.py"
Cohesion: 0.27
Nodes (6): declares_or_overrides_content(), family_members(), _keep(), walk(), FamilyMember, signatures_match()

### Community 184 - "ignored_terms"
Cohesion: 0.33
Nodes (6): ignored_terms, difficulty, platforms, products, solutions, verticals

### Community 185 - "Retirement History"
Cohesion: 0.18
Nodes (11): Backfill for untracked revives, Current workflow and history rows, Family, not stage, How a revive is detected, Related, Retirement History, The signal, Two ways a workflow becomes retired (+3 more)

### Community 187 - "_sync_nonprod_usage"
Cohesion: 0.33
Nodes (3): _nonprod_metrics(), _sync_nonprod_usage(), TestSyncNonprodUsage

### Community 189 - "test_chat_handlers.py"
Cohesion: 0.45
Nodes (8): _noop(), _res(), _settings(), test_infrastructure_handler_no_match_returns_notice(), test_infrastructure_handler_uses_embedding_search(), test_item_facts_handler(), test_overlap_handler(), test_performance_handler_rows_match_scope()

### Community 190 - "content_modes"
Cohesion: 0.40
Nodes (5): content_modes, architecture, demo, lab, sandbox

### Community 191 - ".get_unknown_terms"
Cohesion: 0.20
Nodes (3): TestGetUnknownTerms, TestRecordUnknownTerm, TestResolveUnknownTerm

### Community 192 - "kubernetes.core.k8s_exec"
Cohesion: 0.50
Nodes (4): kubernetes.core.k8s_exec, kubeconfig, namespace, pod

### Community 193 - "collections"
Cohesion: 0.50
Nodes (3): collections, name, version

### Community 195 - "solutions"
Cohesion: 0.50
Nodes (4): solutions, aliases, is_tdp, name

### Community 196 - "ansible.builtin.assert"
Cohesion: 0.67
Nodes (3): fail_msg, that, ansible.builtin.assert

### Community 200 - "_resolve_item_by_name"
Cohesion: 0.22
Nodes (3): _prefix_overlap(), _find_keyword_ties(), _resolve_item_by_name()

### Community 212 - "test_cancel_stops_removal_before_creating_revert"
Cohesion: 0.22
Nodes (5): test_cancel_does_not_recreate_workflow_reconciled_during_jira_cleanup(), test_cancel_stops_removal_before_creating_revert(), test_retired_items_cannot_be_cancelled(), close_jira(), state()

### Community 218 - "analyzer.py"
Cohesion: 0.08
Nodes (24): compute_analysis_config(), compute_description_analysis_config(), fingerprint(), analysis_from_row(), build_module_embedding_text(), compute_analysis_input_hash(), compute_embedding_fingerprint(), _description_analysis_config() (+16 more)

### Community 222 - "test_orphan_cleanup.py"
Cohesion: 0.44
Nodes (7): _reconcile_queued_orphans(), _mock_db(), test_job_present_in_redis_is_not_failed(), test_no_queued_jobs_skips_redis(), test_orphan_not_in_redis_is_failed(), test_orphaned_recommend_job_is_failed(), test_recommend_job_checked_against_recommend_queue()

### Community 223 - "test_showroom_rebuild.py"
Cohesion: 0.24
Nodes (6): snapshots(), test_dry_run_performs_no_writes(), test_full_reset_preserves_non_showroom_sandbox_card(), test_reset_preserves_all_curated_historical_and_architecture_data(), test_reset_rejects_non_babylon_or_missing_ids_atomically(), test_reset_rejects_running_or_queued_analysis_jobs()

### Community 224 - "Field Source Content"
Cohesion: 0.25
Nodes (7): API, Data Import, Data Source, Field Source Content, Frontend, git_repo(), git()

### Community 229 - "test_vocabulary_admin.py"
Cohesion: 0.32
Nodes (3): clear_vocabulary_cache(), client(), TestRoleGating

### Community 240 - "cards_sharing_a_family"
Cohesion: 0.43
Nodes (6): cards_sharing_a_family(), fam(), test_cards_sharing_a_family_flags_member_next_to_its_virtual_ci(), test_two_members_of_a_virtual_ci_that_is_not_a_card_are_allowed(), test_two_virtual_cis_over_one_shared_component_do_not_share_a_family(), test_unrelated_cards_share_nothing()

### Community 242 - "test_already_closed_issue_needs_no_transition"
Cohesion: 0.40
Nodes (3): test_already_closed_issue_needs_no_transition(), test_required_closure_selects_resolution_and_verifies_result(), request()

### Community 243 - "request_with_references"
Cohesion: 0.50
Nodes (3): request_with_references(), test_request_text_describes_what_the_referenced_item_covers(), test_request_text_is_the_query_when_there_is_no_reference()

## Knowledge Gaps
- **75 isolated node(s):** `rcars`, `rcars`, `RCARS_DATABASE_URL`, `RCARS_DEV_USER`, `RCARS_EMBEDDING_URL` (+70 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1547 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **89 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Database` connect `Database` to `test_retirement_history_route.py`, `test_retirement_history_schema.py`, `_reference_context`, `.upsert_retirement_workflow`, `test_retirement_jira_events.py`, `.create_schema`, `.upsert_babylon_catalog_item`, `test_overlap_assessment.py`, `test_description_analysis.py`, `services/catalog.py`, `handlers.py`, `_jira_event_messages`, `orchestrator.py`, `Any`, `.upsert_infrastructure`, `catalog_identity.py`, `._artifact_connection`, `pipeline.py`, `test_retirement_mark_revived.py`, `extract_base_name`, `settings.py`, `test_osspa_analysis.py`, `run_osspa_sync`, `TestGetNonprodBaseNames`, `test_catalog_osspa_routes.py`, `.get_unknown_terms`, `test_overlap_chat_families.py`, `test_field_source_sync.py`, `_resolve_item_by_name`, `json`, `generate_overlap_candidates`, `cli.py`, `showroom_source.py`, `test_nonprod.py`, `run_retirement_sweep`, `ops.py`, `pytest`, `chat/models.py`, `test_api_infrastructure.py`, `seed_chat_fixtures`, `test_db.py`, `._complete_showroom_donor`, `workload_scanner.py`, `scan_configs`, `_generate_key`?**
  _High betweenness centrality (0.158) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `Database` (e.g. with `One owner` and `lifespan()`) actually correct?**
  _`Database` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `rcars`, `rcars`, `RCARS_DATABASE_URL` to the rest of the system?**
  _75 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `_jira_request` be split into smaller, more focused modules?**
  _Cohesion score 0.10344827586206896 - nodes in this community are weakly interconnected._
- **Why does `Advisor v2 — Content-Type Drivers` connect `Advisor v2 — Content-Type Drivers` to `workers/base.py`, `BrowsePage.tsx`?**
  _High betweenness centrality (0.124) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `Settings` (e.g. with `lifespan()` and `get_current_user()`) actually correct?**
  _`Settings` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `Database` be split into smaller, more focused modules?**
  _Cohesion score 0.02244062244062244 - nodes in this community are weakly interconnected._