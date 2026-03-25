from pydantic import BaseModel


class FollowersInsight(BaseModel):
    follows: int = 0
    unfollows: int = 0
    netGrowth: int = 0
    totalFollowers: int = 0
    impactPercent: float = 0.0


class ProfileInfo(BaseModel):
    id: str
    name: str
    handle: str
    avatar: str
