import { useCallback, useEffect, useState } from 'react'
import { Activity, ArrowUpRight, BookOpen, ChevronRight, CircleHelp, ClipboardList, FlaskConical, Layers3, LayoutDashboard, Menu, Plug, X } from 'lucide-react'
import { api, post, type ActivityEvent, type Citation, type Config, type InvoiceCase, type Metrics, type Policy } from './api'
import { Busy, Modal, ReviewModal } from './components'
import { Desk } from './Desk'
import { DocumentModal, IntakeModal } from './Forms'
import { ActivityView, Evaluations, Integrations, Library, Overview } from './Views'
import './styles.css'

type View = 'overview' | 'desk' | 'library' | 'evaluations' | 'activity' | 'integrations'
type Dialog = { type: 'intake' | 'document' | 'review' | 'help' } | { type: 'policy'; policy: Policy | Citation } | null
const navigation = [
  { id: 'overview', label: 'Product overview', icon: LayoutDashboard },
  { id: 'desk', label: 'Exception desk', icon: ClipboardList },
  { id: 'library', label: 'Document library', icon: BookOpen },
  { id: 'evaluations', label: 'Evaluations', icon: FlaskConical },
  { id: 'activity', label: 'Activity log', icon: Activity },
  { id: 'integrations', label: 'Integrations', icon: Plug },
] as const

