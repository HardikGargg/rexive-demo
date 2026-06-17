import { apiFetch } from './api';

export interface HealthAlert {
  level: 'error' | 'warn' | 'info';
  code: string;
  message: string;
  pipeline?: string;
  source?: string;
}

export interface RunSummary {
  id: number | null;
  status: string;
  source: string | null;
  started_at: string | null;
  finished_at: string | null;
  scanned: number;
  applied: number;
  quarantined: number;
  rejected: number;
  error_count: number;
}

export interface PipelineHealth {
  latest: RunSummary | null;
  last_success_at: string | null;
  last_success_age_days: number | null;
  runs_in_window: number;
  failed_in_window: number;
}

export interface SourceAgg {
  runs: number;
  scanned: number;
  applied: number;
  quarantined: number;
  rejected: number;
}

export interface IngestionHealth {
  generated_at: string;
  lookback_days: number;
  ok: boolean;
  has_alerts: boolean;
  alerts: HealthAlert[];
  pipelines: Record<string, PipelineHealth>;
  sources: Record<string, SourceAgg>;
  quarantine: {
    pending_total: number;
    by_reason: Record<string, number>;
    oldest_pending_age_days: number | null;
  };
  anchors: { awaiting_review: number };
}

export interface QuarantineRow {
  id: number;
  venue_id: string | null;
  event_year: number | null;
  field_name: string;
  proposed_value: string | null;
  current_value: string | null;
  source: string;
  confidence: number;
  reason: string;
  status: string;
  created_at: string;
  venue_acronym?: string | null;
  venue_name?: string | null;
}

export interface AnchorProposal {
  id: number;
  venue_id: string;
  external_id_type: string;
  external_id: string;
  match_confidence: number;
  proposal_status: string;
  evidence: Record<string, unknown>;
  created_at: string;
  venue_acronym?: string | null;
  venue_name?: string | null;
}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try { detail = (await res.json()).detail ?? detail; } catch { /* ignore */ }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const getIngestionHealth = (): Promise<IngestionHealth> =>
  apiFetch('/api/v1/admin/ingestion/health').then(json<IngestionHealth>);

export const listQuarantine = (status = 'pending'): Promise<QuarantineRow[]> =>
  apiFetch(`/api/v1/admin/ingestion/quarantine?status_filter=${status}`).then(json<QuarantineRow[]>);

export const approveQuarantine = (ids: number[]) =>
  apiFetch('/api/v1/admin/ingestion/quarantine/approve', {
    method: 'POST', body: JSON.stringify({ ids }),
  }).then(json);

export const rejectQuarantine = (ids: number[], note?: string) =>
  apiFetch('/api/v1/admin/ingestion/quarantine/reject', {
    method: 'POST', body: JSON.stringify({ ids, note }),
  }).then(json);

export const listAnchorProposals = (status = 'manual_review'): Promise<AnchorProposal[]> =>
  apiFetch(`/api/v1/admin/ingestion/anchor-proposals?status_filter=${status}`).then(json<AnchorProposal[]>);

export const approveAnchorProposals = (ids: number[]) =>
  apiFetch('/api/v1/admin/ingestion/anchor-proposals/approve', {
    method: 'POST', body: JSON.stringify({ ids }),
  }).then(json);

export const rejectAnchorProposals = (ids: number[], note?: string) =>
  apiFetch('/api/v1/admin/ingestion/anchor-proposals/reject', {
    method: 'POST', body: JSON.stringify({ ids, note }),
  }).then(json);
