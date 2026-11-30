const BASE = '/api/v1';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });
  if (!resp.ok) {
    const error = await resp.json().catch(() => ({ error: resp.statusText }));
    throw new Error(error.detail || error.error || resp.statusText);
  }
  if (resp.status === 204) return undefined as T;
  return resp.json();
}

/** Browse Platform/TDP counts; each group follows every active filter except its own. */
export interface CatalogLabelCounts {
  platforms: [string, number][]
  tdps: [string, number][]
}

export const api = {
  // Auth
  getMe: () => request<{ email: string; roles: string[]; performance_public: boolean }>('/auth/me'),

  // Advisor
  submitChat: (message: string, sessionId?: string | null, stages: string[] = ['prod'],
               includeZt = true, routed?: Record<string, unknown>,
               contentTypes?: string[] | null) =>
    request<{ job_id: string; session_id: string }>('/advisor/chat', {
      method: 'POST',
      body: JSON.stringify({ message, session_id: sessionId ?? null, stages,
                             include_zt: includeZt, routed: routed ?? null,
                             content_types: contentTypes ?? null }),
    }),
  getQueryResult: (jobId: string) =>
    request<{ status: string; result: unknown; error: string | null }>(`/advisor/query/${jobId}/result`),
  listSessions: () => request<{ items: unknown[]; total: number }>('/advisor/sessions'),
  getSession: (sessionId: string) => request<{ session_id: string; turns: unknown[] }>(`/advisor/sessions/${sessionId}`),
  selectRecommendation: (sessionId: string, turnIndex: number, ciName: string, contentId?: string) =>
    request<{ status: string }>(`/advisor/sessions/${sessionId}/select`, {
      method: 'POST',
      body: JSON.stringify({ turn_index: turnIndex, ci_name: ciName, content_id: contentId }),
    }),

  // Catalog
  listCatalog: (params?: {
    search?: string;
    stage?: string;
    cloud_provider?: string;
    workloads?: string;
    agd_config?: string;
    content_filter?: string;
    content_type?: string;
    category?: string;
    include_retired?: string | boolean;
    limit?: number;
    offset?: number;
    solutions?: string;
    verticals?: string;
    audience?: string;
    difficulty?: string;
    platform?: string;
    tdp?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set('search', params.search);
    if (params?.stage) qs.set('stage', params.stage);
    if (params?.cloud_provider) qs.set('cloud_provider', params.cloud_provider);
    if (params?.workloads) qs.set('workloads', params.workloads);
    if (params?.agd_config) qs.set('agd_config', params.agd_config);
    if (params?.content_filter) qs.set('content_filter', params.content_filter);
    if (params?.content_type) qs.set('content_type', params.content_type);
    if (params?.category) qs.set('category', params.category);
    if (params?.include_retired) qs.set('include_retired', String(params.include_retired));
    if (params?.limit) qs.set('limit', String(params.limit));
    if (params?.offset) qs.set('offset', String(params.offset));
    if (params?.solutions) qs.set('solutions', params.solutions);
    if (params?.verticals) qs.set('verticals', params.verticals);
    if (params?.audience) qs.set('audience', params.audience);
    if (params?.difficulty) qs.set('difficulty', params.difficulty);
    if (params?.platform) qs.set('platform', params.platform);
    if (params?.tdp) qs.set('tdp', params.tdp);
    return request<{ items: unknown[]; total: number; label_counts: CatalogLabelCounts }>(`/catalog?${qs}`);
  },
  getCatalogItem: (ciName: string) => request<unknown>(`/catalog/${encodeURIComponent(ciName)}`),
  getCatalogStats: () => request<unknown>('/catalog/stats'),
  refreshCatalog: () => request<{ job_id: string }>('/catalog/refresh', { method: 'POST' }),

  // Curation
  addTag: (ciName: string, tagType: string, tagValue: string) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/tags`, {
      method: 'POST',
      body: JSON.stringify({ tag_type: tagType, tag_value: tagValue }),
    }),
  removeTag: (ciName: string, tagId: number) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/tags/${tagId}`, { method: 'DELETE' }),
  setNote: (ciName: string, note: string) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/note`, {
      method: 'PUT',
      body: JSON.stringify({ note }),
    }),
  flagItem: (ciName: string) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/flag`, { method: 'POST' }),
  setHiddenFromAdvisor: (ciName: string, hidden: boolean) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/hide-from-advisor`, {
      method: 'PUT',
      body: JSON.stringify({ hidden }),
    }),
  setContentPath: (ciName: string, path: string | null) =>
    request<{ status: string; content_path: string | null; job_id: string }>(`/catalog/${encodeURIComponent(ciName)}/content-path`, {
      method: 'POST',
      body: JSON.stringify({ path }),
    }),
  overrideUrl: (ciName: string, url: string) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/override-url`, {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),
  setAnalysisSource: (
    ciName: string,
    source: 'showroom' | 'agnosticv_description' | 'custom_description',
    customDescription?: string,
  ) =>
    request<{ job_id: string }>(`/catalog/${encodeURIComponent(ciName)}/analysis-source`, {
      method: 'PUT',
      body: JSON.stringify({ source, custom_description: customDescription ?? null }),
    }),
  setCuratedDuration: (ciName: string, durationMin: number | null) =>
    request<{ status: string }>(`/catalog/${encodeURIComponent(ciName)}/duration`, {
      method: 'PUT',
      body: JSON.stringify({ duration_min: durationMin }),
    }),

  // Analysis
  startScan: () => request<{ job_id: string; enqueued: number }>('/analysis/scan', { method: 'POST' }),
  checkStale: () => request<{ job_id: string }>('/analysis/check-stale', { method: 'POST' }),
  rescanAll: () => request<{ job_id: string; marked_stale: number; enqueued: number; total_scannable?: number; unique_pairs?: number }>('/analysis/rescan-all', { method: 'POST' }),
  analyzeSingle: (ciName: string) =>
    request<{ job_id: string }>(`/analysis/${encodeURIComponent(ciName)}`, { method: 'POST' }),

  // SSE streaming
  streamJob: (jobId: string, onMessage: (msg: { user_message: string; phase: string; status: string }) => void): () => void => {
    const es = new EventSource(`${BASE}/analysis/jobs/${jobId}/stream`)
    es.onmessage = (e) => {
      try { onMessage(JSON.parse(e.data)) } catch { /* ignore */ }
    }
    es.onerror = () => es.close()
    return () => es.close()
  },

  // Admin
  getJob: (jobId: string) => request<{ id: string; status: string; progress_json: Record<string, unknown> | null; result_json: Record<string, unknown> | null; error: string | null }>(`/admin/jobs/${jobId}`),
  getTokenUsage: (days = 30) => request<unknown>(`/admin/token-usage?days=${days}`),
  listJobs: (limit = 50) => request<{ items: unknown[]; total: number }>(`/admin/jobs?limit=${limit}`),
  getScanProgress: () => request<{
    queued: number; running: number; complete: number; failed: number;
    total: number; recent_complete: string[]; recent_failures: string[];
  }>('/admin/scan-progress'),
  getJobStatus: (jobId: string) =>
    request<{ status: string; result: unknown; error: string | null }>(`/advisor/query/${jobId}/result`),
  getQueryHistory: (limit = 50) => request<{
    items: Array<{
      session_id: string; started_at: string; query_text: string | null;
      chosen_ci_name: string | null; user_email: string | null; duration_ms: number | null;
    }>;
    total: number;
  }>(`/admin/queries?limit=${limit}`),
  getQuerySessionDetail: (sessionId: string) => request<{ session_id: string; turns: unknown[] }>(`/admin/queries/${sessionId}`),

  // Scheduled maintenance
  getScheduleStatus: () => request<{
    pipeline_enabled: boolean; pipeline_schedule: string;
    last_pipeline: { job_id: string; status: string; created_at: string; completed_at: string | null; result: Record<string, unknown> | null; error: string | null } | null;
  }>('/admin/schedule'),
  runMaintenance: () => request<{ job_id: string }>('/admin/run-maintenance', { method: 'POST' }),
  runBabylon: () => request<{ job_id: string }>('/admin/sync-babylon', { method: 'POST' }),
  syncOsspa: (force = false) => request<{ job_id: string }>('/admin/sync-osspa', { method: 'POST', body: JSON.stringify({ force, confirm_empty_inventory: false }) }),
  retirementSweep: () => request<{ job_id: string }>('/analysis/retirement/sweep', { method: 'POST' }),

  // LLM provider
  getLlmProviderStatus: () => request<{
    litemaas_enabled: boolean; litemaas_url: string | null; litemaas_models: string[];
    uses: { use: string; model: string }[];
  }>('/admin/llm-provider'),

  // Reporting status
  getReportingStatus: () => request<{
    configured: boolean; total: number; with_provisions: number; with_cost: number; with_sales: number; last_synced: string | null;
  }>('/admin/reporting-status'),

  // Infrastructure
  getCatalogFacets: () => request<{
    workloads: string[];
    agd_configs: string[];
    cloud_providers: string[];
    os_images: string[];
    platforms: string[];
    tdps: string[];
  }>('/catalog/facets'),
  getInfraStats: () => request<{
    v2_items: number; with_workloads: number;
    infrastructure_workloads: number; infrastructure_configs: number;
  }>('/catalog/infra-stats'),
  getInfrastructureCatalog: (params?: {
    type?: string; category?: string; collection?: string;
    search?: string; has_mappings?: boolean; limit?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.type) qs.set('type', params.type);
    if (params?.category) qs.set('category', params.category);
    if (params?.collection) qs.set('collection', params.collection);
    if (params?.search) qs.set('search', params.search);
    if (params?.has_mappings !== undefined) qs.set('has_mappings', String(params.has_mappings));
    if (params?.limit) qs.set('limit', String(params.limit));
    return request<{
      items: Array<{
        role_name: string; fqcn: string | null; collection: string | null;
        type: string; description: string | null;
        products: string[]; capabilities: string[];
        category: string | null; requires: string[];
        source_sha: string | null; scanned_at: string | null;
        item_count: number;
      }>;
      total: number;
    }>(`/catalog/infrastructure?${qs}`);
  },
  getInfrastructureItems: (roleName: string) =>
    request<{
      role_name: string; type: string;
      items: Array<{ content_id: string; display_name: string; content_type: string; ci_name: string; stage: string }>;
      total: number;
    }>(`/catalog/infrastructure/${encodeURIComponent(roleName)}/items`),
  scanWorkloads: () => request<{ job_id: string }>('/admin/scan-workloads', { method: 'POST' }),

  // Content overlap
  getOverlapReport: (params?: {
    verdict?: string; search?: string; stage?: string; page?: number; page_size?: number;
    min_shared_products?: number; min_shared_topics?: number;
  }) => {
    const p = new URLSearchParams()
    if (params?.verdict) p.set('verdict', params.verdict)
    if (params?.search) p.set('search', params.search)
    if (params?.stage) p.set('stage', params.stage)
    if (params?.page) p.set('page', String(params.page))
    if (params?.page_size) p.set('page_size', String(params.page_size))
    if (params?.min_shared_products != null) p.set('min_shared_products', String(params.min_shared_products))
    if (params?.min_shared_topics != null) p.set('min_shared_topics', String(params.min_shared_topics))
    const qs = p.toString()
    return request<{
      items: Array<{
        content_id: string; display_name: string; content_type: string; source: string
        ci_name: string | null; category: string | null; stage: string | null
        neighbor_count: number
        neighbors: Array<{
          content_id: string; display_name: string; content_type: string
          source: string; ci_name: string | null; category: string | null
          stage: string | null; shared_products: number; shared_topics: number
          verdict: string | null; recommendation: string | null; assessed_at: string | null
        }>
      }>
      total_items: number; page: number; page_size: number
      stats: {
        redundant: number; complementary: number; differentiated: number
        unassessed: number; total_pairs: number; last_computed: string | null
      }
    }>(`/analysis/overlap${qs ? `?${qs}` : ''}`)
  },

  getOverlapAssessment: (contentIdA: string, contentIdB: string) =>
    request<{
      assessment: {
        verdict: string; shared_topics: string[]; differentiators_a: string[]
        differentiators_b: string[]; recommendation: string; rationale: string
        model: string; tokens: { input: number; output: number }
      } | null
      assessed_at: string | null
      reason?: string
    }>(`/analysis/overlap/${encodeURIComponent(contentIdA)}/${encodeURIComponent(contentIdB)}`),

  // Performance analysis
  getPerformanceDashboard: (params?: {
    sort_by?: string; sort_dir?: string; min_score?: number;
    search?: string; window?: string; channel?: string; workflow_status?: string; include_retired?: string;
  }) => {
    const qs = new URLSearchParams()
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
      })
    }
    const query = qs.toString()
    return request<PerformanceDashboardResponse>(`/analysis/performance${query ? '?' + query : ''}`)
  },

  // Retirement workflows
  getRetirementWorkflow: (baseName: string) =>
    request<{ workflow: RetirementWorkflow | null; metrics: Record<string, unknown> | null; metrics_window: string | null; history?: RetirementWorkflow[] }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}`),

  reviewRetirementItem: (baseName: string) =>
    request<{ status: string; workflow: RetirementWorkflow }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/review`, { method: 'PUT' }),

  approveRetirementItem: (baseName: string, reason: string, replacementCi?: string, replacementName?: string) =>
    request<{ status: string; workflow: RetirementWorkflow }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/approve`, {
      method: 'PUT',
      body: JSON.stringify({ reason, replacement_ci: replacementCi || null, replacement_name: replacementName || null }),
    }),

  notifyRetirementOwner: (baseName: string) =>
    request<{ status: string; workflow: RetirementWorkflow }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/notify`, { method: 'PUT' }),

  startRetirement: (baseName: string, targetDays?: number, jiraProject?: string) =>
    request<{ status: string; workflow: RetirementWorkflow; jira_key: string }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/start`, {
      method: 'PUT',
      body: JSON.stringify({ target_days: targetDays ?? 30, jira_project: jiraProject ?? 'RHDPCD' }),
    }),

  updateRetirementNotes: (baseName: string, notes: string) =>
    request<{ status: string; workflow: RetirementWorkflow }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/notes`, {
      method: 'PUT',
      body: JSON.stringify({ notes }),
    }),

  linkRetirementJira: (baseName: string, jiraKey: string) =>
    request<{ status: string; workflow: RetirementWorkflow }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/link-jira`, {
      method: 'PUT',
      body: JSON.stringify({ jira_key: jiraKey }),
    }),

  editRetirementWorkflow: (baseName: string, changes: { retirement_target_date?: string; replacement_ci?: string; replacement_name?: string }) =>
    request<{ status: string; workflow: RetirementWorkflow; jira_comment_errors?: string[] }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}/edit`, {
      method: 'PUT',
      body: JSON.stringify(changes),
    }),

  cancelRetirementWorkflow: (baseName: string) =>
    request<{ status: string; deleted: boolean; workflow?: RetirementWorkflow; revert_pr_urls?: string[] }>(`/analysis/retirement/workflow/${encodeURIComponent(baseName)}`, { method: 'DELETE' }),

  openAgvNoticePr: (baseName: string) =>
    request<{ status: string; workflow: RetirementWorkflow; pr_url: string; pr_number: number; repo: string }>(
      `/analysis/retirement/workflow/${encodeURIComponent(baseName)}/agv-notice`,
      { method: 'POST' },
    ),

  openAgvRetirePr: (baseName: string) =>
    request<{ status: string; workflow: RetirementWorkflow; pr_url: string; pr_number: number; repo: string }>(
      `/analysis/retirement/workflow/${encodeURIComponent(baseName)}/agv-retire`,
      { method: 'POST' },
    ),

  checkAgvPrStatuses: (baseName: string) =>
    request<{ status: string; deleted: boolean; pr_statuses: Record<string, { state?: string; merged?: boolean; pr_number?: number; url?: string; error?: string }>; jira_status?: { status?: string; resolution?: string; error?: string }; workflow?: RetirementWorkflow; cleanup_error?: string | null }>(
      `/analysis/retirement/workflow/${encodeURIComponent(baseName)}/check-prs`,
      { method: 'POST' },
    ),

  ignoreItem: (baseName: string) =>
    request<{ status: string; ignored_until: string }>(`/analysis/performance/ignore/${encodeURIComponent(baseName)}`, { method: 'PUT' }),

  unignoreItem: (baseName: string) =>
    request<{ status: string }>(`/analysis/performance/ignore/${encodeURIComponent(baseName)}`, { method: 'DELETE' }),

  // Non-prod items
  getNonprodItems: (params?: {
    sort_by?: string; sort_dir?: string; content_type?: string;
    stage?: string; search?: string;
    window?: string; status?: string;
  }) => {
    const qs = new URLSearchParams()
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
      })
    }
    const query = qs.toString()
    return request<NonProdDashboardResponse>(`/analysis/nonprod${query ? '?' + query : ''}`)
  },

  ignoreNonprodItem: (baseName: string) =>
    request<{ status: string; ignored_until: string }>(`/analysis/nonprod/ignore/${encodeURIComponent(baseName)}`, { method: 'PUT' }),

  unignoreNonprodItem: (baseName: string) =>
    request<{ status: string }>(`/analysis/nonprod/ignore/${encodeURIComponent(baseName)}`, { method: 'DELETE' }),

  // Retirement report
  getRetirementDashboard: (params?: { search?: string; window?: string }) => {
    const qs = new URLSearchParams()
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
      })
    }
    const query = qs.toString()
    return request<RetirementDashboardResponse>(`/analysis/retirement${query ? '?' + query : ''}`)
  },

  syncReporting: () =>
    request<{ job_id: string }>('/admin/sync-reporting', { method: 'POST' }),

  // API Keys
  listApiKeys: (active = true) =>
    request<{ keys: Array<{ id: number; key_prefix: string; name: string; created_by: string; role: string; created_at: string; expires_at: string | null; last_used_at: string | null; is_active: boolean }> }>(
      `/auth/keys?active=${active}`
    ),
  createApiKey: (name: string, role: string, expiresInDays: number | null) =>
    request<{ api_key: string; id: number; name: string; role: string; expires_at: string | null }>(
      '/auth/keys',
      { method: 'POST', body: JSON.stringify({ name, role, expires_in_days: expiresInDays }) }
    ),
  revokeApiKey: (keyId: number) =>
    request<{ id: number; revoked_at: string }>(`/auth/keys/${keyId}`, { method: 'DELETE' }),

  getRoleAssignments: () => request<{ assignments: RoleAssignment[] }>('/admin/role-assignments'),
  addRoleAssignment: (type: string, value: string, role: string) =>
    request<RoleAssignment>('/admin/role-assignments', {
      method: 'POST',
      body: JSON.stringify({ type, value, role }),
    }),
  deleteRoleAssignment: (id: number) =>
    request<void>(`/admin/role-assignments/${id}`, { method: 'DELETE' }),
  getVocabulary: () => request<VocabularyData>('/admin/vocabulary'),
  getVocabularyUnknowns: (status = 'pending') =>
    request<{ terms: UnknownTerm[] }>(
      `/admin/vocabulary/unknowns?status=${encodeURIComponent(status)}`
    ),
  resolveVocabularyTerm: (
    dimension: string,
    term: string,
    action: 'alias' | 'promote' | 'reject',
    resolvedTo?: string,
  ) =>
    request<UnknownTerm>(
      `/admin/vocabulary/unknowns/${encodeURIComponent(dimension)}/${encodeURIComponent(term)}`,
      { method: 'PUT', body: JSON.stringify({ action, resolved_to: resolvedTo ?? null }) },
    ),
  vocabularyGenerateUrl: () => `${BASE}/admin/vocabulary/generate`,

  // Field Source Content
  getFieldSource: (catalogItem = 'all') =>
    request<FieldSourceData>(`/analysis/field-source?catalog_item=${catalogItem}`),
};

