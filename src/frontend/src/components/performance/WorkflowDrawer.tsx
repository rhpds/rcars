import { useState, useEffect, useRef } from 'react'
import { api } from '../../services/api'
import { StageBrowseLink } from '../StageBrowseLink'
import type { RetirementWorkflow } from '../../services/api'
import { useAuth } from '../../hooks/useAuth'
import { fmt, num, scoreColor } from './ScoreBreakdownPopover'

export interface WorkflowItem {
  catalog_base_name: string
  display_name: string
  // Metrics are absent when the drawer opens from Browse for an item without
  // its own performance row (e.g. a base merged into its published CI).
  provisions?: number
  unique_users?: number
  experiences?: number
  success_ratio?: number
  failure_ratio?: number
  performance_score?: number
  pipeline_touched?: number
  closed_amount?: number
  total_cost?: number
  avg_cost_per_provision?: number
  first_activity?: string | null
  last_activity?: string | null
  retired_at?: string | null
  owners?: Array<{ name: string; email: string }>
  stages?: Array<{ stage: string; ci_name: string; catalog_url: string }>
}

// Dates in the past-retirements list; a missing value reads as unknown rather
// than "Invalid Date".
function historyDate(value?: string | null): string {
  if (!value) return 'unknown date'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

function ReplacementPicker({
  value,
  displayName,
  excludeBaseName,
  onSelect,
}: {
  value: string
  displayName: string
  excludeBaseName: string
  onSelect: (ci: string, name: string) => void
}) {
  const [query, setQuery] = useState(displayName || value)
  const [results, setResults] = useState<Array<{ ci_name: string; display_name: string }>>([])
  const [open, setOpen] = useState(false)
  const [manualMode, setManualMode] = useState(false)
  const debounceRef = useRef<ReturnType<typeof setTimeout>>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const doSearch = (q: string) => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(async () => {
      if (q.length < 2) { setResults([]); return }
      try {
        const data = await api.listCatalog({ search: q, limit: 10 }) as { items: Array<{ content_id: string; ci_name: string | null; display_name: string; base_ci_name?: string | null; is_published?: boolean }> }
        const stripStages = (name: string) => name.replace(/(\.(prod|dev|event|test))+$/, '')
        const byKey = new Map<string, { ci_name: string; display_name: string; isPublished: boolean }>()
        for (const i of data.items) {
          const ciName = i.ci_name || i.content_id
          const stripped = stripStages(ciName)
          const key = stripStages(i.base_ci_name || ciName)
          if (key === excludeBaseName || stripped === excludeBaseName) continue
          const existing = byKey.get(key)
          if (!existing || (i.is_published && !existing.isPublished)) {
            byKey.set(key, { ci_name: stripStages(ciName), display_name: i.display_name, isPublished: !!i.is_published })
          }
        }
        setResults(Array.from(byKey.values()).map(v => ({ ci_name: v.ci_name, display_name: v.display_name })))
        setOpen(true)
      } catch { setResults([]) }
    }, 250)
  }

  if (manualMode) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <input type="text" className="browse-drawer-input" value={value}
            onChange={e => onSelect(e.target.value, displayName)}
            placeholder="CI base name" style={{ fontSize: '12px', flex: 1 }} />
          <input type="text" className="browse-drawer-input" value={displayName}
            onChange={e => onSelect(value, e.target.value)}
            placeholder="Display name" style={{ fontSize: '12px', flex: 1 }} />
        </div>
        <button onClick={() => setManualMode(false)}
          style={{ background: 'none', border: 'none', color: 'var(--text-link)', fontSize: '11px', cursor: 'pointer', padding: 0, textAlign: 'left' }}>
          Search RCARS catalog instead
        </button>
      </div>
    )
  }

  return (
    <div ref={containerRef} style={{ position: 'relative' }}>
      <input
        type="text"
        className="browse-drawer-input"
        value={query}
        onChange={e => { setQuery(e.target.value); doSearch(e.target.value) }}
        onFocus={() => { if (results.length > 0) setOpen(true) }}
        placeholder="Search for replacement CI..."
        style={{ fontSize: '12px' }}
      />
      {open && results.length > 0 && (
        <div style={{
          position: 'absolute', top: '100%', left: 0, right: 0, zIndex: 20, marginTop: '2px',
          background: 'var(--bg-card)', border: '1px solid var(--border-default)',
          borderRadius: 'var(--radius-sm)', boxShadow: 'var(--shadow-elevated)',
          maxHeight: '180px', overflowY: 'auto',
        }}>
          {results.map(r => (
            <div key={r.ci_name}
              onClick={() => { onSelect(r.ci_name, r.display_name); setQuery(r.display_name); setOpen(false) }}
              style={{
                padding: '6px 10px', cursor: 'pointer', fontSize: '12px',
                borderBottom: '1px solid var(--border-subtle)',
                transition: 'background 150ms',
              }}
              onMouseEnter={e => (e.currentTarget.style.background = 'var(--nav-hover-bg)')}
              onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}>
              <div style={{ color: 'var(--text-primary)' }}>{r.display_name}</div>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px', fontFamily: 'var(--ff-mono)' }}>{r.ci_name}</div>
            </div>
          ))}
        </div>
      )}
      <button onClick={() => setManualMode(true)}
        style={{ background: 'none', border: 'none', color: 'var(--text-muted)', fontSize: '11px', cursor: 'pointer', padding: '2px 0 0', textAlign: 'left' }}>
        Not in RCARS? Enter manually
      </button>
    </div>
  )
}

