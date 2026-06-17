import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity, AlertTriangle, CheckCircle2, XCircle, RefreshCw, ShieldCheck,
  Inbox, Anchor, Info,
} from 'lucide-react';
import {
  getIngestionHealth, listQuarantine, approveQuarantine, rejectQuarantine,
  listAnchorProposals, approveAnchorProposals, rejectAnchorProposals,
  type IngestionHealth, type QuarantineRow, type AnchorProposal, type HealthAlert,
} from '../../services/adminService';

type Tab = 'health' | 'quarantine' | 'anchors';

const fmtAge = (d: number | null) => (d == null ? '-' : `${d}d`);

const StatusPill: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, string> = {
    success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    failed: 'bg-red-50 text-red-700 border-red-200',
    running: 'bg-amber-50 text-amber-700 border-amber-200',
  };
  return (
    <span className={`text-[10px] font-bold px-2 py-0.5 rounded border uppercase tracking-wider ${map[status] ?? 'bg-slate-50 text-slate-500 border-slate-200'}`}>
      {status}
    </span>
  );
};

const AlertRow: React.FC<{ a: HealthAlert }> = ({ a }) => {
  const cfg = {
    error: { icon: XCircle, cls: 'bg-red-50 border-red-200 text-red-800' },
    warn: { icon: AlertTriangle, cls: 'bg-amber-50 border-amber-200 text-amber-800' },
    info: { icon: Info, cls: 'bg-blue-50 border-blue-200 text-blue-800' },
  }[a.level];
  const Icon = cfg.icon;
  return (
    <div className={`flex items-start gap-2.5 px-3 py-2 rounded-lg border ${cfg.cls}`}>
      <Icon className="w-4 h-4 mt-0.5 flex-shrink-0" />
      <div className="text-sm">
        <span className="font-semibold">{a.code}</span>
        <span className="opacity-80"> - {a.message}</span>
      </div>
    </div>
  );
};

