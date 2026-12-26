import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import GeographicMap from './GeographicMap'
import { Crosshair, ArrowDownRight, ArrowUpRight, ChevronRight, CircleDot, Filter, Plus, RefreshCw, Search, ShieldCheck, X } from 'lucide-react'

type StaffNotification = {id:string;recipient_staff_id:string;actor:string;kind:string;title:string;body:string;report_id:string;work_order_id:string;created_at:string;read_at:string|null}
type StaffMember = {staff_id:string;actor:string;role:string;assignable:boolean;demo:boolean;active_work_orders?:number;blocked_work_orders?:number;overdue_work_orders?:number}
type WorkOrder = { id: string; report_id: string; title: string; description: string; assignee: string | null; assignee_id?: string | null; due_at: string | null; status: string; created_at: string; updated_at: string; report_title?: string; location_label?: string }
type Evidence = {id:string;report_id:string;original_name:string;media_type:string;size_bytes:number;sha256:string;uploaded_by:string;created_at:string}
type Report = {
  id: string; title: string; description: string; category: string;
  location_label: string; latitude?: number | null; longitude?: number | null; location_accuracy_m?: number | null; location_method?: string | null; location_source_note?: string | null; status: string; created_at: string;
}
type MappedLocation = {report_id:string;title:string;location_label:string;status:string;latitude:number;longitude:number;accuracy_m:number|null;method:string;source_note:string;updated_at:string}
type AssignmentSuggestion = {staff_id:string;actor:string;role:string;active_work_orders:number;blocked_work_orders:number;overdue_work_orders:number;reason:string}
type OperationsAttention = {generated_at:string;stale_active_reports:number;overdue_active_work_orders:number;stale_reports:Array<{report_id:string;title:string;status:string;hours_since_update:number}>;overdue_work_orders:Array<{work_order_id:string;report_id:string;title:string;report_title:string;location_label:string;hours_overdue:number}>;notice:string}
const API = import.meta.env.VITE_RELAY_API ?? 'http://127.0.0.1:8000'
function apiFetch(path: string, init: RequestInit = {}) {
  const token = localStorage.getItem('relay_staff_token')
  return fetch(API + path, {...init, headers: {...(init.headers ?? {}), ...(token ? {Authorization: 'Bearer ' + token} : {})}})
}
const demo: Report[] = [
  { id: 'demo-01', title: 'Water ingress near north stairwell', description: 'Damp patch spreading along the landing wall.', category: 'Facilities', location_label: 'North block · Level 2', status: 'under_review', created_at: new Date().toISOString() },
  { id: 'demo-02', title: 'Ceiling stain outside seminar room', description: 'New discolouration reported after rainfall.', category: 'Facilities', location_label: 'North block · Level 2', status: 'received', created_at: new Date(Date.now()-3600000).toISOString() },
  { id: 'demo-03', title: 'Library access door not closing', description: 'Door remains ajar after use.', category: 'Accessibility', location_label: 'Central library · Ground', status: 'in_progress', created_at: new Date(Date.now()-7200000).toISOString() },
]
const label = (s: string) => s.replace(/_/g, ' ')
const time = (s: string) => new Intl.DateTimeFormat('en-IN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: 'short' }).format(new Date(s))

function OperationsDesk({ onExit, initialSection }: { onExit: () => void; initialSection: string }) {
  const [reports, setReports] = useState<Report[]>([])
  const [selected, setSelected] = useState<Report | null>(null)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('all')
  const [siteFilter, setSiteFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [online, setOnline] = useState(false)
  const [mappedLocations, setMappedLocations] = useState<MappedLocation[]>([])
  const [proximityPairs, setProximityPairs] = useState<any[]>([])
  const [staffRole, setStaffRole] = useState('')
  const [staffMembers, setStaffMembers] = useState<StaffMember[]>([])
  const [staffWorkload, setStaffWorkload] = useState<StaffMember[]>([])
  const [unassignedWork, setUnassignedWork] = useState(0)
  const [legacyLabelledWork, setLegacyLabelledWork] = useState(0)
  const [notifications, setNotifications] = useState<StaffNotification[]>([])
  const [attention, setAttention] = useState<OperationsAttention | null>(null)
  const [geoLatitude, setGeoLatitude] = useState('')
  const [geoLongitude, setGeoLongitude] = useState('')
  const [geoAccuracy, setGeoAccuracy] = useState('')
  const [geoMethod, setGeoMethod] = useState('manual_gps')
  const [geoSourceNote, setGeoSourceNote] = useState('')
  const [staffToken, setStaffToken] = useState(() => localStorage.getItem('relay_staff_token') ?? '')
  const [tokenDraft, setTokenDraft] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ title: '', description: '', category: 'Facilities', location_label: '' })
  const [related, setRelated] = useState<any[]>([])
  const [investigation, setInvestigation] = useState<any>(null)
  const [audit, setAudit] = useState<any[]>([])
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [uploadingEvidence, setUploadingEvidence] = useState(false)
  const [verificationKind, setVerificationKind] = useState('on_site_inspection')
  const [verificationDetails, setVerificationDetails] = useState('')
  const [selectedEvidenceIds, setSelectedEvidenceIds] = useState<string[]>([])
  const [reviewTarget, setReviewTarget] = useState<any>(null)
  const [reviewDecision, setReviewDecision] = useState('related')
  const [reviewRationale, setReviewRationale] = useState('')
  const [relationshipReviews, setRelationshipReviews] = useState<any[]>([])
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([])
  const [queueOrders, setQueueOrders] = useState<WorkOrder[]>([])
  const [queueFilter, setQueueFilter] = useState('open')
  const [queueSearch, setQueueSearch] = useState('')
  const [workTitle, setWorkTitle] = useState('')
  const [workDescription, setWorkDescription] = useState('')
  const [workAssigneeId, setWorkAssigneeId] = useState('')
  const [workDue, setWorkDue] = useState('')
  const [assignmentSuggestions, setAssignmentSuggestions] = useState<Record<string, AssignmentSuggestion[]>>({})
  const [loadingSuggestions, setLoadingSuggestions] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const res = await apiFetch('/api/reports')
      if (!res.ok) throw new Error(res.status === 401 ? 'Staff token required or invalid · connect with an authorised token' : res.status === 403 ? 'This staff role cannot view the operations desk' : res.status === 503 ? 'Staff authentication is not configured for this deployment' : 'API unavailable')
      const data = await res.json()
      setReports(data); setOnline(true); setError('')
      const [locations, proximity, session, directory, workload, inbox, attentionData] = await Promise.all([apiFetch('/api/locations').then(r=>r.ok?r.json():[]), apiFetch('/api/locations/proximity?radius_m=100').then(r=>r.ok?r.json():null), apiFetch('/api/session').then(r=>r.ok?r.json():null), apiFetch('/api/staff').then(r=>r.ok?r.json():[]), apiFetch('/api/staff/workload').then(r=>r.ok?r.json():null), apiFetch('/api/notifications').then(r=>r.ok?r.json():null), apiFetch('/api/operations/attention').then(r=>r.ok?r.json():null)])
      setMappedLocations(Array.isArray(locations)?locations:[]); setProximityPairs(Array.isArray(proximity?.pairs)?proximity.pairs:[]); setStaffRole(session?.role ?? '')
      setStaffMembers(Array.isArray(directory)?directory:[])
      setStaffWorkload(Array.isArray(workload?.staff)?workload.staff:[])
      setUnassignedWork(Number(workload?.unassigned_active_work_orders ?? 0))
      setLegacyLabelledWork(Number(workload?.legacy_labelled_active_work_orders ?? 0))
      setNotifications(Array.isArray(inbox?.items)?inbox.items:[])
      setAttention(attentionData && typeof attentionData === 'object' ? attentionData : null)
      const queue = await apiFetch('/api/work-orders').then(r => r.ok ? r.json() : [])
      setQueueOrders(Array.isArray(queue) ? queue : [])
    } catch (err) {
      setReports(demo); setQueueOrders([]); setMappedLocations([]); setProximityPairs([]); setStaffRole(''); setStaffMembers([]); setStaffWorkload([]); setUnassignedWork(0); setLegacyLabelledWork(0); setNotifications([]); setAttention(null); setOnline(false); setError((err instanceof Error ? err.message : 'API unavailable') + ' · Showing illustrative sample records')
    } finally { setLoading(false) }
  }, [])
  useEffect(() => { refresh() }, [refresh])
  useEffect(() => { if (initialSection) requestAnimationFrame(() => document.getElementById(initialSection)?.scrollIntoView({behavior:'smooth',block:'start'})) }, [initialSection])

  useEffect(() => {
    if (!selected || selected.id.startsWith('demo-') || !online) { setRelated([]); setInvestigation(null); setRelationshipReviews([]); setReviewTarget(null); setWorkOrders([]); setEvidence([]); return }
    apiFetch('/api/reports/' + selected.id + '/related').then(r => r.json()).then(d => setRelated(d.suggestions ?? [])).catch(() => setRelated([]))
    apiFetch('/api/reports/' + selected.id + '/investigation').then(r => r.json()).then(d => setInvestigation(d)).catch(() => setInvestigation(null))
    apiFetch('/api/reports/' + selected.id + '/relationships').then(r => r.json()).then(d => setRelationshipReviews(Array.isArray(d) ? d : [])).catch(() => setRelationshipReviews([]))
    apiFetch('/api/reports/' + selected.id + '/work-orders').then(r => r.json()).then(d => setWorkOrders(Array.isArray(d) ? d : [])).catch(() => setWorkOrders([]))
    apiFetch('/api/reports/' + selected.id + '/evidence').then(r => r.ok ? r.json() : []).then(d => setEvidence(Array.isArray(d) ? d : [])).catch(() => setEvidence([]))
  }, [selected, online])

  useEffect(() => {
    if (!selected || selected.id.startsWith('demo-') || !online) { setAudit([]); return }
    apiFetch('/api/reports/' + selected.id + '/audit').then(r => r.json()).then(d => setAudit(Array.isArray(d) ? d : [])).catch(() => setAudit([]))
  }, [selected, online])

  const siteGroups = useMemo(() => {
    const groups = new Map<string, number>()
    reports.forEach(report => groups.set(report.location_label, (groups.get(report.location_label) ?? 0) + 1))
    return Array.from(groups.entries()).sort((a, b) => b[1] - a[1]).slice(0, 5)
  }, [reports])
  const filtered = useMemo(() => reports.filter(r =>
    (filter === 'all' || r.status === filter) &&
    (siteFilter === 'all' || r.location_label === siteFilter) &&
    (r.title + r.location_label + r.category).toLowerCase().includes(query.toLowerCase())
  ), [reports, filter, siteFilter, query])
  const workflowStages = [
    { label: 'INCOMING', status: 'received' },
    { label: 'REVIEW', status: 'under_review' },
    { label: 'ACCEPTED', status: 'accepted' },
    { label: 'IN MOTION', status: 'in_progress' },
    { label: 'VERIFY', status: 'awaiting_verification' },
  ]
  const dateStamp = new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date()).toUpperCase()
  const counts = { open: reports.filter(r => !['verified','rejected'].includes(r.status)).length, review: reports.filter(r => ['received','under_review'].includes(r.status)).length, verify: reports.filter(r => r.status === 'awaiting_verification').length }

  async function reassignWorkOrder(order: WorkOrder, staffId: string) {
    try {
      const response = await apiFetch('/api/work-orders/' + order.id, {method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({assignee_id:staffId || null})})
      if (!response.ok) { const body=await response.json().catch(()=>({})); throw new Error(body.detail || 'Assignment could not be updated.') }
      const updated = await response.json()
      setWorkOrders(current=>current.map(item=>item.id===updated.id?updated:item))
      setAssignmentSuggestions(current=>{const next={...current};delete next[order.id];return next})
      const [queue,inbox] = await Promise.all([apiFetch('/api/work-orders').then(r=>r.ok?r.json():[]),apiFetch('/api/notifications').then(r=>r.ok?r.json():null)])
      setQueueOrders(Array.isArray(queue)?queue:[])
      setNotifications(Array.isArray(inbox?.items)?inbox.items:[])
    } catch (err) { setError(err instanceof Error ? err.message : 'Assignment update failed') }
  }

  async function markNotificationRead(item: StaffNotification) {
    try {
      const response = await apiFetch('/api/notifications/' + item.id + '/read', {method:'PATCH'})
      if (!response.ok) throw new Error('Notification could not be updated.')
      setNotifications(current=>current.map(entry=>entry.id===item.id?{...entry,read_at:new Date().toISOString()}:entry))
    } catch (err) { setError(err instanceof Error ? err.message : 'Notification update failed') }
  }

  async function submit(e: FormEvent) {
    e.preventDefault(); setError('')
    try {
      const res = await apiFetch('/api/reports', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(form) })
      if (!res.ok) throw new Error('Could not submit report. Check required fields and API.')
      const created = await res.json(); setShowForm(false); setForm({title:'',description:'',category:'Facilities',location_label:''}); await refresh(); setSelected(created)
    } catch (err) { setError(err instanceof Error ? err.message : 'Submission failed') }
  }
  async function advanceWorkflow(report: Report) {
    const next: Record<string, { status: string; note: string; label: string }> = {
      received: { status: 'under_review', note: 'Accepted for initial coordinator review', label: 'Move to review' },
      under_review: { status: 'accepted', note: 'Coordinator accepted this report for action', label: 'Accept report' },
      accepted: { status: 'in_progress', note: 'Work has started', label: 'Start work' },
      in_progress: { status: 'awaiting_verification', note: 'Work reported complete; verification requested', label: 'Request verification' },
    }
    const step = next[report.status]
    if (!step) return
    try {
      const res = await apiFetch('/api/reports/' + report.id + '/status', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status:step.status,note:step.note}) })
      if (!res.ok) throw new Error('This transition is not available.')
      const updated = await res.json(); setSelected(updated); await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Update failed') }
  }


  async function saveCoordinates(e: FormEvent) {
    e.preventDefault()
    if (!selected) return
    const latitude = Number(geoLatitude), longitude = Number(geoLongitude)
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) { setError('Enter valid decimal coordinates.'); return }
    try {
      const response = await apiFetch('/api/reports/' + selected.id + '/location', {
        method:'PATCH', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({latitude, longitude, accuracy_m:geoAccuracy ? Number(geoAccuracy) : null, method:geoMethod, source_note:geoSourceNote})
      })
      if (!response.ok) { const body=await response.json().catch(()=>({})); throw new Error(body.detail || 'Coordinates could not be recorded.') }
      const updated = await response.json()
      setSelected(updated)
      setGeoSourceNote('')
      await refresh()
      setSelected(updated)
    } catch (err) { setError(err instanceof Error ? err.message : 'Location update failed') }
  }

  async function submitRelationshipReview(e: FormEvent) {
    e.preventDefault()
    if (!selected || !reviewTarget) return
    try {
      const res = await apiFetch('/api/reports/' + selected.id + '/relationships/' + reviewTarget.report_id + '/review', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({decision: reviewDecision, rationale: reviewRationale})
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || 'Review could not be recorded.')
      }
      setReviewTarget(null)
      setReviewRationale('')
      const reviews = await apiFetch('/api/reports/' + selected.id + '/relationships').then(r => r.json())
      setRelationshipReviews(Array.isArray(reviews) ? reviews : [])
      const history = await apiFetch('/api/reports/' + selected.id + '/audit').then(r => r.json())
      setAudit(Array.isArray(history) ? history : [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Relationship review failed') }
  }

  async function submitVerification(e: FormEvent) {
    e.preventDefault()
    if (!selected) return
    try {
      const res = await apiFetch('/api/reports/' + selected.id + '/verify', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({evidence_kind: verificationKind, evidence_details: verificationDetails, evidence_ids: selectedEvidenceIds})
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || 'Verification could not be recorded.')
      }
      const updated = await res.json()
      setSelected(updated)
      setVerificationDetails('')
      setSelectedEvidenceIds([])
      await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Verification failed') }
  }


  async function uploadEvidence(file?: File) {
    if (!selected || !file) return
    if (file.size > 8 * 1024 * 1024) { setError('Evidence files must be 8 MB or smaller.'); return }
    setUploadingEvidence(true); setError('')
    try {
      const body = new FormData(); body.append('file', file)
      const response = await apiFetch('/api/reports/' + selected.id + '/evidence', {method:'POST', body})
      if (!response.ok) { const detail = await response.json().catch(()=>({})); throw new Error(detail.detail || 'Evidence upload failed.') }
      const record = await response.json()
      setEvidence(current => [record, ...current])
      const history = await apiFetch('/api/reports/' + selected.id + '/audit').then(r => r.json())
      setAudit(Array.isArray(history) ? history : [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Evidence upload failed') }
    finally { setUploadingEvidence(false) }
  }

  async function downloadEvidence(item: Evidence) {
    try {
      const response = await apiFetch('/api/evidence/' + item.id + '/download')
      if (!response.ok) throw new Error('You are not authorised to download this evidence.')
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a'); anchor.href = url; anchor.download = item.original_name
      document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url)
    } catch (err) { setError(err instanceof Error ? err.message : 'Evidence download failed') }
  }

  async function createWorkOrder(e: FormEvent) {
    e.preventDefault(); if (!selected) return
    try {
      const res = await apiFetch('/api/reports/' + selected.id + '/work-orders', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({title:workTitle, description:workDescription, assignee_id:workAssigneeId || null, due_at:workDue ? new Date(workDue).toISOString() : null})})
      if (!res.ok) { const body = await res.json().catch(() => ({})); throw new Error(body.detail || 'Work order could not be created.') }
      const created = await res.json(); setWorkOrders(current => [created, ...current]); const queue = await apiFetch('/api/work-orders').then(r => r.json()); setQueueOrders(Array.isArray(queue) ? queue : []); setWorkTitle(''); setWorkDescription(''); setWorkAssigneeId(''); setWorkDue('')
      const history = await apiFetch('/api/reports/' + selected.id + '/audit').then(r => r.json()); setAudit(Array.isArray(history) ? history : [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Work order creation failed') }
  }
  async function suggestAssignment(order: WorkOrder) {
    setLoadingSuggestions(order.id)
    try {
      const response = await apiFetch('/api/work-orders/' + order.id + '/assignment-suggestions')
      if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || 'Assignment suggestions are unavailable.') }
      const data = await response.json()
      setAssignmentSuggestions(current => ({...current, [order.id]: Array.isArray(data.suggestions) ? data.suggestions : []}))
    } catch (err) { setError(err instanceof Error ? err.message : 'Assignment suggestions failed') }
    finally { setLoadingSuggestions(null) }
  }

  async function moveWorkOrder(order: WorkOrder, target?: string) {
    const next = target ?? (order.status === 'open' ? 'in_progress' : order.status === 'in_progress' ? 'completed' : order.status === 'blocked' ? 'in_progress' : null); if (!next) return
    const notes: Record<string,string> = {in_progress:'Work accepted or resumed by the assigned operator.',completed:'Work marked complete by the operator; report still requires verification.',blocked:'Work blocked; a reason must be added to the audit trail.',cancelled:'Work order cancelled by the operator.'}
    const note = notes[next]
    try {
      const res = await apiFetch('/api/work-orders/' + order.id + '/status', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status:next,note})})
      if (!res.ok) { const body = await res.json().catch(() => ({})); throw new Error(body.detail || 'Work order status could not be changed.') }
      const updated = await res.json(); setWorkOrders(current => current.map(item => item.id === updated.id ? updated : item)); setQueueOrders(current => current.map(item => item.id === updated.id ? {...item,...updated} : item))
      if (selected?.id === order.report_id) { const history = await apiFetch('/api/reports/' + selected.id + '/audit').then(r => r.json()); setAudit(Array.isArray(history) ? history : []) }
    } catch (err) { setError(err instanceof Error ? err.message : 'Work order update failed') }
  }
  async function exportCaseRegister() {
    setExporting(true)
    try {
      const response = await apiFetch('/api/exports/reports.csv')
      if (!response.ok) throw new Error(response.status === 403 ? 'Coordinator access is required to export the case register.' : 'Case register export failed.')
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'relay-case-register.csv'
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Case register export failed')
    } finally {
      setExporting(false)
    }
  }

  return <div className="shell">
    <a className="skip-link" href="#main-content">Skip to main content</a>
    <aside className="rail">
      <div className="mark">R<span>.</span></div>
      <div className="rail-rule" />
      <div className="rail-index"><span>FIELD</span><b>01</b><i/></div>
      <div className="rail-bottom"><span className="avatar">OP</span></div>
    </aside>
    <main className="main" id="main-content" tabIndex={-1}>
      <header className="topbar">
        <div className="wordmark">RELAY <span>/ FIELD OPERATIONS</span></div><button className="home-return" type="button" onClick={onExit}>← COMMAND CENTRE</button>{online && (staffRole === 'coordinator' || staffRole === 'admin') && <button className="export-link" type="button" onClick={exportCaseRegister} disabled={exporting}>{exporting ? 'PREPARING…' : 'EXPORT REGISTER ↓'}</button>}<a className="public-intake-link" href="/report">PUBLIC INTAKE ↗</a>
        <div className="top-right"><form className="staff-connect" onSubmit={e=>{e.preventDefault();localStorage.setItem('relay_staff_token',tokenDraft.trim());setStaffToken(tokenDraft.trim());setTokenDraft('');refresh()}}><input aria-label="Staff access token" type="password" value={tokenDraft} onChange={e=>setTokenDraft(e.target.value)} placeholder={staffToken?'Staff token saved':'Staff access token'}/><button type="submit">CONNECT</button>{staffToken && <button type="button" onClick={()=>{localStorage.removeItem('relay_staff_token');setStaffToken('');refresh()}}>SIGN OUT</button>}</form><span className={'connection ' + (online ? 'live' : '')}><i/> {online ? 'API CONNECTED' : 'LOCAL PREVIEW'}</span><span className="date-stamp">{dateStamp}</span></div>
      </header>
      <section className="notification-inbox" id="notifications"><div className="notification-head"><div><div className="eyebrow">STAFF INBOX / HAND-OFFS</div><b>{notifications.filter(item=>!item.read_at).length} unread notifications</b></div><span>ASSIGNMENT UPDATES</span></div>{notifications.slice(0,5).map(item=><div className={'notification-item '+(item.read_at?'notification-read':'')} key={item.id}><div><b>{item.title}</b><p>{item.body}</p><small>{item.actor} · {time(item.created_at)}</small></div><div className="notification-actions"><button type="button" className="text-control" onClick={()=>{const parent=reports.find(report=>report.id===item.report_id);if(parent)setSelected(parent)}}>OPEN CASE ↗</button>{!item.read_at && <button type="button" className="text-control" onClick={()=>markNotificationRead(item)}>MARK READ</button>}</div></div>)}{notifications.length === 0 && <p className="muted notification-empty">No staff hand-offs have been recorded.</p>}</section>
      <section className="intro">
        <div><div className="eyebrow">CAMPUS NETWORK <span>—</span> OPERATIONS DESK / 01</div><h1>The work,<br/><em>in plain sight.</em></h1><p className="subhead">One working record of what was reported, what changed, and what still needs doing.</p></div>
        <button className="primary" onClick={() => setShowForm(true)}><Plus size={16}/> New report</button>
      </section>
      <section className="metrics">
        <div className="metric"><div className="metric-label">ACTIVE REPORTS <ArrowUpRight size={13}/></div><strong>{counts.open.toString().padStart(2,'0')}</strong><small>Not yet verified or rejected</small></div>
        <div className="metric"><div className="metric-label">NEEDS REVIEW <CircleDot size={13}/></div><strong>{counts.review.toString().padStart(2,'0')}</strong><small>Awaiting coordinator attention</small></div>
        <div className="metric"><div className="metric-label">VERIFY OUTCOME <ShieldCheck size={13}/></div><strong>{counts.verify.toString().padStart(2,'0')}</strong><small>Work reported as completed</small></div>
        <div className="metric metric-note"><div className="metric-label">SERVICE STANDARD <ShieldCheck size={13}/></div><strong className="signal-text">Report → Review<br/>→ Verify.</strong><small>Every hand-off leaves a record.</small></div>
      </section>
      <section className="operations-strip">
        <div className="workflow-board">
          <div className="section-head"><div><div className="eyebrow">01A / SERVICE FLOW</div><h2>Work in the system</h2></div><span className="board-note">SELECT A STAGE TO FILTER</span></div>
          <div className="stage-track">{workflowStages.map((stage,i)=><button key={stage.status} className={'stage-cell '+(filter===stage.status?'stage-active':'')} onClick={()=>{setFilter(filter===stage.status?'all':stage.status);setSiteFilter('all')}}><span className="stage-no">0{i+1}</span><b>{stage.label}</b><strong>{reports.filter(r=>r.status===stage.status).length.toString().padStart(2,'0')}</strong><i/></button>)}</div>
          <div className="flow-caption"><span>OPEN WORK <b>{counts.open.toString().padStart(2,'0')}</b></span><span>AWAITING VERIFICATION <b>{counts.verify.toString().padStart(2,'0')}</b></span><span>NO AUTOMATIC CLOSURE</span></div>
        </div>
        <div className="site-board">
          <div className="section-head"><div><div className="eyebrow">01B / SITE REGISTER</div><h2>Where it is happening</h2></div><button className="text-control" onClick={()=>setSiteFilter('all')}>CLEAR</button></div>
          <div className="site-list">{siteGroups.length ? siteGroups.map(([site,total],i)=><button key={site} className={'site-row '+(siteFilter===site?'site-selected':'')} onClick={()=>setSiteFilter(siteFilter===site?'all':site)}><span className="site-no">0{i+1}</span><span className="site-name">{site}</span><span className="site-count">{total.toString().padStart(2,'0')}</span></button>) : <p className="muted">Locations will appear as reports arrive.</p>}</div>
          <div className="site-foot"><span>{siteGroups.length} LOCATIONS SHOWN</span><span>BASED ON REPORTED LABELS</span></div>
        </div>
      </section>

      <section className="geo-register" id="geography">
        <div className="geo-register-head"><div><div className="eyebrow">01D / GEOGRAPHIC REGISTER</div><h2>Mapped locations</h2><p>Only coordinates explicitly recorded by authorised staff appear here. Text labels are never geocoded by assumption.</p></div><span className="geo-total">{mappedLocations.length.toString().padStart(2,'0')} / MAPPED</span></div>
        <GeographicMap points={mappedLocations} onSelectReport={(reportId)=>{const report=reports.find(item=>item.id===reportId);if(report)setSelected(report)}} />
        <div className="geo-register-list">{mappedLocations.length ? mappedLocations.map(point=><button key={point.report_id} className={'geo-register-item '+(selected?.id===point.report_id?'active':'')} onClick={()=>{const report=reports.find(item=>item.id===point.report_id);if(report)setSelected(report)}}><span className="geo-pin">◎</span><span><b>{point.title}</b><small>{point.location_label} · {point.latitude.toFixed(5)}, {point.longitude.toFixed(5)}</small></span><span className={'status status-'+point.status}>{label(point.status)}</span></button>) : null}</div>
        <div className="geo-proximity"><div className="eyebrow">PROXIMITY LEADS / 100 METRE REVIEW RADIUS</div>{proximityPairs.length ? proximityPairs.map((pair,i)=><div className="geo-pair" key={pair.first.report_id+'-'+pair.second.report_id}><span>0{i+1}</span><div><b>{pair.first.location_label}</b><small>{pair.first.title} ↔ {pair.second.title}</small></div><strong>{pair.distance_m} m</strong></div>) : <p className="muted">No mapped reports currently fall within 100 metres of another mapped report.</p>}<small className="geo-disclaimer">Distance is a triage signal only. Nearby reports may be unrelated; human review is required.</small></div>
      </section>

      <section className="coordination-board" id="coordination">
        <div className="coordination-head"><div><div className="eyebrow">01C / COORDINATION REGISTER</div><h2>Work across the network</h2><p>Every assigned action, across every open case.</p></div><div className="workload-summary"><div><b>{staffWorkload.reduce((sum,item)=>sum+(item.active_work_orders||0),0)}</b><small>ACTIVE ASSIGNMENTS</small></div><div><b>{staffWorkload.reduce((sum,item)=>sum+(item.blocked_work_orders||0),0)}</b><small>BLOCKED</small></div><div><b>{staffWorkload.reduce((sum,item)=>sum+(item.overdue_work_orders||0),0)}</b><small>OVERDUE</small></div><div><b>{unassignedWork}</b><small>UNASSIGNED</small></div><div><b>{legacyLabelledWork}</b><small>LEGACY LABELS</small></div></div>
        <div className="workload-people">{staffWorkload.filter(item=>item.assignable).map(item=><div key={item.staff_id}><b>{item.actor}</b><small>{item.active_work_orders||0} active · {item.blocked_work_orders||0} blocked · {item.overdue_work_orders||0} overdue</small></div>)}</div>
        {attention && <div className="attention-strip"><div className="attention-top"><span className="eyebrow">QUEUE ATTENTION / LIVE API</span><small>Updated {time(attention.generated_at)}</small></div><div className="attention-counts"><div><b>{attention.stale_active_reports}</b><small>CASES WITHOUT RECENT UPDATE</small></div><div><b>{attention.overdue_active_work_orders}</b><small>OVERDUE ACTIVE ACTIONS</small></div></div><div className="attention-lists"><div><b>Stale cases</b>{attention.stale_reports.slice(0,3).map(item=><button type="button" key={item.report_id} onClick={()=>{const parent=reports.find(r=>r.id===item.report_id);if(parent)setSelected(parent)}}><span>{item.title}</span><small>{item.status.replace(/_/g,' ')} · {item.hours_since_update}h inactive</small></button>)}{attention.stale_reports.length===0 && <small className="muted">No stale active cases.</small>}</div><div><b>Overdue work</b>{attention.overdue_work_orders.slice(0,3).map(item=><button type="button" key={item.work_order_id} onClick={()=>{const parent=reports.find(r=>r.id===item.report_id);if(parent)setSelected(parent)}}><span>{item.title}</span><small>{item.location_label} · {item.hours_overdue}h overdue</small></button>)}{attention.overdue_work_orders.length===0 && <small className="muted">No overdue active work.</small>}</div></div><small className="attention-note">Attention signals use last-updated and due timestamps; they are not contractual SLA breaches or staff performance ratings.</small></div>}
        <div className="coordination-tools"><input aria-label="Search work orders" value={queueSearch} onChange={e=>setQueueSearch(e.target.value)} placeholder="Find task or owner"/><select aria-label="Filter work orders" value={queueFilter} onChange={e=>setQueueFilter(e.target.value)}><option value="open">Open</option><option value="in_progress">In progress</option><option value="blocked">Blocked</option><option value="completed">Completed</option><option value="overdue">Overdue</option><option value="all">All work</option></select></div></div>
        {online ? <div className="coordination-list">{queueOrders.filter(order => (queueFilter==="all" || (queueFilter==="overdue" ? !!order.due_at && new Date(order.due_at).getTime()<Date.now() && !["completed","cancelled"].includes(order.status) : order.status===queueFilter)) && (order.title+" "+(order.assignee||"")+" "+(order.report_title||"")+" "+(order.location_label||"")).toLowerCase().includes(queueSearch.toLowerCase())).map(order=><div className="coordination-row" key={order.id}><div className="coordination-main"><b>{order.title}</b><small>{order.report_title} · {order.location_label}</small><small>OWNER / {order.assignee || "UNASSIGNED"} · DUE / {order.due_at ? time(order.due_at) : "NOT SET"}</small></div><span className={"status work-status-"+order.status}>{label(order.status)}</span><button type="button" className="text-control" onClick={()=>{const parent=reports.find(r=>r.id===order.report_id);if(parent)setSelected(parent)}}>OPEN CASE ↗</button>{["open","in_progress","blocked"].includes(order.status) && <button type="button" className="work-action" onClick={()=>moveWorkOrder(order)}>{order.status==="open"?"Start":order.status==="blocked"?"Resume":"Complete"}</button>}</div>)}{queueOrders.filter(order => (queueFilter==="all" || (queueFilter==="overdue" ? !!order.due_at && new Date(order.due_at).getTime()<Date.now() && !["completed","cancelled"].includes(order.status) : order.status===queueFilter)) && (order.title+" "+(order.assignee||"")+" "+(order.report_title||"")+" "+(order.location_label||"")).toLowerCase().includes(queueSearch.toLowerCase())).length===0 && <p className="muted coordination-empty">No work orders in this view.</p>}</div> : <p className="muted">Connect the API to load the live coordination register. Sample cases are not treated as real assignments.</p>}
      </section>
      <section className="workarea" id="cases">
        <div className="list-panel">
          <div className="section-head"><div><div className="eyebrow">02 / INTAKE QUEUE</div><h2>Reports <span className="count">{filtered.length}</span></h2></div><button className="icon-button" onClick={refresh} aria-label="Refresh"><RefreshCw size={15}/></button></div>
          <div className="toolbar"><div className="search"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Find a report or place"/></div><div className="filter-wrap"><Filter size={14}/><select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All statuses</option><option value="received">Received</option><option value="under_review">Under review</option><option value="accepted">Accepted</option><option value="in_progress">In progress</option><option value="awaiting_verification">Verify</option><option value="verified">Verified</option></select></div></div>
          {error && <div className="notice" role="alert" aria-live="polite">{error}</div>}
          <div className="report-list">
            {loading ? <div className="empty">Loading the queue…</div> : filtered.length === 0 ? <div className="empty">No reports match this view.</div> : filtered.map((r,i)=><button key={r.id} className={'report-row '+(selected?.id===r.id?'chosen':'')} onClick={()=>setSelected(r)}>
              <div className="row-index">{String(i+1).padStart(2,'0')}</div><div className="row-main"><div className="row-title">{r.title}</div><div className="row-meta">{r.location_label} <span>·</span> {r.category}</div></div><div className="row-end"><span className={'status status-'+r.status}>{label(r.status)}</span><small>{time(r.created_at)}</small></div><ChevronRight size={15} className="chevron"/>
            </button>)}
          </div>
          <div className="list-foot"><span>{siteFilter === 'all' ? 'ALL SITES' : siteFilter.toUpperCase()}</span><span>SHOWING {filtered.length} / {reports.length} · NEWEST FIRST</span></div>
        </div>
        <aside className="detail-panel">
          <div className="eyebrow">03 / CASE RECORD</div>
          {selected ? <><div className="detail-top"><span className="case-id">CASE / {selected.id.slice(0,8).toUpperCase()}</span><span className={'status status-'+selected.status}>{label(selected.status)}</span></div><h2 className="detail-title">{selected.title}</h2><p className="detail-description">{selected.description}</p><div className="detail-facts"><div><small>REPORTED LOCATION</small><b>{selected.location_label}</b></div><div><small>CATEGORY</small><b>{selected.category}</b></div><div><small>RECEIVED</small><b>{time(selected.created_at)}</b></div></div>

            <div className="detail-section geographic-detail"><div className="section-head"><div><div className="eyebrow">LOCATION / GEOGRAPHIC CONTEXT</div><h3>Site coordinates</h3></div><span className="count">{selected.latitude != null && selected.longitude != null ? 'PIN' : '—'}</span></div>
              {selected.latitude != null && selected.longitude != null ? <><iframe className="case-map" title={'Map for '+selected.location_label} loading="lazy" referrerPolicy="no-referrer" src={'https://www.openstreetmap.org/export/embed.html?bbox='+[selected.longitude-0.003,selected.latitude-0.003,selected.longitude+0.003,selected.latitude+0.003].join('%2C')+'&layer=mapnik&marker='+selected.latitude+'%2C'+selected.longitude}/><div className="geo-meta"><b>{selected.latitude.toFixed(6)}, {selected.longitude.toFixed(6)}</b><small>{selected.location_method?.replace('_',' ') || 'Recorded coordinates'} · {selected.location_accuracy_m ? '±'+selected.location_accuracy_m+' m' : 'Accuracy not supplied'}</small><small>{selected.location_source_note}</small><a href={'https://www.openstreetmap.org/?mlat='+selected.latitude+'&mlon='+selected.longitude+'#map=18/'+selected.latitude+'/'+selected.longitude} target="_blank" rel="noreferrer">OPEN FULL MAP ↗</a></div></> : <p className="muted">No geographic coordinates are recorded for this report. The location label remains text-only until a coordinator supplies a GPS reading or official geocoding result.</p>}
              {staffRole === 'coordinator' || staffRole === 'admin' ? <form className="geo-capture-form" onSubmit={saveCoordinates}><div className="eyebrow">RECORD COORDINATES / COORDINATOR ONLY</div><div className="form-grid"><label>LATITUDE<input required type="number" min="-90" max="90" step="any" value={geoLatitude} onChange={e=>setGeoLatitude(e.target.value)} placeholder="e.g. 30.9010"/></label><label>LONGITUDE<input required type="number" min="-180" max="180" step="any" value={geoLongitude} onChange={e=>setGeoLongitude(e.target.value)} placeholder="e.g. 75.8573"/></label></div><div className="form-grid"><label>METHOD<select value={geoMethod} onChange={e=>setGeoMethod(e.target.value)}><option value="manual_gps">On-site GPS reading</option><option value="official_geocode">Official geocoding reference</option></select></label><label>ACCURACY (METRES)<input type="number" min="0.1" max="10000" step="any" value={geoAccuracy} onChange={e=>setGeoAccuracy(e.target.value)} placeholder="Optional"/></label></div><label>SOURCE / HOW WAS THIS CONFIRMED?<textarea required minLength={10} maxLength={500} rows={2} value={geoSourceNote} onChange={e=>setGeoSourceNote(e.target.value)} placeholder="Describe the GPS device, site reading or authoritative map reference."/></label><button className="primary wide" type="submit">Save coordinates <Crosshair size={14}/></button><small>Coordinates are recorded with their stated source, not independently verified by RELAY. Incorrect readings can misplace a report.</small></form> : null}
            </div>
            <div className="detail-section"><div className="eyebrow">RELATED RECORDS / TEXTUAL LEADS</div>{selected.id.startsWith('demo-') ? <p className="muted">Connect the API to calculate transparent similarity suggestions.</p> : related.length ? related.map((item,i)=><div className="related" key={item.report_id}><span>0{i+1}</span><div><b>Possible related report</b><small>{item.reasons?.join(' · ')}</small></div><strong>{Math.round(item.score*100)}%</strong></div>) : <p className="muted">No candidate links found. Similarity is not evidence of a shared cause.</p>}</div>
            <div className="detail-section" id="sentinel"><div className="eyebrow">SENTINEL / INVESTIGATION</div>{investigation?.leads?.length ? <><p className="muted">{investigation.summary} {investigation.notice}</p>{investigation.leads.slice(0,3).map((lead:any)=><div className="lead-card" key={lead.report_id}><div className="related"><span>↳</span><div><b>{lead.title}</b><small>{lead.evidence.join(' · ')}</small><small>{lead.interpretation}</small></div><strong>{Math.round(lead.score*100)}<small> signal</small></strong></div><div className="lead-actions"><button type="button" onClick={()=>{setReviewTarget(lead);setReviewDecision('related')}}>Confirm relationship</button><button type="button" onClick={()=>{setReviewTarget(lead);setReviewDecision('not_related')}}>Dismiss lead</button></div></div>)}{reviewTarget && <form className="review-form" onSubmit={submitRelationshipReview}><div className="eyebrow">{reviewDecision === 'related' ? 'CONFIRM RELATIONSHIP' : 'DISMISS SUGGESTION'}</div><p className="muted">{reviewTarget.title}</p><label>Coordinator rationale<textarea required minLength={20} maxLength={1000} rows={3} value={reviewRationale} onChange={e=>setReviewRationale(e.target.value)} placeholder="Explain what you reviewed and why this decision was made."/></label><div className="review-buttons"><button type="button" onClick={()=>setReviewTarget(null)}>Cancel</button><button className="primary" type="submit">Save review</button></div></form>}<p className="muted">Scores are heuristic signals, not probabilities. Human decisions are recorded separately; original reports are never merged.</p></> : <p className="muted">No investigation leads available. SENTINEL only surfaces explainable overlaps; it does not infer proof or root cause.</p>}</div>
            <div className="detail-section"><div className="eyebrow">HUMAN REVIEW RECORD</div>{relationshipReviews.length ? relationshipReviews.map((item:any)=><div className="history-event" key={item.id}><span className="history-dot"/><div><b>{item.decision === 'related' ? 'Relationship confirmed' : 'Suggestion dismissed'}</b><small>{item.rationale}</small><small>{item.actor} · {time(item.created_at)}</small></div></div>) : <p className="muted">No coordinator relationship decisions recorded.</p>}</div>
            <div className="detail-section work-orders-section" id="work-orders"><div className="section-head"><div><div className="eyebrow">COORDINATION / WORK ORDERS</div><h3>Actions assigned</h3></div><span className="count">{workOrders.length}</span></div>
              {selected.id.startsWith("demo-") ? <p className="muted">Connect the API to create and track accountable work.</p> : <>
                {workOrders.length ? workOrders.map(order => <div className="work-order" key={order.id}>
                  <div className="work-order-top"><b>{order.title}</b><span className={"status work-status-"+order.status}>{label(order.status)}</span></div>
                  <p>{order.description}</p><div className="work-order-meta"><span>OWNER / {order.assignee || "UNASSIGNED"}</span><span>DUE / {order.due_at ? time(order.due_at) : "NOT SET"}</span></div>{['operator','coordinator','admin'].includes(staffRole) && <label className="reassign-control">REASSIGN TO<select aria-label={'Reassign '+order.title} value={order.assignee_id || ''} onChange={e=>reassignWorkOrder(order,e.target.value)}><option value="">Unassigned</option>{staffMembers.filter(member=>member.assignable).map(member=><option key={member.staff_id} value={member.staff_id}>{member.actor}</option>)}</select></label>}{['coordinator','admin'].includes(staffRole) && ['open','in_progress','blocked'].includes(order.status) && <div className="assignment-assist"><button type="button" className="text-control" disabled={loadingSuggestions===order.id} onClick={()=>suggestAssignment(order)}>{loadingSuggestions===order.id?'ASSESSING WORKLOAD…':'SUGGEST AN OWNER ↗'}</button>{assignmentSuggestions[order.id] && <div className="assignment-suggestions"><small>WORKLOAD SIGNALS / COORDINATOR DECISION REQUIRED</small>{assignmentSuggestions[order.id].length ? assignmentSuggestions[order.id].map(item=><div className="assignment-suggestion" key={item.staff_id}><span><b>{item.actor}</b><small>{item.active_work_orders} active · {item.blocked_work_orders} blocked · {item.overdue_work_orders} overdue</small></span><button type="button" className="text-control" onClick={()=>reassignWorkOrder(order,item.staff_id)}>ASSIGN</button></div>) : <p className="muted">No eligible staff suggestions are available.</p>}<p className="muted">Workload is not a measure of skill or availability. Confirm suitability before assigning.</p></div>}</div>}
                  {["open","in_progress"].includes(order.status) && <button type="button" className="work-action" onClick={() => moveWorkOrder(order)}>{order.status === "open" ? "Accept and start →" : "Mark work complete →"}</button>}{order.status === "in_progress" && <button type="button" className="work-action" onClick={() => moveWorkOrder(order,"blocked")}>Mark blocked</button>}{["open","in_progress","blocked"].includes(order.status) && <button type="button" className="work-action muted-action" onClick={() => moveWorkOrder(order,"cancelled")}>Cancel</button>}
                </div>) : <p className="muted">No work orders have been raised against this report.</p>}
                {!["verified","rejected"].includes(selected.status) && <form className="work-order-form" onSubmit={createWorkOrder}>
                  <div className="eyebrow">RAISE AN ACTION</div>
                  <label>WORK ITEM<input required minLength={5} maxLength={140} value={workTitle} onChange={e=>setWorkTitle(e.target.value)} placeholder="e.g. Inspect the pipe joint"/></label>
                  <label>INSTRUCTIONS<textarea required minLength={10} maxLength={3000} rows={2} value={workDescription} onChange={e=>setWorkDescription(e.target.value)} placeholder="Define the task and expected hand-back."/></label>
                  <div className="form-grid"><label>ASSIGN TO STAFF<select value={workAssigneeId} onChange={e=>setWorkAssigneeId(e.target.value)}><option value="">Unassigned</option>{staffMembers.filter(member=>member.assignable).map(member=><option key={member.staff_id} value={member.staff_id}>{member.actor} · {member.role}</option>)}</select></label><label>DUE BY<input type="datetime-local" value={workDue} onChange={e=>setWorkDue(e.target.value)}/></label></div>
                  <small className="evidence-note">Assignments use configured staff identities. Unassigned work remains visible in the workload register.</small>
                  <button className="primary wide" type="submit">Create work order <ArrowUpRight size={14}/></button></form>}
                <p className="muted">Completing a work order does not verify or close its parent report. The report still requires separate evidence-gated verification.</p>
              </>}</div>

            <div className="detail-section evidence-section" id="evidence"><div className="section-head"><div><div className="eyebrow">EVIDENCE / ATTACHMENTS</div><h3>Material on record</h3></div><span className="count">{evidence.length}</span></div>
              {selected.id.startsWith('demo-') ? <p className="muted">Evidence storage is available when the API is connected.</p> : <>
                {evidence.length ? evidence.map(item => <div className="evidence-row" key={item.id}><div className="evidence-file-mark">{item.media_type === 'application/pdf' ? 'PDF' : 'IMG'}</div><div className="evidence-file-info"><b>{item.original_name}</b><small>{(item.size_bytes/1024).toFixed(1)} KB · {item.uploaded_by} · {time(item.created_at)}</small><small>SHA-256 / {item.sha256.slice(0,16)}…</small></div><button type="button" className="work-action" onClick={()=>downloadEvidence(item)}>Download ↗</button></div>) : <p className="muted">No evidence files have been attached to this case.</p>}
                <label className="evidence-upload">{uploadingEvidence ? 'STORING EVIDENCE…' : '＋ ATTACH JPEG, PNG OR PDF'}<input type="file" accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf" disabled={uploadingEvidence} onChange={e=>{const file=e.target.files?.[0];void uploadEvidence(file);e.currentTarget.value=''}}/></label>
                <small className="evidence-note">Maximum 8 MB per file. Files are stored privately and downloads require staff authentication. SHA-256 is recorded for integrity reference; it does not prove authenticity.</small>
              </>}
            </div>
            <div className="detail-section"><div className="eyebrow">CASE HISTORY</div>{audit.length ? audit.map((event,i)=><div className="history-event" key={event.id}><span className="history-dot"/><div><b>{event.event_type.replace(/\./g,' ')}</b><small>{event.detail}</small><small>{event.actor} · {time(event.created_at)}</small></div></div>) : <p className="muted">No persisted activity history available for this sample.</p>}</div>
            <div className="detail-actions">{['received','under_review','accepted','in_progress'].includes(selected.status) && !selected.id.startsWith('demo-') && <button className="primary wide" onClick={()=>advanceWorkflow(selected)}>{({received:'Move to review',under_review:'Accept report',accepted:'Start work',in_progress:'Request verification'} as Record<string,string>)[selected.status]} <ArrowDownRight size={15}/></button>}{selected.status === 'awaiting_verification' && !selected.id.startsWith('demo-') && <form className="verification-form" onSubmit={submitVerification}><div className="eyebrow">RECORD VERIFICATION</div><label>Evidence type<select value={verificationKind} onChange={e=>setVerificationKind(e.target.value)}><option value="on_site_inspection">On-site inspection</option><option value="photo_reference">Photo reference</option><option value="document_reference">Document reference</option><option value="reporter_follow_up">Reporter follow-up</option></select></label><label>What was checked?<textarea required minLength={20} maxLength={2000} rows={3} value={verificationDetails} onChange={e=>setVerificationDetails(e.target.value)} placeholder="Describe the independent check and what it established."/></label>{evidence.length > 0 && <fieldset className="verification-evidence"><legend>ATTACH FILES TO THIS DECISION</legend>{evidence.map(item=><label key={item.id}><input type="checkbox" checked={selectedEvidenceIds.includes(item.id)} onChange={e=>setSelectedEvidenceIds(current=>e.target.checked?[...current,item.id]:current.filter(id=>id!==item.id))}/><span>{item.original_name}</span></label>)}</fieldset>}<button className="primary wide" type="submit">Record verification <ShieldCheck size={15}/></button><small>Verification records the authorised reviewer and written findings. Attachments are retained separately in the evidence register; review them before making a decision.</small></form>}<p><ShieldCheck size={14}/> Status changes are recorded. Verification requires an evidence description.</p></div>
          </> : <div className="empty-detail"><Crosshair size={25}/><p>Select a report to inspect its history and possible connections.</p></div>}
        </aside>
      </section>
      <footer><span>RELAY / FIELD OPERATIONS REGISTER</span><span>PEOPLE DECIDE. THE RECORD REMAINS.</span></footer>
    </main>
    {showForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowForm(false)}}><form className="modal" onSubmit={submit}><div className="modal-head"><div><div className="eyebrow">NEW INTAKE / 01</div><h2>Submit a report</h2></div><button type="button" className="icon-button" onClick={()=>setShowForm(false)}><X size={18}/></button></div><label>SHORT TITLE<input required minLength={5} maxLength={120} value={form.title} onChange={e=>setForm({...form,title:e.target.value})} placeholder="What happened?"/></label><label>DESCRIPTION<textarea required minLength={10} maxLength={4000} rows={4} value={form.description} onChange={e=>setForm({...form,description:e.target.value})} placeholder="Describe what you observed. Avoid assumptions."/></label><div className="form-grid"><label>CATEGORY<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}><option>Facilities</option><option>Accessibility</option><option>Safety</option><option>Equipment</option><option>Sanitation</option><option>Other</option></select></label><label>LOCATION<input required minLength={2} value={form.location_label} onChange={e=>setForm({...form,location_label:e.target.value})} placeholder="Building, floor, room"/></label></div><div className="form-note">Your report is recorded as received. A submission does not mean the issue has been independently verified.</div><button className="primary wide" type="submit">Submit report <ArrowUpRight size={15}/></button></form></div>}
  </div>
}


