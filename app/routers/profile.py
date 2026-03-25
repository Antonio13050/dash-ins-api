from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import ProfileInfo
from app.services.profile import get_profile_info

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=ProfileInfo)
async def get_profile(
    start_date: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_profile_info(start_date=start_date, end_date=end_date)

        if not data.get("id"):
            raise HTTPException(
                status_code=404,
                detail="Nenhuma conta do Instagram encontrada. Execute o ETL primeiro.",
            )

        return data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar dados: {e}")
