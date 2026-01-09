"""
推荐API

提供智能推荐、相似商机等服务
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.services.recommendation import RecommendationService
from app.services.user_profile import UserProfileService

router = APIRouter(prefix="/api/recommendations", tags=["推荐"])


# ==================== 数据模型 ====================

class RecommendationResponse(BaseModel):
    """推荐响应"""
    opportunity: dict
    score: float = Field(..., ge=0, le=1, description="推荐分数")
    reason: str = Field(..., description="推荐理由")
    recommendation_type: str = Field(..., description="推荐类型")


class RecommendationsListResponse(BaseModel):
    """推荐列表响应"""
    success: bool
    message: str
    data: Optional[dict] = None


class UserProfileResponse(BaseModel):
    """用户画像响应"""
    success: bool
    message: str
    data: Optional[dict] = None


class SimilarOpportunity(BaseModel):
    """相似商机"""
    opportunity: dict
    similarity: float = Field(..., ge=0, le=1)


# ==================== 服务实例 ====================

recommendation_service = RecommendationService()
user_profile_service = UserProfileService()


# ==================== API端点 ====================

@router.get("/daily", response_model=RecommendationsListResponse)
async def get_daily_recommendations(
    limit: int = Query(10, ge=1, le=50, description="推荐数量"),
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取每日个性化推荐

    基于用户画像和行为，混合推荐：
    - 40% 内容推荐（匹配用户偏好）
    - 30% 协同过滤（相似用户喜欢）
    - 30% 热门推荐（最近关注多）

    - **limit**: 返回数量（1-50）
    """
    user_id = current_user["user_id"]

    # 获取推荐
    recommendations = await recommendation_service.get_daily_recommendations(
        db=db,
        user_id=user_id,
        limit=limit
    )

    # 记录推荐行为
    from app.services.user_profile import UserActivityTracker
    await UserActivityTracker.track_activity(
        db=db,
        user_id=user_id,
        activity_type="recommendations_view",
        activity_data={"limit": limit, "count": len(recommendations)}
    )

    return RecommendationsListResponse(
        success=True,
        message=f"为你推荐 {len(recommendations)} 个商机",
        data={
            "recommendations": recommendations,
            "total": len(recommendations)
        }
    )


@router.get("/similar/{opportunity_id}")
async def get_similar_opportunities(
    opportunity_id: int,
    limit: int = Query(5, ge=1, le=20),
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取相似商机

    基于地区、行业、预算找到相似的商机

    - **opportunity_id**: 商机ID
    - **limit**: 返回数量（1-20）
    """
    # 获取相似商机
    similar = await recommendation_service.get_similar_opportunities(
        db=db,
        opportunity_id=opportunity_id,
        limit=limit
    )

    return {
        "success": True,
        "message": f"找到 {len(similar)} 个相似商机",
        "data": {
            "opportunity_id": opportunity_id,
            "similar": similar
        }
    }


@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户画像

    返回用户的偏好标签和行为统计
    """
    user_id = current_user["user_id"]

    profile = await user_profile_service.get_user_profile(db, user_id)

    return UserProfileResponse(
        success=True,
        message="获取用户画像成功",
        data=profile
    )


@router.get("/profile/preferences")
async def get_user_preferences(
    tag_type: str = Query(..., description="标签类型：region/industry/purchaser_type"),
    limit: int = Query(5, ge=1, le=20),
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户某类别的顶级偏好

    - **tag_type**: 标签类型（region/industry/purchaser_type）
    - **limit**: 返回数量
    """
    user_id = current_user["user_id"]

    preferences = await user_profile_service.get_top_preferences(
        db=db,
        user_id=user_id,
        tag_type=tag_type,
        limit=limit
    )

    return {
        "success": True,
        "message": f"获取{tag_type}偏好成功",
        "data": {
            "type": tag_type,
            "preferences": preferences
        }
    }


@router.post("/feedback")
async def submit_feedback(
    opportunity_id: int,
    feedback: int = Query(..., ge=-1, le=1, description="反馈：-1不喜欢/0中立/1喜欢"),
    added_to_pool: bool = False,
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    提交推荐反馈

    用于改进推荐算法

    - **opportunity_id**: 商机ID
    - **feedback**: 反馈分数（-1/0/1）
    - **added_to_pool**: 是否添加到机会池
    """
    user_id = current_user["user_id"]

    # 记录反馈行为
    from app.services.user_profile import UserActivityTracker
    await UserActivityTracker.track_activity(
        db=db,
        user_id=user_id,
        activity_type="feedback",
        activity_data={
            "opportunity_id": opportunity_id,
            "feedback": feedback,
            "added_to_pool": added_to_pool
        }
    )

    # TODO: 更新推荐模型

    return {
        "success": True,
        "message": "反馈已提交，谢谢你的反馈！"
    }
