from datetime import date
from typing import Optional

from app.services import database


def get_reach_data(
    start_date: date,
    end_date: date,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "totalReach": 0,
            "previousReach": 0,
            "reachChange": 0.0,
        }

    return database.get_reach_insights(ig_id, start_date, end_date)
