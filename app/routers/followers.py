from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import FollowersData, FollowersInsight
from app.services.followers import get_followers_data, get_followers_growth

router = APIRouter(prefix="/api", tags=["followers"])


@router.get("/followers", response_model=FollowersData)
async def get_followers(
    start_date: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_followers_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar dados: {e}")


@router.get("/followers/insight", response_model=FollowersInsight)
async def get_followers_insight(
    start_date: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_followers_growth(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar dados: {e}")
