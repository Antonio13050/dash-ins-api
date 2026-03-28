from pydantic import BaseModel


class FollowersInsight(BaseModel):
    follows: int = 0
    unfollows: int = 0
    netGrowth: int = 0
    totalFollowers: int = 0
    impactPercent: float = 0.0


class ReachInsight(BaseModel):
    totalReach: int = 0
    previousReach: int = 0
    reachChange: float = 0.0


class EngagementInsight(BaseModel):
    totalInteractions: int = 0
    previousInteractions: int = 0
    interactionsChange: float = 0.0
    engagementRate: float = 0.0
    likes: int = 0
    comments: int = 0
    saves: int = 0
    shares: int = 0
    replies: int = 0


class StoriesInsight(BaseModel):
    totalViews: int = 0
    previousViews: int = 0
    viewsChange: float = 0.0
    avgViewsPerStory: float = 0.0
    totalStories: int = 0
    replies: int = 0
    shares: int = 0
    tapsLink: int = 0
    tapsForward: int = 0
    tapsBack: int = 0
    exited: int = 0


class ReelsInsight(BaseModel):
    totalPlays: int = 0
    previousPlays: int = 0
    playsChange: float = 0.0
    avgWatchTime: float = 0.0
    retentionRate: float = 0.0
    totalReels: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0


class PostsInsight(BaseModel):
    totalImpressions: int = 0
    previousImpressions: int = 0
    impressionsChange: float = 0.0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    profileVisits: int = 0
    reposts: int = 0


class ProfileInfo(BaseModel):
    id: str
    name: str
    handle: str
    avatar: str


class BestContentItem(BaseModel):
    theme: str = "N/A"
    interactions: int = 0
    percentageOfPeriod: float = 0.0
    thumbnail_url: str = ""
    media_url: str = ""


class BestContentResponse(BaseModel):
    bestStory: BestContentItem = BestContentItem()
    bestReel: BestContentItem = BestContentItem()
    bestPost: BestContentItem = BestContentItem()
