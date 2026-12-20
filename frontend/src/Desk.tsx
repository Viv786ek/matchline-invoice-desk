import { useMemo, useState } from 'react'
import { Activity, ArrowDownRight, ArrowRight, CheckCircle2, ChevronRight, CircleCheck, Clock3, Inbox, ListFilter, Plus, Search } from 'lucide-react'
import { money, type Citation, type InvoiceCase, type Metrics, type Status } from './api'
import { CaseDetails, Empty, StatusPill } from './components'

type Props = {
  cases: InvoiceCase[]; metrics: Metrics; selected: string; select: (id: string) => void
  onNew: () => void; onReview: () => void; onEvidence: (c: Citation) => void
  onRerun: () => void; rerunning: boolean
}
export function Desk({ cases, metrics, selected, select, onNew, onReview, onEvidence, onRerun, rerunning }: Props) {
  const [filter, setFilter] = useState<'all' | 'review' | 'cleared'>('all')
  const [query, setQuery] = useState('')
  const shown = useMemo(() => cases.filter(item => {
    const match = (item.invoice.reference + ' ' + item.invoice.vendor + ' ' + item.purchase_order.reference).toLowerCase().includes(query.toLowerCase())
    return match && (filter === 'all' || (filter === 'review' ? item.status === 'needs_review' : item.status !== 'needs_review'))
  }), [cases, filter, query])
  const current = cases.find(c => c.id === selected) || cases[0]
  const cards = [
    { label: 'Open reviews', value: metrics.counts.needs_review, caption: 'Awaiting a decision', icon: Inbox, tone: 'peach' },
    { label: 'Ready to clear', value: metrics.counts.ready, caption: 'Within policy limits', icon: ArrowDownRight, tone: 'blue' },
    { label: 'Decisions made', value: metrics.counts.approved + metrics.counts.rejected, caption: 'Recorded by reviewers', icon: CircleCheck, tone: 'mint' },
    { label: 'Avg. processing', value: metrics.average_ms, suffix: 'ms', caption: 'Across processed cases', icon: Clock3, tone: 'violet' },
  ]
  return <>
    <div className="page-intro"><div><div className="eyebrow"><span className="eyebrow-line" /> ACCOUNTS PAYABLE</div>
      <h1>Exception desk</h1><p>Monitor invoice matching and resolve exceptions in one workspace.</p></div>
      <button className="primary" onClick={onNew}><Plus size={17} /> New intake</button>
    </div>
    <div className="metric-grid">{cards.map(({ label, value, suffix, caption, icon: Icon, tone }) =>
      <div className="metric-card" key={label}>
        <div className="metric-top"><span className={'metric-icon ' + tone}><Icon size={19} strokeWidth={1.8} /></span><Activity size={15} className="metric-decoration" /></div>
        <div className="metric-value">{typeof value === 'number' && !suffix ? String(value).padStart(2, '0') : value}<small>{suffix}</small></div>
        <div className="metric-label">{label}</div><div className="metric-caption">{caption}</div>
      </div>)}</div>
    <div className="desk-grid">
      <section className="card queue">
        <div className="queue-heading"><div><div className="section-kicker">WORK QUEUE</div><h2>Invoice cases <span className="count-badge">{cases.length}</span></h2></div>
          <span className="queue-icon"><ListFilter size={18} /></span></div>
        <div className="queue-controls"><div className="tabs" role="tablist">
          {(['all', 'review', 'cleared'] as const).map(f => <button key={f} role="tab" aria-selected={filter === f} className={filter === f ? 'active' : ''} onClick={() => setFilter(f)}>
            {f === 'all' ? 'All cases' : f === 'review' ? 'Needs review' : 'Other'}</button>)}</div>
          <label className="search-box"><Search size={16} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search cases" aria-label="Search cases" /></label>
        </div>
        <div className="table-wrap"><table className="case-table"><thead><tr><th>Invoice / supplier</th><th>Amount</th><th>Status</th><th /></tr></thead>
          <tbody>{shown.map(item => <tr key={item.id} className={item.id === current?.id ? 'selected' : ''} onClick={() => select(item.id)}>
            <td><button className="case-name" onClick={() => select(item.id)}>{item.invoice.reference || item.id}</button><span className="supplier">{item.invoice.vendor || 'Unknown supplier'}</span></td>
            <td className="amount-cell">{money(item.invoice.total, item.invoice.currency || 'USD')}</td>
            <td><StatusPill status={item.status as Status} /></td><td><ChevronRight size={15} className="row-chevron" /></td>
          </tr>)}</tbody></table></div>
        {!shown.length && <Empty title="No matching cases">Try another search or filter.</Empty>}
        <div className="queue-footer"><span>Showing {shown.length} of {cases.length} cases</span><span><span className="live-dot" /> Workspace data</span></div>
      </section>
      {current && <CaseDetails item={current} onReview={onReview} onEvidence={onEvidence} onRerun={onRerun} rerunning={rerunning} />}
    </div>
    <div className="desk-note"><CheckCircle2 size={15} /> Decisions are recorded in the activity log. <ArrowRight size={14} /></div>
  </>
}
