from fastapi import APIRouter, HTTPException, Query
from datetime import date

from app.models.profile import PostsInsight
from app.services.posts import get_posts_data

router = APIRouter(prefix="/api/posts", tags=["posts"])


@router.get("/metrics", response_model=PostsInsight)
async def get_posts_metrics(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    try:
        data = get_posts_data(start_date=start_date, end_date=end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao buscar métricas de posts: {e}")
