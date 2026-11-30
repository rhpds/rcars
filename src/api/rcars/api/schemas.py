"""Pydantic response schemas for OpenAPI documentation.

These models describe API response shapes so FastAPI can generate
accurate Swagger/ReDoc documentation and validate responses at runtime.
"""

from __future__ import annotations

from datetime import datetime

from typing import Literal

from pydantic import BaseModel, Field


# ── Common ──────────────────────────────────────────────────────────

class StatusResponse(BaseModel):
    status: str = Field(examples=["ok"])


class JobResponse(BaseModel):
    job_id: str = Field(description="Async job identifier for tracking progress")


class ErrorDetail(BaseModel):
    detail: str


# ── Health ──────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])


class HealthChecks(BaseModel):
    database: bool
    redis: bool


class ReadinessResponse(BaseModel):
    status: str = Field(examples=["ok", "degraded"])
    checks: HealthChecks = Field(description="Per-dependency status (database, redis)")


# ── Auth ────────────────────────────────────────────────────────────

class AuthMeResponse(BaseModel):
    email: str = Field(description="Authenticated user's email address")
    roles: list[str] = Field(description="Granted roles: user, curator, admin")
    performance_public: bool = True


class TokenExchangeRequest(BaseModel):
    access_token: str = Field(description="OAuth access token from the implicit grant flow")


class TokenExchangeResponse(BaseModel):
    api_key: str = Field(description="24h API key — shown once")
    expires_at: str
    user: str = Field(description="Authenticated user's email")


# ── Advisor ─────────────────────────────────────────────────────────

class QuerySubmitResponse(BaseModel):
    job_id: str = Field(description="Job ID; poll via /advisor/query/{job_id}/result or stream via /advisor/query/{job_id}/stream")


# ── Recommendations ───────────────────────────────────────────────

class RecommendationCandidate(BaseModel):
    content_id: str = Field(description="Unique content identifier (e.g. 'babylon:my_demo.prod')")
    ci_name: str | None = Field(default=None, description="Catalog item name (Babylon items only)")
    display_name: str = Field(description="Human-readable display name")
    tier: str = Field(description="Relevance tier: white (unranked), yellow (relevant), green (top pick)")
    relevance_score: int | None = Field(default=None, description="Triage relevance score 0-100 (medium effort only)")
    vector_similarity_pct: int = Field(description="Vector similarity percentage 0-100")
    stage: str = Field(description="Lifecycle stage: prod, event, dev")
    catalog_namespace: str = ""
    duration_min: int | None = Field(default=None, description="Estimated duration in minutes")
    duration_source: str = Field(default="ai", description="'curated' or 'ai'")
    learning_objectives: list[str] = []
    provisions_quarter: int | None = Field(default=None, description="Provisions in the last quarter")
    avg_cost_per_provision: float | None = Field(default=None, description="Average cost per provision (USD)")
    sales_impact: str | None = Field(default=None, description="Sales impact tier: high, medium, low, none")

    model_config = {"extra": "ignore"}


class RecommendationMetadata(BaseModel):
    effort: str = Field(description="Effort level used: low or medium")
    elapsed_s: float = Field(description="Wall-clock time in seconds")
    total_candidates: int = Field(description="Total candidates before limit applied")
    returned: int = Field(description="Number of candidates returned")


class RecommendationLowResponse(BaseModel):
    candidates: list[RecommendationCandidate] = Field(description="Matched content items sorted by vector similarity")
    overall_assessment: str | None = Field(default=None, description="Always null for low effort")
    metadata: RecommendationMetadata = Field(description="Query metadata including timing and match count")


class RecommendationMediumResponse(BaseModel):
    job_id: str = Field(description="Job ID — poll via GET /advisor/query/{job_id}/result or stream via GET /advisor/query/{job_id}/stream")


class ChatSubmitResponse(BaseModel):
    job_id: str
    session_id: str


class QueryResultResponse(BaseModel):
    status: str = Field(description="Job status: queued, running, complete, failed")
    result: dict | None = Field(default=None, description="Recommendation results when status=complete")
    error: str | None = Field(default=None, description="Error message when status=failed")


class SessionSummary(BaseModel):
    session_id: str
    started_at: str
    turns: int


class SessionListResponse(BaseModel):
    items: list[SessionSummary]
    total: int


class SessionTurn(BaseModel):
    turn_index: int
    query: str
    result_json: dict | None = None
    chosen_ci_name: str | None = None
    created_at: str


class SessionDetailResponse(BaseModel):
    session_id: str
    turns: list[dict]


# ── Catalog ─────────────────────────────────────────────────────────

