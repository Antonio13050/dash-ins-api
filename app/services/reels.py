from datetime import date
from typing import Any

from app.services import database


def get_reels_data(
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalPlays": 0,
            "previousPlays": 0,
            "playsChange": 0.0,
            "avgWatchTime": 0.0,
            "retentionRate": 0.0,
            "likes": 0,
            "comments": 0,
            "shares": 0,
            "saves": 0,
        }

    return database.get_reels_insights(ig_id, start_date, end_date)
