from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import BestContentResponse
from app.services.best_content import get_best_content_data

router = APIRouter(prefix="/api/best-content", tags=["best-content"])


@router.get("/", response_model=BestContentResponse)
async def get_best_content(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_best_content_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar melhores conteúdos: {e}")