class CatalogListResponse(BaseModel):
    items: list[dict] = Field(description="Catalog items matching filters")
    total: int
    has_more: bool = False


class CatalogItemWorkload(BaseModel):
    role: str
    product_name: str | None = None
    mapped: bool


class CatalogItemResponse(BaseModel):
    """Full catalog item with analysis, tags, workloads, and reporting metrics."""
    ci_name: str | None = None
    display_name: str | None = None
    stage: str | None = None
    cloud_provider: str | None = None
    showroom_url: str | None = None
    analysis_source_override: str | None = None
    custom_description: str | None = None
    analysis: dict | None = None
    tags: list[dict] = []
    workloads: list[dict] = []
    acl_groups: list[dict] = []
    reporting: dict | None = None

    model_config = {"extra": "allow"}


class CatalogStatsResponse(BaseModel):
    total: int = 0
    analyzed: int = 0
    with_showroom: int = 0
    stale: int = 0
    last_refreshed: str | None = None

    model_config = {"extra": "allow"}


class FacetsResponse(BaseModel):
    workloads: list[str] = []
    agd_configs: list[str] = []
    cloud_providers: list[str] = []
    os_images: list[str] = []
    solutions: list[str] = []
    verticals: list[str] = []
    audience: list[str] = []

    model_config = {"extra": "allow"}


class InfraStatsResponse(BaseModel):
    model_config = {"extra": "allow"}


class ContentPathResponse(BaseModel):
    status: str = Field(examples=["ok"])
    content_path: str | None = None
    job_id: str | None = None


# ── Analysis ────────────────────────────────────────────────────────

class PerformanceDashboardResponse(BaseModel):
    items: list[dict] = Field(description="Performance-scored catalog items with reporting metrics")
    total: int
    synced_at: str | None = None
    summary: dict | None = None
    window: str
    channel: str


class WorkflowResponse(BaseModel):
    status: str = Field(examples=["ok"])
    workflow: dict | None = None
    jira_comment_errors: list[str] = Field(default_factory=list)


class WorkflowGetResponse(BaseModel):
    workflow: dict | None = None
    metrics: dict | None = None
    metrics_window: str | None = None
    history: list[dict] = Field(
        default_factory=list,
        description="Revived (past) workflows of the same catalog family, oldest first",
    )


class StartRetirementResponse(BaseModel):
    status: str = Field(examples=["ok"])
    workflow: dict | None = None
    jira_key: str | None = None


class CancelWorkflowResponse(BaseModel):
    status: str = Field(examples=["ok"])
    deleted: bool
    revert_pr_urls: list[str] = Field(default_factory=list)
    workflow: dict | None = None
    jira_comment_errors: list[str] = Field(default_factory=list, description="Deferred Jira comment delivery; required cleanup status is separate")


class AgvPrResponse(BaseModel):
    status: str = Field(examples=["ok"])
    workflow: dict | None = None
    pr_url: str
    pr_number: int
    repo: str
    jira_comment_errors: list[str] = Field(default_factory=list, description="Deferred Jira comment delivery; the PR remains recorded")


class RetirementPrStatusResponse(BaseModel):
    status: str = Field(examples=["ok"])
    deleted: bool = Field(description="True when a merged cancellation revert removed the workflow")
    pr_statuses: dict[str, dict] = Field(description="Live PR states, keyed by workflow PR field; failed lookups include error")
    jira_status: dict | None = None
    cleanup_error: str | None = Field(default=None, description="Required cleanup failed; tracking retained for retry")
    workflow: dict | None = Field(default=None, description="Current workflow, absent or null after deletion")
    jira_comment_errors: list[str] = Field(default_factory=list, description="Jira comments retained for delivery retry")


class RetirementDashboardResponse(BaseModel):
    items: list[dict] = Field(description="Items in retirement workflow or already retired")
    total: int
    earliest_retired_at: str | None = None
    window: str


class ScanResponse(BaseModel):
    job_id: str
    enqueued: int = Field(description="Number of analysis jobs enqueued")
    unique_items: int = 0
    dedup_groups: int = 0
    ref_groups: int = 0
    sha_groups: int = 0
    sha_merged: int = 0

    model_config = {"extra": "allow"}


class RescanResponse(ScanResponse):
    marked_stale: int = 0


# ── Admin ───────────────────────────────────────────────────────────

class TokenUsageResponse(BaseModel):
    stats: list[dict]
    recent_queries: list[dict]
    days: int


class JobListResponse(BaseModel):
    items: list[dict]
    total: int


class QueueDepths(BaseModel):
    recommend: int = 0
    analyze: int = 0
    ops: int = 0


