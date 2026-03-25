from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import StoriesInsight
from app.services.stories import get_stories_data

router = APIRouter(prefix="/api/stories", tags=["stories"])


@router.get("/metrics", response_model=StoriesInsight)
async def get_stories_metrics(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_stories_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar métricas de stories: {e}")