export interface RetirementWorkflow {
  id?: number
  catalog_base_name: string
  content_id: string
  status: string
  step_reviewed_at: string | null
  step_reviewed_by: string | null
  step_approved_at: string | null
  step_approved_by: string | null
  approval_reason: string | null
  approval_snapshot: Record<string, number | string> | null
  step_notified_at: string | null
  step_notified_by: string | null
  step_started_at: string | null
  step_started_by: string | null
  retirement_target_date: string | null
  step_retired_at: string | null
  replacement_ci: string | null
  replacement_name: string | null
  curator_notes: string | null
  jira_key: string | null
  jira_project: string
  agv_notice_pr_url: string | null
  agv_retire_pr_url: string | null
  agv_revert_pr_url: string | null
  cancellation_requested_at?: string | null
  jira_closed_at?: string | null
  cleanup_error?: string | null
  revived_at?: string | null
  revived_reason?: string | null
  created_at: string
  updated_at: string
}

export interface ScoreBreakdownFactor {
  factor: string
  points: number
  max: number
  level: string
  reason: string
}

export interface ScoreBreakdown {
  score: number
  factors: ScoreBreakdownFactor[]
  summary: string
}

export interface MarketingMetrics {
  provisions: number
  unique_users: number
  experiences: number
  page_views: number
  score: number | null
}

