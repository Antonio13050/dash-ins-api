from datetime import date
from typing import Optional

from app.services import database


def get_engagement_data(
    start_date: date,
    end_date: date,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalInteractions": 0,
            "previousInteractions": 0,
            "interactionsChange": 0.0,
            "engagementRate": 0.0,
        }

    return database.get_engagement_insights(ig_id, start_date, end_date)
