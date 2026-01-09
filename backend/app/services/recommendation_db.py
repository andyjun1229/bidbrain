"""
智能推荐引擎（数据库版本）
"""

from typing import List, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime, timedelta

from app.models.database import User, Opportunity, UserOpportunity, UserTag


class RecommendationEngine:
    """推荐引擎"""

    def __init__(self):
        self.content_weight = 0.4
        self.collaborative_weight = 0.3
        self.trending_weight = 0.3

    async def recommend(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 10
    ) -> List[Dict]:
        """生成个性化推荐"""
        # 获取用户标签
        user_tags = await self._get_user_tags(db, user_id)

        # 如果没有用户画像，返回热门推荐
        if not user_tags.get("regions") and not user_tags.get("industries"):
            return await self._get_trending_opportunities(db, limit)

        # 基于内容的推荐
        content_scores = await self._content_based_scoring(db, user_tags)

        # 热门推荐
        trending_scores = await self._get_trending_opportunities(db, limit)

        # 合并并排序
        recommendations = []
        seen_ids = set()

        # 添加内容推荐
        for rec in content_scores:
            if rec["opportunity_id"] not in seen_ids:
                recommendations.append(rec)
                seen_ids.add(rec["opportunity_id"])

        # 添加热门推荐
        for rec in trending_scores:
            if rec["opportunity_id"] not in seen_ids:
                recommendations.append(rec)
                seen_ids.add(rec["opportunity_id"])

        # 排序
        recommendations.sort(key=lambda x: x["score"], reverse=True)

        # 限制数量并获取商机详情
        result = []
        for rec in recommendations[:limit]:
            opp = await db.get(Opportunity, rec["opportunity_id"])
            if opp:
                result.append({
                    "opportunity": {
                        "id": opp.id,
                        "title": opp.title,
                        "region": opp.region,
                        "industry": opp.industry,
                        "budget_amount": opp.budget_amount,
                        "purchaser": opp.purchaser,
                        "deadline": opp.deadline.isoformat() if opp.deadline else None
                    },
                    "score": round(rec["score"], 3),
                    "reason": rec["reason"],
                    "recommendation_type": rec["type"]
                })

        return result

    async def _get_user_tags(self, db: AsyncSession, user_id: int) -> Dict:
        """获取用户标签"""
        result = await db.execute(
            select(UserTag).where(UserTag.user_id == user_id)
        )
        tags = result.scalars().all()

        user_tags = {
            "regions": {},
            "industries": {},
            "purchaser_types": {}
        }

        for tag in tags:
            if tag.tag_type == "region":
                user_tags["regions"][tag.tag_value] = tag.weight
            elif tag.tag_type == "industry":
                user_tags["industries"][tag.tag_value] = tag.weight
            elif tag.tag_type == "purchaser_type":
                user_tags["purchaser_types"][tag.tag_value] = tag.weight

        return user_tags

    async def _content_based_scoring(
        self,
        db: AsyncSession,
        user_tags: Dict
    ) -> List[Dict]:
        """基于内容的推荐"""
        scores = []

        # 获取所有商机
        result = await db.execute(select(Opportunity))
        opportunities = result.scalars().all()

        for opp in opportunities:
            score = 0.0
            reasons = []

            # 地区匹配
            if opp.region in user_tags.get("regions", {}):
                score += user_tags["regions"][opp.region] * 0.3
                reasons.append(f"地区偏好({opp.region})")

            # 行业匹配
            if opp.industry in user_tags.get("industries", {}):
                score += user_tags["industries"][opp.industry] * 0.4
                reasons.append(f"行业偏好({opp.industry})")

            # 采购方类型匹配
            if opp.purchaser_type in user_tags.get("purchaser_types", {}):
                score += user_tags["purchaser_types"][opp.purchaser_type] * 0.2
                reasons.append(f"采购方偏好({opp.purchaser_type})")

            if score > 0:
                scores.append({
                    "opportunity_id": opp.id,
                    "score": score,
                    "reason": "、".join(reasons),
                    "type": "content_based"
                })

        return scores

    async def _get_trending_opportunities(
        self,
        db: AsyncSession,
        limit: int = 10
    ) -> List[Dict]:
        """获取热门商机"""
        # 最近7天被添加到机会池最多的商机
        since_date = datetime.utcnow() - timedelta(days=7)

        result = await db.execute(
            select(
                UserOpportunity.opportunity_id,
                func.count(UserOpportunity.id).label("count")
            )
            .where(UserOpportunity.created_at >= since_date)
            .group_by(UserOpportunity.opportunity_id)
            .order_by(func.count(UserOpportunity.id).desc())
            .limit(limit)
        )

        trending = result.all()

        if not trending:
            # 如果没有数据，返回最新的商机
            result = await db.execute(
                select(Opportunity)
                .order_by(Opportunity.created_at.desc())
                .limit(limit)
            )
            opportunities = result.scalars().all()

            return [
                {
                    "opportunity_id": opp.id,
                    "score": 0.5,
                    "reason": "最新发布",
                    "type": "trending"
                }
                for opp in opportunities
            ]

        max_count = max((t[1] for t in trending), default=1)

        return [
            {
                "opportunity_id": opp_id,
                "score": count / max_count,
                "reason": f"本周{count}人关注",
                "type": "trending"
            }
            for opp_id, count in trending
        ]


async def get_recommendations(
    db: AsyncSession,
    user_id: int,
    limit: int = 10
) -> List[Dict]:
    """获取用户推荐"""
    engine = RecommendationEngine()
    return await engine.recommend(db, user_id, limit)


async def get_similar_opportunities(
    db: AsyncSession,
    opportunity_id: int,
    limit: int = 5
) -> List[Dict]:
    """获取相似商机"""
    # 获取目标商机
    target = await db.get(Opportunity, opportunity_id)
    if not target:
        return []

    # 查找相似商机
    result = await db.execute(
        select(Opportunity).where(
            and_(
                Opportunity.id != opportunity_id,
                or_(
                    Opportunity.region == target.region,
                    Opportunity.industry == target.industry,
                    and_(
                        Opportunity.budget_amount >= (target.budget_range_min or 0) * 0.8,
                        Opportunity.budget_amount <= (target.budget_range_max or 0) * 1.2
                    )
                )
            )
        ).limit(limit * 2)
    )
    opportunities = result.scalars().all()

    # 计算相似度
    similar = []
    for opp in opportunities:
        similarity = 0.0

        if opp.region == target.region:
            similarity += 0.3

        if opp.industry == target.industry:
            similarity += 0.4

        # 预算相似度
        if target.budget_amount and opp.budget_amount:
            budget_ratio = min(opp.budget_amount, target.budget_amount) / max(opp.budget_amount, target.budget_amount)
            if budget_ratio > 0.8:
                similarity += 0.3 * budget_ratio

        if similarity > 0.3:
            similar.append({
                "opportunity": {
                    "id": opp.id,
                    "title": opp.title,
                    "region": opp.region,
                    "industry": opp.industry,
                    "budget_amount": opp.budget_amount,
                    "purchaser": opp.purchaser,
                    "deadline": opp.deadline.isoformat() if opp.deadline else None
                },
                "similarity": round(similarity, 2)
            })

    # 排序
    similar.sort(key=lambda x: x["similarity"], reverse=True)

    return similar[:limit]
