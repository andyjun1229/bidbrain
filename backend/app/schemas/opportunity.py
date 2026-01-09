from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List
from enum import Enum


class OpportunityStatus(str, Enum):
    new = "new"
    evaluating = "evaluating"
    pursuing = "pursuing"
    won = "won"
    lost = "lost"
    on_hold = "on_hold"
    abandoned = "abandoned"


class OpportunityBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    source: Optional[str] = None
    source_url: Optional[str] = None
    region: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None
    budget_amount: Optional[float] = None
    budget_currency: str = "CNY"
    budget_range_min: Optional[float] = None
    budget_range_max: Optional[float] = None
    procurement_method: Optional[str] = None
    project_type: Optional[str] = None
    purchaser: Optional[str] = None
    purchaser_type: Optional[str] = None
    publish_date: Optional[datetime] = None
    deadline: Optional[datetime] = None
    metadata: Optional[dict] = None


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    title: Optional[str] = None
    region: Optional[str] = None
    industry: Optional[str] = None
    budget_amount: Optional[float] = None
    status: Optional[OpportunityStatus] = None
    metadata: Optional[dict] = None


class OpportunityResponse(OpportunityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: OpportunityStatus
    confidence_score: float
    verified: bool
    verification_count: int
    created_at: datetime
    updated_at: Optional[datetime] = None


class OpportunityListResponse(BaseModel):
    total: int
    opportunities: List[OpportunityResponse]


class OpportunitySearchRequest(BaseModel):
    """自然语言搜索请求"""
    query: str = Field(..., min_length=1, description="自然语言搜索查询")
    filters: Optional[dict] = None  # {region: [], industry: [], budget_range: {}}
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class AIUnderstanding(BaseModel):
    """AI理解的搜索意图"""
    regions: List[str] = []
    industries: List[str] = []
    budget_range: Optional[dict] = None
    purchaser_types: List[str] = []
    keywords: List[str] = []
    confidence: float = 0.0


class OpportunitySearchResponse(BaseModel):
    """搜索响应"""
    total: int
    page: int
    page_size: int
    ai_understanding: AIUnderstanding
    opportunities: List[OpportunityResponse]


class RecommendationRequest(BaseModel):
    """推荐请求"""
    user_id: int
    limit: int = Field(default=10, ge=1, le=50)


class RecommendationResponse(BaseModel):
    """推荐响应"""
    recommendations: List[OpportunityResponse]
    reasons: List[str]  # 每个推荐的推荐理由


class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    color: str = "#3b82f6"
    icon: Optional[str] = None
    description: Optional[str] = None


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    icon: Optional[str] = None
    description: Optional[str] = None
    is_system: bool
