"""
ingestion_health.py - Step 7 of the Trustable Venue Ingestion Pipeline.
See docs/venue-ingestion-pipeline-plan.md (Rollout step 7: observability + alerting).

compute_health(client) returns a single JSON-serialisable dict summarising the
ingestion system from sync_runs + the quarantine/proposal backlogs, plus a list
of `alerts`. It is the shared source of truth for:
  * the /cron/ingestion-health endpoint (notifications.py), and
  * scripts/ingestion_health.py (operator CLI / cron alerting).

`client` is any object exposing the Supabase `.table(...).select(...)` chain
(both the FastAPI-injected Client and a standalone create_client() work).

Alert codes:
  pipeline_failed      latest run for a pipeline ended in 'failed'
  pipeline_stale       no successful run within its freshness window
  parser_break         a source scanned records recently but applied none
  high_quarantine_rate a source quarantines an unusually large share of records
  quarantine_backlog   too many pending quarantine rows
  quarantine_stale     oldest pending quarantine row is older than the SLA
  anchor_backlog       anchor proposals awaiting manual review
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

# Pipelines we expect to see and how fresh a successful run should be.
PIPELINE_FRESHNESS_DAYS = {"deadline": 2, "catalog": 35, "anchor": None}

DEFAULTS = {
    "lookback_days": 14,
    "parser_break_min_scanned": 5,   # need a few records before "0 applied" is meaningful
    "high_quarantine_ratio": 0.6,    # >60% of scanned records held -> warn
    "backlog_alert": 50,             # pending quarantine rows
    "quarantine_sla_days": 7,        # oldest pending should be reviewed within this
    "anchor_backlog_alert": 1,       # any proposal awaiting review is worth surfacing
}


def _parse_dt(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def _age_days(value: Any, now: datetime) -> Optional[float]:
    dt = _parse_dt(value)
    return None if dt is None else round((now - dt).total_seconds() / 86400.0, 1)


def _summarize_run(run: Optional[dict]) -> Optional[dict]:
    if not run:
        return None
    return {
        "id": run.get("id"),
        "status": run.get("status"),
        "source": run.get("source"),
        "started_at": run.get("started_at"),
        "finished_at": run.get("finished_at"),
        "scanned": run.get("records_scanned", 0),
        "applied": run.get("records_applied", 0),
        "quarantined": run.get("records_quarantined", 0),
        "rejected": run.get("records_rejected", 0),
        "error_count": len(run.get("errors") or []),
    }


def compute_health(client, **overrides) -> dict:
    cfg = {**DEFAULTS, **overrides}
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=cfg["lookback_days"])).isoformat()
    alerts: list[dict] = []

    runs = (
        client.table("sync_runs").select("*")
        .gte("started_at", since).order("started_at", desc=True).execute().data or []
    )

    # -- per-pipeline status ---------------------------------------------------
    pipelines: dict[str, dict] = {}
    for name, fresh_days in PIPELINE_FRESHNESS_DAYS.items():
        prs = [r for r in runs if r.get("pipeline") == name]
        latest = prs[0] if prs else None
        last_success = next((r for r in prs if r.get("status") == "success"), None)
        success_age = _age_days(last_success.get("finished_at") if last_success else None, now)
        pipelines[name] = {
            "latest": _summarize_run(latest),
            "last_success_at": last_success.get("finished_at") if last_success else None,
            "last_success_age_days": success_age,
            "runs_in_window": len(prs),
            "failed_in_window": sum(1 for r in prs if r.get("status") == "failed"),
        }

        if latest and latest.get("status") == "failed":
            errs = latest.get("errors") or []
            alerts.append({
                "level": "error", "code": "pipeline_failed", "pipeline": name,
                "message": f"Latest '{name}' run #{latest.get('id')} failed"
                           + (f": {errs[0]}" if errs else "."),
            })
        if fresh_days is not None and prs:  # only alert staleness for pipelines we've seen
            if success_age is None or success_age > fresh_days:
                alerts.append({
                    "level": "warn", "code": "pipeline_stale", "pipeline": name,
                    "message": f"No successful '{name}' run in {fresh_days}d "
                               f"(last success {success_age}d ago).",
                })

    # -- per-source activity (parser-break detection) --------------------------
    sources: dict[str, dict] = {}
    for r in runs:
        if r.get("status") == "running":
            continue
        src = r.get("source") or "unknown"
        agg = sources.setdefault(src, {"runs": 0, "scanned": 0, "applied": 0,
                                       "quarantined": 0, "rejected": 0})
        agg["runs"] += 1
        agg["scanned"] += r.get("records_scanned", 0) or 0
        agg["applied"] += r.get("records_applied", 0) or 0
        agg["quarantined"] += r.get("records_quarantined", 0) or 0
        agg["rejected"] += r.get("records_rejected", 0) or 0

    for src, agg in sources.items():
        scanned = agg["scanned"]
        if scanned >= cfg["parser_break_min_scanned"] and agg["applied"] == 0:
            alerts.append({
                "level": "error", "code": "parser_break", "source": src,
                "message": f"Source '{src}' scanned {scanned} record(s) but applied 0 "
                           f"in the last {cfg['lookback_days']}d - likely a broken parser/selector.",
            })
        elif scanned > 0:
            ratio = (agg["quarantined"] + agg["rejected"]) / scanned
            if ratio >= cfg["high_quarantine_ratio"]:
                alerts.append({
                    "level": "warn", "code": "high_quarantine_rate", "source": src,
                    "message": f"Source '{src}' held/rejected {ratio:.0%} of scanned records "
                               f"in the last {cfg['lookback_days']}d.",
                })

    # -- quarantine backlog ----------------------------------------------------
    pending = (
        client.table("venue_data_quarantine").select("id, reason, created_at")
        .eq("status", "pending").execute().data or []
    )
    by_reason = dict(Counter(p.get("reason", "unknown") for p in pending))
    oldest_created = min((p.get("created_at") for p in pending if p.get("created_at")), default=None)
    oldest_age = _age_days(oldest_created, now)
    quarantine = {
        "pending_total": len(pending),
        "by_reason": by_reason,
        "oldest_pending_age_days": oldest_age,
    }
    if len(pending) >= cfg["backlog_alert"]:
        alerts.append({
            "level": "warn", "code": "quarantine_backlog",
            "message": f"{len(pending)} quarantine rows pending review "
                       f"(threshold {cfg['backlog_alert']}).",
        })
    if oldest_age is not None and oldest_age > cfg["quarantine_sla_days"]:
        alerts.append({
            "level": "warn", "code": "quarantine_stale",
            "message": f"Oldest pending quarantine row is {oldest_age}d old "
                       f"(SLA {cfg['quarantine_sla_days']}d).",
        })

    # -- anchor proposal backlog -----------------------------------------------
    proposals = (
        client.table("venue_anchor_proposals").select("id")
        .eq("proposal_status", "manual_review").is_("reviewed_at", "null").execute().data or []
    )
    anchors = {"awaiting_review": len(proposals)}
    if len(proposals) >= cfg["anchor_backlog_alert"]:
        alerts.append({
            "level": "info", "code": "anchor_backlog",
            "message": f"{len(proposals)} anchor proposal(s) awaiting manual review.",
        })

    return {
        "generated_at": now.isoformat(),
        "lookback_days": cfg["lookback_days"],
        "ok": not any(a["level"] == "error" for a in alerts),
        "has_alerts": bool(alerts),
        "alerts": alerts,
        "pipelines": pipelines,
        "sources": sources,
        "quarantine": quarantine,
        "anchors": anchors,
    }
