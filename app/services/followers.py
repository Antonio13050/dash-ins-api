from datetime import date, datetime, timedelta
from typing import Optional

from app.services import database


def get_followers_data(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalFollowers": 0,
            "previousPeriodFollowers": 0,
            "followersChange": 0.0,
        }

    profile = database.get_profile(ig_id)
    current_followers = profile.get("followers_count", 0) if profile else 0

    if not start_date or not end_date:
        return {
            "totalFollowers": current_followers,
            "previousPeriodFollowers": current_followers,
            "followersChange": 0.0,
        }

    prev_date = start_date - timedelta(days=1)
    prev_followers = database.get_follower_count_at_date(
        ig_id, datetime.combine(prev_date, datetime.min.time())
    )

    followers_change = 0.0
    if prev_followers > 0:
        followers_change = round(
            ((current_followers - prev_followers) / prev_followers) * 100,
            1,
        )

    return {
        "totalFollowers": current_followers,
        "previousPeriodFollowers": prev_followers,
        "followersChange": followers_change,
    }


def get_followers_growth(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "follows": 0,
            "unfollows": 0,
            "netGrowth": 0,
            "totalFollowers": 0,
            "impactPercent": 0.0,
        }

    return database.get_followers_insights(ig_id, start_date, end_date)
