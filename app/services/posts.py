from datetime import date
from typing import Any
from app.services import database

def get_posts_data(
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalImpressions": 0,
            "previousImpressions": 0,
            "impressionsChange": 0.0,
            "likes": 0,
            "comments": 0,
            "shares": 0,
            "saves": 0,
            "profileVisits": 0,
            "reposts": 0,
            "totalPosts": 0
        }
    return database.get_posts_insights(ig_id, start_date, end_date)