class RunningJob(BaseModel):
    id: str
    job_type: str
    ci_name: str | None = None
    created_at: datetime


class WorkerHealthResponse(BaseModel):
    queue_depths: QueueDepths = Field(description="Number of pending jobs per arq queue")
    active_jobs: int
    running_jobs: list[RunningJob]
    failed_jobs_recent: int


class ScanProgressResponse(BaseModel):
    queued: int
    running: int
    complete: int
    failed: int
    total: int
    recent_complete: list[str]
    recent_failures: list[str]


class QueryHistorySession(BaseModel):
    session_id: str
    started_at: datetime
    query_text: str | None = None
    chosen_ci_name: str | None = None
    user_email: str | None = None
    duration_ms: int | None = None


class QueryHistoryResponse(BaseModel):
    items: list[QueryHistorySession]
    total: int


class ScheduleResponse(BaseModel):
    pipeline_enabled: bool
    pipeline_schedule: str
    last_pipeline: dict | None = None


class LlmModelUse(BaseModel):
    """One LLM use in RCARS and the model that serves it."""
    use: str
    model: str


class LlmProviderResponse(BaseModel):
    litemaas_enabled: bool
    litemaas_url: str | None = None
    litemaas_models: list[str] = []
    uses: list[LlmModelUse]


class ReportingStatusResponse(BaseModel):
    configured: bool
    total: int = 0
    with_provisions: int = 0
    with_cost: int = 0
    with_sales: int = 0
    last_synced: datetime | None = None


# ── Field Source Content ────────────────────────────────────────────

class FieldSourceProvision(BaseModel):
    provisioned_at: datetime
    retired_at: datetime | None
    user_email: str | None = None
    cloud_provider: str | None = None
    cluster_size: str | None = None
    node_size: str | None = None


class FieldSourceRepo(BaseModel):
    git_repo: str
    git_ref: str | None
    catalog_item: str
    provision_count: int
    cnv_count: int = 0
    aws_count: int = 0
    sno_count: int = 0
    multinode_count: int = 0
    first_seen: datetime
    last_seen: datetime
    provisions: list[FieldSourceProvision]


class FieldSourceResponse(BaseModel):
    repos: list[FieldSourceRepo]
    total_repos: int
    total_provisions: int


# ── API Keys ───────────────────────────────────────────────────────

class CreateApiKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200, description="Human-readable label for the key")
    role: str = Field(default="user", pattern="^(user|curator|admin)$", description="Maximum role: user, curator, or admin")
    expires_in_days: int | None = Field(default=None, ge=1, le=365, description="Days until expiry. Null = never expires.")


class CreateApiKeyResponse(BaseModel):
    api_key: str = Field(description="Raw API key — shown exactly once, never retrievable again")
    id: int
    name: str
    role: str
    expires_at: str | None


class ApiKeyInfo(BaseModel):
    id: int
    key_prefix: str
    name: str
    created_by: str
    role: str
    created_at: str
    expires_at: str | None
    last_used_at: str | None
    is_active: bool


class ApiKeyListResponse(BaseModel):
    keys: list[ApiKeyInfo]


class RevokeApiKeyResponse(BaseModel):
    id: int
    revoked_at: str


# ── Role Assignments ───────────────────────────────────────────────

class RoleAssignment(BaseModel):
    id: int | None = None
    type: str
    value: str
    role: str
    source: str  # 'config' | 'db'
    added_by: str | None = None
    added_at: datetime | None = None


class RoleAssignmentsResponse(BaseModel):
    assignments: list[RoleAssignment]


class AddRoleAssignmentRequest(BaseModel):
    type: str = Field(pattern="^(user|group)$", description="'user' for a username, 'group' for an OpenShift group name")
    value: str = Field(min_length=1, max_length=255)
    role: str = Field(pattern="^(curator|admin)$")


# ── Controlled vocabulary (RHDPCD-507) ──


class VocabEntryOut(BaseModel):
    name: str
    aliases: list[str] = []
    search_terms: list[str] = []
    is_tdp: bool = False


class VocabularyResponse(BaseModel):
    dimensions: dict[str, list[VocabEntryOut]]
    content_modes: dict[str, str]
    ignored_terms: dict[str, list[str]]


class UnknownTerm(BaseModel):
    dimension: str
    term: str
    occurrences: int
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    example_content_id: str | None = None
    status: str
    resolved_to: str | None = None
    resolved_by: str | None = None
    resolved_at: datetime | None = None


class UnknownTermsResponse(BaseModel):
    terms: list[UnknownTerm]


class ResolveUnknownTermRequest(BaseModel):
    action: Literal["alias", "promote", "reject"]
    resolved_to: str | None = None
