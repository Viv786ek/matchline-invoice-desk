import { AlertTriangle, ArrowRight, BookOpen, Check, CheckCircle2, ChevronRight, Clock3, FileText, GitBranch, Loader2, RefreshCw, ScanText, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { dateTime, money, statusLabels, type Citation, type InvoiceCase, type Status } from './api'

export function StatusPill({ status }: { status: Status }) {
  return <span className={'status-pill ' + status}><span className="status-dot" />{statusLabels[status]}</span>
}
export function Modal({ title, subtitle, onClose, children }: { title: string; subtitle?: string; onClose: () => void; children: ReactNode }) {
  return <div className="modal-backdrop" onMouseDown={onClose}>
    <section className="modal" role="dialog" aria-modal="true" aria-label={title} onMouseDown={e => e.stopPropagation()}>
      <header className="modal-head"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>
        <button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={18} /></button></header>
      {children}
    </section>
  </div>
}
export function Busy({ label = 'Loading workspace' }: { label?: string }) {
  return <div className="busy"><Loader2 size={20} className="spin" />{label}</div>
}
export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="empty"><FileText size={24} /><strong>{title}</strong>{children && <p>{children}</p>}</div>
}
export function CaseDetails({ item, onReview, onEvidence, onRerun, rerunning }: {
  item: InvoiceCase; onReview: () => void; onEvidence: (c: Citation) => void; onRerun: () => void; rerunning: boolean
}) {
  const pending = item.status === 'needs_review' || item.status === 'ready'
  const steps = [
    { label: 'Invoice parsed', time: item.timings_ms.parse, icon: ScanText },
    { label: 'Order & receipt matched', time: item.timings_ms.match, icon: GitBranch },
    { label: 'Policy evidence retrieved', time: item.timings_ms.retrieve, icon: BookOpen },
  ]
  return <aside className="card case-detail">
    <div className="panel-heading"><div className="section-kicker">SELECTED CASE</div>
      {pending && <button className="icon-button subtle" onClick={onRerun} disabled={rerunning} title="Rerun workflow" aria-label="Rerun workflow"><RefreshCw size={15} className={rerunning ? 'spin' : ''} /></button>}
    </div>
    <div className="detail-title"><h2>{item.invoice.reference || item.id}</h2><StatusPill status={item.status} /></div>
    <p className="muted detail-vendor">{item.invoice.vendor || 'Unknown supplier'}</p>
    <div className="amount-block"><span>Invoice total</span><strong>{money(item.invoice.total, item.invoice.currency || 'USD')}</strong>
      <small>{item.purchase_order.reference} · {item.profile === 'harbor' ? 'Harbor' : 'Summit'} policy</small></div>
    {item.findings.length > 0 && <div className="finding-box">
      <AlertTriangle size={16} /><div><strong>{item.findings[0].label}</strong><p>{item.findings[0].detail}</p></div>
    </div>}
    <div className="detail-section"><div className="mini-heading"><span>Workflow trace</span><small>{item.timings_ms.total} ms</small></div>
      <div className="trace">{steps.map(({ label, time, icon: Icon }, i) => <div className="trace-step" key={label}>
        <span className="trace-icon"><Icon size={14} /></span><span>{label}</span><small>{time} ms</small>
        {i < steps.length - 1 && <i />}
      </div>)}</div>
    </div>
    {item.citations[0] && <div className="detail-section evidence-section"><div className="mini-heading"><span>Policy evidence</span></div>
      <button className="evidence-link" onClick={() => onEvidence(item.citations[0])}><span className="evidence-icon"><FileText size={15} /></span>
        <span><strong>{item.citations[0].title}</strong><small>Source · {item.citations[0].document_id}</small></span><ChevronRight size={15} /></button>
    </div>}
    {pending ? <button className="primary full" onClick={onReview}>{item.status === 'needs_review' ? 'Review case' : 'Record decision'}<ArrowRight size={16} /></button>
      : <div className="decision-record"><CheckCircle2 size={16} /> Decision recorded</div>}
    <div className="detail-foot"><Clock3 size={13} /> {dateTime(item.created_at)} · {item.mode === 'openai' ? 'Model run' : 'Local run'}</div>
  </aside>
}
export function ReviewModal({ item, close, submit, busy, error }: {
  item: InvoiceCase; close: () => void; submit: (decision: 'approve' | 'reject', note: string, correction: string) => void; busy: boolean; error: string
}) {
  const form = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const action = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement
    submit(action.value as 'approve' | 'reject', String(data.get('note')), String(data.get('correction') || ''))
  }
  return <Modal title={'Review ' + (item.invoice.reference || item.id)} subtitle={item.invoice.vendor || 'Invoice exception'} onClose={close}>
    <form onSubmit={form}>
      <div className="review-summary"><strong>Workflow explanation</strong><p>{item.explanation}</p>
        {item.findings.map(f => <div className="review-finding" key={f.code}><AlertTriangle size={15} />{f.label} · {f.detail}</div>)}</div>
      <label className="field">Decision note<textarea name="note" required minLength={3} maxLength={1000} placeholder="Record why you are approving or rejecting this case." /></label>
      <label className="field">Corrected explanation <small>Optional</small><textarea name="correction" maxLength={1000} placeholder="Add a correction for the review history." /></label>
      {error && <div className="error-message">{error}</div>}
      <div className="modal-actions"><button type="button" className="secondary" onClick={close}>Cancel</button>
        <button name="decision" value="reject" className="secondary" disabled={busy}>Reject</button>
        <button name="decision" value="approve" className="primary" disabled={busy}><Check size={16} /> Approve</button></div>
    </form>
  </Modal>
}
