from datetime import date
from typing import Optional

from app.services import database


def get_best_content_data(
    start_date: date,
    end_date: date,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "bestStory": {
                "theme": "N/A",
                "interactions": 0,
                "percentageOfPeriod": 0.0,
            },
            "bestReel": {
                "theme": "N/A",
                "interactions": 0,
                "percentageOfPeriod": 0.0,
            },
            "bestPost": {
                "theme": "N/A",
                "interactions": 0,
                "percentageOfPeriod": 0.0,
            },
        }

    return database.get_best_content_insights(ig_id, start_date, end_date)
