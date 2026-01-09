"""
智能推荐引擎

基于用户画像和行为，智能推荐商机
"""

from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from app.models.database import User, Opportunity, UserOpportunity, UserTag, UserActivity


class RecommendationEngine:
    """推荐引擎"""

    def __init__(self):
        self.content_weight = 0.4  # 内容推荐权重
        self.collaborative_weight = 0.3  # 协同过滤权重
        self.trending_weight = 0.3  # 热门推荐权重

    async def recommend(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 10,
        exclude_seen: bool = True
    ) -> List[Dict]:
        """
        为用户生成个性化推荐

        Args:
            db: 数据库会话
            user_id: 用户ID
            limit: 返回数量
            exclude_seen: 是否排除已查看的商机

        Returns:
            推荐列表 [{"opportunity": ..., "score": ..., "reason": ...}, ...]
        """
        # 获取已查看的商机ID
        seen_opportunity_ids = set()
        if exclude_seen:
            seen_opportunity_ids = await self._get_seen_opportunities(db, user_id)

        # 获取用户画像
        user_profile = await self._get_user_tags(db, user_id)

        # 并行计算三种推荐分数
        content_scores = await self._content_based_scoring(db, user_id, user_profile)
        collaborative_scores = await self._collaborative_scoring(db, user_id, user_profile)
        trending_scores = await self._trending_scoring(db)

        # 合并分数
        recommendations = self._combine_scores(
            content_scores,
            collaborative_scores,
            trending_scores,
            self.content_weight,
            self.collaborative_weight,
            self.trending_weight
        )

        # 排除已查看的
        if exclude_seen:
            recommendations = [r for r in recommendations if r["opportunity_id"] not in seen_opportunity_ids]

        # 排序并限制数量
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        recommendations = recommendations[:limit]

        # 添加商机详情
        result = []
        for rec in recommendations:
            opportunity = await db.get(Opportunity, rec["opportunity_id"])
            if opportunity:
                result.append({
                    "opportunity": {
                        "id": opportunity.id,
                        "title": opportunity.title,
                        "region": opportunity.region,
                        "industry": opportunity.industry,
                        "budget": opportunity.budget_amount,
                        "purchaser": opportunity.purchaser,
                        "deadline": opportunity.deadline
                    },
                    "score": round(rec["score"], 3),
                    "reason": rec["reason"],
                    "recommendation_type": rec["type"]
                })

        return result

    async def _get_seen_opportunities(self, db: AsyncSession, user_id: int) -> set:
        """获取用户已查看的商机ID"""
        # 从用户商机池获取
        pool_result = await db.execute(
            select(UserOpportunity.opportunity_id)
            .where(UserOpportunity.user_id == user_id)
        )
        pool_ids = set(pool_result.scalars().all())

        # 从最近查看获取
        activity_result = await db.execute(
            select(UserActivity)
            .where(
                UserActivity.user_id == user_id,
                UserActivity.activity_type == "view"
            )
        )
        activities = activity_result.scalars().all()

        for activity in activities:
            if activity.activity_data and "opportunity_id" in activity.activity_data:
                pool_ids.add(activity.activity_data["opportunity_id"])

        return pool_ids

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
        user_id: int,
        user_tags: Dict
    ) -> List[Dict]:
        """
        基于内容的推荐

        匹配用户画像和商机特征
        """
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

    async def _collaborative_scoring(
        self,
        db: AsyncSession,
        user_id: int,
        user_tags: Dict
    ) -> List[Dict]:
        """
        协同过滤推荐

        找到相似用户，推荐他们喜欢的商机
        """
        scores = []

        # 找到与当前用户相似的商机偏好
        similar_users_result = await db.execute(
            select(UserTag)
            .where(UserTag.user_id != user_id)
            .limit(50)  # 限制样本数量
        )
        similar_tags = similar_users_result.scalars().all()

        # 统计相似用户添加的商机
        from collections import Counter

        # 获取相似用户添加到机会池的商机
        similar_user_pools = await db.execute(
            select(UserOpportunity)
            .where(
                UserOpportunity.user_id.in_(
                    select(UserOpportunity.user_id)
                    .where(UserOpportunity.status.in_(["evaluating", "pursuing", "won"]))
                )
            )
        )
        pools = similar_user_pools.scalars().all()

        # 统计商机出现次数
        opp_counter = Counter(pool.opportunity_id for pool in pools)

        # 转换为分数
        for opp_id, count in opp_counter.most_common(20):
            scores.append({
                "opportunity_id": opp_id,
                "score": min(count / 10, 1.0),  # 归一化
                "reason": f"{count}个相似用户关注",
                "type": "collaborative"
            })

        return scores

    async def _trending_scoring(self, db: AsyncSession) -> List[Dict]:
        """
        热门推荐

        推荐最近被添加到机会池最多的商机
        """
        from sqlalchemy import func

        # 最近7天
        since_date = datetime.utcnow() - timedelta(days=7)

        result = await db.execute(
            select(
                UserOpportunity.opportunity_id,
                func.count(UserOpportunity.id).label("count")
            )
            .where(UserOpportunity.created_at >= since_date)
            .group_by(UserOpportunity.opportunity_id)
            .order_by(func.count(UserOpportunity.id).desc())
            .limit(20)
        )

        trending = result.all()

        scores = []
        max_count = max((t[1] for t in trending), default=1)

        for opp_id, count in trending:
            scores.append({
                "opportunity_id": opp_id,
                "score": count / max_count,  # 归一化
                "reason": f"本周{count}人关注",
                "type": "trending"
            })

        return scores

    def _combine_scores(
        self,
        content_scores: List[Dict],
        collaborative_scores: List[Dict],
        trending_scores: List[Dict],
        content_weight: float,
        collaborative_weight: float,
        trending_weight: float
    ) -> List[Dict]:
        """
        合并多种推荐分数

        Args:
            content_scores: 基于内容的分数
            collaborative_scores: 协同过滤分数
            trending_scores: 热门分数
            content_weight: 内容权重
            collaborative_weight: 协同权重
            trending_weight: 热门权重

        Returns:
            合并后的分数列表
        """
        # 创建商机ID到分数的映射
        combined = {}

        def add_score(scores, weight):
            for item in scores:
                opp_id = item["opportunity_id"]
                if opp_id not in combined:
                    combined[opp_id] = {
                        "opportunity_id": opp_id,
                        "score": 0,
                        "reasons": [],
                        "types": []
                    }

                combined[opp_id]["score"] += item["score"] * weight
                combined[opp_id]["reasons"].append(item["reason"])
                combined[opp_id]["types"].append(item["type"])

        # 合并各类分数
        add_score(content_scores, content_weight)
        add_score(collaborative_scores, collaborative_weight)
        add_score(trending_scores, trending_weight)

        # 转换为列表
        result = []
        for opp_id, data in combined.items():
            result.append({
                "opportunity_id": opp_id,
                "score": min(data["score"], 1.0),  # 确保不超过1
                "reason": "、".join(data["reasons"][:3]),  # 最多显示3个理由
                "type": data["types"][0] if data["types"] else "mixed"
            })

        return result


