from datetime import datetime, date
from typing import Any, Optional

import psycopg
from psycopg.rows import dict_row

from app.config import settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)


def get_latest_extraction_id(ig_account_id: str) -> int | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id FROM extractions
            WHERE ig_account_id = %s
            ORDER BY extracted_at DESC
            LIMIT 1
            """,
            (ig_account_id,),
        ).fetchone()
        return row["id"] if row else None


def get_profile(ig_account_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT p.*, e.extracted_at
            FROM profiles p
            JOIN extractions e ON e.id = p.extraction_id
            WHERE p.ig_id = %s
            ORDER BY e.extracted_at DESC
            LIMIT 1
            """,
            (ig_account_id,),
        ).fetchone()

        if not row:
            return None

        return {
            "ig_id": row["ig_id"],
            "username": row["username"],
            "name": row["name"],
            "followers_count": row["followers_count"],
            "follows_count": row["follows_count"],
            "media_count": row["media_count"],
            "biography": row["biography"],
            "profile_picture_url": row["profile_picture_url"],
            "website": row["website"],
            "extracted_at": row["extracted_at"],
        }


def get_follower_count_at_date(ig_account_id: str, target_date: datetime) -> int:
    extraction_id = get_latest_extraction_id(ig_account_id)
    if not extraction_id:
        return 0

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT value
            FROM account_insights
            WHERE extraction_id = %s
              AND metric_name = 'follower_count'
              AND metric_date <= %s
            ORDER BY metric_date DESC
            LIMIT 1
            """,
            (extraction_id, target_date.date()),
        ).fetchone()

        return int(row["value"]) if row else 0


def get_followers_insights(
    ig_account_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict[str, Any]:
    extraction_id = get_latest_extraction_id(ig_account_id)
    if not extraction_id:
        return {
            "follows": 0,
            "unfollows": 0,
            "netGrowth": 0,
            "totalFollowers": 0,
            "impactPercent": 0.0,
        }

    query = """
        SELECT 
            SUM(CASE WHEN metric_name = 'follows' THEN value ELSE 0 END) as follows,
            SUM(CASE WHEN metric_name = 'unfollows' THEN value ELSE 0 END) as unfollows
        FROM account_insights
        WHERE extraction_id = %s
    """
    params: list[Any] = [extraction_id]

    if start_date:
        query += " AND metric_date >= %s"
        params.append(start_date)
    if end_date:
        query += " AND metric_date <= %s"
        params.append(end_date)

    with get_connection() as conn:
        row = conn.execute(query, params).fetchone()

    follows = int(row["follows"] or 0) if row else 0
    unfollows = int(row["unfollows"] or 0) if row else 0
    net_growth = follows - unfollows

    profile = get_profile(ig_account_id)
    total_followers = profile.get("followers_count", 0) if profile else 0

    impact_percent = 0.0
    if total_followers > 0:
        impact_percent = round((net_growth / total_followers) * 100, 2)

    return {
        "follows": follows,
        "unfollows": unfollows,
        "netGrowth": net_growth,
        "totalFollowers": total_followers,
        "impactPercent": impact_percent,
    }


def get_account_id() -> str | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT ig_account_id FROM extractions
            ORDER BY extracted_at DESC
            LIMIT 1
            """
        ).fetchone()

        return row["ig_account_id"] if row else None
