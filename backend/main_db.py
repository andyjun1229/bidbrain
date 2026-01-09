"""
BidBrain Phase 2.2 + PostgreSQL - 数据库版主应用
智能商机发现平台 - 用户画像 + 智能推荐 + PostgreSQL持久化

功能：
- JWT用户认证
- 机会池管理
- AI智能搜索（带用户画像记录）
- 智能推荐引擎
- 用户画像系统
- PostgreSQL数据持久化
"""

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import jwt
import hashlib

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from app.core.database import get_db, engine
from app.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
    get_current_user
)
from app.models.database import User, Opportunity, UserOpportunity, UserActivity, UserTag
from app.services.recommendation import get_recommendations, get_similar_opportunities
from app.services.user_profile import track_user_activity, get_user_profile_data

# 创建FastAPI应用
app = FastAPI(
    title="BidBrain Phase 2.2 + PostgreSQL",
    description="智能商机发现平台 - 用户画像 + 智能推荐 + 数据库持久化",
    version="2.2.0-db",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据模型 ====================

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class OpportunityResponse(BaseModel):
    id: int
    title: str
    region: str
    province: str
    city: str
    industry: str
    sector: str
    budget_amount: float
    budget_range_min: float
    budget_range_max: float
    procurement_method: str
    project_type: str
    purchaser: str
    purchaser_type: str
    publish_date: Optional[datetime]
    deadline: Optional[datetime]
    source: str
    source_url: str

    class Config:
        from_attributes = True


class SearchResult(BaseModel):
    opportunity: OpportunityResponse
    score: float
    reason: str
    match_details: Dict[str, Any]


class AIUnderstanding(BaseModel):
    regions: List[str]
    industries: List[str]
    budget_range: Optional[Dict[str, float]]
    purchaser_types: List[str]
    keywords: List[str]
    confidence: float


class SearchResponse(BaseModel):
    total: int
    ai_understanding: AIUnderstanding
    results: List[SearchResult]
    query_time_ms: float
    ai_method: str


# ==================== 用户认证模型 ====================

class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: Optional[str] = None
    company_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


# ==================== 机会池模型 ====================

class AddToPoolRequest(BaseModel):
    opportunity_id: int
    notes: Optional[str] = None
    status: str = Field("new", description="new/evaluating/pursuing/won/lost/on_hold/abandoned")


class UpdatePoolItemRequest(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class BatchAddRequest(BaseModel):
    opportunity_ids: List[int] = Field(..., max_items=50)


# ==================== AI意图理解 ====================

async def understand_intent(query: str) -> AIUnderstanding:
    """AI理解用户搜索意图（增强版）"""
    import re

    query_lower = query.lower()

    regions = []
    industries = []
    purchaser_types = []
    keywords = []
    budget_range = None

    # 地区提取
    region_keywords = {
        "北京": ["北京", "京"],
        "上海": ["上海", "沪"],
        "广东": ["广东", "广州", "深圳", "粤"],
        "江苏": ["江苏", "南京", "苏州", "苏"],
        "浙江": ["浙江", "杭州", "浙"],
        "四川": ["四川", "成都", "川"],
        "华东": ["华东"],
    }

    for region, keywords_list in region_keywords.items():
        if any(kw in query for kw in keywords_list):
            if region in ["华东"]:
                regions.extend(["江苏", "浙江", "上海"])
            else:
                regions.append(region)

    # 行业提取
    industry_keywords = {
        "智慧城市": ["智慧城市", "智慧化"],
        "医疗信息化": ["医疗", "医院", "卫生"],
        "智慧交通": ["交通", "运输"],
        "智慧社区": ["社区"],
        "数据中心": ["数据中心", "机房"],
        "智慧教育": ["教育", "学校", "校园"],
        "数字化办公": ["办公", "oa"],
        "安防监控": ["安防", "监控", "治安"],
    }

    for industry, keywords_list in industry_keywords.items():
        if any(kw in query for kw in keywords_list):
            industries.append(industry)

    # 预算提取
    budget_pattern = r'(\d+)万\s*(?:左右|大概|大约|约|~)?|(\d+)万[~-](\d+)万'
    budget_match = re.search(budget_pattern, query)
    if budget_match:
        if budget_match.group(2):  # 范围
            min_budget = float(budget_match.group(2)) * 10000
            max_budget = float(budget_match.group(3)) * 10000
            budget_range = {"min": min_budget, "max": max_budget}
        else:  # 单值
            value = float(budget_match.group(1)) * 10000
            if "左右" in query or "大概" in query:
                budget_range = {"min": value * 0.7, "max": value * 1.3}
            else:
                budget_range = {"min": value * 0.8, "max": value * 1.2}

    # 采购方类型
    if "政府" in query or "采购" in query:
        purchaser_types.append("政府")

    # 关键词
    if "招标" in query:
        keywords.append("招标")
    if "采购" in query:
        keywords.append("采购")

    # 计算置信度
    confidence = 0.5
    if regions:
        confidence += 0.15
    if industries:
        confidence += 0.2
    if budget_range:
        confidence += 0.15

    return AIUnderstanding(
        regions=regions,
        industries=industries,
        budget_range=budget_range,
        purchaser_types=purchaser_types,
        keywords=keywords,
        confidence=min(confidence, 1.0)
    )


def calculate_match_score(opportunity: Opportunity, intent: AIUnderstanding) -> tuple:
    """计算商机匹配分数"""
    score = 0.0
    match_details = {
        "region_match": False,
        "industry_match": False,
        "budget_match": False,
        "purchaser_match": False,
        "keyword_match": 0
    }

    if intent.regions and opportunity.region in intent.regions:
        score += 0.3
        match_details["region_match"] = True

    if intent.industries:
        for industry in intent.industries:
            if industry in opportunity.industry or industry in opportunity.sector:
                score += 0.4
                match_details["industry_match"] = True
                break

    if intent.budget_range:
        budget_min = intent.budget_range.get("min", 0)
        budget_max = intent.budget_range.get("max", float("inf"))
        if budget_min <= (opportunity.budget_amount or 0) <= budget_max:
            score += 0.2
            match_details["budget_match"] = True

    if intent.purchaser_types and opportunity.purchaser_type in intent.purchaser_types:
        score += 0.05
        match_details["purchaser_match"] = True

    return (min(score, 1.0), match_details)


def generate_explanation(opportunity: Opportunity, intent: AIUnderstanding, match_details: dict) -> str:
    """生成推荐理由"""
    reasons = []

    if match_details.get("region_match"):
        reasons.append(f"地区匹配({opportunity.region})")

    if match_details.get("industry_match"):
        reasons.append(f"行业匹配({opportunity.industry})")

    if match_details.get("budget_match"):
        reasons.append(f"预算匹配({opportunity.budget_amount/10000:.0f}万)")

    if match_details.get("purchaser_match"):
        reasons.append(f"采购方类型({opportunity.purchaser_type})")

    return "、".join(reasons) if reasons else "综合匹配"


# ==================== API端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "BidBrain Phase 2.2 + PostgreSQL",
        "version": "2.2.0-db",
        "features": [
            "用户认证",
            "机会池管理",
            "AI智能搜索",
            "用户画像",
            "智能推荐",
            "PostgreSQL持久化"
        ]
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "version": "2.2.0-db",
        "database": "postgresql"
    }


# ==================== 认证API ====================

@app.post("/api/auth/register")
async def register(user_data: UserRegister, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    # 检查用户名是否存在
    result = await db.execute(
        select(User).where(
            or_(
                User.username == user_data.username,
                User.email == user_data.email
            )
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名或邮箱已被使用")

    # 创建用户
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name or "",
        preferences={}
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # 生成token
    token = create_access_token({
        "sub": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role
    })

    return {
        "success": True,
        "message": "注册成功",
        "data": {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role
            }
        }
    }


@app.post("/api/auth/login")
async def login(login_data: UserLogin, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    result = await db.execute(
        select(User).where(
            or_(
                User.username == login_data.username,
                User.email == login_data.username
            )
        )
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 更新最后登录时间
    user.last_login = datetime.utcnow()
    await db.commit()

    token = create_access_token({
        "sub": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role
    })

    return {
        "success": True,
        "message": "登录成功",
        "data": {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role
            }
        }
    }


@app.get("/api/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return {
        "success": True,
        "message": "获取用户信息成功",
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "role": current_user.role
        }
    }


@app.post("/api/auth/logout")
async def logout():
    """登出"""
    return {
        "success": True,
        "message": "登出成功"
    }


# ==================== 搜索API ====================

@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest, req: Request, db: AsyncSession = Depends(get_db)):
    """智能搜索接口（自动记录用户画像）"""
    import time

    start_time = time.time()

    # AI理解意图
    intent = await understand_intent(request.query)

    # 查询商机
    result = await db.execute(select(Opportunity))
    opportunities = result.scalars().all()

    # 计算匹配分数
    results = []
    for opp in opportunities:
        score, match_details = calculate_match_score(opp, intent)

        if score > 0:
            results.append((opp, score, match_details))

    # 排序
    results.sort(key=lambda x: x[1], reverse=True)

    # 分页
    total = len(results)
    start_idx = (request.page - 1) * request.page_size
    end_idx = start_idx + request.page_size

    search_results = []
    for opp, score, match_details in results[start_idx:end_idx]:
        search_results.append(SearchResult(
            opportunity=OpportunityResponse.model_validate(opp),
            score=round(score, 3),
            reason=generate_explanation(opp, intent, match_details),
            match_details=match_details
        ))

    query_time = (time.time() - start_time) * 1000

    # 记录用户行为（如果已认证）
    try:
        current_user = await get_current_user(req, db)
        if current_user:
            await track_user_activity(
                db=db,
                user_id=current_user.id,
                activity_type="search",
                activity_data={
                    "query": request.query,
                    "ai_understanding": intent.dict(),
                    "results_count": len(search_results)
                }
            )
    except:
        pass

    return SearchResponse(
        total=total,
        ai_understanding=intent,
        results=search_results,
        query_time_ms=round(query_time, 2),
        ai_method="enhanced_rules"
    )


@app.get("/api/opportunities/{opportunity_id}")
async def get_opportunity(opportunity_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个商机详情"""
    result = await db.execute(
        select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    opportunity = result.scalar_one_or_none()

    if not opportunity:
        raise HTTPException(status_code=404, detail="商机不存在")

    return OpportunityResponse.model_validate(opportunity)


# ==================== 机会池API ====================

@app.post("/api/opportunity-pool/add")
async def add_to_pool(
    request_data: AddToPoolRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """添加到机会池"""
    current_user = await get_current_user(req, db)

    # 检查商机是否存在
    result = await db.execute(
        select(Opportunity).where(Opportunity.id == request_data.opportunity_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="商机不存在")

    # 检查是否已添加
    existing = await db.execute(
        select(UserOpportunity).where(
            and_(
                UserOpportunity.user_id == current_user.id,
                UserOpportunity.opportunity_id == request_data.opportunity_id
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="商机已在机会池中")

    # 添加到机会池
    pool_item = UserOpportunity(
        user_id=current_user.id,
        opportunity_id=request_data.opportunity_id,
        status=request_data.status,
        notes=request_data.notes or ""
    )
    db.add(pool_item)

    # 记录用户行为
    await track_user_activity(
        db=db,
        user_id=current_user.id,
        activity_type="add_pool",
        activity_data={
            "opportunity_id": request_data.opportunity_id,
            "status": request_data.status
        }
    )

    await db.commit()

    return {
        "success": True,
        "message": "已添加到机会池",
        "data": {"pool_item_id": pool_item.id}
    }


@app.get("/api/opportunity-pool/")
async def get_opportunity_pool(
    req: Request,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """获取机会池列表"""
    current_user = await get_current_user(req, db)

    # 构建查询
    query = select(UserOpportunity).where(UserOpportunity.user_id == current_user.id)

    if status:
        query = query.where(UserOpportunity.status == status)

    query = query.order_by(UserOpportunity.created_at.desc())

    # 执行查询
    result = await db.execute(query)
    all_items = result.scalars().all()

    # 分页
    total = len(all_items)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = all_items[start_idx:end_idx]

    # 获取商机详情
    items_with_details = []
    for item in paginated_items:
        opp_result = await db.execute(
            select(Opportunity).where(Opportunity.id == item.opportunity_id)
        )
        opportunity = opp_result.scalar_one_or_none()

        if opportunity:
            items_with_details.append({
                "id": item.id,
                "opportunity_id": item.opportunity_id,
                "status": item.status,
                "notes": item.notes,
                "match_score": item.match_score,
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat(),
                "opportunity": {
                    "id": opportunity.id,
                    "title": opportunity.title,
                    "region": opportunity.region,
                    "industry": opportunity.industry,
                    "budget_amount": opportunity.budget_amount,
                    "purchaser": opportunity.purchaser,
                    "deadline": opportunity.deadline.isoformat() if opportunity.deadline else None
                }
            })

    return {
        "success": True,
        "message": "获取机会池成功",
        "data": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": items_with_details
        }
    }


@app.put("/api/opportunity-pool/{pool_item_id}")
async def update_pool_item(
    pool_item_id: int,
    request_data: UpdatePoolItemRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """更新机会池项"""
    current_user = await get_current_user(req, db)

    # 查询机会池项
    result = await db.execute(
        select(UserOpportunity).where(
            and_(
                UserOpportunity.id == pool_item_id,
                UserOpportunity.user_id == current_user.id
            )
        )
    )
    pool_item = result.scalar_one_or_none()

    if not pool_item:
        raise HTTPException(status_code=404, detail="机会池项不存在")

    # 更新
    if request_data.status is not None:
        pool_item.status = request_data.status
    if request_data.notes is not None:
        pool_item.notes = request_data.notes

    await db.commit()

    return {
        "success": True,
        "message": "更新成功"
    }


@app.delete("/api/opportunity-pool/{pool_item_id}")
async def remove_from_pool(pool_item_id: int, req: Request, db: AsyncSession = Depends(get_db)):
    """从机会池移除"""
    current_user = await get_current_user(req, db)

    # 查询机会池项
    result = await db.execute(
        select(UserOpportunity).where(
            and_(
                UserOpportunity.id == pool_item_id,
                UserOpportunity.user_id == current_user.id
            )
        )
    )
    pool_item = result.scalar_one_or_none()

    if not pool_item:
        raise HTTPException(status_code=404, detail="机会池项不存在")

    await db.delete(pool_item)
    await db.commit()

    return {
        "success": True,
        "message": "已从机会池移除"
    }


@app.get("/api/opportunity-pool/stats")
async def get_pool_stats(req: Request, db: AsyncSession = Depends(get_db)):
    """获取机会池统计"""
    current_user = await get_current_user(req, db)

    # 查询所有机会池项
    result = await db.execute(
        select(UserOpportunity).where(UserOpportunity.user_id == current_user.id)
    )
    items = result.scalars().all()

    # 统计
    by_status = {}
    for item in items:
        status = item.status
        by_status[status] = by_status.get(status, 0) + 1

    return {
        "success": True,
        "message": "获取统计成功",
        "data": {
            "total": len(items),
            "by_status": by_status
        }
    }


# ==================== 推荐API ====================

@app.get("/api/recommendations/daily")
async def get_daily_recommendations(
    req: Request,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """获取每日个性化推荐"""
    current_user = await get_current_user(req, db)

    # 获取推荐
    recommendations = await get_recommendations(db, current_user.id, limit)

    # 记录推荐查看行为
    await track_user_activity(
        db=db,
        user_id=current_user.id,
        activity_type="recommendations_view",
        activity_data={"limit": limit, "count": len(recommendations)}
    )

    return {
        "success": True,
        "message": f"为你推荐 {len(recommendations)} 个商机",
        "data": {
            "recommendations": recommendations,
            "total": len(recommendations)
        }
    }


@app.get("/api/recommendations/profile")
async def get_user_profile_api(req: Request, db: AsyncSession = Depends(get_db)):
    """获取用户画像"""
    current_user = await get_current_user(req, db)

    profile = await get_user_profile_data(db, current_user.id)

    return {
        "success": True,
        "message": "获取用户画像成功",
        "data": profile
    }


# ==================== 统计API ====================

@app.get("/api/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    """获取统计数据"""
    # 统计商机
    opp_count = await db.execute(select(Opportunity))
    opportunities = opp_count.scalars().all()

    # 统计用户
    user_count = await db.execute(select(User))
    users = user_count.scalars().all()

    return {
        "total_opportunities": len(opportunities),
        "total_users": len(users),
        "regions": list(set(opp.region for opp in opportunities if opp.region)),
        "industries": list(set(opp.industry for opp in opportunities if opp.industry)),
        "avg_budget": sum(opp.budget_amount or 0 for opp in opportunities) / len(opportunities) if opportunities else 0
    }


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🧠 BidBrain Phase 2.2 + PostgreSQL                     ║
    ║   智能商机发现平台 - 数据库版                            ║
    ║                                                           ║
    ║   ✨ 新功能：                                               ║
    ║   ✓ 用户认证（JWT注册/登录）                              ║
    ║   ✓ 机会池管理（完整CRUD）                                ║
    ║   ✓ AI智能搜索（支持语义理解）                            ║
    ║   ✓ 用户画像（自动记录偏好）                              ║
    ║   ✓ 智能推荐（基于画像个性化推荐）                        ║
    ║   ✓ PostgreSQL数据持久化                                 ║
    ║                                                           ║
    ║   API文档: http://localhost:8000/docs                    ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "main_db:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