function PublicReportPage() {
  const [form, setForm] = useState({title:'',description:'',category:'Facilities',location_label:''})
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [receipt, setReceipt] = useState<{id:string;created_at:string}|null>(null)
  async function submit(e: FormEvent) {
    e.preventDefault(); setSending(true); setError('')
    try {
      const response = await fetch(API + '/api/reports', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(form)})
      if (!response.ok) { const body = await response.json().catch(()=>({})); throw new Error(body.detail || 'The report could not be submitted.') }
      const data = await response.json(); setReceipt({id:data.id,created_at:data.created_at})
    } catch (err) { setError(err instanceof Error ? err.message : 'Submission failed. Please try again.') }
    finally { setSending(false) }
  }
  return <><a className="skip-link" href="#public-main">Skip to report form</a><main className="public-page" id="public-main" tabIndex={-1}><header className="public-header"><a href="/" className="public-brand">RELAY<span>.</span></a><span>FIELD REPORTING / 01</span><a href="/">OPERATIONS DESK ↗</a></header>
    <section className="public-intro"><div className="eyebrow">CAMPUS NETWORK / PUBLIC INTAKE</div><h1>Tell us what<br/><em>you noticed.</em></h1><p>Submit an observation for the campus operations team to review. Describe what you saw, where it happened, and when relevant. You do not need to identify a cause.</p></section>
    {receipt ? <section className="public-receipt"><div className="eyebrow">REPORT RECEIVED</div><h2>Thank you. It is in the queue.</h2><p>Your reference is <b>{receipt.id.slice(0,8).toUpperCase()}</b>. Keep this reference if you need to discuss the report with the operations team.</p><p className="public-disclaimer">Submission records an observation. It does not mean the issue has been independently verified or that a response time is guaranteed.</p><button className="primary" onClick={()=>{setReceipt(null);setForm({title:'',description:'',category:'Facilities',location_label:''})}}>Submit another report</button></section> : <form className="public-form" onSubmit={submit}>
      <label>WHAT HAPPENED?<input required minLength={5} maxLength={120} value={form.title} onChange={e=>setForm({...form,title:e.target.value})} placeholder="A short description"/></label>
      <label>WHAT DID YOU OBSERVE?<textarea required minLength={10} maxLength={4000} rows={5} value={form.description} onChange={e=>setForm({...form,description:e.target.value})} placeholder="Describe observable details. Avoid guessing at the cause."/></label>
      <div className="form-grid"><label>TYPE OF ISSUE<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}><option>Facilities</option><option>Accessibility</option><option>Safety</option><option>Equipment</option><option>Sanitation</option><option>Other</option></select></label><label>WHERE DID IT HAPPEN?<input required minLength={2} maxLength={180} value={form.location_label} onChange={e=>setForm({...form,location_label:e.target.value})} placeholder="Building, floor, room or landmark"/></label></div>
      <p className="public-disclaimer">Please do not include passwords, sensitive personal information, or details about other people that are not necessary to understand the issue. Do not use this form for emergencies.</p>
      {error && <p className="public-error" role="alert">{error}</p>}<button className="primary" type="submit" disabled={sending}>{sending?'Submitting…':'Submit report'} <ArrowUpRight size={15}/></button>
    </form>}
    <footer className="public-footer"><span>RELAY / REPORT → REVIEW → VERIFY</span><span>OBSERVATIONS ARE REVIEWED BY PEOPLE.</span></footer>
  </main></>
}

