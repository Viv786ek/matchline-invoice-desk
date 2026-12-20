import { useState } from 'react'
import { FileText, Play, Plus } from 'lucide-react'
import { Modal } from './components'

export function IntakeModal({ close, submit, busy, error }: {
  close: () => void; submit: (body: unknown) => void; busy: boolean; error: string
}) {
  const [reference] = useState(() => 'INV-' + String(Date.now()).slice(-6))
  const [invoice, setInvoice] = useState('Invoice: ' + reference + '\nVendor: Harbor Components\nPO: PO-4901\nCurrency: USD\nQuantity: 50\nUnit price: 26.00\nTotal: 1300.00')
  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    submit({ invoice_text: invoice, profile: data.get('profile'), purchase_order: {
      reference: data.get('po'), vendor: data.get('vendor'), currency: data.get('currency'),
      quantity: Number(data.get('quantity')), unit_price: Number(data.get('price')),
      received_quantity: Number(data.get('received')),
    } })
  }
  return <Modal title="New invoice intake" subtitle="Submit an invoice and its matching purchase order." onClose={close}>
    <form onSubmit={onSubmit}>
      <label className="field">Invoice text<textarea className="mono-input" value={invoice} onChange={e => setInvoice(e.target.value)} required rows={7} /></label>
      <div className="form-section-title"><FileText size={16} /> Purchase order and receipt</div>
      <div className="form-grid">
        <label className="field">PO reference<input name="po" defaultValue="PO-4901" required /></label>
        <label className="field">Supplier<input name="vendor" defaultValue="Harbor Components" required /></label>
        <label className="field">Order quantity<input name="quantity" type="number" min="1" defaultValue="50" required /></label>
        <label className="field">Unit price<input name="price" type="number" step="0.01" min="0.01" defaultValue="25" required /></label>
        <label className="field">Received quantity<input name="received" type="number" min="0" defaultValue="50" required /></label>
        <label className="field">Currency<input name="currency" minLength={3} maxLength={3} defaultValue="USD" required /></label>
        <label className="field">Customer policy<select name="profile" defaultValue="harbor"><option value="harbor">Harbor · 2% tolerance</option><option value="summit">Summit · 1% tolerance</option></select></label>
      </div>
      {error && <div className="error-message">{error}</div>}
      <div className="modal-actions"><button type="button" className="secondary" onClick={close}>Cancel</button>
        <button className="primary" disabled={busy}><Play size={16} /> Process intake</button></div>
    </form>
  </Modal>
}
export function DocumentModal({ close, submit, busy, error }: {
  close: () => void; submit: (body: unknown) => void; busy: boolean; error: string
}) {
  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    submit({ title: data.get('title'), category: data.get('category'), body: data.get('body') })
  }
  return <Modal title="Add policy document" subtitle="New policies are indexed for subsequent retrieval." onClose={close}>
    <form onSubmit={onSubmit}>
      <label className="field">Title<input name="title" minLength={3} maxLength={120} required placeholder="e.g. Freight charge policy" /></label>
      <label className="field">Category<select name="category"><option value="matching">Matching</option><option value="receipts">Receipts</option><option value="exceptions">Exceptions</option><option value="operations">Operations</option></select></label>
      <label className="field">Policy text<textarea name="body" minLength={30} maxLength={12000} rows={6} required placeholder="Enter the policy and review instructions." /></label>
      {error && <div className="error-message">{error}</div>}
      <div className="modal-actions"><button type="button" className="secondary" onClick={close}>Cancel</button>
        <button className="primary" disabled={busy}><Plus size={16} /> Add policy</button></div>
    </form>
  </Modal>
}
