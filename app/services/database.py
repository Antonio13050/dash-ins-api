from datetime import datetime, date, timedelta, timezone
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
    elif total_reach > 0:
        reach_change = 100.0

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
    query_media = """
        SELECT 
            SUM(m.like_count) as likes,
            SUM(m.comments_count) as comments,
            SUM(COALESCE(mi.saved, 0)) as saves,
            SUM(COALESCE(mi.shares, 0)) as shares
        FROM media m
        LEFT JOIN media_insights mi ON m.id = mi.media_id
        JOIN extractions e ON e.id = m.extraction_id
        WHERE e.ig_account_id = %s
          AND m.published_at >= %s
          AND m.published_at <= %s
    """
    
    query_stories = """
        SELECT 
            SUM(COALESCE(si.replies, 0)) as replies,
            SUM(COALESCE(si.shares, 0)) as shares
        FROM stories s
        LEFT JOIN story_insights si ON s.id = si.story_id
        JOIN extractions e ON e.id = s.extraction_id
        WHERE e.ig_account_id = %s
          AND s.published_at >= %s
          AND s.published_at <= %s
    """
    
    def _get_period_interactions(conn, dt_start_arg, dt_end_arg):
        rm = conn.execute(query_media, (ig_account_id, dt_start_arg, dt_end_arg)).fetchone()
        rs = conn.execute(query_stories, (ig_account_id, dt_start_arg, dt_end_arg)).fetchone()
        
        likes = int(rm["likes"] or 0) if rm else 0
        comments = int(rm["comments"] or 0) if rm else 0
        saves = int(rm["saves"] or 0) if rm else 0
        media_shares = int(rm["shares"] or 0) if rm else 0
        
        replies = int(rs["replies"] or 0) if rs else 0
        story_shares = int(rs["shares"] or 0) if rs else 0
        
        total_shares = media_shares + story_shares
        
        total = likes + comments + saves + total_shares + replies
        return total, likes, comments, saves, total_shares, replies

    dt_start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    delta = (end_date - start_date).days + 1
    dt_prev_start = dt_start - timedelta(days=delta)
    dt_prev_end = dt_end - timedelta(days=delta)

    with get_connection() as conn:
        curr_total, likes, comments, saves, shares, replies = _get_period_interactions(conn, dt_start, dt_end)
        prev_total, _, _, _, _, _ = _get_period_interactions(conn, dt_prev_start, dt_prev_end)
        row_profile = conn.execute("SELECT followers_count FROM profiles WHERE ig_id = %s", (ig_account_id,)).fetchone()
    
    total_followers = int(row_profile["followers_count"] or 0) if row_profile else 1

    interactions_change = 0.0
    if prev_total > 0:
        interactions_change = round(((curr_total - prev_total) / prev_total) * 100, 1)
    elif curr_total > 0:
        interactions_change = 100.0

    engagement_rate = 0.0
    if total_followers > 0:
        engagement_rate = round((curr_total / total_followers) * 100, 2)

    return {
        "totalInteractions": curr_total,
        "previousInteractions": prev_total,
        "interactionsChange": interactions_change,
        "engagementRate": engagement_rate,
        "likes": likes,
        "comments": comments,
        "saves": saves,
        "shares": shares,
        "replies": replies,
    }