function StepperStep({
  title,
  complete,
  active,
  pending: _pending,
  auto,
  optional,
  completedAt,
  completedBy,
  action,
  children,
}: {
  title: string
  complete: boolean
  active: boolean
  pending: boolean
  auto?: boolean
  optional?: boolean
  completedAt?: string | null
  completedBy?: string | null
  action?: React.ReactNode
  children?: React.ReactNode
}) {
  const cls = complete ? 'ret-step--complete' : active ? 'ret-step--active' : auto ? 'ret-step--auto' : 'ret-step--pending'
  return (
    <div className={`ret-step ${cls}`}>
      <div className="ret-step__dot" />
      <div className="ret-step__title">
        {title}
        {optional && <span className="ret-step__badge ret-step__badge--optional">optional</span>}
        {auto && <span className="ret-step__badge ret-step__badge--auto">auto</span>}
        {action}
      </div>
      {complete && completedAt && (
        <div className="ret-step__meta">
          {new Date(completedAt).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
          {completedBy ? ` · ${completedBy}` : ''}
        </div>
      )}
      {children && <div className="ret-step__content">{children}</div>}
    </div>
  )
}

export function WorkflowDrawer({ item, itemWindow, onClose, onChanged }: {
  item: WorkflowItem
  // Window the passed-in item's metrics cover, used when the fixed window has no data
  itemWindow?: string
  onClose: () => void
  onChanged: () => void
}) {
  const { isAdmin } = useAuth()
  const [drawerWorkflow, setDrawerWorkflow] = useState<RetirementWorkflow | null>(null)
  const [drawerLoading, setDrawerLoading] = useState(false)
  const [approvalReason, setApprovalReason] = useState('')
  const [replacementCi, setReplacementCi] = useState('')
  const [replacementName, setReplacementName] = useState('')
  const [notesText, setNotesText] = useState('')
  const [targetDays, setTargetDays] = useState(30)
  const [jiraProject, setJiraProject] = useState('RHDPCD')
  const [actionLoading, setActionLoading] = useState<string | false>(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [emailTemplate, setEmailTemplate] = useState<string | null>(null)
  const [notesSaved, setNotesSaved] = useState(false)
  const [linkJiraKey, setLinkJiraKey] = useState('')
  const [editDate, setEditDate] = useState(drawerWorkflow?.retirement_target_date || '')
  const [pickerReset, setPickerReset] = useState(0)
  // Baseline the edit form was loaded with; edits are diffed against this
  // snapshot, not the live workflow, so untouched fields never clobber
  // changes another admin made after this drawer opened.
  const [loadedReplacementCi, setLoadedReplacementCi] = useState(drawerWorkflow?.replacement_ci || '')
  const [loadedReplacementName, setLoadedReplacementName] = useState(drawerWorkflow?.replacement_name || '')
  const [prStatuses, setPrStatuses] = useState<Record<string, { state?: string; merged?: boolean }> | null>(null)
  const [jiraStatus, setJiraStatus] = useState<{ status?: string; resolution?: string } | null>(null)
  const [windowMetrics, setWindowMetrics] = useState<Partial<WorkflowItem> | null>(null)
  const [metricsWindow, setMetricsWindow] = useState<string | null>(null)
  // Kept last so the useState order above stays stable for the tests' index-based
  // helper: revived (past) workflows of the same catalog family.
  const [history, setHistory] = useState<RetirementWorkflow[]>([])

  useEffect(() => {
    const loadWorkflow = async () => {
      setDrawerLoading(true)
      setEmailTemplate(null)
      setActionError(null)
      try {
        const { workflow, metrics, metrics_window, history: pastWorkflows } = await api.getRetirementWorkflow(item.catalog_base_name)
        setDrawerWorkflow(workflow)
        setHistory(pastWorkflows || [])
        setWindowMetrics(metrics as Partial<WorkflowItem> | null)
        setMetricsWindow(metrics ? metrics_window : null)
        setApprovalReason(workflow?.approval_reason || '')
        setReplacementCi(workflow?.replacement_ci || '')
        setReplacementName(workflow?.replacement_name || '')
        setLoadedReplacementCi(workflow?.replacement_ci || '')
        setLoadedReplacementName(workflow?.replacement_name || '')
        setNotesText(workflow?.curator_notes || '')
        setTargetDays(30)
        setJiraProject(workflow?.jira_project || 'RHDPCD')
        setLinkJiraKey('')
        setNotesSaved(false)
        setEditDate(workflow?.retirement_target_date || '')
        if (workflow && (workflow.agv_notice_pr_url || workflow.agv_retire_pr_url || workflow.agv_revert_pr_url || workflow.jira_key)) {
          try {
            const result = await api.checkAgvPrStatuses(item.catalog_base_name)
            if (result.cleanup_error) setActionError(result.cleanup_error)
            setPrStatuses(result.pr_statuses)
            if (result.jira_status) setJiraStatus(result.jira_status)
            if (result.deleted) {
              setDrawerWorkflow(null)
              onClose()
              onChanged()
            } else if (result.workflow) {
              setDrawerWorkflow(result.workflow)
              if (result.workflow.status !== workflow.status) onChanged()
            }
          } catch { /* non-critical */ }
        }
      } catch { setDrawerWorkflow(null) }
      setDrawerLoading(false)
    }
    loadWorkflow()
  }, [item.catalog_base_name])

  const handleApprove = async () => {
    if (!approvalReason.trim()) return
    setActionLoading('approve')
    setActionError(null)
    try {
      const { workflow } = await api.approveRetirementItem(
        item.catalog_base_name, approvalReason,
        replacementCi || undefined, replacementName || undefined
      )
      setDrawerWorkflow(workflow)
      // Sync the replacement fields and baselines, so a replacement picked at
      // approval can still be cleared from the edit form without reloading.
      setReplacementCi(workflow?.replacement_ci || '')
      setReplacementName(workflow?.replacement_name || '')
      setLoadedReplacementCi(workflow?.replacement_ci || '')
      setLoadedReplacementName(workflow?.replacement_name || '')
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Approval failed')
    }
    setActionLoading(false)
  }

  const handleNotify = async () => {
    setActionLoading('notify')
    setActionError(null)
    try {
      const { workflow } = await api.notifyRetirementOwner(item.catalog_base_name)
      setDrawerWorkflow(workflow)
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Notification failed')
    }
    setActionLoading(false)
  }

  const handleStart = async () => {
    setActionLoading('start')
    setActionError(null)
    try {
      const { workflow } = await api.startRetirement(item.catalog_base_name, targetDays, jiraProject)
      setDrawerWorkflow(workflow)
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to start retirement')
    }
    setActionLoading(false)
  }

  const handleCancel = async () => {
    const hasJira = drawerWorkflow?.jira_key
    const msg = hasJira
      ? `This will cancel retirement and close ${drawerWorkflow.jira_key} with resolution “Won’t Do” (or confirm it is already closed). Tracking is retained until Jira closure and GitHub cleanup complete. A merged notice requires a revert PR to be merged. Continue?`
      : 'This will cancel retirement. Tracking is retained until GitHub cleanup completes, including any required notice-revert merge. Continue?'
    if (!confirm(msg)) return
    setActionLoading('cancel')
    setActionError(null)
    try {
      const result = await api.cancelRetirementWorkflow(item.catalog_base_name)
      if (result.status === 'pending_revert' && result.workflow) {
        setDrawerWorkflow(result.workflow)
        setPrStatuses(null)
        setJiraStatus(null)
        try {
          const check = await api.checkAgvPrStatuses(item.catalog_base_name)
          setPrStatuses(check.pr_statuses)
          if (check.jira_status) setJiraStatus(check.jira_status)
          if (check.workflow) setDrawerWorkflow(check.workflow)
        } catch { /* non-critical */ }
      } else {
        setDrawerWorkflow(null)
        onClose()
      }
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Cancel failed')
      try {
        const { workflow } = await api.getRetirementWorkflow(item.catalog_base_name)
        setDrawerWorkflow(workflow)
        onChanged()
      } catch { /* The original cleanup error remains visible. */ }
    }
    setActionLoading(false)
  }

  const handleSaveNotes = async () => {
    try {
      const { workflow } = await api.updateRetirementNotes(item.catalog_base_name, notesText)
      setDrawerWorkflow(workflow)
      setNotesSaved(true)
      setTimeout(() => setNotesSaved(false), 2000)
    } catch (e) { console.error(e) }
  }

  const handleLinkJira = async () => {
    if (!linkJiraKey.trim()) return
    setActionLoading('linkJira')
    setActionError(null)
    try {
      const { workflow } = await api.linkRetirementJira(item.catalog_base_name, linkJiraKey.trim())
      setDrawerWorkflow(workflow)
      setLinkJiraKey('')
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to link Jira ticket')
    }
    setActionLoading(false)
  }

  const handleEdit = async () => {
    const changes: { retirement_target_date?: string; replacement_ci?: string; replacement_name?: string } = {}
    if (editDate) changes.retirement_target_date = editDate
    const ciChanged = replacementCi.trim() !== loadedReplacementCi
    const nameChanged = replacementName.trim() !== loadedReplacementName
    if (ciChanged) {
      changes.replacement_ci = replacementCi.trim()
      if (replacementName.trim()) changes.replacement_name = replacementName.trim()
    } else if (nameChanged && replacementCi.trim()) {
      // Name-only edit: never resubmit the CI, so a stale field cannot restore it.
      changes.replacement_name = replacementName.trim()
    }
    if (!changes.retirement_target_date && changes.replacement_ci === undefined && changes.replacement_name === undefined) return
    setActionLoading('edit')
    setActionError(null)
    try {
      const { workflow, jira_comment_errors } = await api.editRetirementWorkflow(item.catalog_base_name, changes)
      setDrawerWorkflow(workflow)
      // Re-sync the form with the saved workflow so repeated saves stay consistent.
      setEditDate(workflow?.retirement_target_date || '')
      setReplacementCi(workflow?.replacement_ci || '')
      setReplacementName(workflow?.replacement_name || '')
      setLoadedReplacementCi(workflow?.replacement_ci || '')
      setLoadedReplacementName(workflow?.replacement_name || '')
      if (jira_comment_errors?.length) setActionError(jira_comment_errors.join('; '))
      onChanged()
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to save changes')
    }
    setActionLoading(false)
  }

  const handleOpenNoticePr = async () => {
    setActionLoading('noticePr')
    setActionError(null)
    try {
      const { workflow } = await api.openAgvNoticePr(item.catalog_base_name)
      setDrawerWorkflow(workflow)
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to open notice PR')
    }
    setActionLoading(false)
  }

  const handleCheckPrStatuses = async () => {
    setActionLoading('checkPr')
    setActionError(null)
    try {
      const result = await api.checkAgvPrStatuses(item.catalog_base_name)
      if (result.cleanup_error) setActionError(result.cleanup_error)
      setPrStatuses(result.pr_statuses)
      if (result.jira_status) setJiraStatus(result.jira_status)
      if (result.deleted) {
        setDrawerWorkflow(null)
        onClose()
        onChanged()
      } else if (result.workflow) {
        setDrawerWorkflow(result.workflow)
        onChanged()
      }
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to check PR statuses')
    }
    setActionLoading(false)
  }

  const handleOpenRetirePr = async () => {
    setActionLoading('retirePr')
    setActionError(null)
    try {
      const { workflow } = await api.openAgvRetirePr(item.catalog_base_name)
      setDrawerWorkflow(workflow)
    } catch (e: unknown) {
      setActionError(e instanceof Error ? e.message : 'Failed to open removal PR')
    }
    setActionLoading(false)
  }

  const generateEmailTemplate = () => {
    const owners = item.owners || []
    const ownerNames = owners.map(o => o.name || o.email).join(', ') || 'Content Owner'
    const reason = drawerWorkflow?.approval_reason || approvalReason || 'See RCARS retirement analysis'
    const replacement = drawerWorkflow?.replacement_name || replacementName
    const metrics: string[] = []
    if (view.provisions != null) metrics.push(`- Provisions: ${view.provisions.toLocaleString()}`)
    if (view.performance_score != null) metrics.push(`- Performance Score: ${view.performance_score}`)
    if (view.total_cost != null) metrics.push(`- Total Cost: ${fmt(view.total_cost)}`)
    if (view.pipeline_touched != null) metrics.push(`- Pipeline Touched: ${fmt(view.pipeline_touched)}`)
    const metricsBlock = metrics.length ? `\nKey metrics${windowLabel ? ` (${windowLabel})` : ''}:\n${metrics.join('\n')}\n` : ''

    const template = `Hi ${ownerNames},

This is a notification that "${item.display_name}" has been flagged for retirement from the Red Hat Demo Platform.

Reason:
${reason.split('\n').filter(l => l.trim()).map(l => `- ${l.trim()}`).join('\n')}
${metricsBlock}${replacement ? `\nReplacement: ${replacement}` : ''}
${drawerWorkflow?.jira_key ? `\nJira: https://redhat.atlassian.net/browse/${drawerWorkflow.jira_key}` : ''}
If you have questions or concerns about this retirement, please reach out to Nate Stephany (nstephan@redhat.com).

Thank you,
RHDP Content Team`

    setEmailTemplate(template)
  }

  // Metrics always come from one fixed window so the drawer reads the same
  // whichever window the page behind it is viewing. Pages without a row for
  // that window fall back to the numbers they passed in, labeled with their window.
  const view: WorkflowItem = windowMetrics ? { ...item, ...windowMetrics } : item
  const shownWindow = windowMetrics ? metricsWindow : itemWindow
  const windowLabel = shownWindow ? `last ${parseInt(shownWindow)} months` : null

  const wf = drawerWorkflow
  const isApproved = !!wf?.step_approved_at
  const isNotified = !!wf?.step_notified_at
  const isStarted = !!wf?.step_started_at
  const isRetired = !!item.retired_at || !!wf?.step_retired_at || wf?.status === 'retired'
  const cleanupError = actionError || wf?.cleanup_error
  const hasMetrics = view.provisions != null

  const approveIsNext = !isApproved
  const notifyIsNext = isApproved && !isNotified && !isStarted
  const startIsNext = isApproved && !isStarted

  return (
    <>
      <div className="browse-drawer-overlay" onClick={onClose} />
      <div className="browse-drawer ret-drawer">
        <div className="browse-drawer-header">
          <div className="browse-drawer-title">{item.display_name}</div>
          <button className="browse-drawer-close" onClick={onClose} aria-label="Close drawer">&times;</button>
        </div>
        <div className="browse-drawer-body" style={{ padding: 0, gap: 0 }}>
          {drawerLoading ? (
            <p className="ca-color-muted" style={{ padding: 'var(--sp-md)' }}>Loading workflow...</p>
          ) : (
            <>
              {wf?.cancellation_requested_at && (
                <div role="status" style={{ padding: 'var(--sp-md)', color: 'var(--score-amber)' }}>
                  Cancellation pending — tracking is retained until Jira closure and GitHub cleanup complete.
                  {isAdmin && <button className="ret-action-btn" onClick={handleCancel} disabled={!!actionLoading}>Retry Cleanup</button>}
                </div>
              )}
              {isRetired && wf?.jira_key && !wf.jira_closed_at && !wf.cancellation_requested_at && (
                <div role="status" style={{ padding: 'var(--sp-md)', color: 'var(--score-amber)' }}>
                  Catalog retirement complete — Jira closure is pending. Refresh or the nightly sweep will retry.
                </div>
              )}
              {/* ── Usage Data Grid (fixed top, not scrollable) ── */}
              <div style={{ flexShrink: 0, padding: 'var(--sp-md)', paddingBottom: 0 }}>
              {windowLabel && hasMetrics && (
                <div className="ca-color-muted" style={{ fontSize: '11px', marginBottom: 'var(--sp-xs)' }}>
                  Metrics for the {windowLabel}
                </div>
              )}
              <div className="ret-data-grid">
                {!hasMetrics ? (
                <div className="ret-data-cell ret-data-cell--wide">
                  <div className="ret-data-label">Usage</div>
                  <div className="ca-color-muted" style={{ marginTop: '4px' }}>
                    No performance data for this item. Its usage may be counted under the published CI that includes it.
                  </div>
                </div>
                ) : (<>
                {view.performance_score != null && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Score</div>
                  <div className="ret-data-value" style={{ color: scoreColor(view.performance_score) }}>
                    {view.performance_score}
                  </div>
                </div>
                )}
                <div className="ret-data-cell">
                  <div className="ret-data-label">Provisions</div>
                  <div className="ret-data-value">{num(view.provisions).toLocaleString()}</div>
                </div>
                <div className="ret-data-cell">
                  <div className="ret-data-label">Unique Users</div>
                  <div className="ret-data-value">{num(view.unique_users).toLocaleString()}</div>
                </div>
                <div className="ret-data-cell">
                  <div className="ret-data-label">Experiences</div>
                  <div className="ret-data-value">{num(view.experiences).toLocaleString()}</div>
                </div>
                {view.pipeline_touched != null && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Touched</div>
                  <div className="ret-data-value">{fmt(view.pipeline_touched)}</div>
                </div>
                )}
                {view.closed_amount != null && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Closed</div>
                  <div className="ret-data-value ret-data-value--green">{fmt(view.closed_amount)}</div>
                </div>
                )}
                {view.total_cost != null && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Total Cost</div>
                  <div className="ret-data-value">{fmt(view.total_cost)}</div>
                </div>
                )}
                {view.avg_cost_per_provision != null && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Cost / Provision</div>
                  <div className="ret-data-value ret-data-value--small">${num(view.avg_cost_per_provision).toFixed(2)}</div>
                </div>
                )}
                <div className="ret-data-cell">
                  <div className="ret-data-label">Success Rate</div>
                  <div className="ret-data-value ret-data-value--green ret-data-value--small">{(num(view.success_ratio) * 100).toFixed(1)}%</div>
                </div>
                <div className="ret-data-cell">
                  <div className="ret-data-label">Failure Rate</div>
                  <div className="ret-data-value ret-data-value--small" style={{ color: num(view.failure_ratio) > 0.1 ? 'var(--score-red)' : 'var(--text-primary)' }}>
                    {(num(view.failure_ratio) * 100).toFixed(1)}%
                  </div>
                </div>
                {'first_activity' in item && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">First Activity</div>
                  <div className="ret-data-value ret-data-value--small">{view.first_activity || 'N/A'}</div>
                </div>
                )}
                {'last_activity' in item && (
                <div className="ret-data-cell">
                  <div className="ret-data-label">Last Activity</div>
                  <div className="ret-data-value ret-data-value--small">{view.last_activity || 'N/A'}</div>
                </div>
                )}
                </>)}
                {item.stages && (
                <div className="ret-data-cell ret-data-cell--wide">
                  <div className="ret-data-label">Environments</div>
                  <div style={{ marginTop: '4px' }}>
                    {item.stages.map(s => (
                      <StageBrowseLink key={s.ci_name} displayName={item.display_name} stage={s.stage} style={{ marginRight: 4 }} />
                    ))}
                    {item.stages.length === 0 && <span className="ca-color-muted">none</span>}
                  </div>
                </div>
                )}
              </div>
              </div>

              {/* ── Scrollable workflow section ── */}
              <div style={{ flex: 1, overflowY: 'auto', padding: 'var(--sp-md)', paddingTop: 0 }}>

              {/* ── Workflow Stepper ── */}
              <div className="ret-drawer-section">
                <div className="ret-drawer-section__title">Retirement Workflow</div>

                <div className="ret-stepper">
                  {/* Step 1: Recommend for Retirement */}
                  <StepperStep
                    title="Recommend for Retirement"
                    complete={isApproved}
                    active={approveIsNext}
                    pending={false}
                    completedAt={wf?.step_approved_at}
                    completedBy={wf?.step_approved_by}
                  >
                    {isApproved ? (
                      <div style={{ fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        {wf?.approval_reason && (
                          <div>
                            <span style={{ color: 'var(--text-muted)', fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Reason: </span>
                            <span style={{ color: 'var(--text-secondary)' }}>{wf.approval_reason}</span>
                          </div>
                        )}
                        {wf?.replacement_ci && (
                          <div>
                            <span style={{ color: 'var(--text-muted)', fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Replacement: </span>
                            <a href={`/browse?search=${encodeURIComponent(wf.replacement_name || wf.replacement_ci)}`} target="_blank" rel="noreferrer"
                              style={{ color: 'var(--text-link)', fontSize: '12px' }}>
                              {wf.replacement_name || wf.replacement_ci}
                            </a>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        <textarea
                          className="browse-drawer-textarea"
                          value={approvalReason}
                          onChange={e => setApprovalReason(e.target.value)}
                          placeholder="Reason for retirement (required)..."
                          rows={2}
                          style={{ fontSize: '12px' }}
                        />
                        <div>
                          <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Replacement CI (optional)</label>
                          <ReplacementPicker
                            value={replacementCi}
                            displayName={replacementName}
                            excludeBaseName={item.catalog_base_name}
                            onSelect={(ci, name) => { setReplacementCi(ci); setReplacementName(name) }}
                          />
                        </div>
                        <button className="ret-action-btn ret-action-btn--primary" onClick={handleApprove}
                          disabled={!!actionLoading || !approvalReason.trim()}>
                          {actionLoading === 'approve' ? 'Submitting...' : 'Recommend Retirement'}
                        </button>
                      </div>
                    )}
                  </StepperStep>

                  {/* Step 2: Owner Notified (optional) */}
                  <StepperStep
                    title="Owner Notified"
                    complete={isNotified}
                    active={notifyIsNext}
                    pending={!isApproved}
                    optional
                    completedAt={wf?.step_notified_at}
                    completedBy={wf?.step_notified_by}
                  >
                    {isApproved && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {/* Show detected owners */}
                        {item.owners && item.owners.length > 0 && (
                          <div style={{ fontSize: '12px' }}>
                            <div style={{ color: 'var(--text-muted)', marginBottom: '4px' }}>Detected owners:</div>
                            {item.owners.map((o, i) => (
                              <div key={i} style={{ color: 'var(--text-secondary)', marginBottom: '2px' }}>
                                {o.name || o.email}
                                {o.name && o.email && <span style={{ color: 'var(--text-muted)' }}> ({o.email})</span>}
                              </div>
                            ))}
                          </div>
                        )}
                        {item.owners && item.owners.length === 0 && (
                          <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                            No owner info in AgnosticV metadata
                          </div>
                        )}

                        {/* Email template generator + notify (admin only) */}
                        {!isNotified && !isStarted && (
                          isAdmin ? (
                            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                              <button className="ret-action-btn ret-action-btn--primary" onClick={generateEmailTemplate}
                                style={{ fontSize: '11px' }}>
                                Generate Email Template
                              </button>
                              <button className="ret-action-btn ret-action-btn--primary" onClick={handleNotify}
                                disabled={!!actionLoading} style={{ fontSize: '11px' }}>
                                {actionLoading === 'notify' ? 'Saving...' : 'Mark as Notified'}
                              </button>
                            </div>
                          ) : (
                            <div style={{ fontSize: '11px', color: 'var(--score-amber)' }}>
                              Admin access required to notify owner
                            </div>
                          )
                        )}

                        {/* Show generated email template */}
                        {emailTemplate && (
                          <div style={{ position: 'relative', background: 'var(--bg-section)', border: '1px solid var(--border-section)', borderRadius: 'var(--radius-sm)', padding: '6px' }}>
                            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '4px', marginBottom: '4px' }}>
                              <button
                                className="ret-action-btn ret-action-btn--start"
                                onClick={() => { navigator.clipboard.writeText(emailTemplate); }}
                                style={{ padding: '3px 8px', fontSize: '11px', lineHeight: 1 }}
                                title="Copy to clipboard">
                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ verticalAlign: 'middle' }}>
                                  <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                                  <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                                </svg>
                              </button>
                              <button
                                className="ret-action-btn ret-action-btn--danger"
                                onClick={() => setEmailTemplate(null)}
                                style={{ padding: '3px 8px', fontSize: '11px', lineHeight: 1 }}
                                title="Dismiss">
                                &times;
                              </button>
                            </div>
                            <textarea
                              className="browse-drawer-textarea"
                              value={emailTemplate}
                              readOnly
                              rows={6}
                              style={{ fontSize: '11px', fontFamily: 'var(--ff-mono)', lineHeight: '1.5', maxHeight: '150px', resize: 'vertical' }}
                            />
                          </div>
                        )}
                      </div>
                    )}
                  </StepperStep>

                  {/* Step 3: Retirement In Progress */}
                  <StepperStep
                    title="Retirement In Progress"
                    complete={isStarted}
                    active={startIsNext}
                    pending={!isApproved}
                    completedAt={wf?.step_started_at}
                    completedBy={wf?.step_started_by}
                    action={isStarted && isAdmin ? (
                      <button className="ret-action-btn ret-action-btn--start"
                        onClick={handleCheckPrStatuses}
                        disabled={!!actionLoading}
                        style={{ padding: '2px 6px', fontSize: '11px', lineHeight: 1, marginLeft: '6px' }}
                        title="Refresh Jira and PR statuses">
                        {actionLoading === 'checkPr' ? '...' : '↻'}
                      </button>
                    ) : undefined}
                  >
                    {isStarted ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {wf?.jira_key && (
                          <a href={`https://redhat.atlassian.net/browse/${wf.jira_key}`}
                            target="_blank" rel="noreferrer" className="ret-jira-link"
                            style={jiraStatus?.status?.toLowerCase() === 'done' ? { textDecoration: 'line-through' } : undefined}>
                            {wf.jira_key}{jiraStatus ? ` (${jiraStatus.resolution || jiraStatus.status})` : ''}
                          </a>
                        )}
                        {wf?.retirement_target_date && (
                          <div style={{ fontSize: '12px' }}>
                            <span style={{ color: 'var(--text-muted)', fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Target date: </span>
                            <span style={{ color: new Date(wf.retirement_target_date) <= new Date() ? 'var(--score-red)' : 'var(--text-secondary)' }}>
                              {new Date(wf.retirement_target_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                              {new Date(wf.retirement_target_date) <= new Date() && ' (past due)'}
                            </span>
                          </div>
                        )}
                        {isAdmin && !isRetired && !wf?.cancellation_requested_at && !wf?.agv_revert_pr_url && (
                          <details>
                            <summary style={{ fontSize: '11px', color: 'var(--text-link)', cursor: 'pointer' }}>Edit target date or replacement CI</summary>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '6px' }}>
                              <div>
                                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Target date</label>
                                <input
                                  type="date"
                                  className="browse-drawer-input"
                                  value={editDate}
                                  onChange={e => setEditDate(e.target.value)}
                                  style={{ fontSize: '12px' }}
                                />
                              </div>
                              <div>
                                <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', marginBottom: '4px' }}>
                                  <label style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Replacement CI</label>
                                  {(wf?.replacement_ci || replacementCi) && (
                                    <button className="ret-action-btn" onClick={() => { setReplacementCi(''); setReplacementName(''); setPickerReset(n => n + 1) }}
                                      style={{ padding: '1px 8px', fontSize: '11px', lineHeight: 1 }}>
                                      Clear Replacement
                                    </button>
                                  )}
                                </div>
                                {/* keyed on the clear counter only, so manual typing never remounts the picker */}
                                <ReplacementPicker
                                  key={pickerReset}
                                  value={replacementCi}
                                  displayName={replacementName}
                                  excludeBaseName={item.catalog_base_name}
                                  onSelect={(ci, name) => { setReplacementCi(ci); setReplacementName(name) }}
                                />
                              </div>
                              <button className="ret-action-btn ret-action-btn--start" onClick={handleEdit}
                                disabled={!!actionLoading} style={{ fontSize: '11px', alignSelf: 'flex-start' }}>
                                {actionLoading === 'edit' ? 'Saving...' : 'Save Changes'}
                              </button>
                            </div>
                          </details>
                        )}
                        {wf?.agv_notice_pr_url ? (
                          <a href={wf.agv_notice_pr_url} target="_blank" rel="noreferrer"
                            className="ret-jira-link"
                            style={prStatuses?.agv_notice_pr_url?.merged || prStatuses?.agv_notice_pr_url?.state === 'closed' ? { textDecoration: 'line-through' } : undefined}>
                            Notice PR #{wf.agv_notice_pr_url.split('/').pop()}{prStatuses?.agv_notice_pr_url?.merged ? ' (merged)' : prStatuses?.agv_notice_pr_url?.state === 'closed' ? ' (closed)' : ''} →
                          </a>
                        ) : isAdmin && !wf?.cancellation_requested_at && (
                          <button className="ret-action-btn ret-action-btn--start"
                            onClick={handleOpenNoticePr}
                            disabled={!!actionLoading || isRetired}
                            title={isRetired ? 'This item is already retired' : undefined}
                            style={{ fontSize: '11px' }}>
                            {actionLoading === 'noticePr' ? 'Opening PR...' : 'Open Notice PR'}
                          </button>
                        )}
                        {wf?.agv_revert_pr_url && (
                          <>
                            <div style={{ fontSize: '11px', color: 'var(--score-amber)' }}>
                              Cancellation pending — revert PR must be merged
                            </div>
                            <a href={wf.agv_revert_pr_url} target="_blank" rel="noreferrer"
                              className="ret-jira-link">
                              Revert PR #{wf.agv_revert_pr_url.split('/').pop()}{prStatuses?.agv_revert_pr_url?.merged ? ' (merged)' : ''} →
                            </a>
                          </>
                        )}
                        {wf?.agv_retire_pr_url ? (
                          <a href={wf.agv_retire_pr_url} target="_blank" rel="noreferrer"
                            className="ret-jira-link"
                            style={prStatuses?.agv_retire_pr_url?.merged || prStatuses?.agv_retire_pr_url?.state === 'closed' ? { textDecoration: 'line-through' } : undefined}>
                            Removal PR #{wf.agv_retire_pr_url.split('/').pop()}{prStatuses?.agv_retire_pr_url?.merged ? ' (merged)' : prStatuses?.agv_retire_pr_url?.state === 'closed' ? ' (closed)' : ''} →
                          </a>
                        ) : isAdmin && !wf?.agv_revert_pr_url && !wf?.cancellation_requested_at && (
                          <button className="ret-action-btn ret-action-btn--start"
                            onClick={handleOpenRetirePr}
                            disabled={!!actionLoading || isRetired}
                            title={isRetired ? 'This item is already retired' : undefined}
                            style={{ fontSize: '11px' }}>
                            {actionLoading === 'retirePr' ? 'Opening PR...' : 'Open Removal PR'}
                          </button>
                        )}
                        {!wf?.agv_revert_pr_url && (
                          isAdmin ? (
                            <button className="ret-action-btn ret-action-btn--danger" onClick={handleCancel}
                              disabled={!!actionLoading || isRetired}
                              title={isRetired ? 'This item is already retired' : undefined}
                              style={{ fontSize: '11px', marginTop: '4px' }}>
                              {actionLoading === 'cancel' ? 'Stopping...' : 'Stop Retirement'}
                            </button>
                          ) : (
                            <div style={{ fontSize: '11px', color: 'var(--score-amber)' }}>
                              Admin access required to stop retirement
                            </div>
                          )
                        )}
                      </div>
                    ) : isApproved ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {isAdmin ? (
                          <>
                            {/* Link existing Jira */}
                            <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                              Already have a Jira ticket for this retirement?
                            </div>
                            <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                              <input type="text" className="browse-drawer-input"
                                value={linkJiraKey} onChange={e => setLinkJiraKey(e.target.value.toUpperCase())}
                                placeholder="RHDPCD-123"
                                style={{ width: '120px', fontSize: '12px' }} />
                              <button className="ret-action-btn ret-action-btn--start" onClick={handleLinkJira}
                                disabled={!!actionLoading || !linkJiraKey.trim()}
                                style={{ padding: '3px 10px', fontSize: '11px' }}>
                                {actionLoading === 'linkJira' ? 'Linking...' : 'Link Jira'}
                              </button>
                            </div>

                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', margin: '4px 0' }}>
                              <div style={{ flex: 1, height: '1px', background: 'var(--border-section)' }} />
                              <span style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>or create new</span>
                              <div style={{ flex: 1, height: '1px', background: 'var(--border-section)' }} />
                            </div>

                            {/* Create new Jira */}
                            <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                              Creates a Jira ticket with retirement details and metrics snapshot.
                            </div>
                            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                              <label style={{ fontSize: '12px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>Target days:</label>
                              <input type="number" className="browse-drawer-input"
                                value={targetDays} onChange={e => setTargetDays(Number(e.target.value) || 30)}
                                style={{ width: '60px', fontSize: '12px' }} />
                              <label style={{ fontSize: '12px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>Jira:</label>
                              <input type="text" className="browse-drawer-input"
                                value={jiraProject} onChange={e => setJiraProject(e.target.value)}
                                style={{ width: '80px', fontSize: '12px' }} />
                            </div>
                            <button className="ret-action-btn ret-action-btn--start" onClick={handleStart}
                              disabled={!!actionLoading}>
                              {actionLoading === 'start' ? 'Creating Jira...' : 'Start Retirement'}
                            </button>
                          </>
                        ) : (
                          <div style={{ fontSize: '11px', color: 'var(--score-amber)' }}>
                            Admin access required to start retirement
                          </div>
                        )}
                      </div>
                    ) : (
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        Requires recommendation first
                      </div>
                    )}
                  </StepperStep>

                  {/* Step 4: Retired (auto) */}
                  <StepperStep
                    title="Retired"
                    complete={isRetired}
                    active={false}
                    pending={!isStarted}
                    auto
                    completedAt={item.retired_at || wf?.step_retired_at}
                  >
                    {!isRetired && (
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        Auto-completes when the removal PR is merged or the item disappears from Babylon
                      </div>
                    )}
                  </StepperStep>
                </div>
              </div>

              {/* ── Past Retirements (revived workflows) ── */}
              {history.length > 0 && (
                <details className="ret-drawer-section">
                  <summary className="ret-drawer-section__title" style={{ cursor: 'pointer' }}>
                    {`Past retirements (${history.length})`}
                  </summary>
                  {history.map(past => (
                    <div
                      key={past.id ?? `${past.content_id}-${past.revived_at}`}
                      style={{ borderTop: '1px solid var(--border-section)', marginTop: '6px', paddingTop: '6px', fontSize: '12px' }}
                    >
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' }}>
                        <span>Retired {historyDate(past.step_retired_at)}</span>
                        <span>·</span>
                        {past.jira_key ? (
                          <a href={`https://redhat.atlassian.net/browse/${past.jira_key}`}
                            target="_blank" rel="noreferrer" className="ret-jira-link">
                            Jira {past.jira_key}
                          </a>
                        ) : (
                          <span style={{ color: 'var(--text-muted)' }}>No Jira</span>
                        )}
                        <span>·</span>
                        <span>Revived {historyDate(past.revived_at)}</span>
                      </div>
                      {past.revived_reason && (
                        <div style={{ color: 'var(--text-muted)', marginTop: '2px' }}>{past.revived_reason}</div>
                      )}
                      {past.replacement_ci && (
                        <div style={{ marginTop: '2px' }}>
                          <span style={{ color: 'var(--text-muted)' }}>Replacement: </span>
                          <span style={{ color: 'var(--text-secondary)' }}>{past.replacement_name || past.replacement_ci}</span>
                        </div>
                      )}
                      {(past.agv_notice_pr_url || past.agv_retire_pr_url || past.agv_revert_pr_url) && (
                        <div style={{ display: 'flex', gap: '8px', marginTop: '2px' }}>
                          {past.agv_notice_pr_url && (
                            <a href={past.agv_notice_pr_url} target="_blank" rel="noreferrer" className="ret-jira-link">Notice PR</a>
                          )}
                          {past.agv_retire_pr_url && (
                            <a href={past.agv_retire_pr_url} target="_blank" rel="noreferrer" className="ret-jira-link">Removal PR</a>
                          )}
                          {past.agv_revert_pr_url && (
                            <a href={past.agv_revert_pr_url} target="_blank" rel="noreferrer" className="ret-jira-link">Revert PR</a>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </details>
              )}

              {/* ── Action Error ── */}
              {cleanupError && (
                <div style={{
                  background: 'var(--error-bg)', border: '1px solid var(--error-border)',
                  borderRadius: 'var(--radius-sm)', padding: '8px 12px', fontSize: '12px',
                  color: 'var(--error-title)', marginTop: '8px',
                }}>
                  {cleanupError}
                </div>
              )}

              {/* ── Approval Snapshot Comparison ── */}
              {wf?.approval_snapshot && (
                <div className="ret-drawer-section">
                  <div className="ret-drawer-section__title">Metrics at Approval vs Current</div>
                  <table className="ret-snapshot-table">
                    <thead>
                      <tr>
                        <th>Metric</th>
                        <th>At Approval</th>
                        <th>Current</th>
                        <th>Δ</th>
                      </tr>
                    </thead>
                    <tbody>
                      {([
                        ['score', 'Score', item.performance_score],
                        ['provisions', 'Provisions', item.provisions],
                        ['unique_users', 'Users', item.unique_users],
                        ['experiences', 'Experiences', item.experiences],
                        ['total_cost', 'Cost', item.total_cost],
                        ['pipeline_touched', 'Touched', item.pipeline_touched],
                        ['closed_amount', 'Closed', item.closed_amount],
                      ] as [string, string, number | undefined][]).map(([key, label, current]) => {
                        const snap = (wf.approval_snapshot?.sales ?? wf.approval_snapshot) as Record<string, number>
                        const snapped = snap[key as string]
                        if (snapped === undefined) return null
                        const snapVal = num(snapped)
                        const isMoney = ['total_cost', 'pipeline_touched', 'closed_amount'].includes(key as string)
                        const fmtVal = (v: number) => isMoney ? fmt(v) : v.toLocaleString()

                        if (current == null) {
                          return (
                            <tr key={key}>
                              <td>{label}</td>
                              <td>{fmtVal(snapVal)}</td>
                              <td>N/A</td>
                              <td />
                            </tr>
                          )
                        }

                        const delta = current - snapVal
                        let deltaClass = ''
                        if (delta !== 0) {
                          if (key === 'score') {
                            deltaClass = delta > 0 ? 'ret-snapshot-delta--up' : 'ret-snapshot-delta--down'
                          } else if (key === 'total_cost') {
                            deltaClass = delta > 0 ? 'ret-snapshot-delta--down' : 'ret-snapshot-delta--up'
                          } else {
                            deltaClass = delta > 0 ? 'ret-snapshot-delta--up' : 'ret-snapshot-delta--down'
                          }
                        }

                        return (
                          <tr key={key}>
                            <td>{label}</td>
                            <td>{fmtVal(snapVal)}</td>
                            <td>{fmtVal(current)}</td>
                            <td>
                              {delta !== 0 && (
                                <span className={`ret-snapshot-delta ${deltaClass}`}>
                                  {delta > 0 ? '+' : ''}{isMoney ? fmt(delta) : delta.toLocaleString()}
                                </span>
                              )}
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              )}

              {/* ── Curator Notes ── */}
              <div className="ret-drawer-section">
                <div className="ret-drawer-section__title">Curator Notes</div>
                <textarea
                  className="browse-drawer-textarea"
                  value={notesText}
                  onChange={e => { setNotesText(e.target.value); setNotesSaved(false) }}
                  placeholder="Add notes about this item..."
                  rows={3}
                  style={{ fontSize: '12px' }}
                />
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
                  <button className="ret-action-btn ret-action-btn--start"
                    onClick={handleSaveNotes}
                    style={{ padding: '3px 10px', fontSize: '11px' }}>
                    Save Notes
                  </button>
                  {notesSaved && (
                    <span style={{ fontSize: '11px', color: 'var(--pf-t--global--color--status--success--default)' }}>Saved</span>
                  )}
                </div>
              </div>

              {/* ── Cancel Workflow (admin only, when approved but not yet started) ── */}
              {wf && isApproved && !isStarted && isAdmin && (
                <div style={{ paddingTop: '8px' }}>
                  <button className="ret-action-btn ret-action-btn--danger" onClick={handleCancel}
                    disabled={!!actionLoading}>
                    {actionLoading === 'cancel' ? 'Canceling...' : 'Cancel Workflow'}
                  </button>
                </div>
              )}
              </div>
            </>
          )}
        </div>
      </div>
    </>
  )
}
