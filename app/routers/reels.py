from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import ReelsInsight
from app.services.reels import get_reels_data

router = APIRouter(prefix="/api/reels", tags=["reels"])


@router.get("/metrics", response_model=ReelsInsight)
async def get_reels_metrics(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_reels_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar métricas de reels: {e}")
