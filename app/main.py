from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import profile, followers, reach, engagement, stories, reels, posts, best_content

app = FastAPI(title="InstaMetrics API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(profile.router)
app.include_router(followers.router)
app.include_router(reach.router)
app.include_router(engagement.router)
app.include_router(stories.router)
app.include_router(reels.router)
app.include_router(posts.router)
app.include_router(best_content.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
