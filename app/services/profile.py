from datetime import date, datetime, timedelta
from typing import Optional

from app.services import database


def get_profile_info(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict:
    ig_id = database.get_account_id()

    if not ig_id:
        return {
            "id": "",
            "name": "",
            "handle": "",
            "avatar": "",
        }

    profile = database.get_profile(ig_id)
    if not profile:
        return {
            "id": ig_id,
            "name": "",
            "handle": "",
            "avatar": "",
        }

    return {
        "id": ig_id,
        "name": profile.get("name", ""),
        "handle": f"@{profile.get('username', '')}",
        "avatar": profile.get("profile_picture_url", ""),
    }