type RelayMode = 'standby' | 'listening' | 'analysing' | 'responding'

type SpeechRecognitionResultEvent = Event & { results: ArrayLike<ArrayLike<{ transcript: string }>> }
type SpeechRecognitionLike = {
  lang: string
  interimResults: boolean
  maxAlternatives: number
  onresult: ((event: SpeechRecognitionResultEvent) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}
type SpeechRecognitionWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike
  webkitSpeechRecognition?: new () => SpeechRecognitionLike
}

function RelayPresence({ mode }: { mode: RelayMode }) {
  return <section className={`presence-stage presence-${mode}`} aria-label="SENTINEL intelligence presence">
    <div className="presence-orbit orbit-one"/><div className="presence-orbit orbit-two"/><div className="presence-orbit orbit-three"/>
    <div className="presence-core"><div className="core-ring ring-a"/><div className="core-ring ring-b"/><div className="core-ring ring-c"/><div className="core-eye"><span/><i/></div></div>
    <div className="presence-coordinate coordinate-top">S / 01 <span>SENTINEL INTELLIGENCE</span></div>
    <div className="presence-coordinate coordinate-bottom">RELAY NETWORK <span>VOICE INTERFACE / READY</span></div>
    <div className="presence-readout"><span className="presence-led"/>{mode === 'standby' ? 'STANDING BY' : mode === 'listening' ? 'LISTENING' : mode === 'analysing' ? 'ASSESSING REQUEST' : 'RESPONSE READY'}</div>
    <div className="presence-controls" aria-label="Presence state"><span>SENTINEL / {mode.toUpperCase()}</span></div>
  </section>
}

