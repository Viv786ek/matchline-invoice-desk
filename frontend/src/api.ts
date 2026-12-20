export type Status = 'needs_review' | 'ready' | 'approved' | 'rejected'
export type Citation = { id: string; document_id: string; title: string; category: string; excerpt: string; score: number }
export type Finding = { code: string; label: string; detail: string; severity: string; query: string }
export type InvoiceCase = {
  id: string; status: Status; created_at: string; severity: string; profile: string
  invoice: { reference: string | null; vendor: string | null; po: string | null; currency: string | null; quantity: string | null; unit_price: string | null; total: string | null }
  purchase_order: { reference: string; vendor: string; currency: string; quantity: number; unit_price: number; received_quantity: number }
  findings: Finding[]; citations: Citation[]; citation_ids: string[]; explanation: string
  mode: string; tokens: number; cost_usd: number | null; prompt_version: string
  timings_ms: Record<string, number>
}
export type Metrics = { total: number; counts: Record<Status, number>; average_ms: number; tokens: number; model_runs: number }
export type Policy = { id: string; title: string; category: string; body: string }
export type ActivityEvent = { id: number; case_id: string; kind: string; detail: string; created_at: string }
export type Config = { profiles: Record<string, number>; model_enabled: boolean; prompt_version: string; storage: string }
export type EvalReport = {
  dataset_version: string
  retrieval: Record<string, number>
  workflow: Record<string, number>
  cases: { query: string; expected: string; baseline: string[]; reranked: string[]; baseline_hit: boolean; reranked_hit: boolean; latency_ms: number }[]
  outcomes: { invoice: string; expected: string[]; actual: string[]; outcome_correct: boolean; citation_correct: boolean }[]
  elapsed_ms: number; model: string
}
export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch('/api' + path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options?.headers },
  })
  if (!response.ok) {
    let message = 'Request failed (' + response.status + ')'
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch { /* use the response status */ }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}
export function post<T>(path: string, body?: unknown) {
  return api<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) })
}
export function money(amount: string | number | null, currency = 'USD') {
  if (amount === null || amount === '') return '—'
  try { return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 2 }).format(Number(amount)) }
  catch { return String(amount) }
}
export function dateTime(value: string) {
  return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(value))
}
export const statusLabels: Record<Status, string> = {
  needs_review: 'Needs review', ready: 'Ready', approved: 'Approved', rejected: 'Rejected',
}
