"""
用户画像和行为追踪服务（数据库版本）
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy import func as sql_func

from app.models.database import User, UserActivity, UserTag, Opportunity


class UserActivityTracker:
    """用户行为追踪器"""

    @staticmethod
    async def track_activity(
        db: AsyncSession,
        user_id: int,
        activity_type: str,
        activity_data: Dict[str, Any],
        ip_address: str = None,
        user_agent: str = None
    ):
        """记录用户行为"""
        activity = UserActivity(
            user_id=user_id,
            activity_type=activity_type,
            activity_data=activity_data,
            ip_address=ip_address,
            user_agent=user_agent
        )

        db.add(activity)

        # 异步更新用户画像
        await UserProfileUpdater.update_from_activity(
            db, user_id, activity_type, activity_data
        )


class UserProfileUpdater:
    """用户画像更新器"""

    @staticmethod
    async def update_from_activity(
        db: AsyncSession,
        user_id: int,
        activity_type: str,
        activity_data: Dict[str, Any]
    ):
        """根据用户行为更新画像"""
        if activity_type == "search":
            await UserProfileUpdater._update_from_search(db, user_id, activity_data)
        elif activity_type == "add_pool":
            await UserProfileUpdater._update_from_add_pool(db, user_id, activity_data)
        elif activity_type == "view":
            await UserProfileUpdater._update_from_view(db, user_id, activity_data)

    @staticmethod
    async def _update_from_search(db: AsyncSession, user_id: int, activity_data: Dict):
        """从搜索行为更新画像"""
        ai_understanding = activity_data.get("ai_understanding", {})

        # 提取地区偏好
        for region in ai_understanding.get("regions", []):
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "region", region, weight=0.5
            )

        # 提取行业偏好
        for industry in ai_understanding.get("industries", []):
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "industry", industry, weight=0.6
            )

        # 提取采购方类型偏好
        for pt in ai_understanding.get("purchaser_types", []):
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "purchaser_type", pt, weight=0.3
            )

    @staticmethod
    async def _update_from_add_pool(db: AsyncSession, user_id: int, activity_data: Dict):
        """从添加到机会池行为更新画像"""
        opportunity_id = activity_data.get("opportunity_id")

        # 查询商机详情
        result = await db.execute(
            select(Opportunity).where(Opportunity.id == opportunity_id)
        )
        opportunity = result.scalar_one_or_none()

        if not opportunity:
            return

        # 增加相关标签权重
        if opportunity.region:
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "region", opportunity.region, weight=0.8
            )

        if opportunity.industry:
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "industry", opportunity.industry, weight=0.9
            )

        if opportunity.purchaser_type:
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "purchaser_type", opportunity.purchaser_type, weight=0.7
            )

    @staticmethod
    async def _update_from_view(db: AsyncSession, user_id: int, activity_data: Dict):
        """从查看行为更新画像"""
        opportunity_id = activity_data.get("opportunity_id")

        # 查询商机详情
        result = await db.execute(
            select(Opportunity).where(Opportunity.id == opportunity_id)
        )
        opportunity = result.scalar_one_or_none()

        if not opportunity:
            return

        # 查看行为权重略低于添加
        if opportunity.region:
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "region", opportunity.region, weight=0.3
            )

        if opportunity.industry:
            await UserProfileUpdater._add_or_update_tag(
                db, user_id, "industry", opportunity.industry, weight=0.4
            )

    @staticmethod
    async def _add_or_update_tag(
        db: AsyncSession,
        user_id: int,
        tag_type: str,
        tag_value: str,
        weight: float = 1.0
    ):
        """添加或更新用户标签"""
        # 查找现有标签
        result = await db.execute(
            select(UserTag).where(
                and_(
                    UserTag.user_id == user_id,
                    UserTag.tag_type == tag_type,
                    UserTag.tag_value == tag_value
                )
            )
        )
        tag = result.scalar_one_or_none()

        if tag:
            # 更新现有标签
            tag.weight = max(tag.weight, weight)
            tag.count += 1
            tag.last_seen = datetime.utcnow()
        else:
            # 创建新标签
            tag = UserTag(
                user_id=user_id,
                tag_type=tag_type,
                tag_value=tag_value,
                weight=weight,
                count=1
            )
            db.add(tag)

        await db.commit()


class UserProfileService:
    """用户画像服务"""

    @staticmethod
    async def get_user_profile(db: AsyncSession, user_id: int) -> Dict[str, Any]:
        """获取用户画像"""
        # 获取用户
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return {}

        # 获取用户标签
        tags_result = await db.execute(
            select(UserTag).where(UserTag.user_id == user_id)
        )
        tags = tags_result.scalars().all()

        # 组织标签
        profile = {
            "user_id": user_id,
            "username": user.username,
            "email": user.email,
            "preferences": user.preferences or {},
            "tags": {
                "regions": [],
                "industries": [],
                "purchaser_types": []
            },
            "stats": {
                "total_tags": len(tags)
            }
        }

        # 按类型组织标签
        for tag in tags:
            tag_data = {
                "value": tag.tag_value,
                "weight": tag.weight,
                "count": tag.count
            }

            if tag.tag_type == "region":
                profile["tags"]["regions"].append(tag_data)
            elif tag.tag_type == "industry":
                profile["tags"]["industries"].append(tag_data)
            elif tag.tag_type == "purchaser_type":
                profile["tags"]["purchaser_types"].append(tag_data)

        # 排序
        profile["tags"]["regions"].sort(key=lambda x: x["weight"], reverse=True)
        profile["tags"]["industries"].sort(key=lambda x: x["weight"], reverse=True)
        profile["tags"]["purchaser_types"].sort(key=lambda x: x["weight"], reverse=True)

        # 获取最近活动
        activity_result = await db.execute(
            select(UserActivity)
            .where(UserActivity.user_id == user_id)
            .order_by(UserActivity.created_at.desc())
            .limit(1)
        )
        last_activity = activity_result.scalar_one_or_none()
        if last_activity:
            profile["stats"]["last_activity"] = last_activity.created_at.isoformat()

        return profile

    @staticmethod
    async def get_top_preferences(
        db: AsyncSession,
        user_id: int,
        tag_type: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取用户某类别的顶级偏好"""
        result = await db.execute(
            select(UserTag)
            .where(
                and_(
                    UserTag.user_id == user_id,
                    UserTag.tag_type == tag_type
                )
            )
            .order_by(UserTag.weight.desc(), UserTag.count.desc())
            .limit(limit)
        )
        tags = result.scalars().all()

        return [
            {
                "value": tag.tag_value,
                "weight": tag.weight,
                "count": tag.count
            }
            for tag in tags
        ]


# 便捷函数
async def track_user_activity(
    db: AsyncSession,
    user_id: int,
    activity_type: str,
    activity_data: Dict[str, Any],
    ip_address: str = None,
    user_agent: str = None
):
    """记录用户行为"""
    await UserActivityTracker.track_activity(
        db, user_id, activity_type, activity_data, ip_address, user_agent
    )


async def get_user_profile_data(db: AsyncSession, user_id: int) -> Dict[str, Any]:
    """获取用户画像数据"""
    return await UserProfileService.get_user_profile(db, user_id)
