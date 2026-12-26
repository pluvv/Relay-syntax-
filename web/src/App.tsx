import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, ChevronRight, CircleDot, Command, Crosshair, Filter, Plus, RefreshCw, Search, ShieldCheck, Signal, SlidersHorizontal, X } from 'lucide-react'

type Report = {
  id: string; title: string; description: string; category: string;
  location_label: string; status: string; created_at: string;
}
const API = import.meta.env.VITE_RELAY_API ?? 'http://127.0.0.1:8000'
const demo: Report[] = [
  { id: 'demo-01', title: 'Water ingress near north stairwell', description: 'Damp patch spreading along the landing wall.', category: 'Facilities', location_label: 'North block · Level 2', status: 'under_review', created_at: new Date().toISOString() },
  { id: 'demo-02', title: 'Ceiling stain outside seminar room', description: 'New discolouration reported after rainfall.', category: 'Facilities', location_label: 'North block · Level 2', status: 'received', created_at: new Date(Date.now()-3600000).toISOString() },
  { id: 'demo-03', title: 'Library access door not closing', description: 'Door remains ajar after use.', category: 'Accessibility', location_label: 'Central library · Ground', status: 'in_progress', created_at: new Date(Date.now()-7200000).toISOString() },
]
const label = (s: string) => s.replace(/_/g, ' ')
const time = (s: string) => new Intl.DateTimeFormat('en-IN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: 'short' }).format(new Date(s))

export default function App() {
  const [reports, setReports] = useState<Report[]>([])
  const [selected, setSelected] = useState<Report | null>(null)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [online, setOnline] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ title: '', description: '', category: 'Facilities', location_label: '' })
  const [related, setRelated] = useState<any[]>([])
  const [investigation, setInvestigation] = useState<any>(null)
  const [audit, setAudit] = useState<any[]>([])
  const [verificationKind, setVerificationKind] = useState('on_site_inspection')
  const [verificationDetails, setVerificationDetails] = useState('')
  const [reviewTarget, setReviewTarget] = useState<any>(null)
  const [reviewDecision, setReviewDecision] = useState('related')
  const [reviewRationale, setReviewRationale] = useState('')
  const [relationshipReviews, setRelationshipReviews] = useState<any[]>([])

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch(API + '/api/reports')
      if (!res.ok) throw new Error('API unavailable')
      const data = await res.json()
      setReports(data); setOnline(true); setError('')
    } catch {
      setReports(demo); setOnline(false); setError('Showing illustrative sample records · API not connected')
    } finally { setLoading(false) }
  }, [])
  useEffect(() => { refresh() }, [refresh])

  useEffect(() => {
    if (!selected || selected.id.startsWith('demo-') || !online) { setRelated([]); setInvestigation(null); setRelationshipReviews([]); setReviewTarget(null); return }
    fetch(API + '/api/reports/' + selected.id + '/related').then(r => r.json()).then(d => setRelated(d.suggestions ?? [])).catch(() => setRelated([]))
    fetch(API + '/api/reports/' + selected.id + '/investigation').then(r => r.json()).then(d => setInvestigation(d)).catch(() => setInvestigation(null))
    fetch(API + '/api/reports/' + selected.id + '/relationships').then(r => r.json()).then(d => setRelationshipReviews(Array.isArray(d) ? d : [])).catch(() => setRelationshipReviews([]))
  }, [selected, online])

  useEffect(() => {
    if (!selected || selected.id.startsWith('demo-') || !online) { setAudit([]); return }
    fetch(API + '/api/reports/' + selected.id + '/audit').then(r => r.json()).then(d => setAudit(Array.isArray(d) ? d : [])).catch(() => setAudit([]))
  }, [selected, online])

  const filtered = useMemo(() => reports.filter(r =>
    (filter === 'all' || r.status === filter) &&
    (r.title + r.location_label + r.category).toLowerCase().includes(query.toLowerCase())
  ), [reports, filter, query])
  const counts = { open: reports.filter(r => !['verified','rejected'].includes(r.status)).length, review: reports.filter(r => ['received','under_review'].includes(r.status)).length, verify: reports.filter(r => r.status === 'awaiting_verification').length }

  async function submit(e: FormEvent) {
    e.preventDefault(); setError('')
    try {
      const res = await fetch(API + '/api/reports', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(form) })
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
      const res = await fetch(API + '/api/reports/' + report.id + '/status', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status:step.status,note:step.note}) })
      if (!res.ok) throw new Error('This transition is not available.')
      const updated = await res.json(); setSelected(updated); await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Update failed') }
  }

  async function submitRelationshipReview(e: FormEvent) {
    e.preventDefault()
    if (!selected || !reviewTarget) return
    try {
      const res = await fetch(API + '/api/reports/' + selected.id + '/relationships/' + reviewTarget.report_id + '/review', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({decision: reviewDecision, rationale: reviewRationale})
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || 'Review could not be recorded.')
      }
      setReviewTarget(null)
      setReviewRationale('')
      const reviews = await fetch(API + '/api/reports/' + selected.id + '/relationships').then(r => r.json())
      setRelationshipReviews(Array.isArray(reviews) ? reviews : [])
      const history = await fetch(API + '/api/reports/' + selected.id + '/audit').then(r => r.json())
      setAudit(Array.isArray(history) ? history : [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Relationship review failed') }
  }

  async function submitVerification(e: FormEvent) {
    e.preventDefault()
    if (!selected) return
    try {
      const res = await fetch(API + '/api/reports/' + selected.id + '/verify', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({evidence_kind: verificationKind, evidence_details: verificationDetails})
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || 'Verification could not be recorded.')
      }
      const updated = await res.json()
      setSelected(updated)
      setVerificationDetails('')
      await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Verification failed') }
  }

  return <div className="shell">
    <aside className="rail">
      <div className="mark">R<span>.</span></div>
      <div className="rail-rule" />
      <div className="rail-icon active" aria-hidden="true"><Command size={18}/></div>
      <div className="rail-icon" aria-hidden="true"><Activity size={18}/></div>
      <div className="rail-icon" aria-hidden="true"><Crosshair size={18}/></div>
      <div className="rail-bottom"><span className="avatar">OP</span></div>
    </aside>
    <main className="main">
      <header className="topbar">
        <div className="wordmark">RELAY <span>/ FIELD OPERATIONS</span></div>
        <div className="top-right"><span className={'connection ' + (online ? 'live' : '')}><i/> {online ? 'API CONNECTED' : 'LOCAL PREVIEW'}</span><span className="date-stamp">26 DEC 2026</span></div>
      </header>
      <section className="intro">
        <div><div className="eyebrow">CAMPUS NETWORK <span>—</span> OPERATIONS DESK</div><h1>Good morning.<br/><em>What needs attention?</em></h1><p className="subhead">A shared view of incoming reports, emerging patterns, and work in motion.</p></div>
        <button className="primary" onClick={() => setShowForm(true)}><Plus size={16}/> New report</button>
      </section>
      <section className="metrics">
        <div className="metric"><div className="metric-label">ACTIVE REPORTS <ArrowUpRight size={13}/></div><strong>{counts.open.toString().padStart(2,'0')}</strong><small>Not yet verified or rejected</small></div>
        <div className="metric"><div className="metric-label">NEEDS REVIEW <CircleDot size={13}/></div><strong>{counts.review.toString().padStart(2,'0')}</strong><small>Awaiting coordinator attention</small></div>
        <div className="metric"><div className="metric-label">VERIFY OUTCOME <ShieldCheck size={13}/></div><strong>{counts.verify.toString().padStart(2,'0')}</strong><small>Work reported as completed</small></div>
        <div className="metric metric-note"><div className="metric-label">NETWORK SIGNAL <Signal size={13}/></div><strong className="signal-text">Patterns emerge<br/>from proximity.</strong><small>Related reports are leads, not proof.</small></div>
      </section>
      <section className="workarea">
        <div className="list-panel">
          <div className="section-head"><div><div className="eyebrow">01 / INTAKE QUEUE</div><h2>Reports <span className="count">{filtered.length}</span></h2></div><button className="icon-button" onClick={refresh} aria-label="Refresh"><RefreshCw size={15}/></button></div>
          <div className="toolbar"><div className="search"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Find a report or place"/></div><div className="filter-wrap"><Filter size={14}/><select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All statuses</option><option value="received">Received</option><option value="under_review">Under review</option><option value="accepted">Accepted</option><option value="in_progress">In progress</option><option value="awaiting_verification">Verify</option><option value="verified">Verified</option></select></div></div>
          {error && <div className="notice">{error}</div>}
          <div className="report-list">
            {loading ? <div className="empty">Loading the queue…</div> : filtered.length === 0 ? <div className="empty">No reports match this view.</div> : filtered.map((r,i)=><button key={r.id} className={'report-row '+(selected?.id===r.id?'chosen':'')} onClick={()=>setSelected(r)}>
              <div className="row-index">{String(i+1).padStart(2,'0')}</div><div className="row-main"><div className="row-title">{r.title}</div><div className="row-meta">{r.location_label} <span>·</span> {r.category}</div></div><div className="row-end"><span className={'status status-'+r.status}>{label(r.status)}</span><small>{time(r.created_at)}</small></div><ChevronRight size={15} className="chevron"/>
            </button>)}
          </div>
          <div className="list-foot"><span>SHOWING {filtered.length} OF {reports.length}</span><span>ORDERED BY RECENT</span></div>
        </div>
        <aside className="detail-panel">
          <div className="eyebrow">02 / CASE DETAIL</div>
          {selected ? <><div className="detail-top"><span className="case-id">CASE / {selected.id.slice(0,8).toUpperCase()}</span><span className={'status status-'+selected.status}>{label(selected.status)}</span></div><h2 className="detail-title">{selected.title}</h2><p className="detail-description">{selected.description}</p><div className="detail-facts"><div><small>REPORTED LOCATION</small><b>{selected.location_label}</b></div><div><small>CATEGORY</small><b>{selected.category}</b></div><div><small>RECEIVED</small><b>{time(selected.created_at)}</b></div></div>
            <div className="detail-section"><div className="eyebrow">POTENTIAL CONNECTIONS</div>{selected.id.startsWith('demo-') ? <p className="muted">Connect the API to calculate transparent similarity suggestions.</p> : related.length ? related.map((item,i)=><div className="related" key={item.report_id}><span>0{i+1}</span><div><b>Possible related report</b><small>{item.reasons?.join(' · ')}</small></div><strong>{Math.round(item.score*100)}%</strong></div>) : <p className="muted">No candidate links found. Similarity is not evidence of a shared cause.</p>}</div>
            <div className="detail-section"><div className="eyebrow">SENTINEL / INVESTIGATION</div>{investigation?.leads?.length ? <><p className="muted">{investigation.summary} {investigation.notice}</p>{investigation.leads.slice(0,3).map((lead:any)=><div className="lead-card" key={lead.report_id}><div className="related"><span>↳</span><div><b>{lead.title}</b><small>{lead.evidence.join(' · ')}</small><small>{lead.interpretation}</small></div><strong>{Math.round(lead.score*100)}<small> signal</small></strong></div><div className="lead-actions"><button type="button" onClick={()=>{setReviewTarget(lead);setReviewDecision('related')}}>Confirm relationship</button><button type="button" onClick={()=>{setReviewTarget(lead);setReviewDecision('not_related')}}>Dismiss lead</button></div></div>)}{reviewTarget && <form className="review-form" onSubmit={submitRelationshipReview}><div className="eyebrow">{reviewDecision === 'related' ? 'CONFIRM RELATIONSHIP' : 'DISMISS SUGGESTION'}</div><p className="muted">{reviewTarget.title}</p><label>Coordinator rationale<textarea required minLength={20} maxLength={1000} rows={3} value={reviewRationale} onChange={e=>setReviewRationale(e.target.value)} placeholder="Explain what you reviewed and why this decision was made."/></label><div className="review-buttons"><button type="button" onClick={()=>setReviewTarget(null)}>Cancel</button><button className="primary" type="submit">Save review</button></div></form>}<p className="muted">Scores are heuristic signals, not probabilities. Human decisions are recorded separately; original reports are never merged.</p></> : <p className="muted">No investigation leads available. SENTINEL only surfaces explainable overlaps; it does not infer proof or root cause.</p>}</div>
            <div className="detail-section"><div className="eyebrow">HUMAN REVIEW RECORD</div>{relationshipReviews.length ? relationshipReviews.map((item:any)=><div className="history-event" key={item.id}><span className="history-dot"/><div><b>{item.decision === 'related' ? 'Relationship confirmed' : 'Suggestion dismissed'}</b><small>{item.rationale}</small><small>{item.actor} · {time(item.created_at)}</small></div></div>) : <p className="muted">No coordinator relationship decisions recorded.</p>}</div>
            <div className="detail-section"><div className="eyebrow">CASE HISTORY</div>{audit.length ? audit.map((event,i)=><div className="history-event" key={event.id}><span className="history-dot"/><div><b>{event.event_type.replace(/\./g,' ')}</b><small>{event.detail}</small><small>{event.actor} · {time(event.created_at)}</small></div></div>) : <p className="muted">No persisted activity history available for this sample.</p>}</div>
            <div className="detail-actions">{['received','under_review','accepted','in_progress'].includes(selected.status) && !selected.id.startsWith('demo-') && <button className="primary wide" onClick={()=>advanceWorkflow(selected)}>{({received:'Move to review',under_review:'Accept report',accepted:'Start work',in_progress:'Request verification'} as Record<string,string>)[selected.status]} <ArrowDownRight size={15}/></button>}{selected.status === 'awaiting_verification' && !selected.id.startsWith('demo-') && <form className="verification-form" onSubmit={submitVerification}><div className="eyebrow">RECORD VERIFICATION</div><label>Evidence type<select value={verificationKind} onChange={e=>setVerificationKind(e.target.value)}><option value="on_site_inspection">On-site inspection</option><option value="photo_reference">Photo reference</option><option value="document_reference">Document reference</option><option value="reporter_follow_up">Reporter follow-up</option></select></label><label>What was checked?<textarea required minLength={20} maxLength={2000} rows={3} value={verificationDetails} onChange={e=>setVerificationDetails(e.target.value)} placeholder="Describe the independent check and what it established."/></label><button className="primary wide" type="submit">Record verification <ShieldCheck size={15}/></button><small>Prototype note only. Attachments and verifier accounts are not yet supported.</small></form>}<p><ShieldCheck size={14}/> Status changes are recorded. Verification requires an evidence description.</p></div>
          </> : <div className="empty-detail"><Crosshair size={25}/><p>Select a report to inspect its history and possible connections.</p></div>}
        </aside>
      </section>
      <footer><span>RELAY / REAL-WORLD INTELLIGENCE & ACTION NETWORK</span><span>BUILT AROUND EVIDENCE, NOT ASSUMPTIONS.</span></footer>
    </main>
    {showForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowForm(false)}}><form className="modal" onSubmit={submit}><div className="modal-head"><div><div className="eyebrow">NEW INTAKE / 01</div><h2>Submit a report</h2></div><button type="button" className="icon-button" onClick={()=>setShowForm(false)}><X size={18}/></button></div><label>SHORT TITLE<input required minLength={5} maxLength={120} value={form.title} onChange={e=>setForm({...form,title:e.target.value})} placeholder="What happened?"/></label><label>DESCRIPTION<textarea required minLength={10} maxLength={4000} rows={4} value={form.description} onChange={e=>setForm({...form,description:e.target.value})} placeholder="Describe what you observed. Avoid assumptions."/></label><div className="form-grid"><label>CATEGORY<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}><option>Facilities</option><option>Accessibility</option><option>Safety</option><option>Equipment</option><option>Sanitation</option><option>Other</option></select></label><label>LOCATION<input required minLength={2} value={form.location_label} onChange={e=>setForm({...form,location_label:e.target.value})} placeholder="Building, floor, room"/></label></div><div className="form-note">Your report is recorded as received. A submission does not mean the issue has been independently verified.</div><button className="primary wide" type="submit">Submit report <ArrowUpRight size={15}/></button></form></div>}
  </div>
}
