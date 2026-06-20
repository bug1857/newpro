"""
AI Audit Log Retention Service
===============================
Implements a 90-day rolling retention policy for:
  1. AuditLog table  — general platform activity logs
  2. AiCopilotResponse table — LLM response records

Can be triggered:
  - Manually via DELETE /api/settings/cleanup (admin only)
  - Automatically on app startup (purges stale records on boot)
  - On a recurring schedule (call run_retention_cleanup() from a cron job)

RETENTION_DAYS = 90 (configurable via env AUDIT_RETENTION_DAYS)
"""

import os
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import delete

from app.models.models import AuditLog, AiCopilotResponse

logger = logging.getLogger(__name__)

# ─── Configuration ─────────────────────────────────────────────────────────
RETENTION_DAYS: int = int(os.environ.get("AUDIT_RETENTION_DAYS", 90))


class AuditRetentionService:
    """
    Handles time-based pruning of audit and AI copilot response records.
    Safe to run repeatedly — idempotent DELETE WHERE created_at < cutoff.
    """

    def __init__(self, db: Session):
        self.db = db

    def _cutoff(self) -> datetime:
        return datetime.utcnow() - timedelta(days=RETENTION_DAYS)

    def purge_audit_logs(self) -> int:
        """Delete AuditLog rows older than RETENTION_DAYS. Returns count deleted."""
        cutoff = self._cutoff()
        try:
            result = self.db.execute(
                delete(AuditLog).where(AuditLog.created_at < cutoff)
            )
            self.db.commit()
            deleted = result.rowcount
            logger.info(
                f"[Retention] Purged {deleted} AuditLog records older than {RETENTION_DAYS} days "
                f"(cutoff: {cutoff.isoformat()})"
            )
            return deleted
        except Exception as exc:
            self.db.rollback()
            logger.error(f"[Retention] Failed to purge AuditLog: {exc}")
            raise

    def purge_copilot_responses(self) -> int:
        """Delete AiCopilotResponse rows older than RETENTION_DAYS. Returns count deleted."""
        cutoff = self._cutoff()
        try:
            result = self.db.execute(
                delete(AiCopilotResponse).where(AiCopilotResponse.created_at < cutoff)
            )
            self.db.commit()
            deleted = result.rowcount
            logger.info(
                f"[Retention] Purged {deleted} AiCopilotResponse records older than {RETENTION_DAYS} days "
                f"(cutoff: {cutoff.isoformat()})"
            )
            return deleted
        except Exception as exc:
            self.db.rollback()
            logger.error(f"[Retention] Failed to purge AiCopilotResponse: {exc}")
            raise

    def run_all(self) -> dict:
        """
        Run full retention sweep across all tables.
        Returns a dict with counts of deleted records per table.
        """
        logger.info(f"[Retention] Starting full retention sweep (policy: {RETENTION_DAYS} days)")
        audit_deleted = self.purge_audit_logs()
        copilot_deleted = self.purge_copilot_responses()
        summary = {
            "retention_days": RETENTION_DAYS,
            "cutoff": self._cutoff().isoformat() + "Z",
            "purged": {
                "audit_logs": audit_deleted,
                "ai_copilot_responses": copilot_deleted,
            },
            "total_purged": audit_deleted + copilot_deleted,
            "ran_at": datetime.utcnow().isoformat() + "Z",
        }
        logger.info(f"[Retention] Sweep complete: {summary}")
        return summary


def run_retention_cleanup(db: Session) -> dict:
    """
    Convenience function — call from a startup hook or a scheduled job.
    """
    service = AuditRetentionService(db)
    return service.run_all()
