from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import EngagementInsight
from app.services.engagement import get_engagement_data

router = APIRouter(prefix="/api", tags=["engagement"])


@router.get("/engagement", response_model=EngagementInsight)
async def get_engagement(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_engagement_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar dados de engajamento: {e}")
