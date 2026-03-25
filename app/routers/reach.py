from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import ReachInsight
from app.services.reach import get_reach_data

router = APIRouter(prefix="/api", tags=["reach"])


@router.get("/reach", response_model=ReachInsight)
async def get_reach(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_reach_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar dados de alcance: {e}")
