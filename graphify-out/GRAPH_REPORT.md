# Graph Report - feat-rhdpcd-2300-hide-from-advisor  (2026-11-30)

## Corpus Check
- 308 files · ~342,534 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .css 5, .example 2)

## Summary
- 4657 nodes · 11795 edges · 241 communities (160 shown, 81 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 1223 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `13b40450`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _jira_request
- Database
- react
- Portfolio Architecture Ingest Design Spec
- common.yml
- devDependencies
- item
- config.py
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
- Request
- test_showroom_source.py
- Any
- seed
- App.tsx
- .upsert_babylon_catalog_item
- test_agv_access.py
- test_catalog_identity.py
- test_content_owner.py
- osspa_sync.py
- Controlled Vocabulary
- load_vocabulary
- ._artifact_connection
- test_test_content_exclusion.py
- compilerOptions
- test_jira_service.py
- time
- extract_catalog_item
- analyzer.py
- middleware/auth.py
- compute_sales_impact
- api.ts
- normalize_analysis
- dev-services.sh
- test_hide_from_advisor.py
- structlog
- Candidate
- test_analysis_identity.py
- fetch_litemaas_models
- test_osspa_analysis.py
- test_osspa_csv.py
- run_osspa_sync
- loader.py
- Retirement System
- event_parser.py
- test_llm_provider_status.py
- test_catalog_osspa_routes.py
- SyncPage.tsx
- with
- test_overlap_chat_families.py
- test_field_source_sync.py
- reporting_sync.py
- TestPromptInjection
- api.ts
- ECA Production Redesign Spec
- commit_for_ref
- json
- analysis.py
- test_drivers.py
- routes/auth.py
- ContentAnalysisPage.tsx
- Path
- cli.py
- Description-Based Analysis for Items With No Showroom — Design
- test_auth_middleware.py
- Content Owner Model for Virtual CIs — Design
- test_nonprod.py
- run_retirement_sweep
- _user_has_db_role
- _make_request
- ops.py
- advisor.py
- build_retirement_description
- mcp_query
- create_app
- datetime
- test_showroom_scan.py
- services/catalog.py
- Showroom analysis isolation
- Scan Pipeline
- pytest
- Infrastructure-Aware Catalog Metadata
- API Authentication Design
- patch
- seed_chat_fixtures
- test_vocabulary_admin.py
- rcars-login.sh
- CLAUDE.md — Project Instructions
- AdocRead
- test_db.py
- RCARS OCP Deployment Playbook
- os
- test_chat_turn_integration.py
- Rec Card Duration and Best Fit Spec
- jira_auth_configured
- workers/base.py
- jira.py
- content_entities Table
- workload_scanner.py
- Deploy Docs GitHub Actions Workflow
- Change Detection
- test_reporting.py
- Overlap Detection Redesign
- search
- test_vocabulary.py
- _expand_query_terms
- RouterOutput
- test_chat_handlers.py
- retirement_cleanup.py
- _reset_token_cache
- _generate_key
- ArchitectureDriver
- vocabulary.yaml
- pre_tasks
- test_retirement_history_schema.py
- QueryState
- cli.py
- _parse_sa_allowlist
- .upsert_retirement_workflow
- test_llm_routing.py
- docker-entrypoint.sh
- RCARS — Agent Instructions
- test_catalog_labels.py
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
- chat_sessions.py
- Infrastructure Catalog
- deploy.yml
- LLM Overlap Assessment Design
- rcars
- rcars
- tasks
- test_retirement_mark_revived.py
- Match Event Prompt Template
- extract_base_name
- run_category
- app.py
- dedup_topics
- Python Requirements Entry Point
- rcars-login.py
- RequestLoggingMiddleware
- build_embedding_text
- generate_vocabulary_yaml
- test_analysis_labels.py
- ignored_terms
- render_vocabulary_block
- test_api_infrastructure.py
- TestGetNonprodBaseNames
- family_members
- content_modes
- .get_unknown_terms
- kubernetes.core.k8s_exec
- collections
- test_auth_routes.py
- solutions
- ansible.builtin.assert
- unittest_mock
- require_performance_view
- Browse Page Redesign Spec
- test_retirement_start_offloop.py
- test_auth_security.py
- analyzer.py
- test_orphan_cleanup.py
- main
- services/__init__.py

## God Nodes (most connected - your core abstractions)
1. `Database` - 331 edges
2. `Settings` - 179 edges
3. `load_vocabulary()` - 66 edges
4. `Candidate` - 50 edges
5. `seed()` - 50 edges
6. `item()` - 50 edges
7. `scan_babylon_item()` - 48 edges
8. `create_app()` - 46 edges
9. `RouterOutput` - 41 edges
10. `run_retirement_sweep()` - 39 edges

## Surprising Connections (you probably didn't know these)
- `Advisor` --references--> `search()`  [INFERRED]
  docs/superpowers/specs/2026-11-04-content-owner-model-design.md → src/api/rcars/services/recommender/vector_search.py
- `Catalog family` --references--> `build_catalog_families()`  [INFERRED]
  docs/architecture/catalog-identity.md → src/api/rcars/services/catalog.py
- `Root cause` --references--> `AnalysisSignature`  [INFERRED]
  docs/superpowers/specs/2026-11-04-content-owner-model-design.md → src/api/rcars/services/showroom_source.py
- `Entry Points` --references--> `run_category()`  [INFERRED]
  docs/superpowers/specs/2026-09-25-advisor-v2-content-type-drivers-design.md → src/api/rcars/services/recommender/pipeline.py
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

## Communities (241 total, 81 thin omitted)

### Community 0 - "_jira_request"
Cohesion: 0.14
Nodes (12): _FakeResponse, _header(), _oauth_settings(), test_oauth_token_fetched_on_first_call_and_cached(), fake_urlopen(), test_oauth_token_refreshed_near_or_past_expiry(), fake_urlopen(), test_oauth_token_request_format() (+4 more)

### Community 1 - "Database"
Cohesion: 0.02
Nodes (4): Database, test_advisor_session(), test_enrichment_tags(), test_advisory_lock_is_not_reentrant_across_sessions()

### Community 2 - "react"
Cohesion: 0.12
Nodes (24): InfraDetailBlock(), InfraDetailBlockProps, catalogUrl(), ItemCardBlock(), ItemCardBlockProps, ItemNeighbor, NoticeBlock(), NoticeBlockProps (+16 more)

### Community 3 - "Portfolio Architecture Ingest Design Spec"
Cohesion: 0.16
Nodes (20): architecture_analysis DB Table, OSSPA Asset Type Vocabulary (PA/VP/SP), Babylon CRD Catalog Pipeline, Browse Catalog Integration for Architecture Items, content_entities Universal Entity Registry Table, nomic-embed-text-v1.5 Embedding Model, Jira RHDPCD-28 Portfolio Architecture Ingest, LLM Architecture Analysis (+12 more)

### Community 4 - "common.yml"
Cohesion: 0.03
Nodes (58): admin_emails, api_cpu_limit, api_cpu_request, api_memory_limit, api_memory_request, api_replicas, app_name, app_port (+50 more)

### Community 5 - "devDependencies"
Cohesion: 0.05
Nodes (52): eslint, @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, globals, @patternfly/react-icons, @patternfly/react-table, react-dom (+44 more)

### Community 6 - "item"
Cohesion: 0.09
Nodes (62): family_exclusion_core(), request_with_references(), assert_invariant(), card_ids(), _clear_own_analysis(), item(), link(), _not_eligible() (+54 more)

### Community 7 - "config.py"
Cohesion: 0.08
Nodes (9): _prefix_overlap(), generate_embedding(), _expand_vocab_aliases(), _find_keyword_ties(), _extract_duration_target(), extract_urls(), _resolve_ci_references(), test_routing_golden() (+1 more)

### Community 8 - "routes/catalog.py"
Cohesion: 0.13
Nodes (25): add_tag(), ContentPathRequest, _curation_target(), DurationRequest, flag_item(), get_analysis(), get_catalog_item(), HideFromAdvisorRequest (+17 more)

### Community 9 - "schemas.py"
Cohesion: 0.06
Nodes (58): field_source_report(), AgvPrResponse, AuthMeResponse, CancelWorkflowResponse, CatalogItemResponse, CatalogItemWorkload, CatalogListResponse, CatalogStatsResponse (+50 more)

### Community 10 - "test_retirement_jira_events.py"
Cohesion: 0.06
Nodes (41): ensure_issue_event_comment(), deliver_pending_events(), _deliver_pending_events(), client(), comments(), event_time(), settings(), test_comment_existing_event_on_later_page_prevents_post() (+33 more)

### Community 11 - ".create_schema"
Cohesion: 0.05
Nodes (35): db(), db(), seed_infrastructure(), db(), db(), db(), db(), db() (+27 more)

### Community 12 - "BrowsePage.tsx"
Cohesion: 0.09
Nodes (40): Summary, getPageNumbers(), Pagination(), PaginationProps, WorkloadMultiSelect(), WorkloadMultiSelectProps, AdvisorHideToggle, advisorHideToggle() (+32 more)

### Community 13 - "test_overlap_assessment.py"
Cohesion: 0.08
Nodes (24): assess_overlap(), _build_assessment_prompt(), _coerce_list(), _fmt_json_field(), _load_analysis_pair(), _validate_assessment(), _make_vector(), _seed_overlap_pair() (+16 more)

### Community 14 - "derive_status"
Cohesion: 0.07
Nodes (3): derive_status(), TestDeriveStatus, TestStepOrder

### Community 15 - "Generalized Content Model Design"
Cohesion: 0.08
Nodes (25): Retirement Analysis Integration Design, Nightly Reporting Sync Pipeline, Reporting Metrics Table, PatternFly 6 Migration Design, Retirement Workflow Actions Design, Jira Ticket Creation for Retirement, Retirement Workflow Five Stages (Reviewed to Retired), Generalized Content Model Design (+17 more)

### Community 16 - "test_showroom_reuse.py"
Cohesion: 0.07
Nodes (28): API, Data Import, Data Source, Field Source Content, Frontend, git_repo(), git(), as_donor() (+20 more)

### Community 17 - "test_description_analysis.py"
Cohesion: 0.10
Nodes (48): AnalysisSourceRequest, set_analysis_source(), add_description_item(), add_item(), analyzed_description_item(), mock_analysis(), persist_result(), refresh_item() (+40 more)

### Community 18 - "services/catalog.py"
Cohesion: 0.12
Nodes (11): CatalogReader, collect(), load(), extract_base_ci_refs(), extract_infrastructure_metadata(), is_agnosticd_v2(), parse_workload_fqcn(), test_refresh_catalog_graph_returns_nodes_and_refresh_catalog_is_unchanged() (+3 more)

### Community 19 - "handlers.py"
Cohesion: 0.13
Nodes (22): get_item_workloads(), get_performance_scores(), _analysis(), _detect_type_hint(), handle_help(), handle_infrastructure(), handle_item_chat(), handle_item_facts() (+14 more)

### Community 20 - "test_catalog_families.py"
Cohesion: 0.15
Nodes (31): build_catalog_families(), _clean(), four_level(), graph(), _item(), members(), node(), _rows() (+23 more)

### Community 21 - "_jira_event_messages"
Cohesion: 0.07
Nodes (15): _jira_event_messages(), test_edit_changes_replacement_ci(), test_edit_changes_replacement_name_only(), test_edit_clears_replacement_ci(), test_edit_moves_target_date(), test_edit_rejected_for_retired_item(), test_edit_rejected_while_cancellation_pending(), test_edit_rejects_name_without_replacement_ci() (+7 more)

### Community 22 - "orchestrator.py"
Cohesion: 0.13
Nodes (15): build_scaffold(), compose_answer(), _strip_formatting(), _help_answer(), process_turn(), _scope_echo(), followup_chips(), test_answer_failure_degrades_to_scaffold() (+7 more)

### Community 23 - "test_osspa_adoc.py"
Cohesion: 0.11
Nodes (23): compute_content_hash(), expand_includes(), _expand(), is_tracked_at_head(), read_detail_adoc(), resolve_repo_path(), strip_passthrough(), _git() (+15 more)

### Community 24 - "react"
Cohesion: 0.08
Nodes (37): react, BlockErrorBoundary, Props, State, CATEGORY_LABELS, ChatEnvelope, ProgressMessage, ProgressStream() (+29 more)

### Community 25 - "Settings"
Cohesion: 0.09
Nodes (23): list_role_assignments(), _parse_csv(), Settings, _get_embedding_client(), _FakeModels, _litemaas_settings(), _patch_litemaas_client(), test_admin_check() (+15 more)

### Community 26 - "Request"
Cohesion: 0.08
Nodes (42): invalidate_role_assignments_cache(), add_role_assignment(), delete_role_assignment(), generate_vocabulary(), get_job(), get_vocabulary_unknowns(), list_jobs(), query_history() (+34 more)

### Community 27 - "test_showroom_source.py"
Cohesion: 0.20
Nodes (23): ComponentLink, content_owner(), node(), resolve(), test_branch_with_two_sources_is_ambiguous(), test_component_reference_honors_explicit_stage(), test_converging_paths_to_one_owner_are_unambiguous(), test_curator_content_path_override_is_not_a_pure_stub() (+15 more)

### Community 28 - "Any"
Cohesion: 0.13
Nodes (11): _row(), test_architecture_analysis_staleness_round_trip(), test_babylon_upsert_writes_status_from_stage(), test_curator_note_and_flag_are_source_aware(), test_ensure_architecture_analysis_row_is_stale(), test_retire_missing_osspa_only_touches_portfolio_arch(), test_retire_missing_osspa_refuses_empty_set_without_override(), test_schema_backfills_status_from_stage() (+3 more)

### Community 29 - "seed"
Cohesion: 0.10
Nodes (43): snapshots(), test_dry_run_performs_no_writes(), test_full_reset_preserves_non_showroom_sandbox_card(), test_reset_preserves_all_curated_historical_and_architecture_data(), test_reset_rejects_non_babylon_or_missing_ids_atomically(), test_reset_rejects_running_or_queued_analysis_jobs(), add_stub(), link() (+35 more)

### Community 30 - "App.tsx"
Cohesion: 0.08
Nodes (37): @patternfly/react-core, react-router-dom, App(), ApiKeyRow, ApiKeysPanel(), expiryLabel(), timeAgo(), API_DOCS_URL (+29 more)

### Community 31 - ".upsert_babylon_catalog_item"
Cohesion: 0.08
Nodes (20): _do(), test_content_path(), test_retire_missing_babylon_ignores_other_sources(), _arch(), test_browse_babylon_only_facet_still_works(), test_browse_default_content_types_exclude_architectures(), test_browse_maps_retirement_to_sibling_stages(), test_browse_mixed_content_types_return_both_sources() (+12 more)

### Community 32 - "test_agv_access.py"
Cohesion: 0.06
Nodes (69): AgVPathAbsent, _branch_name(), close_pr(), _create_branch(), create_notice_pr(), _create_pr(), create_retire_pr(), _delete_directory_tree() (+61 more)

### Community 33 - "test_catalog_identity.py"
Cohesion: 0.08
Nodes (50): Catalog family, Catalog Identity, Deploy smoke check, Hide from Advisor, Invariant, One owner, Rules for new code, Same content (+42 more)

### Community 34 - "test_content_owner.py"
Cohesion: 0.13
Nodes (32): rescan_all(), reconcile_pure_stubs(), scan_candidates(), add_item(), _browse_row(), seed_stub_artifacts(), test_analyze_single_on_a_stub_analyzes_its_owner(), test_browse_difficulty_filter_finds_a_stub_by_its_mirrored_card() (+24 more)

### Community 35 - "osspa_sync.py"
Cohesion: 0.18
Nodes (6): _as_bool(), content_id_for(), derive_osspa_status(), normalize_row(), _split_list(), test_content_id_format()

### Community 36 - "Controlled Vocabulary"
Cohesion: 0.23
Nodes (10): Controlled Vocabulary, Difficulty Levels Taxonomy, Platforms Taxonomy, Products Taxonomy, Solutions Taxonomy, Verticals Taxonomy, Learning Objectives Extraction (Stated + Inferred), Module-Level Analysis Output (+2 more)

### Community 37 - "load_vocabulary"
Cohesion: 0.13
Nodes (6): get_vocabulary(), load_vocabulary(), _noise_variants(), snap_term(), TestLoadPackagedDefault, TestMatchLadder

### Community 39 - "test_test_content_exclusion.py"
Cohesion: 0.11
Nodes (17): is_content_excluded(), resolve_showroom_source(), unresolved(), walk(), legacy_test_item(), node(), test_already_queued_or_forced_test_scan_is_excluded_without_artifact_changes(), test_existing_test_vectors_never_enter_content_retrieval() (+9 more)

### Community 40 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+10 more)

### Community 41 - "test_jira_service.py"
Cohesion: 0.18
Nodes (19): create_retirement_ticket(), _create_body(), _fake_jira(), fake(), _make_metrics(), _make_workflow(), _settings(), test_basic_description() (+11 more)

### Community 42 - "time"
Cohesion: 0.10
Nodes (10): What Moves Into Drivers, _run_low(), call_llm(), _build_deterministic_assessment(), _call_rationale_single(), _call_synthesis(), _format_single_candidate(), generate_content_gaps() (+2 more)

### Community 43 - "extract_catalog_item"
Cohesion: 0.16
Nodes (11): Anti-goals, Constraints, Decisions, Goals, Left to the builder, Non-goals, Platform and Technical Decision Point filters — design, Rollout (+3 more)

### Community 44 - "analyzer.py"
Cohesion: 0.11
Nodes (24): check_showroom_stale(), clone_showroom(), filter_boilerplate_files(), get_repo_head(), parse_analysis_response(), _parse_nav_includes(), read_showroom_content(), test_content_path_antora_start_path_resolves_pages_and_nav() (+16 more)

### Community 45 - "middleware/auth.py"
Cohesion: 0.27
Nodes (9): Key Patterns, _check_api_key_role_ceiling(), _get_cached_role_assignments(), _log_auth_decision(), require_admin(), require_auth(), require_curator(), _validate_api_key_cached() (+1 more)

### Community 46 - "compute_sales_impact"
Cohesion: 0.13
Nodes (5): compute_performance_score(), compute_performance_score_breakdown(), _compute_performance_score_with_breakdown(), compute_sales_impact(), TestComputePerformanceScore

### Community 47 - "api.ts"
Cohesion: 0.09
Nodes (55): vitest, CollapsibleFilterGroup(), CollapsibleFilterGroupProps, render(), LabelFilterGroup(), LabelFilterGroupProps, fmtTargetDate(), isInProgress() (+47 more)

### Community 48 - "normalize_analysis"
Cohesion: 0.12
Nodes (4): normalize_analysis(), _record_unknowns(), TestIgnoredTermsSuppression, TestNormalizeAnalysis

### Community 49 - "dev-services.sh"
Cohesion: 0.20
Nodes (17): db_pull(), frontend_only(), init_db(), RCARS_DATABASE_URL, RCARS_DEV_USER, RCARS_EMBEDDING_URL, RCARS_REDIS_URL, dev-services.sh script (+9 more)

### Community 50 - "test_hide_from_advisor.py"
Cohesion: 0.12
Nodes (28): _resolve_item_by_name(), eligible(), embed(), item(), item_with_analysis(), link(), log_rows(), run_search() (+20 more)

### Community 51 - "structlog"
Cohesion: 0.12
Nodes (16): lifespan(), _add_component(), get_logger(), _reorder_keys(), setup_logging(), test_logger_outputs_json(), test_logger_with_job_id(), _clean() (+8 more)

### Community 52 - "Candidate"
Cohesion: 0.11
Nodes (10): HandsOnDriver, Candidate, _make_hands_on_candidate(), test_candidate_universal_fields(), test_candidate_with_type_data(), test_hands_on_display_config(), test_hands_on_format_for_rationale(), test_hands_on_serialize_streaming() (+2 more)

### Community 53 - "test_analysis_identity.py"
Cohesion: 0.05
Nodes (32): Constraints, canonical_content(), compute_content_hash(), donor_matches_commit(), donor_matches_content(), _donor_signature(), pre_clone_key(), _signature() (+24 more)

### Community 54 - "fetch_litemaas_models"
Cohesion: 0.21
Nodes (7): llm_provider_status(), workload_scan(), fetch_litemaas_models(), recommend_startup(), scan_startup(), _startup(), settings()

### Community 55 - "test_osspa_analysis.py"
Cohesion: 0.16
Nodes (11): analyze_architecture_item(), build_architecture_embedding_text(), build_architecture_prompt(), stub_llm(), test_analyze_flags_review_when_the_adoc_was_truncated(), test_analyze_leaves_item_stale_when_the_embedding_write_fails(), test_analyze_normalizes_vocabulary_and_queues_unknown_terms(), test_analyze_uses_the_dedicated_model_when_configured() (+3 more)

### Community 56 - "test_osspa_csv.py"
Cohesion: 0.18
Nodes (19): asset_type_tokens(), fetch_palist_csv(), OsspaSyncError, parse_palist_csv(), scope_rows(), _csv_row(), test_asset_type_tokens_splits_and_uppercases(), test_derive_osspa_status() (+11 more)

### Community 57 - "run_osspa_sync"
Cohesion: 0.33
Nodes (16): run_osspa_sync(), _csv(), _stub_csv(), test_clone_failure_aborts_before_any_db_write(), test_empty_active_set_aborts_without_retiring(), test_empty_active_set_with_confirmation_retires_everything(), test_force_reanalyzes_unchanged_items(), test_missing_detail_page_marks_stale_and_skips() (+8 more)

### Community 58 - "loader.py"
Cohesion: 0.12
Nodes (12): _entries_to_dicts(), _as_tuple(), _build_lookups(), _parse_entries(), _validate(), squash_key(), VocabEntry, Vocabulary (+4 more)

### Community 59 - "Retirement System"
Cohesion: 0.08
Nodes (26): AgV Access Layer, Architecture, Authentication and Scope, Automatic Removal Eligibility, Cancellation and Recovery, Catalog Soft-Delete, Checking Merges, Code Organization (+18 more)

### Community 60 - "event_parser.py"
Cohesion: 0.15
Nodes (7): _extract_links(), fetch_event_content(), _fetch_html(), _find_content_pages(), parse_event_url(), _strip_html(), _validate_url()

### Community 61 - "test_llm_provider_status.py"
Cohesion: 0.28
Nodes (4): _make_client(), no_litemaas_fetch(), test_lists_model_for_every_llm_use(), test_litemaas_active_with_models()

### Community 62 - "test_catalog_osspa_routes.py"
Cohesion: 0.15
Nodes (8): client(), _second_architecture(), settings(), test_curator_actions_work_on_a_pa_identifier(), test_detail_route_reports_sibling_stage_retirement(), test_facets_include_solutions_verticals_and_audience(), test_solutions_filter_narrows_to_matching_architectures(), test_verticals_filter_narrows_to_matching_architectures()

### Community 63 - "SyncPage.tsx"
Cohesion: 0.33
Nodes (10): LogWindow(), LogWindowProps, ActionState, AdminAction(), RescanAllSection(), ScanMonitor(), ScheduledMaintenance(), ScheduleInfo (+2 more)

### Community 64 - "with"
Cohesion: 0.07
Nodes (31): runs-on, steps, environment, needs, runs-on, steps, name, url (+23 more)

### Community 65 - "test_overlap_chat_families.py"
Cohesion: 0.10
Nodes (40): generate_overlap_candidates(), lift_to_covering(), pattern_check(), resolve_item(), test_pattern_check_url_and_lb(), add(), _family_with_pairs_on_the_member(), link() (+32 more)

### Community 66 - "test_field_source_sync.py"
Cohesion: 0.15
Nodes (11): _build_field_source_sql(), run_field_source_sync(), FakeSettings, _mock_mcp_query(), _row(), test_field_source_sync_captures_user_email(), test_field_source_sync_ignores_agd_v2_items(), tracking_mock() (+3 more)

### Community 67 - "reporting_sync.py"
Cohesion: 0.10
Nodes (14): _extract_json(), _build_closed_sql(), _build_cost_sql(), _build_provisions_quarter_sql(), _build_provisions_sql(), _build_touched_sql(), _build_unique_users_window_sql(), _build_windowed_metrics() (+6 more)

### Community 68 - "TestPromptInjection"
Cohesion: 0.17
Nodes (4): build_analysis_prompt(), truncate_content(), test_prompt_carries_only_content_and_entity_content_type(), TestPromptInjection

### Community 70 - "api.ts"
Cohesion: 0.07
Nodes (29): findButton(), findLink(), hasText(), hooks, FieldSourcePage(), formatDate(), repoDisplayName(), SortField (+21 more)

### Community 71 - "ECA Production Redesign Spec"
Cohesion: 0.15
Nodes (10): ECA Production Redesign Spec, RCARS Web UI Design Spec, OpenShift Deployment Spec, Catalog Refresh Feedback Spec, Async Advisor Query Spec, Recommender Three-Phase Pipeline Spec, Token Usage Tracking Spec, Advisor List Persistence and Feedback Spec (+2 more)

### Community 72 - "commit_for_ref"
Cohesion: 0.18
Nodes (6): commit_for_ref(), _is_github_throttle(), ls_remote_refs(), resolve(), _resolve_ref_from_lookup(), _run_git_with_retry()

### Community 73 - "json"
Cohesion: 0.19
Nodes (12): build_product_entry(), _fetch(), fetch_all_products(), fetch_product_detail(), _find_current_match(), load_current_vocabulary(), main(), log() (+4 more)

### Community 74 - "analysis.py"
Cohesion: 0.13
Nodes (26): approve_item(), ApproveRequest, _base_name_to_content_id(), cancel_workflow(), check_pr_statuses(), edit_retirement(), EditRetirementRequest, ignore_item() (+18 more)

### Community 75 - "test_drivers.py"
Cohesion: 0.09
Nodes (15): ContentTypeDriver, get_driver(), get_drivers_for_types(), _init_drivers(), _register(), format_triage_candidates(), run_recommendation(), test_format_triage_candidates_architecture() (+7 more)

### Community 76 - "routes/auth.py"
Cohesion: 0.20
Nodes (14): invalidate_api_key_cache(), create_api_key(), exchange_token(), _generate_api_key(), list_api_keys(), revoke_api_key(), revoke_own_token(), _user_max_role() (+6 more)

### Community 77 - "ContentAnalysisPage.tsx"
Cohesion: 0.20
Nodes (14): AssessmentSection(), ComparisonDrawer(), ContentOverlapPage(), DrawerPair, extractSummary(), ItemSummary, NeighborItem, OverlapAssessment (+6 more)

### Community 78 - "Path"
Cohesion: 0.39
Nodes (4): clone_examples_repo(), file_commit_sha(), get_head_sha(), _run_git()

### Community 79 - "cli.py"
Cohesion: 0.07
Nodes (30): command, check_card_families(), cli(), flag(), get_db(), infra_stats(), init_db(), note() (+22 more)

### Community 80 - "Description-Based Analysis for Items With No Showroom — Design"
Cohesion: 0.10
Nodes (16): 1. Storage, 2. Source resolution, 5. API, 6. Frontend, 7. Coverage math, Anti-goals, Approaches considered, Decisions (Nate, 2026-11-19) (+8 more)

### Community 81 - "test_auth_middleware.py"
Cohesion: 0.18
Nodes (6): _fetch_group_members(), _user_in_groups(), _mock_async_client_get(), _mock_group_response(), TestApiKeyRoleCeiling, TestGroupLookup

### Community 82 - "Content Owner Model for Virtual CIs — Design"
Cohesion: 0.14
Nodes (13): Advisor, Browse, Content Owner Model for Virtual CIs — Design, Curator edits, Model, Overlap, Problem, Pure stub (+5 more)

### Community 83 - "test_nonprod.py"
Cohesion: 0.06
Nodes (14): _nonprod_retirement_metrics(), _retirement_metrics(), _sort_empty_last(), _build_nonprod_provisions_sql(), TestListNonprodItems, TestNonprodIgnore, TestNonprodProvisionsSql, TestNonprodRouteExists (+6 more)

### Community 84 - "run_retirement_sweep"
Cohesion: 0.07
Nodes (45): run_retirement_sweep(), run_retirement_sweep_job(), _sweep_context(), test_cancel_audit_reports_jira_outcome(), test_cancel_cannot_delete_tracking_during_manual_pr_creation(), test_cancel_does_not_recreate_workflow_reconciled_during_jira_cleanup(), test_cancel_preserves_tracking_on_github_failure(), close() (+37 more)

### Community 86 - "_make_request"
Cohesion: 0.21
Nodes (5): get_current_user(), _make_request(), TestApiKeyAuth, TestGetCurrentUser, TestProxySecretEnforcement

### Community 87 - "ops.py"
Cohesion: 0.05
Nodes (32): prune_stale_candidates(), batch_assess_overlaps(), log_scan_reuse_summary(), publish_progress(), with_job_context(), WorkerContext, run_chat_turn(), on_progress() (+24 more)

### Community 88 - "advisor.py"
Cohesion: 0.12
Nodes (14): ChatRequest, get_query_result(), get_session(), list_sessions(), QueryRequest, select_recommendation(), SelectRequest, stream_query() (+6 more)

### Community 89 - "build_retirement_description"
Cohesion: 0.08
Nodes (20): AgV access layer (Python module), Credential strategy, Current RCARS Workflow Steps, Dev Testing Requirements, Documentation Updates Required, New API endpoints, New DB fields (retirement_workflow table), Open Questions / Risks (+12 more)

### Community 90 - "mcp_query"
Cohesion: 0.15
Nodes (6): mcp_query(), _nonprod_metrics(), _sync_nonprod_usage(), TestMcpQueryOrdering, TestSyncNonprodUsage, TestMcpPagination

### Community 91 - "create_app"
Cohesion: 0.10
Nodes (10): create_app(), client(), test_auth_me_unauthenticated(), client(), non_admin_client(), curator_client(), user_client(), client() (+2 more)

### Community 92 - "datetime"
Cohesion: 0.12
Nodes (9): client(), test_field_source_endpoint(), test_field_source_filter(), test_field_source_filter_shared_and_cloud(), test_field_source_route_registered(), test_delete_field_source(), test_empty_upsert(), test_upsert_and_query_field_source() (+1 more)

### Community 93 - "test_showroom_scan.py"
Cohesion: 0.08
Nodes (54): start_scan(), InvalidShowroomRef, ls_remote_sha(), order_for_reuse(), resolve_commits(), showroom_reuse_key(), item_reuse_key(), scan_babylon_item() (+46 more)

### Community 94 - "services/catalog.py"
Cohesion: 0.12
Nodes (11): _apply_component_inheritance(), CatalogFamilies, _collect_bases(), component_item_to_ci_name(), _content_fields(), extract_showroom_url(), _resolve_template_var(), _source_node() (+3 more)

### Community 95 - "Showroom analysis isolation"
Cohesion: 0.17
Nodes (11): Acceptance, Content source resolution, Engineering choices to review with the plan, Incremental maintenance: unchanged means no work, Intent and approval, Rebuild and preservation, Recommendation behavior, Required boundaries (+3 more)

### Community 96 - "Scan Pipeline"
Cohesion: 0.33
Nodes (5): Dry run, review, then execute, Maintenance prerequisites, Rebuild and verify, Rebuild Babylon Showroom analysis, What changes

### Community 97 - "pytest"
Cohesion: 0.16
Nodes (16): Chip, Clarify, Envelope, HelpArgs, InfrastructureArgs, ItemChatArgs, ItemFactsArgs, OverlapArgs (+8 more)

### Community 99 - "API Authentication Design"
Cohesion: 0.38
Nodes (5): API Authentication Design, API Key Authentication (X-API-Key Header), Role Assignments Design, Role Assignments Table (DB-Backed Role Elevation), External API Tools Documentation

### Community 100 - "patch"
Cohesion: 0.36
Nodes (4): _validate_sa_token(), _mock_async_client(), _mock_token_review_response(), TestValidateSaToken

### Community 101 - "seed_chat_fixtures"
Cohesion: 0.15
Nodes (16): build_evidence_pack(), fake_embedding(), seed_chat_fixtures(), _settings(), test_depth_low_stops_before_triage(), test_scope_filter_restricts_pool(), test_empty_anchor_empty_pack(), test_pack_bounded_and_sorted() (+8 more)

### Community 102 - "test_vocabulary_admin.py"
Cohesion: 0.14
Nodes (4): clear_vocabulary_cache(), client(), TestRoleGating, TestVocabularyEndpoints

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
Cohesion: 0.07
Nodes (22): _do(), retirement_label(), db_with_perf_data(), _seed_items(), test_filtered_catalog_agd_config(), test_filtered_catalog_cloud_provider(), test_filtered_catalog_content_filter_failures(), test_filtered_catalog_content_filter_stale() (+14 more)

### Community 107 - "RCARS OCP Deployment Playbook"
Cohesion: 0.18
Nodes (12): RCARS OCP Deployment Playbook, Ansible kubernetes.core Collection Requirement, Apply Infra Manifests Task, Apply App Manifests Task, Build API Task, Build Frontend Task, Management RBAC Bootstrap Task, Namespace Creation Task (+4 more)

### Community 108 - "os"
Cohesion: 0.10
Nodes (11): get_overlap_items(), get_overlap_stats(), seed_items(), test_generates_candidates_above_threshold(), test_get_overlap_items_groups_by_item(), test_get_overlap_stats(), test_idempotent_upsert(), test_overlap_candidates_exclude_non_babylon_sources() (+3 more)

### Community 109 - "test_chat_turn_integration.py"
Cohesion: 0.17
Nodes (16): _call_litemaas_inner(), LLMResult, route(), _fake(), llm_call(), test_call_error_falls_back(), test_hallucinated_intent_falls_back_to_recommend(), test_malformed_then_valid_retries_once() (+8 more)

### Community 111 - "jira_auth_configured"
Cohesion: 0.22
Nodes (5): jira_auth_configured(), test_jira_auth_configured_requires_all_oauth_fields(), test_request_with_no_jira_config_raises(), test_request_without_full_oauth_config_raises(), unexpected()

### Community 112 - "workers/base.py"
Cohesion: 0.06
Nodes (35): 1. Content-Type Drivers, 3. Candidate Model, 4. SSE Streaming, 5. Frontend Card Rendering, 6. Unified Serialization, Adding a New Content Type, Advisor v2 — Content-Type Drivers, Approach Decision (+27 more)

### Community 113 - "jira.py"
Cohesion: 0.13
Nodes (10): _close_issue(), close_issue_done(), _fetch_oauth_token(), _get_access_token(), get_issue_status(), _issue_is_closed(), _jira_request(), _move_to_in_progress() (+2 more)

### Community 114 - "content_entities Table"
Cohesion: 0.25
Nodes (7): babylon_items Table, content_entities Table, performance_channels Table, performance_scores Table, retirement_workflow Table, showroom_analysis Table, Retirement Workflow

### Community 115 - "workload_scanner.py"
Cohesion: 0.08
Nodes (16): build_infrastructure_embedding_text(), regenerate_embeddings(), analyze_config(), analyze_role(), discover_roles(), _follow_task_includes(), _normalize_products(), read_config_code() (+8 more)

### Community 118 - "test_reporting.py"
Cohesion: 0.18
Nodes (4): _extrapolate_count(), _window_start(), TestExtrapolateCount, TestWindowStart

### Community 120 - "search"
Cohesion: 0.10
Nodes (10): _collapse_families(), _embedding_owner_id(), _is_excluded(), _neighbor_rows(), _owner_scope_ids(), _reference_context(), search(), _strip_embedding_filler() (+2 more)

### Community 121 - "test_vocabulary.py"
Cohesion: 0.15
Nodes (5): clear_vocabulary_cache(), TestPathOverride, TestSquashKey, TestValidation, write_vocab()

### Community 122 - "_expand_query_terms"
Cohesion: 0.09
Nodes (7): _build_expansion_map(), _expand_query_terms(), clear_vocabulary_cache(), TestExpansionReadsVocabulary, TestMigrationCoverage, TestOldFileGone, TestSearchTerms

### Community 123 - "RouterOutput"
Cohesion: 0.27
Nodes (16): RouterOutput, Scope, _parse_catalog_url(), resolve_and_verify(), _result_turns(), _turn_chips(), test_lb_ref_resolves(), test_low_confidence_clarifies() (+8 more)

### Community 124 - "test_chat_handlers.py"
Cohesion: 0.19
Nodes (13): build_router_prompt(), _noop(), _res(), _settings(), test_infrastructure_handler_no_match_returns_notice(), test_infrastructure_handler_uses_embedding_search(), test_item_facts_handler(), test_overlap_handler() (+5 more)

### Community 125 - "retirement_cleanup.py"
Cohesion: 0.10
Nodes (21): _base_name(), cancel_retirement(), CleanupBusy, CleanupError, _close_jira(), _close_open_pr(), complete_retirement(), _ensure_cancellable() (+13 more)

### Community 127 - "_generate_key"
Cohesion: 0.16
Nodes (6): _generate_key(), TestCreateApiKey, TestGetApiKeyByHash, TestListApiKeys, TestRevokeApiKey, TestTouchApiKey

### Community 128 - "ArchitectureDriver"
Cohesion: 0.20
Nodes (8): ArchitectureDriver, _primary_asset_type(), _make_arch_candidate(), test_arch_format_for_rationale(), test_arch_post_triage_is_passthrough(), test_arch_serialize_no_performance(), test_arch_serialize_with_performance_no_crash(), test_arch_triage_guidance()

### Community 129 - "vocabulary.yaml"
Cohesion: 0.14
Nodes (13): difficulty, aliases, name, platforms, aliases, name, products, aliases (+5 more)

### Community 130 - "pre_tasks"
Cohesion: 0.15
Nodes (13): msg, babylon_kubeconfig_content, path, kubeconfig, pre_tasks, ansible.builtin.fail, ansible.builtin.set_fact, ansible.builtin.stat (+5 more)

### Community 131 - "test_retirement_history_schema.py"
Cohesion: 0.19
Nodes (11): _columns(), _index_keys(), _indexes(), _primary_key(), _require_test_database(), _rows(), _scratch_schema_dsn(), test_current_row_index_keeps_history_rows_out_of_the_upsert() (+3 more)

### Community 132 - "QueryState"
Cohesion: 0.12
Nodes (12): QueryState, test_query_state_no_grouped_results(), test_rationale_and_synthesis_receive_the_reference_summary(), _run_catalog_second_pass(), test_candidate_tier_defaults(), test_imports(), test_multi_base_published_ci(), test_published_ci_name_not_set_by_non_published() (+4 more)

### Community 133 - "cli.py"
Cohesion: 0.13
Nodes (9): concurrency, cancel-in-progress, group, infra_group(), osspa_group(), reporting_db_group(), retirement_group(), vocab_group() (+1 more)

### Community 135 - ".upsert_retirement_workflow"
Cohesion: 0.09
Nodes (24): build_jira_event(), event_timestamp(), observe_pr_events(), _current_id(), _insert_history_row(), _other_babylon_ids(), _seed_family(), _seed_item() (+16 more)

### Community 136 - "test_llm_routing.py"
Cohesion: 0.21
Nodes (10): _call_litemaas(), FakeCompletions, reset_temperature_cache(), _settings(), test_logs_model_and_usage_on_success(), test_logs_model_on_failure(), test_reraises_unrelated_errors(), test_retries_without_temperature_when_model_rejects_it() (+2 more)

### Community 138 - "RCARS — Agent Instructions"
Cohesion: 0.17
Nodes (11): Architecture, Backlog and Docs, Build and Deploy, CLI, Database, Git Workflow, graphify, RCARS — Agent Instructions (+3 more)

### Community 139 - "test_catalog_labels.py"
Cohesion: 0.05
Nodes (21): _seed_label_count_items(), test_extract_keys_are_case_sensitive(), test_extract_missing_labels_are_none(), test_extract_reads_platform_and_tdps(), test_facets_platforms_and_tdps(), test_filter_groups_and(), test_filter_platform_none_excludes_architectures(), test_filter_platform_none_or_value() (+13 more)

### Community 143 - "retirement-system.md"
Cohesion: 0.19
Nodes (18): Token Usage Tracking (5 Operation Types), CLI Admin Guide, Worker Management, Token Usage Tracking Guide, Advisor Chat System, API Reference, Content Overlap Detection, Cosine Similarity for Overlap (+10 more)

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
Cohesion: 0.23
Nodes (5): clean_infra(), test_get_infrastructure_with_item_counts(), test_list_infrastructure_with_type_filter(), test_upsert_infrastructure_insert(), test_upsert_infrastructure_update()

### Community 160 - "Python Dependency Manifest (requirements.lock)"
Cohesion: 0.22
Nodes (9): Anthropic SDK Dependency (v0.120.0), arq Dependency (v0.28.0), Python Dependency Manifest (requirements.lock), FastAPI Dependency (v0.140.7), OpenAI SDK Dependency (v2.49.0), psycopg Dependency (v3.3.4), Pydantic Dependency (v2.13.4), Redis Client Dependency (v5.3.1) (+1 more)

### Community 161 - "chat_sessions.py"
Cohesion: 0.17
Nodes (9): get_session_context(), log_chat_turn(), next_turn_index(), session_owner_ok(), test_chat_append_checks_ownership(), _log(), test_context_builder_shape_and_window(), test_ownership() (+1 more)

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

### Community 173 - "run_category"
Cohesion: 0.17
Nodes (10): 2. Orchestrator and Pipeline, What Gets Deleted, registered_content_types(), run_category(), emit(), serialize_candidates(), run_query(), _run_one() (+2 more)

### Community 174 - "app.py"
Cohesion: 0.13
Nodes (3): _get_user_key(), health(), readiness()

### Community 178 - "rcars-login.py"
Cohesion: 0.23
Nodes (7): cmd_logout(), _load_credentials(), main(), cmd_login(), cmd_status(), cmd_token(), _save_credentials()

### Community 182 - "generate_vocabulary_yaml"
Cohesion: 0.18
Nodes (4): generate_vocabulary_yaml(), _header_comment(), _resolve_path(), TestGenerator

### Community 183 - "test_analysis_labels.py"
Cohesion: 0.15
Nodes (5): client(), test_nonprod_rows_have_labels(), test_performance_rows_have_labels(), test_retirement_rows_have_labels(), test_rows_without_labels_get_empty_lists()

### Community 184 - "ignored_terms"
Cohesion: 0.33
Nodes (6): ignored_terms, difficulty, platforms, products, solutions, verticals

### Community 189 - "family_members"
Cohesion: 0.43
Nodes (5): declares_or_overrides_content(), family_members(), _keep(), walk(), FamilyMember

### Community 190 - "content_modes"
Cohesion: 0.40
Nodes (5): content_modes, architecture, demo, lab, sandbox

### Community 191 - ".get_unknown_terms"
Cohesion: 0.12
Nodes (5): TestGetUnknownTerms, TestRecordUnknownTerm, TestResolveUnknownTerm, TestReviewBadgeUntouched, TestUnknownTermsSchema

### Community 192 - "kubernetes.core.k8s_exec"
Cohesion: 0.50
Nodes (4): kubernetes.core.k8s_exec, kubeconfig, namespace, pod

### Community 193 - "collections"
Cohesion: 0.50
Nodes (3): collections, name, version

### Community 194 - "test_auth_routes.py"
Cohesion: 0.15
Nodes (4): client(), TestCreateApiKey, TestListApiKeys, TestRevokeApiKey

### Community 195 - "solutions"
Cohesion: 0.50
Nodes (4): solutions, aliases, is_tdp, name

### Community 196 - "ansible.builtin.assert"
Cohesion: 0.67
Nodes (3): fail_msg, that, ansible.builtin.assert

### Community 213 - "test_retirement_start_offloop.py"
Cohesion: 0.12
Nodes (3): client(), TestTokenExchange, test_start_retirement_creates_ticket_off_event_loop()

### Community 214 - "test_auth_security.py"
Cohesion: 0.11
Nodes (7): app_no_auth(), client(), TestExpiredApiKey, TestRevokedApiKey, TestRoleCeiling, TestSpoofedProxyHeaders, TestUnauthenticatedAccess

### Community 218 - "analyzer.py"
Cohesion: 0.08
Nodes (33): Rescan after a prompt change, 3. Scan pipeline branch, 4. Candidate selection and stale check, compute_analysis_config(), compute_description_analysis_config(), fingerprint(), analysis_from_row(), analyze_description() (+25 more)

### Community 222 - "test_orphan_cleanup.py"
Cohesion: 0.44
Nodes (7): _reconcile_queued_orphans(), _mock_db(), test_job_present_in_redis_is_not_failed(), test_no_queued_jobs_skips_redis(), test_orphan_not_in_redis_is_failed(), test_orphaned_recommend_job_is_failed(), test_recommend_job_checked_against_recommend_queue()

### Community 223 - "main"
Cohesion: 0.32
Nodes (3): main(), test_execute_requires_scans_paused_confirmation(), test_script_rejects_selection_with_no_showroom_items()

### Community 242 - "services/__init__.py"
Cohesion: 0.19
Nodes (6): close_issue_wont_do(), test_already_closed_issue_needs_no_transition(), test_closure_requires_a_terminal_result(), test_required_closure_selects_resolution_and_verifies_result(), request(), test_jira_close_reports_whether_it_transitioned()

## Knowledge Gaps
- **75 isolated node(s):** `rcars`, `rcars`, `RCARS_DATABASE_URL`, `RCARS_DEV_USER`, `RCARS_EMBEDDING_URL` (+70 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1547 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **81 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Database` connect `Database` to `test_retirement_history_schema.py`, `config.py`, `.upsert_retirement_workflow`, `test_retirement_jira_events.py`, `.create_schema`, `test_catalog_labels.py`, `test_overlap_assessment.py`, `services/catalog.py`, `handlers.py`, `_jira_event_messages`, `orchestrator.py`, `test_showroom_source.py`, `Any`, `.upsert_infrastructure`, `.upsert_babylon_catalog_item`, `test_catalog_identity.py`, `chat_sessions.py`, `._artifact_connection`, `time`, `test_retirement_mark_revived.py`, `extract_base_name`, `run_category`, `test_hide_from_advisor.py`, `structlog`, `test_analysis_identity.py`, `fetch_litemaas_models`, `test_osspa_analysis.py`, `test_analysis_labels.py`, `run_osspa_sync`, `test_api_infrastructure.py`, `TestGetNonprodBaseNames`, `test_catalog_osspa_routes.py`, `.get_unknown_terms`, `test_overlap_chat_families.py`, `test_field_source_sync.py`, `cli.py`, `Description-Based Analysis for Items With No Showroom — Design`, `test_nonprod.py`, `run_retirement_sweep`, `test_retirement_start_offloop.py`, `ops.py`, `analyzer.py`, `datetime`, `main`, `seed_chat_fixtures`, `test_db.py`, `os`, `test_chat_turn_integration.py`, `workload_scanner.py`, `search`, `RouterOutput`, `retirement_cleanup.py`, `_generate_key`?**
  _High betweenness centrality (0.147) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `Database` (e.g. with `One owner` and `lifespan()`) actually correct?**
  _`Database` has 29 INFERRED edges - model-reasoned connections that need verification._
- **What connects `rcars`, `rcars`, `RCARS_DATABASE_URL` to the rest of the system?**
  _75 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `_jira_request` be split into smaller, more focused modules?**
  _Cohesion score 0.13852813852813853 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `Settings` to `config.py`, `routes/catalog.py`, `schemas.py`, `test_llm_routing.py`, `test_retirement_jira_events.py`, `test_overlap_assessment.py`, `test_description_analysis.py`, `handlers.py`, `_jira_event_messages`, `orchestrator.py`, `Request`, `seed`, `test_test_content_exclusion.py`, `time`, `middleware/auth.py`, `app.py`, `run_category`, `test_hide_from_advisor.py`, `structlog`, `test_analysis_identity.py`, `fetch_litemaas_models`, `test_analysis_labels.py`, `test_osspa_analysis.py`, `run_osspa_sync`, `test_api_infrastructure.py`, `test_llm_provider_status.py`, `test_catalog_osspa_routes.py`, `test_auth_routes.py`, `analysis.py`, `require_performance_view`, `routes/auth.py`, `cli.py`, `run_retirement_sweep`, `test_retirement_start_offloop.py`, `_make_request`, `ops.py`, `advisor.py`, `test_auth_security.py`, `analyzer.py`, `create_app`, `datetime`, `test_showroom_scan.py`, `main`, `seed_chat_fixtures`, `test_vocabulary_admin.py`, `AdocRead`, `test_chat_turn_integration.py`, `RouterOutput`, `test_chat_handlers.py`, `retirement_cleanup.py`?**
  _High betweenness centrality (0.132) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Settings` (e.g. with `lifespan()` and `get_current_user()`) actually correct?**
  _`Settings` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `Database` be split into smaller, more focused modules?**
  _Cohesion score 0.022121993127147768 - nodes in this community are weakly interconnected._