class RecommendationService:
    """推荐服务"""

    def __init__(self):
        self.engine = RecommendationEngine()

    async def get_daily_recommendations(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 10
    ) -> List[Dict]:
        """
        获取每日推荐

        Args:
            db: 数据库会话
            user_id: 用户ID
            limit: 推荐数量

        Returns:
            推荐列表
        """
        # 生成推荐
        recommendations = await self.engine.recommend(db, user_id, limit)

        # 记录推荐到数据库
        # for rec in recommendations:
        #     # TODO: 保存到Recommendation表

        return recommendations

    async def get_similar_opportunities(
        self,
        db: AsyncSession,
        opportunity_id: int,
        limit: int = 5
    ) -> List[Dict]:
        """
        获取相似商机

        Args:
            db: 数据库会话
            opportunity_id: 商机ID
            limit: 返回数量

        Returns:
            相似商机列表
        """
        # 获取目标商机
        opportunity = await db.get(Opportunity, opportunity_id)
        if not opportunity:
            return []

        # 查找相似商机
        # 基于地区、行业、预算范围
        result = await db.execute(
            select(Opportunity).where(
                and_(
                    Opportunity.id != opportunity_id,
                    or_(
                        Opportunity.region == opportunity.region,
                        Opportunity.industry == opportunity.industry,
                        and_(
                            Opportunity.budget_amount >= opportunity.budget_range_min * 0.8,
                            Opportunity.budget_amount <= opportunity.budget_range_max * 1.2
                        )
                    )
                )
            ).limit(limit * 2)  # 多取一些，然后排序
        )
        opportunities = result.scalars().all()

        # 计算相似度
        similar = []
        for opp in opportunities:
            similarity = 0.0

            if opp.region == opportunity.region:
                similarity += 0.3
            if opp.industry == opportunity.industry:
                similarity += 0.4

            # 预算相似度
            if opportunity.budget_amount > 0 and opp.budget_amount > 0:
                budget_ratio = min(opp.budget_amount, opportunity.budget_amount) / max(opp.budget_amount, opportunity.budget_amount)
                if budget_ratio > 0.8:
                    similarity += 0.3 * budget_ratio

            if similarity > 0.3:
                similar.append({
                    "opportunity": opp,
                    "similarity": round(similarity, 2)
                })

        # 排序
        similar.sort(key=lambda x: x["similarity"], reverse=True)

        return similar[:limit]
