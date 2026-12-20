import { describe, expect, it, vi } from 'vitest'
import { act, create } from 'react-test-renderer'
import { StatusPill } from './components'
import { Desk } from './Desk'
import { money, type InvoiceCase, type Metrics } from './api'

const example: InvoiceCase = {
  id: 'case-1', status: 'needs_review', created_at: '2026-12-20T00:00:00Z',
  severity: 'medium', profile: 'harbor',
  invoice: { reference: 'INV-1', vendor: 'Acme', po: 'PO-1', currency: 'USD', quantity: '2', unit_price: '12', total: '24' },
  purchase_order: { reference: 'PO-1', vendor: 'Acme', currency: 'USD', quantity: 2, unit_price: 10, received_quantity: 2 },
  findings: [], citations: [], citation_ids: [], explanation: 'Price differs.', mode: 'local',
  tokens: 0, cost_usd: null, prompt_version: 'explain_v1',
  timings_ms: { parse: 1, match: 1, retrieve: 1, total: 3 },
}
const metrics: Metrics = { total: 1, counts: { needs_review: 1, ready: 0, approved: 0, rejected: 0 },
  average_ms: 3, tokens: 0, model_runs: 0 }

describe('workspace components', () => {
  it('shows a readable status and formats currency', () => {
    const tree = create(<StatusPill status="needs_review" />)
    expect(JSON.stringify(tree.toJSON())).toContain('Needs review')
    expect(money(1200, 'USD')).toBe('$1,200.00')
    expect(money(null)).toBe('—')
  })
  it('filters the queue when a tab is selected', () => {
    const noop = vi.fn()
    const tree = create(<Desk cases={[example]} metrics={metrics} selected="case-1" select={noop}
      onNew={noop} onReview={noop} onEvidence={noop} onRerun={noop} rerunning={false} />)
    const other = tree.root.findAllByProps({ role: 'tab' }).find(n => n.children.includes('Other'))!
    act(() => other.props.onClick())
    expect(JSON.stringify(tree.toJSON())).toContain('No matching cases')
  })
})