function CommandCentre({ onOpenOperations }: { onOpenOperations: (section?: string) => void }) {
  const [mode, setMode] = useState<RelayMode>('standby')
  const [menuOpen, setMenuOpen] = useState(false)
  const [command, setCommand] = useState('')
  const [reply, setReply] = useState('')
  const [conversation, setConversation] = useState<Array<{role:'user'|'assistant';content:string}>>([])
  const [lastCommand, setLastCommand] = useState('')
  const [voiceEnabled, setVoiceEnabled] = useState(true)
  const [micActive, setMicActive] = useState(false)
  const [voiceNotice, setVoiceNotice] = useState('VOICE OUTPUT ENABLED · MICROPHONE AVAILABLE ON SUPPORTED BROWSERS')
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const timersRef = useRef<number[]>([])
  const recognitionConstructor = typeof window !== 'undefined'
    ? ((window as SpeechRecognitionWindow).SpeechRecognition || (window as SpeechRecognitionWindow).webkitSpeechRecognition)
    : undefined
  const speak = (message: string) => {
    if (!voiceEnabled || !('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(message)
    const voices = window.speechSynthesis.getVoices()
    utterance.voice = voices.find(voice => /^en-GB/i.test(voice.lang)) || voices.find(voice => /^en/i.test(voice.lang)) || null
    utterance.lang = utterance.voice?.lang || 'en-GB'
    utterance.rate = 0.88
    utterance.pitch = 0.72
    utterance.volume = 0.92
    window.speechSynthesis.speak(utterance)
  }
  const sendConversation = async (text: string) => {
    const next: Array<{role:'user'|'assistant';content:string}> = [...conversation, {role: 'user', content: text}].slice(-20)
    setConversation(next)
    setMode('analysing')
    setReply('Connecting to SENTINEL intelligence…')
    try {
      if (!API) throw new Error('SENTINEL conversational service is not connected. The API must be hosted and VITE_RELAY_API configured for this website.')
      const response = await apiFetch('/api/sentinel/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({messages: next}),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'SENTINEL could not complete that request.')
      const answer = String(data.reply || '').trim()
      if (!answer) throw new Error('SENTINEL returned an empty response. Please try again.')
      const updated: typeof next = [...next, {role: 'assistant', content: answer}].slice(-20)
      setConversation(updated)
      setReply(answer)
      setMode('responding')
      speak(answer)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'SENTINEL is temporarily unavailable.'
      setReply(message)
      const updated: typeof next = [...next, {role: 'assistant', content: message}].slice(-20)
      setConversation(updated)
      setMode('responding')
    } finally {
      timersRef.current.push(window.setTimeout(() => setMode('standby'), 5000))
    }
  }
  const submitCommand = (raw: string) => {
    const text = raw.trim()
    if (!text || mode !== 'standby') return
    setLastCommand(text)
    setCommand('')
    setMode('listening')
    setReply('Understood. Assessing your request.')
    const lower = text.toLowerCase()
    const destination = /public intake|submit report|new report/.test(lower) ? 'report'
      : /notification|inbox|hand.?off/.test(lower) ? 'notifications'
      : /sentinel|investigat|related report/.test(lower) ? 'cases'
      : /map|geograph|location|nearby/.test(lower) ? 'geography'
      : /work.?order|assignment|coordination|staff/.test(lower) ? 'coordination'
      : /evidence|verification|verify/.test(lower) ? 'cases'
      : /case|report|intake|desk|queue/.test(lower) ? 'cases' : ''
    if (!destination) {
      void sendConversation(text)
      return
    }
    const response = destination
      ? 'Request understood. Opening ' + (destination === 'report' ? 'public intake' : destination === 'notifications' ? 'staff notifications' : destination === 'geography' ? 'geographic intelligence' : destination === 'coordination' ? 'work orders and coordination' : 'the case register. Select a case to inspect its SENTINEL investigation and evidence details') + '.'
      : 'I can open cases, SENTINEL investigations, maps, work orders, staff notifications, evidence, or public intake. Choose a case to inspect its evidence-backed investigation leads. I do not infer causes or change operational records on your behalf.'
    setMode('analysing')
    timersRef.current.push(window.setTimeout(() => {
      setReply(response)
      setMode('responding')
      speak(response)
      if (destination) {
        timersRef.current.push(window.setTimeout(() => {
          if (destination === 'report') window.location.assign(import.meta.env.BASE_URL + 'report')
          else onOpenOperations(destination)
        }, voiceEnabled ? Math.min(2600, Math.max(1100, response.length * 38)) : 650))
      } else {
        timersRef.current.push(window.setTimeout(() => setMode('standby'), voiceEnabled ? 3500 : 1800))
      }
    }, 420))
  }
  const startListening = () => {
    if (!recognitionConstructor) {
      setVoiceNotice('MICROPHONE INPUT IS NOT SUPPORTED IN THIS BROWSER. TRY CHROME OR EDGE.')
      return
    }
    if (micActive) {
      recognitionRef.current?.stop()
      setMicActive(false)
      return
    }
    try {
      const recognition = new recognitionConstructor()
      recognition.lang = 'en-GB'
      recognition.interimResults = false
      recognition.maxAlternatives = 1
      recognition.onresult = event => {
        const transcript = event.results[0]?.[0]?.transcript || ''
        setMicActive(false)
        if (transcript) submitCommand(transcript)
      }
      recognition.onerror = () => {
        setMicActive(false)
        setVoiceNotice('MICROPHONE INPUT ENDED. CHECK BROWSER PERMISSION AND TRY AGAIN.')
      }
      recognition.onend = () => setMicActive(false)
      recognitionRef.current = recognition
      setMicActive(true)
      setVoiceNotice('MICROPHONE ACTIVE · SPEAK A SHORT COMMAND')
      recognition.start()
    } catch {
      setMicActive(false)
      setVoiceNotice('MICROPHONE COULD NOT START. CHECK BROWSER PERMISSION.')
    }
  }
  useEffect(() => () => {
    timersRef.current.forEach(window.clearTimeout)
    recognitionRef.current?.stop()
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
  }, [])
  useEffect(() => {
    if (!menuOpen) return
    const menu = document.getElementById('command-menu')
    const focusable = () => menu?.querySelectorAll<HTMLElement>('button:not([disabled]), a[href]')
    focusable()?.[0]?.focus()
    const handleKeys = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        setMenuOpen(false)
      }
      if (event.key === 'Tab') {
        const items = Array.from(focusable() ?? [])
        if (!items.length) return
        const first = items[0]
        const last = items[items.length - 1]
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }
    window.addEventListener('keydown', handleKeys)
    return () => {
      window.removeEventListener('keydown', handleKeys)
      document.querySelector<HTMLButtonElement>('.command-menu-trigger')?.focus()
    }
  }, [menuOpen])
  return <main className="command-centre">
    <header className="command-header"><a className="command-brand" href="/">RELAY<span>.</span></a><div className="command-header-meta"><span>SENTINEL / INTELLIGENCE SYSTEM</span><span><i/> NETWORK / READY</span></div><button className={`command-menu-trigger ${menuOpen?'is-open':''}`} type="button" aria-expanded={menuOpen} aria-controls="command-menu" onClick={()=>setMenuOpen(v=>!v)}><span>EXPLORE</span><b>{menuOpen ? '×' : '+'}</b></button></header>
    {menuOpen && <><button className="menu-scrim" aria-label="Close navigation menu" onClick={()=>setMenuOpen(false)}/><nav className="command-menu" id="command-menu" role="dialog" aria-modal="true" aria-label="RELAY sections">
      <div className="eyebrow">NAVIGATION / 01—08</div><button onClick={()=>{setMenuOpen(false);onOpenOperations('cases')}}><span>01</span><b>Operations desk</b><small>Cases, workflows and coordination</small></button>
      <a href={import.meta.env.BASE_URL + 'report'}><span>02</span><b>Public intake</b><small>Submit a new field observation ↗</small></a>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('cases')}}><span>03</span><b>SENTINEL</b><small>Select a case to inspect investigation leads</small></button>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('geography')}}><span>04</span><b>Geographic intelligence</b><small>Recorded locations and proximity</small></button>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('coordination')}}><span>05</span><b>Work orders</b><small>Ownership, assignments and due actions</small></button>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('coordination')}}><span>06</span><b>Staff & hand-offs</b><small>Team directory, workload and notifications</small></button>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('cases')}}><span>07</span><b>Evidence & verification</b><small>Open a case to inspect its evidence record</small></button>
      <button onClick={()=>{setMenuOpen(false);onOpenOperations('notifications')}}><span>08</span><b>Notifications</b><small>Staff inbox and operational hand-offs</small></button>
      <div className="command-menu-foot">TOOLS OPEN INSIDE THE OPERATIONS DESK</div>
    </nav></>}
    <div className="command-body">
      <section className="command-copy"><div className="eyebrow">FIELD INTELLIGENCE / SYSTEM 001</div><p className="command-kicker">OBSERVE. CONNECT. ACT.</p><h1>Complex systems.<br/><em>Clear decisions.</em></h1><p className="command-description">RELAY brings scattered field observations into one accountable operational picture. SENTINEL helps surface patterns worth investigating — with evidence, limits and human judgement kept in view.</p>
      <form className="command-console" onSubmit={(event: FormEvent) => { event.preventDefault(); submitCommand(command) }}>
        <label htmlFor="relay-command">SENTINEL <span>INTELLIGENCE CONSOLE</span></label><span className="command-hint" id="relay-command-hint">Ask SENTINEL a question or request an operational module. AI guidance is advisory; people remain in control.</span>
        <div className="command-console-row"><input id="relay-command" maxLength={180} autoComplete="off" aria-describedby="relay-command-hint" value={command} onChange={event=>setCommand(event.target.value)} placeholder="Ask SENTINEL… or say “show me the map”" disabled={mode !== 'standby'} /><button type="submit" disabled={!command.trim() || mode !== 'standby'} aria-label="Send command">↗</button></div>
        <div className="sentinel-quick-actions" aria-label="Suggested commands">
          {['Open investigations','Show the map','View work orders'].map(item=><button type="button" key={item} disabled={mode !== 'standby'} onClick={()=>submitCommand(item)}>{item}<span>↗</span></button>)}
        </div>
        <div className="sentinel-voice-row">
          <button type="button" className={voiceEnabled?'voice-toggle is-enabled':'voice-toggle'} aria-pressed={voiceEnabled} onClick={()=>{setVoiceEnabled(v=>{if(v&&'speechSynthesis'in window)window.speechSynthesis.cancel();return !v})}}>{voiceEnabled?'VOICE ON':'VOICE OFF'} <span>{voiceEnabled?'◖':'○'}</span></button>
          <button type="button" className={micActive?'voice-mic is-active':'voice-mic'} onClick={startListening} disabled={mode !== 'standby'} aria-label={micActive?'Stop microphone':'Start microphone'}>{micActive?'STOP LISTENING':'SPEAK A COMMAND'} <span>◉</span></button>
        </div>
        <p className="voice-notice" aria-live="polite">{voiceNotice}</p>
        {conversation.length > 0 && <div className="sentinel-conversation" aria-live="polite" aria-label="SENTINEL conversation">{conversation.slice(-6).map((message,index)=><div className={message.role === 'user' ? 'sentinel-message user-message' : 'sentinel-message assistant-message'} key={conversation.length - 6 + index}><span>{message.role === 'user' ? 'YOU' : 'SENTINEL'}</span><p>{message.content}</p></div>)}</div>}{reply && conversation.length === 0 && <div className="command-response" aria-live="polite"><span>{lastCommand ? 'YOU / ' + lastCommand : 'SENTINEL / RESPONSE'}</span><p>{reply}</p></div>}
      </form><button className="command-enter" onClick={()=>onOpenOperations("cases")}>ENTER OPERATIONS <span>↗</span></button><div className="command-principle"><span>01 / OPERATING PRINCIPLE</span><b>Signals are not proof.<br/>People remain in control.</b></div></section>
      <RelayPresence mode={mode}/>
    </div>
    <footer className="command-footer"><span>RELAY / REAL-WORLD INTELLIGENCE & ACTION NETWORK</span><span>SENTINEL / EXPLAINABLE · HUMAN-LED INTELLIGENCE</span></footer>
  </main>
}

export default function App() {
  const [showOperations, setShowOperations] = useState(false)
  const [initialSection, setInitialSection] = useState('cases')
  if (window.location.pathname === import.meta.env.BASE_URL + 'report') return <PublicReportPage/>
  return showOperations ? <OperationsDesk initialSection={initialSection} onExit={()=>setShowOperations(false)}/> : <CommandCentre onOpenOperations={(section='cases')=>{setInitialSection(section);setShowOperations(true)}}/>
}