export interface SalesMetrics {
  provisions: number
  unique_users: number
  experiences: number
  page_views: number
  pipeline_touched: number
  closed_amount: number
  total_cost: number
  score: number | null
}

export interface PerformanceItem {
  content_id: string
  catalog_base_name: string
  display_name: string
  ci_name?: string | null
  category: string | null
  performance_score: number
  score_breakdown?: ScoreBreakdown | null
  channel_scores?: Record<string, { score?: number }> | null
  channels_present: string[]
  marketing?: MarketingMetrics | null
  sales?: SalesMetrics | null
  provisions: number
  experiences: number
  requests: number
  unique_users: number
  success_ratio: number
  failure_ratio: number
  pipeline_touched: number
  closed_amount: number
  total_cost: number
  avg_cost_per_provision: number
  first_activity: string | null
  last_activity: string | null
  sales_impact: string | null
  stages: Array<{ stage: string; ci_name: string; catalog_url: string }>
  owners: Array<{ name: string; email: string }>
  workflow_status?: string | null
  jira_key?: string | null
  retirement_target_date?: string | null
  ignored_until?: string | null
  extrapolated?: boolean
  active_months?: number | null
  platforms: string[]
  tdps: string[]
}

export interface PerformanceDashboardResponse {
  items: PerformanceItem[]
  total: number
  synced_at: string | null
  summary: { total: number; last_synced: string | null } | null
  window: string
  channel: string
}

