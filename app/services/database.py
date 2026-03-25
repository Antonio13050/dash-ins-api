from datetime import datetime, date, timedelta
from typing import Any, Optional

import psycopg
from psycopg.rows import dict_row

from app.config import settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)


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




def get_followers_insights(
    ig_account_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict[str, Any]:
    query = """
        SELECT 
            SUM(CASE WHEN metric_name = 'follows' THEN value ELSE 0 END) as follows,
            SUM(CASE WHEN metric_name = 'unfollows' THEN value ELSE 0 END) as unfollows
        FROM account_insights
        WHERE ig_account_id = %s
    """
    params: list[Any] = [ig_account_id]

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


def get_reach_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # 1. Current period reach
    query = """
        SELECT SUM(value) as total_reach
        FROM account_insights
        WHERE ig_account_id = %s
          AND metric_name = 'reach'
          AND metric_date >= %s
          AND metric_date <= %s
    """
    with get_connection() as conn:
        row = conn.execute(query, (ig_account_id, start_date, end_date)).fetchone()
    
    total_reach = int(row["total_reach"] or 0) if row else 0

    # 2. Previous period reach (same duration)
    delta = (end_date - start_date).days + 1
    prev_start = start_date - timedelta(days=delta)
    prev_end = start_date - timedelta(days=1)

    with get_connection() as conn:
        row_prev = conn.execute(query, (ig_account_id, prev_start, prev_end)).fetchone()
    
    prev_reach = int(row_prev["total_reach"] or 0) if row_prev else 0

    # 3. Calculation
    reach_change = 0.0
    if prev_reach > 0:
        reach_change = round(((total_reach - prev_reach) / prev_reach) * 100, 1)

    return {
        "totalReach": total_reach,
        "previousReach": prev_reach,
        "reachChange": reach_change,
    }


def get_engagement_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # 1. Current period metrics
    query = """
        SELECT 
            SUM(CASE WHEN metric_name = 'total_interactions' THEN value ELSE 0 END) as total_interactions,
            SUM(CASE WHEN metric_name = 'reach' THEN value ELSE 0 END) as total_reach
        FROM account_insights
        WHERE ig_account_id = %s
          AND metric_date >= %s
          AND metric_date <= %s
    """
    with get_connection() as conn:
        row = conn.execute(query, (ig_account_id, start_date, end_date)).fetchone()
    
    total_interactions = int(row["total_interactions"] or 0) if row else 0
    total_reach = int(row["total_reach"] or 0) if row else 0

    # 2. Previous period interactions (for comparison)
    delta = (end_date - start_date).days + 1
    prev_start = start_date - timedelta(days=delta)
    prev_end = start_date - timedelta(days=1)

    with get_connection() as conn:
        row_prev = conn.execute(query, (ig_account_id, prev_start, prev_end)).fetchone()
    
    prev_interactions = int(row_prev["total_interactions"] or 0) if row_prev else 0

    # 3. Calculations
    interactions_change = 0.0
    if prev_interactions > 0:
        interactions_change = round(((total_interactions - prev_interactions) / prev_interactions) * 100, 1)

    engagement_rate = 0.0
    if total_reach > 0:
        engagement_rate = round((total_interactions / total_reach) * 100, 2)

    return {
        "totalInteractions": total_interactions,
        "previousInteractions": prev_interactions,
        "interactionsChange": interactions_change,
        "engagementRate": engagement_rate,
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
