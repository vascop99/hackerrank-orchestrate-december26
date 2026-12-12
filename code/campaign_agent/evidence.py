"""Read-only evidence tools over the supplied briefs and SQLite files."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .models import CaseEvidence, CaseFacts, Record


_REPORTS = (
    ("outcome_reports", "report_id"),
    ("secondary_reports", "report_id"),
    ("ab_tests", "comparison_id, arm_id, delivery_id"),
    ("video_segment_metrics", "segment_report_id"),
)
_DATABASES = ("case_scopes", "delivery_report", "ads", "ad_limits", *[name for name, _ in _REPORTS])
_CASE_DELIVERIES = """
    SELECT d.delivery_id
    FROM delivery_report.delivery_report d
    JOIN case_scopes.case_scopes s ON s.scope_id = d.scope_id
    WHERE s.case_id = ? AND d.delivery_date <= ?
"""


class EvidenceStore:
    def __init__(self, dataset_path: Path):
        self.root = dataset_path.resolve()
        self.briefs: dict[str, str] = {}
        for path in sorted((self.root / "campaign_briefs").glob("*.md")):
            brief = path.read_text(encoding="utf-8")
            match = re.search(r"\*\*Campaign ID\*\*\s*`([^`]+)`", brief)
            if match:
                campaign_id = match.group(1)
                if campaign_id in self.briefs:
                    raise ValueError(f"Duplicate campaign brief: {campaign_id}")
                self.briefs[campaign_id] = brief

    @contextmanager
    def _connect(self, databases: tuple[str, ...]):
        # A separate connection per call also keeps concurrent workers isolated.
        connection = sqlite3.connect(":memory:", uri=True)
        connection.row_factory = sqlite3.Row
        try:
            for name in databases:
                uri = (self.root / f"{name}.sqlite").as_uri() + "?mode=ro"
                connection.execute(f"ATTACH DATABASE ? AS {name}", (uri,))
            connection.execute("PRAGMA query_only = ON")
            yield connection
        finally:
            connection.close()

    def for_case(self, case: CaseFacts) -> CaseEvidence:
        """Collect visible records, retaining snapshots for later interpretation."""
        cutoff = case.as_of.isoformat()
        with self._connect(_DATABASES) as connection:
            def rows(sql: str, *parameters) -> list[Record]:
                return [dict(row) for row in connection.execute(sql, parameters)]

            scopes = rows(
                "SELECT * FROM case_scopes.case_scopes WHERE case_id = ? ORDER BY scope_id", case.case_id
            )
            deliveries = rows(f"""
                SELECT d.*, a.campaign_id, a.ad_source, a.brand, a.ad_copy, a.cta, a.media_path
                FROM delivery_report.delivery_report d
                JOIN ads.ads a ON a.ad_id = d.ad_id
                WHERE d.delivery_id IN ({_CASE_DELIVERIES})
                ORDER BY d.delivery_id
            """, case.case_id, cutoff)
            limits = rows("""
                SELECT l.* FROM ad_limits.ad_limits l
                JOIN case_scopes.case_scopes s ON s.scope_id = l.scope_id
                WHERE s.case_id = ? AND l.reported_on <= ?
                ORDER BY l.effective_on, l.reported_on, l.limit_id
            """, case.case_id, cutoff)
            reports = {
                table: rows(f"""
                    SELECT * FROM {table}.{table}
                    WHERE reported_on <= ? AND delivery_id IN ({_CASE_DELIVERIES})
                    ORDER BY reported_on, {order}
                """, cutoff, case.case_id, cutoff)
                for table, order in _REPORTS
            }
        return CaseEvidence(
            brief=self.get_brief(case.campaign_id),
            scopes=scopes,
            deliveries=deliveries,
            outcomes=reports["outcome_reports"],
            secondary=reports["secondary_reports"],
            limits=limits,
            comparisons=reports["ab_tests"],
            video_segments=reports["video_segment_metrics"],
        )

    def get_brief(self, campaign_id: str) -> str:
        return self.briefs[campaign_id]

    def lookup_ad(self, ad_id: str) -> Record | None:
        with self._connect(("ads",)) as connection:
            row = connection.execute("SELECT * FROM ads.ads WHERE ad_id = ?", (ad_id,)).fetchone()
            return dict(row) if row is not None else None