export interface NonProdEnvMetrics {
  provisions: number
  total_provisions: number
  experiences: number
  unique_users: number
  first_provision: string | null
  last_provision: string | null
}

export interface NonProdItem {
  content_id: string
  catalog_base_name: string
  display_name: string
  content_type: string | null
  stage: string | null
  catalog_namespace: string | null
  ci_name: string | null
  provisions: number
  total_provisions: number
  requests: number
  experiences: number
  unique_users: number
  success_ratio: number
  failure_ratio: number
  first_provision: string | null
  last_provision: string | null
  by_env: Record<string, NonProdEnvMetrics>
  stages: Array<{ stage: string; ci_name: string; catalog_url: string; has_showroom: boolean }>
  workflow_status?: string | null
  jira_key?: string | null
  retirement_target_date?: string | null
  ignored_until?: string | null
  platforms: string[]
  tdps: string[]
}

export interface RetirementItem {
  content_id: string
  catalog_base_name: string
  display_name: string
  content_type: string | null
  retired_at: string | null
  provisions: number
  unique_users: number
  experiences: number
  total_provisions: number | null
  success_ratio: number | null
  failure_ratio: number | null
  first_activity: string | null
  last_activity: string | null
  performance_score: number | null
  score_breakdown: ScoreBreakdown | null
  effective_status: string
  workflow_raw_status: string | null
  step_reviewed_at: string | null
  step_reviewed_by: string | null
  step_approved_at: string | null
  step_approved_by: string | null
  step_notified_at: string | null
  step_notified_by: string | null
  step_started_at: string | null
  step_started_by: string | null
  step_retired_at: string | null
  retirement_target_date: string | null
  jira_key: string | null
  jira_project: string | null
  approval_reason: string | null
  replacement_ci: string | null
  replacement_name: string | null
  curator_notes: string | null
  approval_snapshot: Record<string, unknown> | null
  stages: Array<{ stage: string; ci_name: string; catalog_url: string }>
  stage: string | null
  catalog_namespace: string | null
  platforms: string[]
  tdps: string[]
}