function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 40 40" fill="none">
    <path d="M5 13.5 20 5l15 8.5-15 8.6L5 13.5Z" fill="#F58A67" />
    <path d="m5 20 15 8.6L35 20v5.5L20 34 5 25.5V20Z" fill="#F7A487" />
    <path d="m5 15.8 15 8.6 15-8.6v3.5l-15 8.6L5 19.3v-3.5Z" fill="#DF6D4C" />
  </svg></span>
}
export default function App() {
  const [view, setView] = useState<View>('desk')
  const [cases, setCases] = useState<InvoiceCase[]>([])
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [documents, setDocuments] = useState<Policy[]>([])
  const [events, setEvents] = useState<ActivityEvent[]>([])
  const [config, setConfig] = useState<Config | null>(null)
  const [selected, setSelected] = useState('')
  const [dialog, setDialog] = useState<Dialog>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [dialogError, setDialogError] = useState('')
  const [busy, setBusy] = useState(false)
  const [rerunning, setRerunning] = useState(false)
  const [toast, setToast] = useState('')
  const [menu, setMenu] = useState(false)
  const refresh = useCallback(async () => {
    const [c, m, d, e, cfg] = await Promise.all([
      api<InvoiceCase[]>('/cases'), api<Metrics>('/metrics'), api<Policy[]>('/documents'),
      api<ActivityEvent[]>('/events'), api<Config>('/config'),
    ])
    setCases(c); setMetrics(m); setDocuments(d); setEvents(e); setConfig(cfg)
    setSelected(old => c.some(x => x.id === old) ? old : c[0]?.id || '')
  }, [])
  useEffect(() => {
    refresh().catch(e => setError(e.message)).finally(() => setLoading(false))
  }, [refresh])
  useEffect(() => {
    if (!toast) return
    const id = window.setTimeout(() => setToast(''), 3500)
    return () => window.clearTimeout(id)
  }, [toast])
  useEffect(() => {
    const listener = (event: KeyboardEvent) => { if (event.key === 'Escape') { setDialog(null); setMenu(false) } }
    window.addEventListener('keydown', listener)
    return () => window.removeEventListener('keydown', listener)
  }, [])
  function navigate(next: View) { setView(next); setMenu(false); window.scrollTo(0, 0) }
  function open(next: Dialog) { setDialogError(''); setDialog(next) }
  async function mutate(path: string, body: unknown, message: string, selectNew = false) {
    setBusy(true); setDialogError('')
    try {
      const result = await post<{ id: string }>(path, body)
      await refresh()
      if (selectNew) { setSelected(result.id); navigate('desk') }
      setDialog(null); setToast(message)
    } catch (e) { setDialogError((e as Error).message) } finally { setBusy(false) }
  }
  async function rerun() {
    setRerunning(true)
    try { await post('/cases/' + selected + '/rerun'); await refresh(); setToast('Workflow rerun completed') }
    catch (e) { setToast((e as Error).message) } finally { setRerunning(false) }
  }
  const current = cases.find(c => c.id === selected) || cases[0]
  const label = navigation.find(n => n.id === view)?.label
  return <div className="app-shell">
    {menu && <button className="sidebar-scrim" onClick={() => setMenu(false)} aria-label="Close navigation" />}
    <aside className={'sidebar ' + (menu ? 'open' : '')}>
      <button className="brand" onClick={() => navigate('overview')}><BrandMark /><span><strong>Matchline</strong><small>OPERATIONS CLOUD</small></span></button>
      <div className="side-label">WORKSPACE</div>
      <nav className="side-nav">{navigation.map(({ id, label, icon: Icon }) => <button key={id}
        className={view === id ? 'nav-item active' : 'nav-item'} onClick={() => navigate(id)} aria-current={view === id ? 'page' : undefined}>
        <Icon size={19} strokeWidth={1.8} /><span>{label}</span>{view === id && <span className="nav-indicator" />}</button>)}</nav>
      <div className="side-bottom">
        <button className="side-help" onClick={() => open({ type: 'help' })}><CircleHelp size={18} /> Demo guide <ArrowUpRight size={14} /></button>
        <div className="workspace-user"><span className="user-avatar">HR</span><span><strong>Harbor Retail</strong><small>Demo workspace</small></span></div>
      </div>
    </aside>
    <div className="main-area">
      <header className="topbar">
        <div className="breadcrumbs"><button className="mobile-menu icon-button" onClick={() => setMenu(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <Layers3 size={17} /><span>Workspace</span><ChevronRight size={14} /><strong>{label}</strong></div>
        <div className="top-right"><span className="demo-badge"><span /> Demo data</span><span className="top-avatar">HR</span></div>
      </header>
      <main className="content">
        {loading ? <Busy /> : error ? <div className="card error-message">Could not load the workspace. {error} <button className="secondary" onClick={() => {
          setLoading(true); setError(''); refresh().catch(e => setError(e.message)).finally(() => setLoading(false))
        }}>Retry</button></div> : <>
          {view === 'desk' && metrics && <Desk cases={cases} metrics={metrics} selected={selected} select={setSelected}
            onNew={() => open({ type: 'intake' })} onReview={() => open({ type: 'review' })}
            onEvidence={policy => open({ type: 'policy', policy })} onRerun={rerun} rerunning={rerunning} />}
          {view === 'overview' && metrics && <Overview metrics={metrics} go={() => navigate('desk')} />}
          {view === 'library' && <Library documents={documents} onOpen={policy => open({ type: 'policy', policy })} onAdd={() => open({ type: 'document' })} />}
          {view === 'evaluations' && <Evaluations />}
          {view === 'activity' && <ActivityView events={events} goCase={id => { setSelected(id); navigate('desk') }} />}
          {view === 'integrations' && <Integrations config={config} />}
        </>}
      </main>
    </div>
    {dialog?.type === 'intake' && <IntakeModal close={() => setDialog(null)} busy={busy} error={dialogError}
      submit={body => mutate('/cases', body, 'Invoice processed', true)} />}
    {dialog?.type === 'document' && <DocumentModal close={() => setDialog(null)} busy={busy} error={dialogError}
      submit={body => mutate('/documents', body, 'Policy indexed')} />}
    {dialog?.type === 'review' && current && <ReviewModal item={current} close={() => setDialog(null)} busy={busy} error={dialogError}
      submit={(decision, note, correction) => mutate('/cases/' + current.id + '/decision',
        { decision, note, corrected_explanation: correction || null }, 'Decision recorded')} />}
    {dialog?.type === 'policy' && <Modal title={dialog.policy.title} subtitle={'Policy · ' + dialog.policy.category} onClose={() => setDialog(null)}>
      <div className="policy-body">{'body' in dialog.policy ? dialog.policy.body : dialog.policy.excerpt}</div>
      <div className="modal-actions"><button className="secondary" onClick={() => setDialog(null)}>Close</button></div>
    </Modal>}
    {dialog?.type === 'help' && <Modal title="Demo guide" subtitle="A short path through the workspace." onClose={() => setDialog(null)}>
      <ol className="guide-list"><li>Select a case in the exception desk and inspect its workflow trace.</li>
        <li>Open policy evidence, then record an approval or rejection with a note.</li>
        <li>Submit a new intake to compare an invoice with its purchase order.</li>
        <li>Run the evaluation suite to inspect retrieval and outcome quality.</li></ol>
      <div className="modal-actions"><button className="secondary" onClick={() => setDialog(null)}><X size={15} /> Close</button></div>
    </Modal>}
    {toast && <div className="toast" role="status">{toast}</div>}
  </div>
}
