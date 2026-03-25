from datetime import date
from typing import Optional

from app.services import database


def get_stories_data(
    start_date: date,
    end_date: date,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalViews": 0,
            "previousViews": 0,
            "viewsChange": 0.0,
            "avgViewsPerStory": 0.0,
            "totalStories": 0,
        }

    return database.get_stories_insights(ig_id, start_date, end_date)