export interface RetirementDashboardResponse {
  items: RetirementItem[]
  total: number
  earliest_retired_at: string | null
  window: string
}

export interface NonProdDashboardResponse {
  items: NonProdItem[]
  total: number
  synced_at: string | null
  window: string
}

export interface RoleAssignment {
  id: number | null
  type: string
  value: string
  role: string
  source: string
  added_by: string | null
  added_at: string | null
}

export interface VocabEntry {
  name: string
  aliases: string[]
  search_terms: string[]
  is_tdp: boolean
}

export interface VocabularyData {
  dimensions: Record<string, VocabEntry[]>
  content_modes: Record<string, string>
  ignored_terms: Record<string, string[]>
}

export interface FieldSourceProvision {
  provisioned_at: string
  retired_at: string | null
  user_email: string | null
  cloud_provider: string | null
  cluster_size: string | null
  node_size: string | null
}

export interface FieldSourceRepo {
  git_repo: string
  git_ref: string | null
  catalog_item: string
  provision_count: number
  cnv_count: number
  aws_count: number
  sno_count: number
  multinode_count: number
  first_seen: string
  last_seen: string
  provisions: FieldSourceProvision[]
}

export interface FieldSourceData {
  repos: FieldSourceRepo[]
  total_repos: number
  total_provisions: number
}

export interface UnknownTerm {
  dimension: string
  term: string
  occurrences: number
  first_seen: string | null
  last_seen: string | null
  example_content_id: string | null
  status: string
  resolved_to: string | null
  resolved_by: string | null
  resolved_at: string | null
}
