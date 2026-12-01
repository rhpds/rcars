import { useState, useEffect, useCallback, useRef } from 'react'
import { useSearchParams, useLocation } from 'react-router-dom'
import { api, type CatalogLabelCounts } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { Pagination } from '../components/Pagination'
import { WorkloadMultiSelect } from '../components/WorkloadMultiSelect'
import { CollapsibleFilterGroup } from '../components/CollapsibleFilterGroup'
import { LabelFilterGroup } from '../components/LabelFilterGroup'
import { WorkflowDrawer, type WorkflowItem } from '../components/performance/WorkflowDrawer'
import { fmtTargetDate, isInProgress, isRecommended } from '../components/performance/RetirementBadge'
import {
  contentTypeParam, isArchitecture, isZtItem, itemKey, assetTypeLabel, retirementBaseName,
  architectureDetailUrl, architectureSubline, toggleValue, advisorHideToggle,
  type ContentFormat, type AdvisorVisibilityStatus,
} from './browse/helpers'
import { labelDisplay } from '../utils/labelFilters'

function safeHref(url: string | null): string {
  if (!url) return '#'
  try { return ['http:', 'https:'].includes(new URL(url).protocol) ? url : '#' }
  catch { return '#' }
}

/* ── Types ── */

interface CatalogItem {
  content_id: string
  ci_name: string | null          // Babylon-only — null for architectures
  source?: string
  content_type?: string
  is_hands_on?: boolean
  status?: string
  display_name: string
  category: string | null
  stage: string | null
  catalog_namespace: string | null
  showroom_url: string | null
  showroom_ref: string | null
  scan_status: string | null
  is_published?: boolean
  is_stale?: boolean
  enrichment_review_needed?: boolean
  hidden_from_advisor?: boolean
  advisor_hidden?: boolean
  advisor_hidden_by?: string | null
  is_agd_v2?: boolean
  agd_config?: string | null
  cloud_provider?: string | null
  retired_at?: string | null
  workflow_status?: string | null
  retirement_target_date?: string | null
  // Architecture fields (null for Babylon rows)
  pa_name?: string | null
  asset_type?: string | null
  solutions?: string[] | null
  verticals?: string[] | null
  detail_page?: string | null
}

interface Module {
  title: string
  topics?: string[]
  learning_objectives?: string[]
}

interface LearningObjectives {
  stated?: string[]
  inferred?: string[]
}

interface ItemDetail {
  ci_name: string | null
  content_id?: string
  content_type?: string
  source?: string
  status?: string
  pa_name?: string | null
  detail_page?: string | null
  source_url?: string | null
  display_name: string
  category: string | null
  stage: string | null
  catalog_namespace: string | null
  showroom_url: string | null
  showroom_ref: string | null
  analysis_source_override: string | null
  custom_description: string | null
  scan_status: string | null
  content_owner?: string | null
  content_path: string | null
  showroom_url_override: string | null
  hidden_from_advisor?: boolean
  advisor_hidden?: boolean
  advisor_hidden_by?: string | null
  scan_error_class: string | null
  scan_error: string | null
  scan_failed_at: string | null
  analysis: {
    summary: string | null
    content_type: string | null
    difficulty: string | null
    estimated_duration_min: number | null
    curated_duration_min: number | null
    topics_json: string[] | null
    products_json: string[] | null
    audience_json: string[] | null
    modules_json: Module[] | null
    learning_objectives_json: LearningObjectives | null
    // Architecture-only
    asset_type?: string | null
    use_cases_json?: string[] | null
    key_components_json?: string[] | null
    solution_areas_json?: string[] | null
    notes: string | null
    is_stale: boolean
    enrichment_review_needed: boolean
  } | null
  tags: Array<{ id: number; tag_type: string; tag_value: string; added_by: string | null }>
  is_agd_v2?: boolean
  agd_config?: string | null
  cloud_provider?: string | null
  ocp_version?: string | null
  os_image?: string | null
  worker_instance_count?: string | null
  control_plane_instance_count?: string | null
  workloads?: Array<{ workload_fqcn: string; workload_role: string; workload_collection: string | null; has_infrastructure: boolean }>
  acl_groups?: string[]
}

type AnalysisSource = 'showroom' | 'agnosticv_description' | 'custom_description'

function effectiveAnalysisSource(detail: ItemDetail): AnalysisSource {
  return detail.analysis_source_override === 'agnosticv_description'
    || detail.analysis_source_override === 'custom_description'
    ? detail.analysis_source_override
    : 'showroom'
}

interface Facets {
  workloads: string[]
  agd_configs: string[]
  cloud_providers: string[]
  os_images: string[]
  solutions: string[]
  verticals: string[]
  audience: string[]
  platforms: string[]
  tdps: string[]
}

type ContentFilter = 'unanalyzed' | 'scan_failures' | 'stale' | 'needs_review' | 'retired'

const PAGE_SIZE = 50
const OBJECTIVES_PREVIEW_COUNT = 5

/* ── Helpers ── */

function catalogUrl(ciName: string, namespace: string): string {
  return `https://catalog.demo.redhat.com/catalog?item=${namespace}/${ciName}`
}

const CONTENT_FILTER_LABELS: Record<ContentFilter, string> = {
  unanalyzed: 'Unanalyzed',
  scan_failures: 'Failures',
  stale: 'Stale',
  needs_review: 'Needs Review',
  retired: 'Retired',
}

/* ── Sub-components ── */

function StageToggle({ label, active, onToggle }: { label: string; active: boolean; onToggle: () => void }) {
  return (
    <div
      className={`browse-toggle${active ? ' active' : ''}`}
      onClick={onToggle}
      role="switch"
      aria-checked={active}
      tabIndex={0}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onToggle() } }}
    >
      <div className="browse-toggle-track">
        <div className="browse-toggle-knob" />
      </div>
      <span>{label}</span>
    </div>
  )
}

function Badge({ className, children }: { className: string; children: React.ReactNode }) {
  return <span className={`browse-badge ${className}`}>{children}</span>
}

function Pill({ variant, children }: { variant: string; children: React.ReactNode }) {
  return <span className={`browse-pill browse-pill--${variant}`}>{children}</span>
}

function SectionLabel({ color, children }: { color: string; children: React.ReactNode }) {
  return <div className={`browse-section-label browse-section-label--${color}`}>{children}</div>
}

function CollapsibleSection({
  label,
  color,
  count,
  children,
}: {
  label: string
  color: string
  count?: number
  children: React.ReactNode
}) {
  const [open, setOpen] = useState(false)
  return (
    <div className="browse-card-section">
      <div
        className="browse-section-toggle"
        onClick={() => setOpen(!open)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOpen(!open) } }}
      >
        <SectionLabel color={color}>
          <span className="browse-toggle-caret" style={open ? { transform: 'rotate(90deg)' } : undefined}>&#9654;</span>
          {label}
          {count != null && <span className="browse-section-count">{count}</span>}
        </SectionLabel>
      </div>
      {open && <div className="browse-section-body">{children}</div>}
    </div>
  )
}

/* ── Curator Drawer ── */

