import { useEffect, useState } from 'react'
import { Activity, ArrowRight, ArrowUpRight, BookOpen, CheckCircle2, CircleDollarSign, Database, FileText, FlaskConical, Layers3, Play, Plus, RefreshCw, Workflow } from 'lucide-react'
import { api, dateTime, post, type ActivityEvent, type Config, type EvalReport, type Metrics, type Policy } from './api'
import { Busy, Empty } from './components'

export function Intro({ kicker, title, description, children }: { kicker: string; title: string; description: string; children?: React.ReactNode }) {
  return <div className="page-intro"><div><div className="eyebrow"><span className="eyebrow-line" /> {kicker}</div>
    <h1>{title}</h1><p>{description}</p></div>{children}</div>
}
export function Overview({ metrics, go }: { metrics: Metrics; go: () => void }) {
  return <>
    <Intro kicker="PRODUCT OVERVIEW" title="Meet Matchline" description="An evidence-led workspace for invoice exception operations." />
    <section className="overview-hero">
      <div><div className="hero-tag"><span className="live-dot" /> Invoice operations</div>
        <h2>From invoice discrepancy<br />to a confident decision.</h2>
        <p>Match invoices against orders and receipts, surface the relevant policy, and keep a reviewer in control of each exception.</p>
        <button className="primary" onClick={go}>Open exception desk <ArrowRight size={17} /></button></div>
      <div className="hero-visual"><div className="visual-card"><FileText size={20} /><span>Invoice intake</span><CheckCircle2 size={17} /></div>
        <div className="visual-line" /><div className="visual-card"><Layers3 size={20} /><span>Policy matching</span><CheckCircle2 size={17} /></div>
        <div className="visual-line" /><div className="visual-card"><Workflow size={20} /><span>Human review</span><ArrowRight size={17} /></div></div>
    </section>
    <div className="overview-stats">{[
      ['Cases in workspace', metrics.total], ['Awaiting review', metrics.counts.needs_review], ['Recorded decisions', metrics.counts.approved + metrics.counts.rejected],
    ].map(([label, value]) => <div className="card overview-stat" key={label}><small>{label}</small><strong>{value}</strong></div>)}</div>
  </>
}
export function Library({ documents, onOpen, onAdd }: { documents: Policy[]; onOpen: (p: Policy) => void; onAdd: () => void }) {
  const [query, setQuery] = useState('')
  const shown = documents.filter(d => (d.title + ' ' + d.category).toLowerCase().includes(query.toLowerCase()))
  return <>
    <Intro kicker="KNOWLEDGE" title="Document library" description="Manage the policies used as evidence in invoice reviews.">
      <button className="primary" onClick={onAdd}><Plus size={17} /> Add policy</button></Intro>
    <div className="view-toolbar"><input className="standalone-input" placeholder="Search policies" value={query} onChange={e => setQuery(e.target.value)} />
      <span>{shown.length} documents</span></div>
    <div className="library-grid">{shown.map(doc => <button className="card library-card" key={doc.id} onClick={() => onOpen(doc)}>
      <span className="metric-icon blue"><BookOpen size={19} /></span><span className="category-tag">{doc.category}</span>
      <h3>{doc.title}</h3><p>{doc.body}</p><span className="card-link">View policy <ArrowRight size={15} /></span>
    </button>)}</div>
    {!shown.length && <Empty title="No policies found">Try a different search.</Empty>}
  </>
}
export function Evaluations() {
  const [report, setReport] = useState<EvalReport | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => { api<EvalReport | null>('/evaluations/latest').then(setReport).catch(e => setError(e.message)) }, [])
  async function run() {
    setBusy(true); setError('')
    try { setReport(await post<EvalReport>('/evaluations/run')) } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  const percent = (v: number) => Math.round(v * 100) + '%'
  return <>
    <Intro kicker="QUALITY LAB" title="Evaluations" description="Compare retrieval and workflow behavior against held-out examples.">
      <button className="primary" onClick={run} disabled={busy}><Play size={16} /> Run evaluation</button></Intro>
    {error && <div className="error-message">{error}</div>}
    {busy ? <Busy label="Running evaluation suite" /> : !report ? <div className="card"><Empty title="Run the evaluation suite">The report measures retrieval ranking and invoice outcomes on the bundled golden dataset.</Empty></div> : <>
      <div className="eval-grid">{[
        ['Baseline top-1', report.retrieval.baseline_top1], ['Reranked top-1', report.retrieval.reranked_top1],
        ['Recall at 3', report.retrieval.recall_at_3], ['Outcome accuracy', report.workflow.outcome_accuracy],
      ].map(([label, value]) => <div className="metric-card" key={String(label)}><div className="metric-icon violet"><FlaskConical size={18} /></div>
        <div className="metric-value">{percent(Number(value))}</div><div className="metric-label">{label}</div></div>)}</div>
      <section className="card report-card"><div className="panel-heading"><div><div className="section-kicker">GOLDEN DATASET</div><h2>Retrieval results</h2></div><small>{report.elapsed_ms} ms</small></div>
        <p className="muted">{report.dataset_version} · {report.model}</p>
        <div className="table-wrap"><table className="simple-table"><thead><tr><th>Query</th><th>Expected</th><th>Baseline</th><th>Reranked</th></tr></thead>
          <tbody>{report.cases.map(c => <tr key={c.query}><td>{c.query}</td><td>{c.expected}</td><td>{c.baseline[0]}</td><td>{c.reranked[0]}</td></tr>)}</tbody></table></div>
      </section>
      <section className="card report-card"><h2>Workflow checks</h2><div className="check-list">
        {Object.entries(report.workflow).map(([key, value]) => <div key={key}><span>{key.replaceAll('_', ' ')}</span><strong>{percent(value)}</strong></div>)}</div>
        <p className="muted">Numeric support and answer relevance are local proxies. Model-generated text requires separate evaluation.</p></section>
    </>}
  </>
}
export function ActivityView({ events, goCase }: { events: ActivityEvent[]; goCase: (id: string) => void }) {
  return <>
    <Intro kicker="OBSERVABILITY" title="Activity log" description="Inspect processing events and recorded reviewer decisions." />
    <section className="card report-card"><div className="panel-heading"><div><div className="section-kicker">EVENT STREAM</div><h2>Recent activity</h2></div><Activity size={19} /></div>
      {events.map(e => <div className="event-row" key={e.id}><span className="event-icon">{e.kind === 'processed' ? <Workflow size={16} /> : <CheckCircle2 size={16} />}</span>
        <div><strong>{e.kind[0].toUpperCase() + e.kind.slice(1)}</strong><p>{e.detail}</p><button className="text-button" onClick={() => goCase(e.case_id)}>{e.case_id} <ArrowRight size={13} /></button></div>
        <small>{dateTime(e.created_at)}</small></div>)}
      {!events.length && <Empty title="No activity yet" />}
    </section>
  </>
}
export function Integrations({ config }: { config: Config | null }) {
  const [rate, setRate] = useState<{ base: string; quote: string; rate: number; date: string } | null>(null)
  const [awards, setAwards] = useState<Record<string, string | number | null>[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [awardsBusy, setAwardsBusy] = useState(false)
  const [error, setError] = useState('')
  const [awardsError, setAwardsError] = useState('')
  async function fetchRate() {
    setBusy(true); setError('')
    try { setRate(await api('/integrations/reference-rate')) } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  async function fetchAwards() {
    setAwardsBusy(true); setAwardsError('')
    try { setAwards(await api('/integrations/public-awards')) }
    catch (e) { setAwardsError((e as Error).message) } finally { setAwardsBusy(false) }
  }
  return <>
    <Intro kicker="CONNECTIONS" title="Integrations" description="Inspect the services connected to the workspace." />
    <div className="library-grid">
      <div className="card library-card"><span className="metric-icon blue"><CircleDollarSign size={19} /></span><h3>Reference rates</h3>
        <p>Fetch an indicative USD/EUR rate from Frankfurter. Matching does not convert currencies.</p>
        {rate && <div className="rate-result">1 {rate.base} = {rate.rate} {rate.quote} · {rate.date}</div>}
        {error && <div className="error-message">{error}</div>}
        <button className="secondary" onClick={fetchRate} disabled={busy}><RefreshCw size={15} className={busy ? 'spin' : ''} /> Fetch rate</button></div>
      <div className="card library-card"><span className="metric-icon mint"><BookOpen size={19} /></span><h3>Public contract awards</h3>
        <p>Browse recent federal contract awards from USAspending. These records are public awards, independent of demo invoices.</p>
        <button className="secondary" onClick={fetchAwards} disabled={awardsBusy}><RefreshCw size={15} className={awardsBusy ? 'spin' : ''} /> Browse awards</button>
        {awardsError && <div className="error-message">{awardsError}</div>}
        {awards && <div className="award-list">{awards.map((award, i) => <div key={String(award['Award ID']) + i}>
          <strong>{award['Recipient Name'] || 'Unnamed recipient'}</strong><small>{award['Award ID']} · {award['Awarding Agency']}</small></div>)}</div>}</div>
      <div className="card library-card"><span className="metric-icon violet"><Layers3 size={19} /></span><h3>Model provider</h3>
        <p>{config?.model_enabled ? 'OpenAI is configured for new workflow runs.' : 'Local explanations are active. Configure the model adapter to enable live generation.'}</p>
        <span className="category-tag">{config?.model_enabled ? 'Configured' : 'Local mode'}</span></div>
      <div className="card library-card"><span className="metric-icon peach"><Workflow size={19} /></span><h3>n8n automation</h3>
        <p>Import the included intake workflow into n8n. It forwards an intake event to the Matchline API.</p>
        <span className="category-tag">Workflow included</span></div>
      <div className="card library-card"><span className="metric-icon mint"><Database size={19} /></span><h3>Data store</h3>
        <p>Cases, policy documents, embeddings and review events are persisted in the configured database.</p>
        <span className="category-tag">{config?.storage || 'Loading'}</span></div>
    </div>
  </>
}
