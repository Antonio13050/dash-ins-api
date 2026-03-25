from datetime import date, datetime, timedelta
from typing import Optional

from app.services import database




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