function CuratorDrawer({
  ciName,
  babylonOnlyActions,
  detail,
  newTag,
  onNewTagChange,
  onAddTag,
  onRemoveTag,
  noteText,
  onNoteChange,
  onNoteSave,
  curatedDuration,
  onDurationChange,
  onDurationSave,
  overrideUrl,
  onOverrideUrlChange,
  onOverrideUrlSave,
  analysisSource,
  onAnalysisSourceChange,
  customDescription,
  onCustomDescriptionChange,
  onAnalysisSourceSave,
  jobError,
  contentPath,
  onContentPathChange,
  onContentPathSave,
  flagged,
  onFlag,
  hidden,
  hiddenBy,
  hiddenStatus,
  hiddenError,
  onToggleHidden,
  onRetryHidden,
  analyzing,
  onAnalyze,
  onClose,
}: {
  ciName: string
  detail: ItemDetail
  newTag: string
  onNewTagChange: (val: string) => void
  onAddTag: () => void
  onRemoveTag: (tagId: number) => void
  noteText: string
  onNoteChange: (val: string) => void
  onNoteSave: () => void
  curatedDuration: string
  onDurationChange: (val: string) => void
  onDurationSave: () => void
  overrideUrl: string
  onOverrideUrlChange: (val: string) => void
  onOverrideUrlSave: () => Promise<void>
  analysisSource: AnalysisSource
  onAnalysisSourceChange: (val: AnalysisSource) => void
  customDescription: string
  onCustomDescriptionChange: (val: string) => void
  onAnalysisSourceSave: () => Promise<void>
  jobError: string
  contentPath: string
  onContentPathChange: (val: string) => void
  onContentPathSave: () => Promise<void>
  flagged: boolean
  onFlag: () => void
  hidden: boolean
  hiddenBy: string | null
  hiddenStatus: AdvisorVisibilityStatus
  hiddenError: string
  onToggleHidden: () => void
  onRetryHidden: () => void
  analyzing: boolean
  onAnalyze: () => void
  onClose: () => void
  babylonOnlyActions: boolean
}) {
  const [savedUrl, setSavedUrl] = useState(false)
  const [savedPath, setSavedPath] = useState(false)
  const [savedSource, setSavedSource] = useState(false)
  const hideToggle = advisorHideToggle(hidden, hiddenBy, hiddenStatus)
  const [sourceError, setSourceError] = useState('')
  const flashSave = (setter: (v: boolean) => void) => { setter(true); setTimeout(() => setter(false), 1500) }
  const saveAnalysisSource = () => {
    setSourceError('')
    onAnalysisSourceSave()
      .then(() => flashSave(setSavedSource))
      .catch((err: unknown) => setSourceError(
        err instanceof Error ? err.message : 'Could not set the analysis source'))
  }
  return (
    <>
      <div className="browse-drawer-overlay" onClick={onClose} />
      <div className="browse-drawer">
        <div className="browse-drawer-header">
          <div className="browse-drawer-title">Edit: {detail.display_name || ciName}</div>
          <button className="browse-drawer-close" onClick={onClose} aria-label="Close drawer">&times;</button>
        </div>
        <div className="browse-drawer-body">
          {/* Tags */}
          <div className="browse-drawer-field">
            <label className="browse-drawer-label">Tags</label>
            <div className="browse-drawer-tags">
              {detail.tags.map(tag => (
                <span
                  key={tag.id}
                  className="browse-pill browse-pill--curator browse-pill--removable"
                  onClick={() => onRemoveTag(tag.id)}
                  title="Click to remove"
                >
                  {tag.tag_value} &times;
                </span>
              ))}
            </div>
            <div className="browse-drawer-tag-input-row">
              <input
                type="text"
                className="browse-drawer-input"
                value={newTag}
                onChange={(e) => onNewTagChange(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') onAddTag() }}
                placeholder="Add tag..."
              />
              <button className="browse-btn-action" onClick={onAddTag}>Add</button>
            </div>
          </div>

          {/* Notes */}
          <div className="browse-drawer-field">
            <label className="browse-drawer-label">Notes</label>
            <textarea
              className="browse-drawer-textarea"
              value={noteText}
              onChange={(e) => onNoteChange(e.target.value)}
              onBlur={onNoteSave}
              placeholder="Add a note..."
              rows={3}
            />
          </div>

          {babylonOnlyActions && (
            <>
              {/* Curated Duration */}
              <div className="browse-drawer-field">
                <label className="browse-drawer-label">Curated Duration (min)</label>
                <input
                  type="number"
                  className="browse-drawer-input"
                  value={curatedDuration}
                  onChange={(e) => onDurationChange(e.target.value)}
                  onBlur={onDurationSave}
                  onKeyDown={(e) => { if (e.key === 'Enter') onDurationSave() }}
                  placeholder={detail.analysis?.estimated_duration_min ? `${detail.analysis.estimated_duration_min} (AI)` : 'Duration (min)'}
                />
              </div>

              {/* URL Override */}
              <div className="browse-drawer-field">
                <label className="browse-drawer-label">URL Override</label>
                <div className="browse-drawer-input-row">
                  <input
                    type="text"
                    className="browse-drawer-input"
                    value={overrideUrl}
                    onChange={(e) => onOverrideUrlChange(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') onOverrideUrlSave() }}
                    placeholder="Override Showroom URL..."
                  />
                  <button className="browse-btn-action" onClick={() => onOverrideUrlSave().then(() => flashSave(setSavedUrl))}>
                    {savedUrl ? 'Saved' : 'Set URL'}
                  </button>
                </div>
              </div>

              {/* Analysis Source */}
              <div className="browse-drawer-field">
                <label className="browse-drawer-label">Analysis Source</label>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {([
                    ['showroom', 'Showroom (default)', 'Analyzed from the Showroom repo. Refreshes nightly.'],
                    ['agnosticv_description', 'Use catalog description', 'Analyzed from the stored catalog description. Re-analyzed when the description changes.'],
                    ['custom_description', 'Custom description', 'Analyzed once from the text below. Re-run only when you edit it.'],
                  ] as Array<[AnalysisSource, string, string]>).map(([value, label, help]) => (
                    <label key={value} style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
                      <input
                        type="radio"
                        name={`analysis-source-${ciName}`}
                        checked={analysisSource === value}
                        onChange={() => onAnalysisSourceChange(value)}
                      />
                      <span>
                        <span>{label}</span>
                        <span className="browse-drawer-help" style={{ display: 'block', opacity: 0.7, fontSize: '0.85em' }}>{help}</span>
                      </span>
                    </label>
                  ))}
                </div>
                {analysisSource === 'custom_description' && (
                  <textarea
                    className="browse-drawer-textarea"
                    value={customDescription}
                    onChange={(e) => onCustomDescriptionChange(e.target.value)}
                    placeholder="Paste the text to analyze. It runs once when you save."
                    rows={4}
                  />
                )}
                <div className="browse-drawer-input-row">
                  <button className="browse-btn-action" onClick={saveAnalysisSource}>
                    {savedSource ? 'Saved' : 'Set Source'}
                  </button>
                </div>
                {(sourceError || jobError) && (
                  <div role="alert" style={{ color: 'var(--pf-t--global--text--color--status--danger--default, #c9190b)', fontSize: '0.9em' }}>
                    {sourceError || jobError}
                  </div>
                )}
              </div>

              {/* Content Path */}
              <div className="browse-drawer-field">
                <label className="browse-drawer-label">Content Path</label>
                <div className="browse-drawer-input-row">
                  <input
                    type="text"
                    className="browse-drawer-input"
                    value={contentPath}
                    onChange={(e) => onContentPathChange(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') onContentPathSave() }}
                    placeholder="Content path (e.g. docs/labs/)"
                  />
                  <button className="browse-btn-action" onClick={() => onContentPathSave().then(() => flashSave(setSavedPath))}>
                    {savedPath ? 'Saved' : 'Set Path'}
                  </button>
                </div>
              </div>
            </>
          )}

          {/* Actions */}
          <div className="browse-drawer-actions">
            {hiddenBy && !hidden && (
              <div className="browse-drawer-help" style={{ opacity: 0.7, fontSize: '0.85em' }}>
                Hidden from Advisor by {hiddenBy}.
              </div>
            )}
            {hiddenError && (
              <div role="alert" style={{ color: 'var(--pf-t--global--text--color--status--danger--default, #c9190b)', fontSize: '0.9em' }}>
                {hiddenError}
              </div>
            )}
            <button
              className="browse-btn-action"
              onClick={onToggleHidden}
              disabled={hideToggle.disabled}
              title="Hidden items and their whole catalog family leave Advisor results."
            >
              {hideToggle.label}
            </button>
            {hiddenStatus === 'error' && (
              <button className="browse-btn-action" onClick={onRetryHidden}>Retry</button>
            )}
            <button
              className="browse-btn-action"
              onClick={onFlag}
              disabled={flagged}
            >
              {flagged ? 'Flagged for review' : 'Flag for review'}
            </button>
            {babylonOnlyActions && (
              <button
                className="browse-btn-action browse-btn-action--primary"
                onClick={onAnalyze}
                disabled={analyzing}
              >
                {analyzing ? 'Analyzing...' : 'Re-analyze'}
              </button>
            )}
          </div>
        </div>
      </div>
    </>
  )
}

/* ── Main component ── */

export function BrowsePage() {
  const auth = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const location = useLocation()

  // Filter state
  const [search, setSearch] = useState(searchParams.get('search') || '')
  const [showDev, setShowDev] = useState((auth.isCurator || auth.isAdmin) && (searchParams.get('stage')?.includes('dev') || false))
  const [showEvent, setShowEvent] = useState((auth.isCurator || auth.isAdmin) && (searchParams.get('stage')?.includes('event') || false))
  const [cloudProvider, setCloudProvider] = useState(searchParams.get('cloud_provider') || '')
  const [agdConfig, setAgdConfig] = useState(searchParams.get('agd_config') || '')
  const [selectedWorkloads, setSelectedWorkloads] = useState<string[]>(
    searchParams.get('workloads')?.split(',').filter(Boolean) || []
  )
  const [contentFilter, setContentFilter] = useState<ContentFilter | ''>(
    (searchParams.get('content_filter') as ContentFilter) || ''
  )
  const [formats, setFormats] = useState<Set<ContentFormat>>(
    () => new Set(
      searchParams.get('format') === 'architecture' ? ['architecture'] as ContentFormat[]
        : searchParams.get('format') === 'all' ? ['hands_on', 'architecture'] as ContentFormat[]
        : ['hands_on'] as ContentFormat[]
    )
  )
  const toggleFormat = (format: ContentFormat) => {
    setFormats(prev => {
      const next = new Set(prev)
      if (next.has(format)) next.delete(format)
      else next.add(format)
      return next.size === 0 ? new Set<ContentFormat>(['hands_on']) : next
    })
  }
  const [selectedSolutions, setSelectedSolutions] = useState<string[]>(
    searchParams.get('solutions')?.split(',').filter(Boolean) || [])
  const [selectedVerticals, setSelectedVerticals] = useState<string[]>(
    searchParams.get('verticals')?.split(',').filter(Boolean) || [])
  const [selectedAudience, setSelectedAudience] = useState<string[]>(
    searchParams.get('audience')?.split(',').filter(Boolean) || [])
  const [selectedDifficulty, setSelectedDifficulty] = useState<string>(
    searchParams.get('difficulty') || '')
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>(
    searchParams.get('platform')?.split(',').filter(Boolean) || [])
  const [selectedTdps, setSelectedTdps] = useState<string[]>(
    searchParams.get('tdp')?.split(',').filter(Boolean) || [])
  const [page, setPage] = useState(Number(searchParams.get('page')) || 1)

  useEffect(() => {
    if ((location.state as { reset?: number } | null)?.reset && !searchParams.toString()) {
      setSearch('')
      setShowDev(false)
      setShowEvent(false)
      setCloudProvider('')
      setAgdConfig('')
      setSelectedWorkloads([])
      setContentFilter('')
      setFormats(new Set<ContentFormat>(['hands_on']))
      setSelectedSolutions([])
      setSelectedVerticals([])
      setSelectedAudience([])
      setSelectedDifficulty('')
      setSelectedPlatforms([])
      setSelectedTdps([])
      setPage(1)
    }
  }, [location.state, searchParams])

  // Data state
  const [items, setItems] = useState<CatalogItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [facets, setFacets] = useState<Facets | null>(null)
  const [labelCounts, setLabelCounts] = useState<CatalogLabelCounts | null>(null)

  // Expanded card state
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set())
  const [itemDetails, setItemDetails] = useState<Record<string, ItemDetail>>({})
  const [objectivesExpanded, setObjectivesExpanded] = useState<Set<string>>(new Set())

  // Curator editing state
  const [drawerItem, setDrawerItem] = useState<string | null>(null)
  const [drawerVisibility, setDrawerVisibility] = useState<AdvisorVisibilityStatus>('loading')
  const [hiddenSaveError, setHiddenSaveError] = useState('')
  const drawerRequestRef = useRef<string | null>(null)
  // Base components merged into a published CI are hidden from Performance
  // and Non-Prod, so Browse is where curators start their retirement.
  const [retireItem, setRetireItem] = useState<WorkflowItem | null>(null)
  const [newTags, setNewTags] = useState<Record<string, string>>({})
  const [noteTexts, setNoteTexts] = useState<Record<string, string>>({})
  const [contentPaths, setContentPaths] = useState<Record<string, string>>({})
  const [overrideUrls, setOverrideUrls] = useState<Record<string, string>>({})
  const [analysisSources, setAnalysisSources] = useState<Record<string, AnalysisSource>>({})
  const [customDescriptions, setCustomDescriptions] = useState<Record<string, string>>({})
  const [analysisJobErrors, setAnalysisJobErrors] = useState<Record<string, string>>({})
  const [curatedDurations, setCuratedDurations] = useState<Record<string, string>>({})
  const [flaggedItems, setFlaggedItems] = useState<Set<string>>(new Set())
  const [analyzing, setAnalyzing] = useState<string | null>(null)

  const searchTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const searchRef = useRef(search)
  const requestRef = useRef(0)
  searchRef.current = search
  // Polling callbacks outlive the render they started in; read the latest
  // page and fetch function through refs so a job finishing late cannot
  // refresh the list with a stale page or stale filters.
  const pageRef = useRef(page)
  pageRef.current = page

  // Load facets
  useEffect(() => {
    api.getCatalogFacets().then(data => setFacets(data as Facets)).catch(() => {})
  }, [])

  const buildStageString = useCallback(() => {
    const stages = ['prod']
    if (showDev) stages.push('dev')
    if (showEvent) stages.push('event')
    return stages.join(',')
  }, [showDev, showEvent])

  const fetchItems = useCallback(async (targetPage: number, searchOverride?: string) => {
    // Only the latest request may update state, so a slow earlier response
    // can't overwrite results for the current filters.
    const reqId = ++requestRef.current
    setLoading(true)
    try {
      const searchVal = searchOverride !== undefined ? searchOverride : searchRef.current
      const params: Record<string, string | number> = {
        stage: buildStageString(),
        limit: PAGE_SIZE,
        offset: (targetPage - 1) * PAGE_SIZE,
      }
      const effectiveFormats = new Set(formats)
      if (selectedSolutions.length > 0 || selectedVerticals.length > 0) effectiveFormats.add('architecture')
      params.content_type = contentTypeParam(effectiveFormats)
      if (searchVal) params.search = searchVal
      if (cloudProvider) params.cloud_provider = cloudProvider
      if (agdConfig) params.agd_config = agdConfig
      if (selectedWorkloads.length > 0) params.workloads = selectedWorkloads.join(',')
      if (selectedSolutions.length > 0) params.solutions = selectedSolutions.join(',')
      if (selectedVerticals.length > 0) params.verticals = selectedVerticals.join(',')
      if (selectedAudience.length > 0) params.audience = selectedAudience.join(',')
      if (selectedDifficulty) params.difficulty = selectedDifficulty
      if (selectedPlatforms.length > 0) params.platform = [...selectedPlatforms].sort().join(',')
      if (selectedTdps.length > 0) params.tdp = [...selectedTdps].sort().join(',')
      if (contentFilter && contentFilter !== 'retired') params.content_filter = contentFilter
      if (contentFilter === 'retired') (params as Record<string, unknown>).include_retired = 'only'

      const data = await api.listCatalog(params as Parameters<typeof api.listCatalog>[0])
      if (reqId !== requestRef.current) return
      setItems(data.items as CatalogItem[])
      setTotal(data.total)
      setLabelCounts(data.label_counts)
    } catch (err) {
      if (reqId !== requestRef.current) return
      console.error('Failed to load catalog:', err)
    }
    setLoading(false)
  }, [buildStageString, cloudProvider, agdConfig, selectedWorkloads, selectedSolutions, selectedVerticals, selectedAudience, selectedDifficulty, selectedPlatforms, selectedTdps, contentFilter, formats])
  const fetchItemsRef = useRef(fetchItems)
  fetchItemsRef.current = fetchItems

  // Sync URL params
  useEffect(() => {
    const params: Record<string, string> = {}
    if (search) params.search = search
    const stage = buildStageString()
    if (stage !== 'prod') params.stage = stage
    if (cloudProvider) params.cloud_provider = cloudProvider
    if (agdConfig) params.agd_config = agdConfig
    if (selectedWorkloads.length > 0) params.workloads = selectedWorkloads.join(',')
    if (selectedSolutions.length > 0) params.solutions = selectedSolutions.join(',')
    if (selectedVerticals.length > 0) params.verticals = selectedVerticals.join(',')
    if (selectedAudience.length > 0) params.audience = selectedAudience.join(',')
    if (selectedDifficulty) params.difficulty = selectedDifficulty
    if (selectedPlatforms.length > 0) params.platform = [...selectedPlatforms].sort().join(',')
    if (selectedTdps.length > 0) params.tdp = [...selectedTdps].sort().join(',')
    const showsArchitecture = formats.has('architecture')
    const showsHandsOn = formats.has('hands_on')
    if (showsArchitecture) params.format = showsHandsOn ? 'all' : 'architecture'
    if (contentFilter) params.content_filter = contentFilter
    if (page > 1) params.page = String(page)
    setSearchParams(params, { replace: true })
  }, [search, buildStageString, cloudProvider, agdConfig, selectedWorkloads, selectedSolutions, selectedVerticals, selectedAudience, selectedDifficulty, selectedPlatforms, selectedTdps, formats, contentFilter, page, setSearchParams])

  // Fetch on filter change
  useEffect(() => {
    setPage(1)
    fetchItems(1)
  }, [fetchItems])

  // Fetch on page change
  useEffect(() => {
    fetchItems(page)
  }, [page]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleSearchChange = (value: string) => {
    setSearch(value)
    if (searchTimerRef.current) clearTimeout(searchTimerRef.current)
    searchTimerRef.current = setTimeout(() => {
      setPage(1)
      fetchItems(1, value)
    }, 300)
  }

  const totalPages = Math.ceil(total / PAGE_SIZE)

  // Active filter chips
  const activeFilters: Array<{ label: string; onRemove: () => void }> = []
  if (cloudProvider) activeFilters.push({ label: cloudProvider, onRemove: () => setCloudProvider('') })
  if (agdConfig) activeFilters.push({ label: agdConfig, onRemove: () => setAgdConfig('') })
  selectedWorkloads.forEach(wl => {
    activeFilters.push({ label: wl, onRemove: () => setSelectedWorkloads(prev => prev.filter(w => w !== wl)) })
  })
  selectedSolutions.forEach(s => {
    activeFilters.push({ label: s, onRemove: () => setSelectedSolutions(prev => prev.filter(v => v !== s)) })
  })
  selectedVerticals.forEach(v => {
    activeFilters.push({ label: v, onRemove: () => setSelectedVerticals(prev => prev.filter(x => x !== v)) })
  })
  selectedAudience.forEach(a => {
    activeFilters.push({ label: a, onRemove: () => setSelectedAudience(prev => prev.filter(x => x !== a)) })
  })
  if (selectedDifficulty) {
    activeFilters.push({ label: selectedDifficulty, onRemove: () => setSelectedDifficulty('') })
  }
  selectedPlatforms.forEach(p => {
    activeFilters.push({ label: `Platform: ${labelDisplay(p)}`, onRemove: () => setSelectedPlatforms(prev => prev.filter(x => x !== p)) })
  })
  selectedTdps.forEach(t => {
    activeFilters.push({ label: `TDP: ${labelDisplay(t)}`, onRemove: () => setSelectedTdps(prev => prev.filter(x => x !== t)) })
  })
  if (formats.has('architecture')) {
    activeFilters.push({ label: 'Architectures', onRemove: () => toggleFormat('architecture') })
  }
  if (contentFilter) {
    activeFilters.push({ label: CONTENT_FILTER_LABELS[contentFilter], onRemove: () => setContentFilter('') })
  }

  const clearAllFilters = () => {
    setCloudProvider('')
    setAgdConfig('')
    setSelectedWorkloads([])
    setSelectedSolutions([])
    setSelectedVerticals([])
    setSelectedAudience([])
    setSelectedDifficulty('')
    setSelectedPlatforms([])
    setSelectedTdps([])
    setFormats(new Set<ContentFormat>(['hands_on']))
    setContentFilter('')
  }

  /* ── Expand / collapse ── */

  const handleExpand = async (ciName: string) => {
    const next = new Set(expandedItems)
    if (next.has(ciName)) {
      next.delete(ciName)
      setExpandedItems(next)
      return
    }
    next.add(ciName)
    setExpandedItems(next)
    if (!itemDetails[ciName]) {
      const detail = await api.getCatalogItem(ciName) as ItemDetail
      setItemDetails(prev => ({ ...prev, [ciName]: detail }))
      setNoteTexts(prev => ({ ...prev, [ciName]: detail.analysis?.notes || '' }))
      setContentPaths(prev => ({ ...prev, [ciName]: detail.content_path || '' }))
      setOverrideUrls(prev => ({ ...prev, [ciName]: detail.showroom_url_override || '' }))
      setCuratedDurations(prev => ({
        ...prev,
        [ciName]: detail.analysis?.curated_duration_min != null ? String(detail.analysis.curated_duration_min) : '',
      }))
      if (detail.analysis?.enrichment_review_needed) {
        setFlaggedItems(prev => new Set(prev).add(ciName))
      }
    }
  }

  /* ── Curator actions ── */

  const handleAnalyze = async (ciName: string) => {
    setAnalyzing(ciName)
    const { job_id } = await api.analyzeSingle(ciName)
    const poll = async () => {
      const result = await api.getJobStatus(job_id)
      if (result.status === 'complete' || result.status === 'failed') {
        setAnalyzing(null)
        fetchItemsRef.current(pageRef.current)
        if (expandedItems.has(ciName)) {
          const detail = await api.getCatalogItem(ciName) as ItemDetail
          setItemDetails(prev => ({ ...prev, [ciName]: detail }))
        }
      } else {
        setTimeout(poll, 3000)
      }
    }
    setTimeout(poll, 3000)
  }

  const handleAddTag = async (ciName: string) => {
    const tag = (newTags[ciName] || '').trim()
    if (!tag) return
    await api.addTag(ciName, 'label', tag)
    setNewTags(prev => ({ ...prev, [ciName]: '' }))
    const detail = await api.getCatalogItem(ciName) as ItemDetail
    setItemDetails(prev => ({ ...prev, [ciName]: detail }))
  }

  const handleRemoveTag = async (ciName: string, tagId: number) => {
    await api.removeTag(ciName, tagId)
    const detail = await api.getCatalogItem(ciName) as ItemDetail
    setItemDetails(prev => ({ ...prev, [ciName]: detail }))
  }

  const handleSaveNote = async (ciName: string) => {
    await api.setNote(ciName, noteTexts[ciName] || '')
  }

  const handleSetContentPath = async (ciName: string) => {
    const path = contentPaths[ciName]?.trim() || null
    await api.setContentPath(ciName, path)
    const detail = await api.getCatalogItem(ciName) as ItemDetail
    setItemDetails(prev => ({ ...prev, [ciName]: detail }))
  }

  const handleOverrideUrl = async (ciName: string) => {
    const url = overrideUrls[ciName]?.trim()
    if (!url) return
    await api.overrideUrl(ciName, url)
    const detail = await api.getCatalogItem(ciName) as ItemDetail
    setItemDetails(prev => ({ ...prev, [ciName]: detail }))
  }

  const handleSetAnalysisSource = async (ciName: string) => {
    setAnalysisJobErrors(prev => ({ ...prev, [ciName]: '' }))
    const detail = itemDetails[ciName]
    const source = analysisSources[ciName] ?? (detail ? effectiveAnalysisSource(detail) : 'showroom')
    const custom = customDescriptions[ciName] ?? detail?.custom_description ?? ''
    const { job_id } = await api.setAnalysisSource(
      ciName, source, source === 'custom_description' ? custom.trim() : undefined)
    const refreshed = await api.getCatalogItem(ciName) as ItemDetail
    setItemDetails(prev => ({ ...prev, [ciName]: refreshed }))
    const poll = async () => {
      const result = await api.getJobStatus(job_id)
      if (result.status === 'complete' || result.status === 'failed') {
        if (result.status === 'failed') {
          setAnalysisJobErrors(prev => ({
            ...prev, [ciName]: result.error || 'The analysis job failed',
          }))
        }
        fetchItemsRef.current(pageRef.current)
        if (expandedItems.has(ciName)) {
          const detail = await api.getCatalogItem(ciName) as ItemDetail
          setItemDetails(prev => ({ ...prev, [ciName]: detail }))
        }
      } else {
        setTimeout(poll, 3000)
      }
    }
    setTimeout(poll, 3000)
  }

  const handleSetDuration = async (ciName: string) => {
    const val = curatedDurations[ciName]?.trim()
    const durationMin = val ? parseInt(val, 10) : null
    if (val && isNaN(durationMin!)) return
    await api.setCuratedDuration(ciName, durationMin)
  }

  const handleFlag = async (ciName: string) => {
    await api.flagItem(ciName)
    setFlaggedItems(prev => new Set(prev).add(ciName))
    fetchItems(page)
  }

  const refreshDrawerVisibility = async (ciName: string) => {
    // Only the CURRENT drawer request may unlock the toggle. A late response
    // for a drawer the curator already left must not.
    drawerRequestRef.current = ciName
    setDrawerVisibility('loading')
    try {
      const detail = await api.getCatalogItem(ciName) as ItemDetail
      setItemDetails(prev => ({ ...prev, [ciName]: detail }))
      if (drawerRequestRef.current === ciName) setDrawerVisibility('ready')
    } catch {
      if (drawerRequestRef.current === ciName) setDrawerVisibility('error')
    }
  }

  const handleToggleHidden = async (ciName: string) => {
    const next = !itemDetails[ciName]?.hidden_from_advisor
    setHiddenSaveError('')
    try {
      await api.setHiddenFromAdvisor(ciName, next)
      fetchItems(page)
      await refreshDrawerVisibility(ciName)
    } catch (err) {
      setHiddenSaveError(err instanceof Error ? err.message : 'Could not save Advisor visibility')
      // Reload the true visibility, then keep the toggle locked behind Retry.
      await refreshDrawerVisibility(ciName)
      setDrawerVisibility('error')
    }
  }

  const handleOpenDrawer = async (ciName: string) => {
    setDrawerItem(ciName)
    setHiddenSaveError('')
    // Family visibility can change through another item's flag; read it fresh.
    await refreshDrawerVisibility(ciName)
  }

  /* ── Render ── */

  const drawerDetail = drawerItem ? itemDetails[drawerItem] : null

  return (
    <div className="browse-layout">
      {/* ── Top Bar: search + stage toggles + count ── */}
      <div className="browse-toolbar">
        <input
          type="text"
          className="browse-search"
          placeholder="Search by name or CI..."
          value={search}
          onChange={(e) => handleSearchChange(e.target.value)}
        />

        {/* Active filter chips */}
        {activeFilters.length > 0 && (
          <>
            <div className="browse-toolbar-divider" />
            {activeFilters.map(f => (
              <span key={f.label} className="browse-chip" onClick={f.onRemove}>
                {f.label} <span className="browse-chip-x">&times;</span>
              </span>
            ))}
            <button className="browse-chip browse-chip--clear" onClick={clearAllFilters}>
              Clear all
            </button>
          </>
        )}

        <span className="browse-item-count">{total} items</span>
      </div>

      {/* ── Content area: filter sidebar + item list ── */}
      <div className="browse-content">
        {/* Filter sidebar */}
        <div className="browse-filter-sidebar">
          {/* Content Type */}
          <div className="browse-filter-group">
            <div className="browse-filter-group-label">Content Type</div>
            <StageToggle label="Hands-on Labs" active={formats.has('hands_on')} onToggle={() => toggleFormat('hands_on')} />
            <StageToggle label="Architectures" active={formats.has('architecture')} onToggle={() => toggleFormat('architecture')} />
          </div>

          {/* Stage — curator/admin only; prod is always shown */}
          {(auth.isCurator || auth.isAdmin) && (
            <CollapsibleFilterGroup title="Stage" activeCount={(showDev ? 1 : 0) + (showEvent ? 1 : 0)}>
              <StageToggle label="dev" active={showDev} onToggle={() => setShowDev(!showDev)} />
              <StageToggle label="event" active={showEvent} onToggle={() => setShowEvent(!showEvent)} />
            </CollapsibleFilterGroup>
          )}

          {/* Platform / Technical Decision Point — Babylon catalog labels */}
          <LabelFilterGroup
            title="Platform"
            options={labelCounts?.platforms ?? []}
            selected={new Set(selectedPlatforms)}
            onToggle={v => setSelectedPlatforms(toggleValue(selectedPlatforms, v))}
            onClear={() => setSelectedPlatforms([])}
          />
          <LabelFilterGroup
            title="Technical Decision Point"
            options={labelCounts?.tdps ?? []}
            selected={new Set(selectedTdps)}
            onToggle={v => setSelectedTdps(toggleValue(selectedTdps, v))}
            onClear={() => setSelectedTdps([])}
          />

          {/* Audience & Difficulty — AI-derived, shared across both content types */}
          <CollapsibleFilterGroup title="Audience & Difficulty" note="AI-derived from content analysis"
            activeCount={selectedAudience.length + (selectedDifficulty ? 1 : 0)}>
            <WorkloadMultiSelect options={facets?.audience || []} selected={selectedAudience} onChange={setSelectedAudience} placeholder="Select audience..." />
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', margin: '8px 0 4px' }}>Difficulty</div>
            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
              {(['beginner', 'intermediate', 'advanced'] as const).map(d => (
                <button
                  key={d}
                  className={`browse-curator-pill${selectedDifficulty === d ? ' active' : ''}`}
                  onClick={() => setSelectedDifficulty(selectedDifficulty === d ? '' : d)}
                >
                  {d.charAt(0).toUpperCase() + d.slice(1)}
                </button>
              ))}
            </div>
          </CollapsibleFilterGroup>

          {/* Architecture Filters */}
          <CollapsibleFilterGroup title="Architectures" note="Architecture items only"
            activeCount={selectedSolutions.length + selectedVerticals.length}>
            <WorkloadMultiSelect options={facets?.solutions || []} selected={selectedSolutions} onChange={setSelectedSolutions} placeholder="Select solutions..." />
            <WorkloadMultiSelect options={facets?.verticals || []} selected={selectedVerticals} onChange={setSelectedVerticals} placeholder="Select verticals..." />
          </CollapsibleFilterGroup>

          {/* Lab Infrastructure — AgnosticD v2 only */}
          <CollapsibleFilterGroup title="Hands-on Labs" note="AgnosticD v2 hands-on lab items only"
            activeCount={(cloudProvider ? 1 : 0) + selectedWorkloads.length + (agdConfig ? 1 : 0)}>
            <select
              className="browse-filter-select"
              value={cloudProvider}
              onChange={(e) => setCloudProvider(e.target.value)}
            >
              <option value="">All cloud providers</option>
              {facets?.cloud_providers.map(cp => (
                <option key={cp} value={cp}>{cp}</option>
              ))}
            </select>
            <WorkloadMultiSelect
              options={facets?.workloads || []}
              selected={selectedWorkloads}
              onChange={setSelectedWorkloads}
            />
            <select
              className="browse-filter-select"
              value={agdConfig}
              onChange={(e) => setAgdConfig(e.target.value)}
            >
              <option value="">All configs</option>
              {facets?.agd_configs?.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </CollapsibleFilterGroup>

          {/* Curator filters — curator/admin only */}
          {(auth.isCurator || auth.isAdmin) && (
            <CollapsibleFilterGroup title="Curator Tools" activeCount={contentFilter ? 1 : 0}>
              <div className="browse-curator-pills">
                {(['unanalyzed', 'scan_failures', 'stale', 'needs_review', 'retired'] as ContentFilter[]).map(cf => (
                  <button
                    key={cf}
                    className={`browse-curator-pill${contentFilter === cf ? ' active' : ''}`}
                    onClick={() => setContentFilter(contentFilter === cf ? '' : cf)}
                  >
                    {CONTENT_FILTER_LABELS[cf]}
                  </button>
                ))}
              </div>
            </CollapsibleFilterGroup>
          )}
        </div>

        {/* Item list */}
        <div className="browse-list">
        {loading ? (
          <div className="browse-loading">Loading...</div>
        ) : (
          <>
            {items.map(item => {
              const key = itemKey(item)
              const isExpanded = expandedItems.has(key)
              const detail = itemDetails[key]
              const isZt = isZtItem(item)
              const isArch = isArchitecture(item)

              return (
                <div
                  key={key}
                  className={`browse-item${isExpanded ? ' expanded' : ''}`}
                  style={item.retired_at ? { opacity: 0.6 } : undefined}
                >
                  {/* ── Row header ── */}
                  <div className="browse-item-header">
                    <div className="browse-item-header-left">
                      <div
                        className="browse-item-title"
                        onClick={() => handleExpand(key)}
                        role="button"
                        tabIndex={0}
                        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); handleExpand(key) } }}
                      >
                        <span className="browse-expand-icon">{isExpanded ? '▼' : '▶'}</span>
                        {item.display_name || item.ci_name}
                        {!isArch && item.stage && item.stage !== 'prod' && (
                          <Badge className={item.stage === 'dev' ? 'badge-dev' : 'badge-event'}>
                            {item.stage.toUpperCase()}
                          </Badge>
                        )}
                        {isZt && <Badge className="badge-zt">ZT</Badge>}
                        {!isArch && item.is_agd_v2 && <Badge className="badge-v2">v2</Badge>}
                        {isArch && <Badge className="badge-v2">{assetTypeLabel(item.asset_type)}</Badge>}
                        {!isArch && item.scan_status === 'failed' && <Badge className="badge-failed">FAILED</Badge>}
                        {item.enrichment_review_needed && <Badge className="badge-review">needs review</Badge>}
                        {item.advisor_hidden && <Badge className="badge-hidden">HIDDEN FROM ADVISOR</Badge>}
                        {item.retired_at && (
                          <Badge className="badge-retired">RETIRED {new Date(item.retired_at).toLocaleDateString()}</Badge>
                        )}
                        {!item.retired_at && isRecommended(item.workflow_status) && (
                          <Badge className="badge-retired">RETIREMENT RECOMMENDED</Badge>
                        )}
                        {!item.retired_at && isInProgress(item.workflow_status) && (
                          <Badge className="badge-retired">
                            {item.retirement_target_date
                              ? `RETIRING ${fmtTargetDate(item.retirement_target_date)!.toUpperCase()}`
                              : 'RETIREMENT IN PROGRESS'}
                          </Badge>
                        )}
                      </div>
                      <div className="browse-item-ci">
                        {isArch ? architectureSubline(item) : `${item.ci_name ?? item.pa_name} · ${item.category}`}
                      </div>
                    </div>
                    {(auth.isCurator || auth.isAdmin) && isExpanded && detail && (
                      <button className="browse-btn-action" onClick={() => handleOpenDrawer(key)}>
                        Edit
                      </button>
                    )}
                    {(auth.isCurator || auth.isAdmin) && isExpanded && retirementBaseName(item) && (
                      <button
                        className="browse-btn-action"
                        onClick={() => setRetireItem({
                          catalog_base_name: retirementBaseName(item)!,
                          display_name: item.display_name,
                          retired_at: item.retired_at,
                        })}
                      >
                        Retire
                      </button>
                    )}
                  </div>

                  {/* ── Expanded card body ── */}
                  {isExpanded && detail && (
                    <div className="browse-item-body" onClick={(e) => e.stopPropagation()}>
                      {/* Scan Error */}
                      {detail.scan_status === 'failed' && (
                        <div className="browse-scan-error">
                          <div className="browse-scan-error-title">
                            Scan Error{detail.scan_error_class ? `: ${detail.scan_error_class}` : ''}
                          </div>
                          <div className="browse-scan-error-text">
                            {detail.scan_error || 'No error details available'}
                          </div>
                          {detail.scan_failed_at && (
                            <div className="browse-scan-error-time">
                              Failed: {new Date(detail.scan_failed_at).toLocaleString()}
                            </div>
                          )}
                        </div>
                      )}

                      {/* 1. Description */}
                      <div>
                        {detail.analysis?.content_type && (
                          <div className="browse-type-line">
                            <span className="browse-type-val">{detail.analysis.content_type}</span>
                            {detail.analysis.difficulty && (
                              <><span className="browse-type-sep">&middot;</span><span>{detail.analysis.difficulty}</span></>
                            )}
                            {(detail.analysis.curated_duration_min || detail.analysis.estimated_duration_min) && (
                              <><span className="browse-type-sep">&middot;</span><span>
                                ~{detail.analysis.curated_duration_min || detail.analysis.estimated_duration_min} min
                                {detail.analysis.curated_duration_min ? ' (curated)' : ' (AI estimate)'}
                              </span></>
                            )}
                          </div>
                        )}
                        {detail.analysis?.summary && (
                          <p className="browse-description">{detail.analysis.summary}</p>
                        )}
                        {detail.content_owner && (
                          <p className="browse-content-owner">
                            Content from{' '}
                            <a className="browse-content-owner-link"
                               href={`/browse?search=${encodeURIComponent(detail.content_owner)}${
                                 detail.stage === 'dev' || detail.stage === 'event'
                                   ? `&stage=${encodeURIComponent(detail.stage)}` : ''}`}>
                              {detail.content_owner}
                            </a>
                          </p>
                        )}
                      </div>

                      {/* 2. Learning Objectives */}
                      {detail.analysis?.learning_objectives_json && (() => {
                        const lo = detail.analysis.learning_objectives_json
                        const allObjectives = [...(lo.stated || []), ...(lo.inferred || [])]
                        if (allObjectives.length === 0) return null
                        const showAll = objectivesExpanded.has(key)
                        const visible = showAll ? allObjectives : allObjectives.slice(0, OBJECTIVES_PREVIEW_COUNT)
                        const remaining = allObjectives.length - OBJECTIVES_PREVIEW_COUNT
                        return (
                          <div>
                            <SectionLabel color="blue">Learning Objectives</SectionLabel>
                            <ul className="browse-objectives">
                              {visible.map((obj, i) => <li key={i}>{obj}</li>)}
                            </ul>
                            {remaining > 0 && !showAll && (
                              <button
                                className="browse-objectives-more"
                                onClick={() => setObjectivesExpanded(prev => new Set(prev).add(key))}
                              >
                                Show {remaining} more...
                              </button>
                            )}
                            {showAll && allObjectives.length > OBJECTIVES_PREVIEW_COUNT && (
                              <button
                                className="browse-objectives-more"
                                onClick={() => setObjectivesExpanded(prev => { const s = new Set(prev); s.delete(key); return s })}
                              >
                                Show less
                              </button>
                            )}
                          </div>
                        )
                      })()}

                      {/* 3. Content Analysis */}
                      {detail.analysis && (detail.analysis.products_json?.length || detail.analysis.topics_json?.length) ? (
                        <div className="browse-card-section">
                          <SectionLabel color="purple">Content Analysis</SectionLabel>
                          {detail.analysis.products_json && detail.analysis.products_json.length > 0 && (
                            <div className="browse-pill-group">
                              <div className="browse-pill-sublabel">Products</div>
                              <div className="browse-pill-row">
                                {detail.analysis.products_json.map((prod, i) => (
                                  <Pill key={i} variant="product">{prod}</Pill>
                                ))}
                              </div>
                            </div>
                          )}
                          {detail.analysis.topics_json && detail.analysis.topics_json.length > 0 && (
                            <div className="browse-pill-group">
                              <div className="browse-pill-sublabel">Topics</div>
                              <div className="browse-pill-row">
                                {detail.analysis.topics_json.map((topic, i) => (
                                  <Pill key={i} variant="topic">{topic}</Pill>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      ) : null}

                      {/* 3b. Architecture-specific fields */}
                      {isArch && detail.analysis && (
                        (detail.analysis as {use_cases_json?: string[] | null; key_components_json?: string[] | null; solution_areas_json?: string[] | null}).use_cases_json?.length ||
                        (detail.analysis as {use_cases_json?: string[] | null; key_components_json?: string[] | null; solution_areas_json?: string[] | null}).key_components_json?.length ||
                        (detail.analysis as {use_cases_json?: string[] | null; key_components_json?: string[] | null; solution_areas_json?: string[] | null}).solution_areas_json?.length
                      ) ? (() => {
                        const arch = detail.analysis as {use_cases_json?: string[] | null; key_components_json?: string[] | null; solution_areas_json?: string[] | null}
                        return (
                          <div className="browse-card-section">
                            <SectionLabel color="blue">Architecture Details</SectionLabel>
                            {arch.use_cases_json && arch.use_cases_json.length > 0 && (
                              <div className="browse-pill-group">
                                <div className="browse-pill-sublabel">Use Cases</div>
                                <div className="browse-pill-row">
                                  {arch.use_cases_json.map((u, i) => <Pill key={i} variant="topic">{u}</Pill>)}
                                </div>
                              </div>
                            )}
                            {arch.key_components_json && arch.key_components_json.length > 0 && (
                              <div className="browse-pill-group">
                                <div className="browse-pill-sublabel">Key Components</div>
                                <div className="browse-pill-row">
                                  {arch.key_components_json.map((k, i) => <Pill key={i} variant="product">{k}</Pill>)}
                                </div>
                              </div>
                            )}
                            {arch.solution_areas_json && arch.solution_areas_json.length > 0 && (
                              <div className="browse-pill-group">
                                <div className="browse-pill-sublabel">Solution Areas</div>
                                <div className="browse-pill-row">
                                  {arch.solution_areas_json.map((s, i) => <Pill key={i} variant="topic">{s}</Pill>)}
                                </div>
                              </div>
                            )}
                          </div>
                        )
                      })() : null}

                      {/* 4. Modules (collapsible) */}
                      {detail.analysis?.modules_json && detail.analysis.modules_json.length > 0 && (
                        <CollapsibleSection
                          label="Modules"
                          color="amber"
                          count={detail.analysis.modules_json.length}
                        >
                          {detail.analysis.modules_json.map((mod, i) => (
                            <div key={i} className="browse-module-item">
                              <div className="browse-module-title">{mod.title}</div>
                              {mod.topics && mod.topics.length > 0 && (
                                <div className="browse-pill-row">
                                  {mod.topics.map((t, ti) => (
                                    <Pill key={ti} variant="module">{t}</Pill>
                                  ))}
                                </div>
                              )}
                            </div>
                          ))}
                        </CollapsibleSection>
                      )}

                      {/* 5. Infrastructure (collapsible) */}
                      {detail.is_agd_v2 && (
                        <CollapsibleSection label="Workloads & Automation" color="green">
                          <div className="browse-infra-grid">
                            <span className="browse-infra-kv">Config: <strong>{detail.agd_config || '—'}</strong></span>
                            {detail.cloud_provider && detail.cloud_provider !== 'none' && (
                              <span className="browse-infra-kv">Cloud: <strong>{detail.cloud_provider}</strong></span>
                            )}
                            {detail.ocp_version && (
                              <span className="browse-infra-kv">OCP: <strong>{detail.ocp_version}</strong></span>
                            )}
                            {detail.os_image && (
                              <span className="browse-infra-kv">OS: <strong>{detail.os_image}</strong></span>
                            )}
                            {detail.worker_instance_count && (
                              <span className="browse-infra-kv">Workers: <strong>{detail.worker_instance_count}</strong></span>
                            )}
                            {detail.control_plane_instance_count && (
                              <span className="browse-infra-kv">Control plane: <strong>{detail.control_plane_instance_count}</strong></span>
                            )}
                          </div>
                          {detail.workloads && detail.workloads.length > 0 && (
                            <div className="browse-pill-group">
                              <div className="browse-pill-sublabel">Mapped Workloads ({detail.workloads.length})</div>
                              <div className="browse-pill-row">
                                {detail.workloads.map((w, i) => (
                                  w.has_infrastructure
                                    ? <a key={i} href={`/browse/workloads?search=${encodeURIComponent(w.workload_role)}`}
                                         className="browse-pill browse-pill--workload"
                                         style={{ textDecoration: 'none' }} target="_blank" rel="noreferrer">
                                        {w.workload_role}
                                      </a>
                                    : <span key={i} className="browse-pill browse-pill--workload-legacy" title="Legacy v1 workload — no v2 equivalent scanned">
                                        {w.workload_role}
                                      </span>
                                ))}
                              </div>
                            </div>
                          )}
                          {detail.acl_groups && detail.acl_groups.length > 0 && (
                            <div className="browse-infra-access">Access: {detail.acl_groups.join(', ')}</div>
                          )}
                        </CollapsibleSection>
                      )}


                      {/* 7. Curator Tags */}
                      {detail.tags.length > 0 && (
                        <div>
                          <div className="browse-pill-sublabel">Curator Tags</div>
                          <div className="browse-pill-row">
                            {detail.tags.map(tag => (
                              <Pill key={tag.id} variant="curator">{tag.tag_value}</Pill>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* 8. Links */}
                      <div className="browse-links">
                        {isArch ? (
                          <>
                            <a href={safeHref(architectureDetailUrl(item.pa_name))} target="_blank" rel="noopener noreferrer">
                              View Architecture
                            </a>
                            {detail.source_url && (
                              <a href={safeHref(detail.source_url)} target="_blank" rel="noopener noreferrer">
                                Source (.adoc)
                              </a>
                            )}
                          </>
                        ) : (
                          <>
                            {item.ci_name && (
                              <a
                                href={catalogUrl(item.ci_name, item.catalog_namespace || 'babylon-catalog-prod')}
                                target="_blank"
                                rel="noopener noreferrer"
                              >
                                RHDP Catalog
                              </a>
                            )}
                            {item.showroom_url && (
                              <a href={safeHref(item.showroom_ref ? `${item.showroom_url}/tree/${item.showroom_ref}` : item.showroom_url)} target="_blank" rel="noopener noreferrer">
                                Showroom Repo
                              </a>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )
            })}

            <Pagination currentPage={page} totalPages={totalPages} onPageChange={setPage} />
          </>
        )}
      </div>
      </div>{/* end browse-content */}

      {/* ── Curator Drawer ── */}
      {drawerItem && drawerDetail && (
        <CuratorDrawer
          ciName={drawerItem}
          detail={drawerDetail}
          newTag={newTags[drawerItem] || ''}
          onNewTagChange={(val) => setNewTags(prev => ({ ...prev, [drawerItem]: val }))}
          onAddTag={() => handleAddTag(drawerItem)}
          onRemoveTag={(tagId) => handleRemoveTag(drawerItem, tagId)}
          noteText={noteTexts[drawerItem] || ''}
          onNoteChange={(val) => setNoteTexts(prev => ({ ...prev, [drawerItem]: val }))}
          onNoteSave={() => handleSaveNote(drawerItem)}
          curatedDuration={curatedDurations[drawerItem] ?? ''}
          onDurationChange={(val) => setCuratedDurations(prev => ({ ...prev, [drawerItem]: val }))}
          onDurationSave={() => handleSetDuration(drawerItem)}
          overrideUrl={overrideUrls[drawerItem] ?? ''}
          onOverrideUrlChange={(val) => setOverrideUrls(prev => ({ ...prev, [drawerItem]: val }))}
          onOverrideUrlSave={() => handleOverrideUrl(drawerItem)}
          analysisSource={analysisSources[drawerItem] ?? effectiveAnalysisSource(drawerDetail)}
          onAnalysisSourceChange={(val) => setAnalysisSources(prev => ({ ...prev, [drawerItem]: val }))}
          customDescription={customDescriptions[drawerItem] ?? drawerDetail.custom_description ?? ''}
          onCustomDescriptionChange={(val) => setCustomDescriptions(prev => ({ ...prev, [drawerItem]: val }))}
          onAnalysisSourceSave={() => handleSetAnalysisSource(drawerItem)}
          jobError={analysisJobErrors[drawerItem] ?? ''}
          contentPath={contentPaths[drawerItem] ?? ''}
          onContentPathChange={(val) => setContentPaths(prev => ({ ...prev, [drawerItem]: val }))}
          onContentPathSave={() => handleSetContentPath(drawerItem)}
          flagged={flaggedItems.has(drawerItem)}
          onFlag={() => handleFlag(drawerItem)}
          hidden={drawerDetail.hidden_from_advisor ?? false}
          hiddenBy={drawerDetail.advisor_hidden_by ?? null}
          hiddenStatus={drawerVisibility}
          hiddenError={hiddenSaveError}
          onToggleHidden={() => handleToggleHidden(drawerItem)}
          onRetryHidden={() => {
            setHiddenSaveError('')
            void refreshDrawerVisibility(drawerItem)
          }}
          analyzing={analyzing === drawerItem}
          onAnalyze={() => handleAnalyze(drawerItem)}
          onClose={() => setDrawerItem(null)}
          babylonOnlyActions={!isArchitecture(drawerDetail || {})}
        />
      )}

      {retireItem && (
        <WorkflowDrawer item={retireItem} onClose={() => setRetireItem(null)} onChanged={() => fetchItems(page)} />
      )}
    </div>
  )
}