// ─── Health tab ────────────────────────────────────────────────────────────────
const HealthPanel: React.FC<{ data: IngestionHealth }> = ({ data }) => (
  <div className="space-y-6">
    <div className={`flex items-center gap-3 px-4 py-3 rounded-xl border ${data.ok ? 'bg-emerald-50 border-emerald-200' : 'bg-red-50 border-red-200'}`}>
      {data.ok ? <CheckCircle2 className="w-5 h-5 text-emerald-600" /> : <AlertTriangle className="w-5 h-5 text-red-600" />}
      <div>
        <p className="font-semibold text-slate-800">{data.ok ? 'All systems nominal' : 'Needs attention'}</p>
        <p className="text-xs text-slate-500">Window {data.lookback_days}d - generated {new Date(data.generated_at).toLocaleString()}</p>
      </div>
    </div>

    {data.alerts.length > 0 && (
      <div className="space-y-2">
        {data.alerts.map((a, i) => <AlertRow key={i} a={a} />)}
      </div>
    )}

    <div>
      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Pipelines</h3>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {Object.entries(data.pipelines).map(([name, p]) => (
          <div key={name} className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="font-semibold capitalize text-slate-800">{name}</span>
              {p.latest ? <StatusPill status={p.latest.status} /> : <span className="text-[10px] text-slate-400">no runs</span>}
            </div>
            {p.latest && (
              <div className="text-xs text-slate-500 space-y-0.5">
                <div>applied {p.latest.applied} - quar {p.latest.quarantined} - rej {p.latest.rejected}</div>
                <div>last success {fmtAge(p.last_success_age_days)} ago - {p.runs_in_window} run(s)</div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>

    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Quarantine backlog</h3>
        <p className="text-2xl font-bold text-slate-800">{data.quarantine.pending_total}
          <span className="text-sm font-normal text-slate-400"> pending</span></p>
        {data.quarantine.oldest_pending_age_days != null && (
          <p className="text-xs text-slate-500 mt-1">oldest {data.quarantine.oldest_pending_age_days}d</p>
        )}
        <div className="mt-2 space-y-1">
          {Object.entries(data.quarantine.by_reason).sort((a, b) => b[1] - a[1]).map(([r, n]) => (
            <div key={r} className="flex justify-between text-xs text-slate-600">
              <span>{r}</span><span className="font-semibold">{n}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Sources (window)</h3>
        <div className="space-y-1">
          {Object.entries(data.sources).map(([s, a]) => (
            <div key={s} className="flex justify-between text-xs text-slate-600">
              <span className="truncate mr-2">{s}</span>
              <span className="font-mono">{a.applied}/{a.scanned} applied</span>
            </div>
          ))}
          {Object.keys(data.sources).length === 0 && <p className="text-xs text-slate-400">no source activity</p>}
        </div>
      </div>
    </div>
  </div>
);

// ─── Review tables (shared chrome) ──────────────────────────────────────────────
function useSelection() {
  const [sel, setSel] = useState<Set<number>>(new Set());
  const toggle = (id: number) => setSel(prev => {
    const n = new Set(prev);
    n.has(id) ? n.delete(id) : n.add(id);
    return n;
  });
  const clear = () => setSel(new Set());
  return { sel, toggle, clear, setSel };
}

const QuarantinePanel: React.FC<{ onChanged: () => void }> = ({ onChanged }) => {
  const [rows, setRows] = useState<QuarantineRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { sel, toggle, clear, setSel } = useSelection();

  const load = useCallback(() => {
    setLoading(true);
    listQuarantine('pending')
      .then(r => { setRows(r); clear(); })
      .catch(e => setErr(e.message))
      .finally(() => setLoading(false));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { load(); }, [load]);

  const act = async (kind: 'approve' | 'reject') => {
    if (sel.size === 0) return;
    setBusy(true); setErr(null);
    try {
      const ids = [...sel];
      if (kind === 'approve') await approveQuarantine(ids);
      else await rejectQuarantine(ids);
      load(); onChanged();
    } catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };

  if (loading) return <p className="text-sm text-slate-400">Loading quarantine...</p>;
  if (rows.length === 0) return <p className="text-sm text-slate-500">No pending items. Backlog clear.</p>;

  return (
    <div>
      {err && <p className="mb-3 text-sm text-red-600">{err}</p>}
      <div className="flex items-center gap-2 mb-3">
        <button onClick={() => setSel(new Set(rows.map(r => r.id)))}
          className="text-xs text-slate-500 hover:text-slate-800">Select all ({rows.length})</button>
        <span className="text-slate-300">|</span>
        <button onClick={clear} className="text-xs text-slate-500 hover:text-slate-800">Clear</button>
        <div className="ml-auto flex gap-2">
          <button disabled={busy || sel.size === 0} onClick={() => act('approve')}
            className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-emerald-600 text-white disabled:opacity-40 hover:bg-emerald-700">
            Approve ({sel.size})
          </button>
          <button disabled={busy || sel.size === 0} onClick={() => act('reject')}
            className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-red-600 text-white disabled:opacity-40 hover:bg-red-700">
            Reject ({sel.size})
          </button>
        </div>
      </div>
      <div className="space-y-2">
        {rows.map(r => (
          <label key={r.id}
            className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${sel.has(r.id) ? 'border-[#d3e4fe] bg-[#f3f8ff]' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
            <input type="checkbox" checked={sel.has(r.id)} onChange={() => toggle(r.id)} className="mt-1" />
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-semibold text-slate-800 text-sm">{r.venue_acronym ?? '(unmatched)'}</span>
                <span className="text-xs text-slate-400 truncate">{r.venue_name}</span>
                <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200">{r.reason}</span>
              </div>
              <div className="mt-1 text-xs text-slate-600">
                <span className="font-mono font-semibold">{r.field_name}{r.event_year ? ` (${r.event_year})` : ''}</span>
                <span className="text-slate-400"> from {r.source} - conf {r.confidence.toFixed(2)}</span>
              </div>
              <div className="mt-1 text-xs">
                <span className="text-slate-400">current: </span>
                <span className="text-slate-600">{r.current_value ?? 'null'}</span>
                <span className="text-slate-400"> -&gt; proposed: </span>
                <span className="text-slate-800 font-medium">{r.proposed_value}</span>
              </div>
            </div>
          </label>
        ))}
      </div>
    </div>
  );
};

const AnchorPanel: React.FC<{ onChanged: () => void }> = ({ onChanged }) => {
  const [rows, setRows] = useState<AnchorProposal[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { sel, toggle, clear, setSel } = useSelection();

  const load = useCallback(() => {
    setLoading(true);
    listAnchorProposals('manual_review')
      .then(r => { setRows(r); clear(); })
      .catch(e => setErr(e.message))
      .finally(() => setLoading(false));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { load(); }, [load]);

  const act = async (kind: 'approve' | 'reject') => {
    if (sel.size === 0) return;
    setBusy(true); setErr(null);
    try {
      const ids = [...sel];
      if (kind === 'approve') await approveAnchorProposals(ids);
      else await rejectAnchorProposals(ids);
      load(); onChanged();
    } catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };

  if (loading) return <p className="text-sm text-slate-400">Loading proposals...</p>;
  if (rows.length === 0) return <p className="text-sm text-slate-500">No proposals awaiting review.</p>;

  return (
    <div>
      {err && <p className="mb-3 text-sm text-red-600">{err}</p>}
      <div className="flex items-center gap-2 mb-3">
        <button onClick={() => setSel(new Set(rows.map(r => r.id)))}
          className="text-xs text-slate-500 hover:text-slate-800">Select all ({rows.length})</button>
        <span className="text-slate-300">|</span>
        <button onClick={clear} className="text-xs text-slate-500 hover:text-slate-800">Clear</button>
        <div className="ml-auto flex gap-2">
          <button disabled={busy || sel.size === 0} onClick={() => act('approve')}
            className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-emerald-600 text-white disabled:opacity-40 hover:bg-emerald-700">
            Approve &amp; verify ({sel.size})
          </button>
          <button disabled={busy || sel.size === 0} onClick={() => act('reject')}
            className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-red-600 text-white disabled:opacity-40 hover:bg-red-700">
            Reject ({sel.size})
          </button>
        </div>
      </div>
      <div className="space-y-2">
        {rows.map(r => (
          <label key={r.id}
            className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${sel.has(r.id) ? 'border-[#d3e4fe] bg-[#f3f8ff]' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
            <input type="checkbox" checked={sel.has(r.id)} onChange={() => toggle(r.id)} className="mt-1" />
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-semibold text-slate-800 text-sm">{r.venue_acronym ?? r.venue_id}</span>
                <span className="text-xs text-slate-400 truncate">{r.venue_name}</span>
                <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">conf {r.match_confidence.toFixed(2)}</span>
              </div>
              <div className="mt-1 text-xs text-slate-600 font-mono">
                {r.external_id_type} = {r.external_id}
              </div>
            </div>
          </label>
        ))}
      </div>
    </div>
  );
};

// ─── Page ───────────────────────────────────────────────────────────────────────
const IngestionAdmin: React.FC = () => {
  const [tab, setTab] = useState<Tab>('health');
  const [health, setHealth] = useState<IngestionHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const loadHealth = useCallback(() => {
    setLoading(true);
    getIngestionHealth()
      .then(h => { setHealth(h); setErr(null); })
      .catch(e => setErr(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { loadHealth(); }, [loadHealth]);

  const tabs: { id: Tab; label: string; icon: React.ElementType; badge?: number }[] = [
    { id: 'health', label: 'Health', icon: Activity },
    { id: 'quarantine', label: 'Quarantine', icon: Inbox, badge: health?.quarantine.pending_total },
    { id: 'anchors', label: 'Anchors', icon: Anchor, badge: health?.anchors.awaiting_review },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#131b2e] flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-serif font-extrabold text-slate-900">Ingestion Operations</h1>
            <p className="text-xs text-slate-500">Trust pipeline health, quarantine review &amp; anchor approvals</p>
          </div>
        </div>
        <button onClick={loadHealth}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </button>
      </div>

      <div className="flex gap-1 mb-6 border-b border-slate-200">
        {tabs.map(t => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 -mb-px transition-colors ${active ? 'border-[#131b2e] text-slate-900' : 'border-transparent text-slate-400 hover:text-slate-600'}`}>
              <Icon className="w-4 h-4" />
              {t.label}
              {t.badge ? <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-700">{t.badge}</span> : null}
            </button>
          );
        })}
      </div>

      {err && (
        <div className="mb-4 px-4 py-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {err}
        </div>
      )}

      {tab === 'health' && (loading ? <p className="text-sm text-slate-400">Loading...</p> : health && <HealthPanel data={health} />)}
      {tab === 'quarantine' && <QuarantinePanel onChanged={loadHealth} />}
      {tab === 'anchors' && <AnchorPanel onChanged={loadHealth} />}
    </div>
  );
};

export default IngestionAdmin;