def get_stories_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # 1. Current period metrics
    query = """
        SELECT 
            SUM(si.reach) as total_views,
            COUNT(s.id) as total_stories,
            SUM(si.replies) as replies,
            SUM(si.shares) as shares,
            SUM(si.taps_link) as taps_link,
            SUM(COALESCE((si.navigation_json::json->>'taps_forward')::int, 0)) as taps_forward,
            SUM(COALESCE((si.navigation_json::json->>'taps_back')::int, 0)) as taps_back,
            SUM(COALESCE((si.navigation_json::json->>'exited')::int, 0)) as exited
        FROM stories s
        JOIN story_insights si ON s.id = si.story_id
        JOIN extractions e ON e.id = s.extraction_id
        WHERE e.ig_account_id = %s
          AND s.published_at >= %s
          AND s.published_at <= %s
    """
    # Need to convert date to datetime for published_at comparison
    dt_start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    with get_connection() as conn:
        row = conn.execute(query, (ig_account_id, dt_start, dt_end)).fetchone()
    
    total_views = int(row["total_views"] or 0) if row else 0
    total_stories = int(row["total_stories"] or 0) if row else 0

    # 2. Previous period views (for comparison)
    delta = (end_date - start_date).days + 1
    prev_start_date = start_date - timedelta(days=delta)
    prev_end_date = start_date - timedelta(days=1)
    
    dt_prev_start = datetime.combine(prev_start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_prev_end = datetime.combine(prev_end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    # Use a simpler query for previous period views comparison
    query_prev = """
        SELECT SUM(si.reach) as total_views
        FROM stories s
        JOIN story_insights si ON s.id = si.story_id
        JOIN extractions e ON e.id = s.extraction_id
        WHERE e.ig_account_id = %s
          AND s.published_at >= %s
          AND s.published_at <= %s
    """

    with get_connection() as conn:
        row_prev = conn.execute(query_prev, (ig_account_id, dt_prev_start, dt_prev_end)).fetchone()
    
    prev_views = int(row_prev["total_views"] or 0) if row_prev else 0

    # 3. Calculations
    views_change = 0.0
    if prev_views > 0:
        views_change = round(((total_views - prev_views) / prev_views) * 100, 1)
    elif total_views > 0:
        views_change = 100.0

    avg_views = 0.0
    if total_stories > 0:
        avg_views = round(total_views / total_stories, 1)

    return {
        "totalViews": total_views,
        "previousViews": prev_views,
        "viewsChange": views_change,
        "avgViewsPerStory": avg_views,
        "totalStories": total_stories,
        "replies": int(row["replies"] or 0) if row else 0,
        "shares": int(row["shares"] or 0) if row else 0,
        "tapsLink": int(row["taps_link"] or 0) if row else 0,
        "tapsForward": int(row["taps_forward"] or 0) if row else 0,
        "tapsBack": int(row["taps_back"] or 0) if row else 0,
        "exited": int(row["exited"] or 0) if row else 0,
    }


def get_reels_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # 1. Current period metrics
    query = """
        SELECT 
            SUM(mi.plays) as total_plays,
            AVG(mi.ig_reels_avg_watch_time) as avg_watch_time_ms,
            AVG(m.duration) as avg_duration,
            COUNT(m.id) as total_reels,
            SUM(m.like_count) as likes,
            SUM(m.comments_count) as comments,
            SUM(mi.shares) as shares,
            SUM(mi.saved) as saves
        FROM media m
        JOIN media_insights mi ON m.id = mi.media_id
        JOIN extractions e ON e.id = m.extraction_id
        WHERE e.ig_account_id = %s
          AND m.media_product_type = 'REELS'
          AND m.published_at >= %s
          AND m.published_at <= %s
    """
    dt_start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    with get_connection() as conn:
        row = conn.execute(query, (ig_account_id, dt_start, dt_end)).fetchone()
    
    total_plays = int(row["total_plays"] or 0) if row else 0
    avg_watch_time_ms = float(row["avg_watch_time_ms"] or 0) if row else 0
    avg_duration = float(row["avg_duration"] or 0) if row else 0
    
    # 2. Previous period plays (for comparison)
    delta = (end_date - start_date).days + 1
    prev_start_date = start_date - timedelta(days=delta)
    prev_end_date = start_date - timedelta(days=1)
    
    dt_prev_start = datetime.combine(prev_start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_prev_end = datetime.combine(prev_end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    query_prev = """
        SELECT SUM(mi.plays) as total_plays
        FROM media m
        JOIN media_insights mi ON m.id = mi.media_id
        JOIN extractions e ON e.id = m.extraction_id
        WHERE e.ig_account_id = %s
          AND m.media_product_type = 'REELS'
          AND m.published_at >= %s
          AND m.published_at <= %s
    """
    with get_connection() as conn:
        row_prev = conn.execute(query_prev, (ig_account_id, dt_prev_start, dt_prev_end)).fetchone()
    
    prev_plays = int(row_prev["total_plays"] or 0) if row_prev else 0

    # 3. Calculations
    plays_change = 0.0
    if prev_plays > 0:
        plays_change = round(((total_plays - prev_plays) / prev_plays) * 100, 1)
    elif total_plays > 0:
        plays_change = 100.0

    # avg_watch_time in seconds
    avg_watch_time = round(avg_watch_time_ms / 1000, 1) if avg_watch_time_ms > 0 else 0.0
    
    # retention_rate = (avg_watch_time / avg_duration) * 100
    retention_rate = 0.0
    if avg_duration > 0:
        retention_rate = round((avg_watch_time / avg_duration) * 100, 1)

    return {
        "totalPlays": total_plays,
        "previousPlays": prev_plays,
        "playsChange": plays_change,
        "avgWatchTime": avg_watch_time,
        "retentionRate": min(retention_rate, 100.0),
        "totalReels": int(row["total_reels"] or 0) if row else 0,
        "likes": int(row["likes"] or 0) if row else 0,
        "comments": int(row["comments"] or 0) if row else 0,
        "shares": int(row["shares"] or 0) if row else 0,
        "saves": int(row["saves"] or 0) if row else 0,
    }


def get_posts_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # FEED posts
    query = """
        SELECT 
            SUM(mi.reach) as reach,
            SUM(m.like_count) as likes,
            SUM(m.comments_count) as comments,
            SUM(COALESCE(mi.shares, 0)) as shares,
            SUM(COALESCE(mi.saved, 0)) as saves,
            COUNT(m.id) as total_posts
        FROM media m
        LEFT JOIN media_insights mi ON m.id = mi.media_id
        JOIN extractions e ON e.id = m.extraction_id
        WHERE e.ig_account_id = %s
          AND m.media_product_type = 'FEED'
          AND m.published_at >= %s
          AND m.published_at <= %s
    """
    dt_start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    with get_connection() as conn:
        row = conn.execute(query, (ig_account_id, dt_start, dt_end)).fetchone()
    
    total_impressions = int(row["reach"] or 0) if row else 0
    total_posts = int(row["total_posts"] or 0) if row else 0

    # Previous period comparison
    delta = (end_date - start_date).days + 1
    prev_start_date = start_date - timedelta(days=delta)
    prev_end_date = start_date - timedelta(days=1)
    
    dt_prev_start = datetime.combine(prev_start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    dt_prev_end = datetime.combine(prev_end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    query_prev = """
        SELECT SUM(mi.reach) as reach
        FROM media m
        LEFT JOIN media_insights mi ON m.id = mi.media_id
        JOIN extractions e ON e.id = m.extraction_id
        WHERE e.ig_account_id = %s
          AND m.media_product_type = 'FEED'
          AND m.published_at >= %s
          AND m.published_at <= %s
    """
    with get_connection() as conn:
        row_prev = conn.execute(query_prev, (ig_account_id, dt_prev_start, dt_prev_end)).fetchone()
    
    prev_impressions = int(row_prev["reach"] or 0) if row_prev else 0

    impressions_change = 0.0
    if prev_impressions > 0:
        impressions_change = round(((total_impressions - prev_impressions) / prev_impressions) * 100, 1)
    elif total_impressions > 0:
        impressions_change = 100.0

    return {
        "totalImpressions": total_impressions,
        "previousImpressions": prev_impressions,
        "impressionsChange": impressions_change,
        "likes": int(row["likes"] or 0) if row else 0,
        "comments": int(row["comments"] or 0) if row else 0,
        "shares": int(row["shares"] or 0) if row else 0,
        "saves": int(row["saves"] or 0) if row else 0,
        "profileVisits": 0,
        "reposts": 0,
        "totalPosts": total_posts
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


def get_best_content_insights(
    ig_account_id: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    # Usar timezone local -3 (America/Sao_Paulo) como os dados do Instagram
    from datetime import timedelta
    tz_offset = timedelta(hours=-3)  # UTC-3
    
    dt_start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=None) + tz_offset
    dt_end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=None) + tz_offset

    best_story = {"theme": "N/A", "interactions": 0, "percentageOfPeriod": 0.0}
    best_reel = {"theme": "N/A", "interactions": 0, "percentageOfPeriod": 0.0}
    best_post = {"theme": "N/A", "interactions": 0, "percentageOfPeriod": 0.0}

    with get_connection() as conn:
        # Best Story (já está correto)
        story_query = """
            SELECT 
                COALESCE(s.caption, 'N/A') as theme,
                s.thumbnail_url,
                SUM(si.replies + si.shares + COALESCE(si.taps_link, 0)) as interactions,
                (SUM(si.replies + si.shares + COALESCE(si.taps_link, 0)) * 100.0 / 
                 (SELECT SUM(si2.replies + si2.shares + COALESCE(si2.taps_link, 0)) 
                  FROM stories s2 
                  JOIN story_insights si2 ON s2.id = si2.story_id 
                  JOIN extractions e2 ON e2.id = s2.extraction_id 
                  WHERE e2.ig_account_id = %s 
                    AND s2.published_at >= %s 
                    AND s2.published_at <= %s)) as percentage
            FROM stories s
            JOIN story_insights si ON s.id = si.story_id
            JOIN extractions e ON e.id = s.extraction_id
            WHERE e.ig_account_id = %s
              AND s.published_at >= %s
              AND s.published_at <= %s
            GROUP BY s.id, s.caption, s.thumbnail_url
            ORDER BY interactions DESC
            LIMIT 1
        """
        
        story_row = conn.execute(story_query, (ig_account_id, dt_start, dt_end, ig_account_id, dt_start, dt_end)).fetchone()
        if story_row and story_row["interactions"] and story_row["interactions"] > 0:
            # Stories sempre terão "N/A" pois captions estão vazios no banco
            theme = "N/A"
            best_story = {
                "theme": theme[:50] + "..." if len(theme) > 50 else theme,
                "interactions": int(story_row["interactions"]),
                "percentageOfPeriod": round(float(story_row["percentage"]) if story_row["percentage"] else 0.0, 1),
                "thumbnail_url": story_row["thumbnail_url"] or ""
            }

        # Best Reel (corrigido para usar tabela media)
        reel_query = """
            SELECT 
                COALESCE(m.caption, 'N/A') as theme,
                m.thumbnail_url,
                m.media_url,
                (m.like_count + m.comments_count + COALESCE(mi.shares, 0) + COALESCE(mi.saved, 0)) as interactions,
                0.0 as percentage
            FROM media m
            JOIN media_insights mi ON m.id = mi.media_id
            JOIN extractions e ON e.id = m.extraction_id
            WHERE e.ig_account_id = %s
              AND m.media_product_type = 'REELS'
              AND m.published_at >= %s
              AND m.published_at <= %s
            ORDER BY interactions DESC
            LIMIT 1
        """
        
        reel_row = conn.execute(reel_query, (ig_account_id, dt_start, dt_end)).fetchone()
        if reel_row and reel_row["interactions"] and reel_row["interactions"] > 0:
            theme = reel_row["theme"] if reel_row["theme"] and reel_row["theme"].strip() else "N/A"
            
            # Calcular porcentagem separadamente
            total_query = """
                SELECT SUM(m.like_count + m.comments_count + COALESCE(mi.shares, 0) + COALESCE(mi.saved, 0)) as total
                FROM media m
                JOIN media_insights mi ON m.id = mi.media_id
                JOIN extractions e ON e.id = m.extraction_id
                WHERE e.ig_account_id = %s
                  AND m.media_product_type = 'REELS'
                  AND m.published_at >= %s
                  AND m.published_at <= %s
            """
            total_row = conn.execute(total_query, (ig_account_id, dt_start, dt_end)).fetchone()
            total_interactions = total_row["total"] if total_row and total_row["total"] else 1
            
            percentage = (reel_row["interactions"] * 100.0 / total_interactions) if total_interactions > 0 else 0.0
            
            best_reel = {
                "theme": theme[:50] + "..." if len(theme) > 50 else theme,
                "interactions": int(reel_row["interactions"]),
                "percentageOfPeriod": round(percentage, 1),
                "thumbnail_url": reel_row["thumbnail_url"] or "",
                "media_url": reel_row["media_url"] or ""
            }

        # Best Post (corrigido para usar tabela media)
        post_query = """
            SELECT 
                COALESCE(m.caption, 'N/A') as theme,
                m.thumbnail_url,
                m.media_url,
                (m.like_count + m.comments_count + COALESCE(mi.shares, 0) + COALESCE(mi.saved, 0)) as interactions,
                0.0 as percentage
            FROM media m
            JOIN media_insights mi ON m.id = mi.media_id
            JOIN extractions e ON e.id = m.extraction_id
            WHERE e.ig_account_id = %s
              AND m.media_product_type = 'FEED'
              AND m.published_at >= %s
              AND m.published_at <= %s
            ORDER BY interactions DESC
            LIMIT 1
        """
        
        post_row = conn.execute(post_query, (ig_account_id, dt_start, dt_end)).fetchone()
        if post_row and post_row["interactions"] and post_row["interactions"] > 0:
            theme = post_row["theme"] if post_row["theme"] and post_row["theme"].strip() else "N/A"
            
            # Calcular porcentagem separadamente
            total_query = """
                SELECT SUM(m.like_count + m.comments_count + COALESCE(mi.shares, 0) + COALESCE(mi.saved, 0)) as total
                FROM media m
                JOIN media_insights mi ON m.id = mi.media_id
                JOIN extractions e ON e.id = m.extraction_id
                WHERE e.ig_account_id = %s
                  AND m.media_product_type = 'FEED'
                  AND m.published_at >= %s
                  AND m.published_at <= %s
            """
            total_row = conn.execute(total_query, (ig_account_id, dt_start, dt_end)).fetchone()
            total_interactions = total_row["total"] if total_row and total_row["total"] else 1
            
            percentage = (post_row["interactions"] * 100.0 / total_interactions) if total_interactions > 0 else 0.0
            
            best_post = {
                "theme": theme[:50] + "..." if len(theme) > 50 else theme,
                "interactions": int(post_row["interactions"]),
                "percentageOfPeriod": round(percentage, 1),
                "thumbnail_url": post_row["thumbnail_url"] or "",
                "media_url": post_row["media_url"] or ""
            }

    return {
        "bestStory": best_story,
        "bestReel": best_reel,
        "bestPost": best_post
    }
