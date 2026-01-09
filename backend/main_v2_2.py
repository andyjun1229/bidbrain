"""
BidBrain Phase 2.2 - 完整版主应用
智能商机发现平台 - 用户画像 + 智能推荐

功能：
- JWT用户认证
- 机会池管理
- AI智能搜索（带用户画像记录）
- 智能推荐引擎
- 用户画像系统
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json
import re
import time
import hashlib
import jwt

# 创建FastAPI应用
app = FastAPI(
    title="BidBrain Phase 2.2",
    description="智能商机发现平台 - 用户画像 + 智能推荐",
    version="2.2.0",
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

# ==================== 配置 ====================

SECRET_KEY = "bidbrain-secret-key-change-in-production"
ALGORITHM = "HS256"

# ==================== 数据模型 ====================

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class Opportunity(BaseModel):
    id: int
    title: str
    region: str
    province: str
    city: str
    industry: str
    sector: str
    budget: float
    budget_range_min: float
    budget_range_max: float
    procurement_method: str
    project_type: str
    purchaser: str
    purchaser_type: str
    publish_date: str
    deadline: str
    source: str
    source_url: str


class SearchResult(BaseModel):
    opportunity: Opportunity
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


# ==================== 测试数据 ====================

OPPORTUNITIES = [
    {
        "id": 1,
        "title": "北京市智慧城市建设项目（二期）",
        "region": "北京",
        "province": "北京",
        "city": "北京",
        "industry": "智慧城市",
        "sector": "政府信息化",
        "budget": 5000000,
        "budget_range_min": 4000000,
        "budget_range_max": 6000000,
        "procurement_method": "公开招标",
        "project_type": "服务类",
        "purchaser": "北京市人民政府",
        "purchaser_type": "政府",
        "publish_date": "2026-01-05",
        "deadline": "2026-02-01",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260105_01.htm"
    },
    {
        "id": 2,
        "title": "上海医疗信息化升级项目",
        "region": "上海",
        "province": "上海",
        "city": "上海",
        "industry": "医疗信息化",
        "sector": "医疗卫生",
        "budget": 2800000,
        "budget_range_min": 2000000,
        "budget_range_max": 3500000,
        "procurement_method": "公开招标",
        "project_type": "服务类",
        "purchaser": "上海市某公立医院",
        "purchaser_type": "事业单位",
        "publish_date": "2026-01-06",
        "deadline": "2026-01-25",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260106_02.htm"
    },
    {
        "id": 3,
        "title": "广东省智慧交通系统采购项目",
        "region": "广东",
        "province": "广东",
        "city": "广州",
        "industry": "智慧交通",
        "sector": "交通信息化",
        "budget": 3500000,
        "budget_range_min": 3000000,
        "budget_range_max": 4000000,
        "procurement_method": "公开招标",
        "project_type": "工程类",
        "purchaser": "广东省交通运输厅",
        "purchaser_type": "政府",
        "publish_date": "2026-01-07",
        "deadline": "2026-02-05",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260107_03.htm"
    },
    {
        "id": 4,
        "title": "江苏省智慧医疗平台建设",
        "region": "江苏",
        "province": "江苏",
        "city": "南京",
        "industry": "医疗信息化",
        "sector": "医疗卫生",
        "budget": 3500000,
        "budget_range_min": 3000000,
        "budget_range_max": 4000000,
        "procurement_method": "邀请招标",
        "project_type": "服务类",
        "purchaser": "江苏省卫生健康委员会",
        "purchaser_type": "政府",
        "publish_date": "2026-01-08",
        "deadline": "2026-02-08",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260108_04.htm"
    },
    {
        "id": 5,
        "title": "浙江省医院管理系统采购",
        "region": "浙江",
        "province": "浙江",
        "city": "杭州",
        "industry": "医疗信息化",
        "sector": "医疗卫生",
        "budget": 1800000,
        "budget_range_min": 1500000,
        "budget_range_max": 2000000,
        "procurement_method": "公开招标",
        "project_type": "货物类",
        "purchaser": "杭州市某人民医院",
        "purchaser_type": "事业单位",
        "publish_date": "2026-01-09",
        "deadline": "2026-01-29",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260109_05.htm"
    },
    {
        "id": 6,
        "title": "深圳市智慧社区建设项目",
        "region": "广东",
        "province": "广东",
        "city": "深圳",
        "industry": "智慧社区",
        "sector": "政府信息化",
        "budget": 1800000,
        "budget_range_min": 1500000,
        "budget_range_max": 2000000,
        "procurement_method": "公开招标",
        "project_type": "服务类",
        "purchaser": "深圳市福田区政府",
        "purchaser_type": "政府",
        "publish_date": "2026-01-10",
        "deadline": "2026-01-30",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260110_06.htm"
    },
    {
        "id": 7,
        "title": "成都市数据中心建设项目",
        "region": "四川",
        "province": "四川",
        "city": "成都",
        "industry": "数据中心",
        "sector": "IT基础设施",
        "budget": 6000000,
        "budget_range_min": 5500000,
        "budget_range_max": 6500000,
        "procurement_method": "竞争性谈判",
        "project_type": "工程类",
        "purchaser": "成都市政府办公厅",
        "purchaser_type": "政府",
        "publish_date": "2026-01-11",
        "deadline": "2026-02-10",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260111_07.htm"
    },
    {
        "id": 8,
        "title": "南京市智慧教育云平台",
        "region": "江苏",
        "province": "江苏",
        "city": "南京",
        "industry": "智慧教育",
        "sector": "教育信息化",
        "budget": 3200000,
        "budget_range_min": 2800000,
        "budget_range_max": 3500000,
        "procurement_method": "公开招标",
        "project_type": "服务类",
        "purchaser": "南京市教育局",
        "purchaser_type": "政府",
        "publish_date": "2026-01-12",
        "deadline": "2026-02-12",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260112_08.htm"
    },
    {
        "id": 9,
        "title": "广州市数字化办公平台",
        "region": "广东",
        "province": "广东",
        "city": "广州",
        "industry": "数字化办公",
        "sector": "政府信息化",
        "budget": 1500000,
        "budget_range_min": 1200000,
        "budget_range_max": 1800000,
        "procurement_method": "单一来源",
        "project_type": "服务类",
        "purchaser": "广州市政务服务中心",
        "purchaser_type": "政府",
        "publish_date": "2026-01-13",
        "deadline": "2026-02-13",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260113_09.htm"
    },
    {
        "id": 10,
        "title": "江苏省安防监控系统采购",
        "region": "江苏",
        "province": "江苏",
        "city": "苏州",
        "industry": "安防监控",
        "sector": "公共安全",
        "budget": 2000000,
        "budget_range_min": 1800000,
        "budget_range_max": 2200000,
        "procurement_method": "公开招标",
        "project_type": "货物类",
        "purchaser": "苏州市公安局",
        "purchaser_type": "政府",
        "publish_date": "2026-01-14",
        "deadline": "2026-01-24",
        "source": "中国政府采购网",
        "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260114_10.htm"
    },
]


# ==================== 内存数据存储 ====================

# 用户存储
_users_db = {}
_user_id_counter = 1

# 机会池存储
_opportunity_pools = {}
_pool_id_counter = 1

# 用户画像存储
_user_profiles = {}
_user_activities = []


# ==================== 辅助函数 ====================

def create_user_id():
    global _user_id_counter
    user_id = _user_id_counter
    _user_id_counter += 1
    return user_id


def create_pool_id():
    global _pool_id_counter
    pool_id = _pool_id_counter
    _pool_id_counter += 1
    return pool_id


# ==================== JWT工具函数 ====================

def create_access_token(data: dict):
    """创建JWT token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str):
    """解码JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None


def get_password_hash(password: str):
    """生成密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str):
    """验证密码"""
    return get_password_hash(plain_password) == hashed_password


def get_current_user(request: Request):
    """从请求中获取当前用户"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ")[1]
    payload = decode_token(token)
    if not payload:
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    for user in _users_db.values():
        if user["id"] == user_id:
            return user

    return None


# ==================== 用户画像系统 ====================

def track_user_activity(user_id: int, activity_type: str, activity_data: dict):
    """
    记录用户行为并更新画像

    Args:
        user_id: 用户ID
        activity_type: 行为类型 (search/add_pool/view/feedback)
        activity_data: 行为数据
    """
    # 记录活动
    activity = {
        "user_id": user_id,
        "activity_type": activity_type,
        "activity_data": activity_data,
        "created_at": datetime.utcnow().isoformat()
    }
    _user_activities.append(activity)

    # 更新用户画像
    if user_id not in _user_profiles:
        _user_profiles[user_id] = {
            "regions": {},
            "industries": {},
            "purchaser_types": {},
            "budget_range": None,
            "stats": {
                "total_searches": 0,
                "total_adds": 0,
                "total_views": 0
            }
        }

    profile = _user_profiles[user_id]

    if activity_type == "search":
        profile["stats"]["total_searches"] += 1
        ai_understanding = activity_data.get("ai_understanding", {})

        # 提取地区偏好
        for region in ai_understanding.get("regions", []):
            if region not in profile["regions"]:
                profile["regions"][region] = {"weight": 0.5, "count": 0}
            profile["regions"][region]["weight"] = max(profile["regions"][region]["weight"], 0.5)
            profile["regions"][region]["count"] += 1

        # 提取行业偏好
        for industry in ai_understanding.get("industries", []):
            if industry not in profile["industries"]:
                profile["industries"][industry] = {"weight": 0.6, "count": 0}
            profile["industries"][industry]["weight"] = max(profile["industries"][industry]["weight"], 0.6)
            profile["industries"][industry]["count"] += 1

        # 提取采购方偏好
        for pt in ai_understanding.get("purchaser_types", []):
            if pt not in profile["purchaser_types"]:
                profile["purchaser_types"][pt] = {"weight": 0.3, "count": 0}
            profile["purchaser_types"][pt]["weight"] = max(profile["purchaser_types"][pt]["weight"], 0.3)
            profile["purchaser_types"][pt]["count"] += 1

        # 预算偏好
        budget_range = ai_understanding.get("budget_range")
        if budget_range:
            profile["budget_range"] = budget_range

    elif activity_type == "add_pool":
        profile["stats"]["total_adds"] += 1
        opportunity_id = activity_data.get("opportunity_id")

        for opp in OPPORTUNITIES:
            if opp["id"] == opportunity_id:
                if opp["region"]:
                    if opp["region"] not in profile["regions"]:
                        profile["regions"][opp["region"]] = {"weight": 0, "count": 0}
                    profile["regions"][opp["region"]]["weight"] = max(profile["regions"][opp["region"]]["weight"], 0.8)
                    profile["regions"][opp["region"]]["count"] += 1

                if opp["industry"]:
                    if opp["industry"] not in profile["industries"]:
                        profile["industries"][opp["industry"]] = {"weight": 0, "count": 0}
                    profile["industries"][opp["industry"]]["weight"] = max(profile["industries"][opp["industry"]]["weight"], 0.9)
                    profile["industries"][opp["industry"]]["count"] += 1

                if opp["purchaser_type"]:
                    if opp["purchaser_type"] not in profile["purchaser_types"]:
                        profile["purchaser_types"][opp["purchaser_type"]] = {"weight": 0, "count": 0}
                    profile["purchaser_types"][opp["purchaser_type"]]["weight"] = max(profile["purchaser_types"][opp["purchaser_type"]]["weight"], 0.7)
                    profile["purchaser_types"][opp["purchaser_type"]]["count"] += 1
                break


# ==================== AI意图理解 ====================

async def understand_intent(query: str) -> AIUnderstanding:
    """
    AI理解用户搜索意图（增强版）

    支持语义理解：华东、左右、等模糊词汇
    """
    query_lower = query.lower()

    regions = []
    industries = []
    purchaser_types = []
    keywords = []
    budget_range = None

    # 地区提取（支持"华东"等语义）
    region_keywords = {
        "北京": ["北京", "京"],
        "上海": ["上海", "沪"],
        "广东": ["广东", "广州", "深圳", "粤"],
        "江苏": ["江苏", "南京", "苏州", "苏"],
        "浙江": ["浙江", "杭州", "浙"],
        "四川": ["四川", "成都", "川"],
        "华东": ["华东"],
        "华东地区": ["华东"],
        "华东区域": ["华东"],
    }

    for region, keywords_list in region_keywords.items():
        if any(kw in query for kw in keywords_list):
            if region in ["华东", "华东地区", "华东区域"]:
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

    # 预算提取（支持"左右"、"大概"等语义）
    budget_pattern = r'(\d+)万\s*(?:左右|大概|大约|约|~)?|(\d+)万[~-](\d+)万'
    budget_match = re.search(budget_pattern, query)
    if budget_match:
        if budget_match.group(2):  # 范围: 100-200万
            min_budget = float(budget_match.group(2)) * 10000
            max_budget = float(budget_match.group(3)) * 10000
            budget_range = {"min": min_budget, "max": max_budget}
        else:  # 单值: 100万左右
            value = float(budget_match.group(1)) * 10000
            if "左右" in query or "大概" in query or "大约" in query:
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


def calculate_match_score(opportunity: dict, intent: AIUnderstanding) -> tuple:
    """计算商机匹配分数"""
    score = 0.0
    match_details = {
        "region_match": False,
        "industry_match": False,
        "budget_match": False,
        "purchaser_match": False,
        "keyword_match": 0
    }

    # 地区匹配 (30%)
    if intent.regions and opportunity["region"] in intent.regions:
        score += 0.3
        match_details["region_match"] = True

    # 行业匹配 (40%)
    if intent.industries:
        for industry in intent.industries:
            if industry in opportunity["industry"] or industry in opportunity["sector"]:
                score += 0.4
                match_details["industry_match"] = True
                break

    # 预算匹配 (20%)
    if intent.budget_range:
        budget_min = intent.budget_range.get("min", 0)
        budget_max = intent.budget_range.get("max", float("inf"))
        if budget_min <= opportunity["budget"] <= budget_max:
            score += 0.2
            match_details["budget_match"] = True

    # 采购方类型匹配 (5%)
    if intent.purchaser_types and opportunity["purchaser_type"] in intent.purchaser_types:
        score += 0.05
        match_details["purchaser_match"] = True

    # 关键词匹配 (5%)
    keyword_score = 0
    for keyword in intent.keywords:
        if keyword in opportunity["title"] or keyword in opportunity["procurement_method"]:
            keyword_score += 0.05
    score += min(keyword_score, 0.05)
    match_details["keyword_match"] = int(keyword_score / 0.05)

    return (min(score, 1.0), match_details)


def generate_explanation(opportunity: dict, intent: AIUnderstanding, match_details: dict) -> str:
    """生成推荐理由"""
    reasons = []

    if match_details.get("region_match"):
        reasons.append(f"地区匹配({opportunity['region']})")

    if match_details.get("industry_match"):
        reasons.append(f"行业匹配({opportunity['industry']})")

    if match_details.get("budget_match"):
        reasons.append(f"预算匹配({opportunity['budget']/10000:.0f}万)")

    if match_details.get("purchaser_match"):
        reasons.append(f"采购方类型({opportunity['purchaser_type']})")

    return "、".join(reasons) if reasons else "综合匹配"


# ==================== 智能推荐引擎 ====================

def get_personalized_recommendations(user_id: int, limit: int = 10) -> List[dict]:
    """
    获取个性化推荐

    混合推荐：
    - 40% 基于内容（匹配用户画像）
    - 30% 协同过滤（热门商机）
    - 30% 新发现（最近发布）
    """
    if user_id not in _user_profiles:
        return [
            {
                "opportunity": {
                    "id": opp["id"],
                    "title": opp["title"],
                    "region": opp["region"],
                    "industry": opp["industry"],
                    "budget": opp["budget"],
                    "purchaser": opp["purchaser"],
                    "deadline": opp["deadline"]
                },
                "score": 0.5,
                "reason": "热门推荐",
                "recommendation_type": "trending"
            }
            for opp in OPPORTUNITIES[:limit]
        ]

    profile = _user_profiles[user_id]

    # 基于内容的推荐
    content_scores = []
    for opp in OPPORTUNITIES:
        score = 0.0
        reasons = []

        if opp["region"] in profile["regions"]:
            weight = profile["regions"][opp["region"]]["weight"]
            score += weight * 0.3
            reasons.append(f"地区偏好({opp['region']})")

        if opp["industry"] in profile["industries"]:
            weight = profile["industries"][opp["industry"]]["weight"]
            score += weight * 0.4
            reasons.append(f"行业偏好({opp['industry']})")

        if opp["purchaser_type"] in profile["purchaser_types"]:
            weight = profile["purchaser_types"][opp["purchaser_type"]]["weight"]
            score += weight * 0.2
            reasons.append(f"采购方偏好({opp['purchaser_type']})")

        if score > 0:
            content_scores.append({
                "opportunity": opp,
                "score": score,
                "reason": "、".join(reasons),
                "type": "content_based"
            })

    # 协同过滤（简化版：热门商机）
    trending = []
    for opp in OPPORTUNITIES[:5]:
        trending.append({
            "opportunity": opp,
            "score": 0.5,
            "reason": "热门关注",
            "type": "trending"
        })

    # 合并并排序
    recommendations = content_scores + trending
    recommendations.sort(key=lambda x: x["score"], reverse=True)

    # 格式化结果
    result = []
    for rec in recommendations[:limit]:
        opp = rec["opportunity"]
        result.append({
            "opportunity": {
                "id": opp["id"],
                "title": opp["title"],
                "region": opp["region"],
                "industry": opp["industry"],
                "budget": opp["budget"],
                "purchaser": opp["purchaser"],
                "deadline": opp["deadline"]
            },
            "score": round(rec["score"], 3),
            "reason": rec["reason"],
            "recommendation_type": rec["type"]
        })

    return result


def get_similar_opportunities(opportunity_id: int, limit: int = 5) -> List[dict]:
    """获取相似商机"""
    target = None
    for opp in OPPORTUNITIES:
        if opp["id"] == opportunity_id:
            target = opp
            break

    if not target:
        return []

    similar = []
    for opp in OPPORTUNITIES:
        if opp["id"] == opportunity_id:
            continue

        similarity = 0.0

        if opp["region"] == target["region"]:
            similarity += 0.3

        if opp["industry"] == target["industry"]:
            similarity += 0.4

        if target["budget"] > 0 and opp["budget"] > 0:
            budget_ratio = min(opp["budget"], target["budget"]) / max(opp["budget"], target["budget"])
            if budget_ratio > 0.8:
                similarity += 0.3 * budget_ratio

        if similarity > 0.3:
            similar.append({
                "opportunity": opp,
                "similarity": round(similarity, 2)
            })

    similar.sort(key=lambda x: x["similarity"], reverse=True)
    return similar[:limit]


# ==================== API端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "BidBrain Phase 2.2",
        "version": "2.2.0",
        "features": [
            "用户认证",
            "机会池管理",
            "AI智能搜索",
            "用户画像",
            "智能推荐"
        ]
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "version": "2.2.0",
        "tracked_users": len(_user_profiles),
        "total_opportunities": len(OPPORTUNITIES)
    }


# ==================== 认证API ====================

@app.post("/api/auth/register")
async def register(user_data: UserRegister):
    """用户注册"""
    for user in _users_db.values():
        if user["username"] == user_data.username:
            raise HTTPException(status_code=400, detail="用户名已被使用")
        if user["email"] == user_data.email:
            raise HTTPException(status_code=400, detail="邮箱已被注册")

    user_id = create_user_id()
    user = {
        "id": user_id,
        "email": user_data.email,
        "username": user_data.username,
        "hashed_password": get_password_hash(user_data.password),
        "full_name": user_data.full_name or "",
        "company_name": user_data.company_name or "",
        "role": "member",
        "is_active": True,
        "is_verified": False,
        "created_at": datetime.utcnow().isoformat()
    }

    _users_db[user_id] = user

    token = create_access_token({
        "sub": user_id,
        "username": user_data.username,
        "email": user_data.email,
        "role": "member"
    })

    return {
        "success": True,
        "message": "注册成功",
        "data": {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"],
                "full_name": user["full_name"],
                "company_name": user["company_name"],
                "role": user["role"]
            }
        }
    }


@app.post("/api/auth/login")
async def login(login_data: UserLogin):
    """用户登录"""
    user = None
    for u in _users_db.values():
        if u["username"] == login_data.username or u["email"] == login_data.username:
            if verify_password(login_data.password, u["hashed_password"]):
                user = u
            break

    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_access_token({
        "sub": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"]
    })

    return {
        "success": True,
        "message": "登录成功",
        "data": {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"],
                "full_name": user["full_name"],
                "company_name": user["company_name"],
                "role": user["role"]
            }
        }
    }


@app.get("/api/auth/me")
async def get_current_user_info(request: Request):
    """获取当前用户信息"""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    return {
        "success": True,
        "message": "获取用户信息成功",
        "data": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"]
        }
    }


@app.post("/api/auth/logout")
async def logout():
    """登出"""
    return {
        "success": True,
        "message": "登出成功（请客户端删除token）"
    }


# ==================== 搜索API ====================

@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest, req: Request):
    """智能搜索接口（自动记录用户画像）"""
    start_time = time.time()

    # AI理解意图
    intent = await understand_intent(request.query)

    # 计算匹配分数
    results = []
    for opp in OPPORTUNITIES:
        score, match_details = calculate_match_score(opp, intent)

        if score > 0:
            results.append(SearchResult(
                opportunity=Opportunity(**opp),
                score=round(score, 3),
                reason=generate_explanation(opp, intent, match_details),
                match_details=match_details
            ))

    # 排序
    results.sort(key=lambda x: x.score, reverse=True)

    # 分页
    total = len(results)
    start_idx = (request.page - 1) * request.page_size
    end_idx = start_idx + request.page_size
    paginated_results = results[start_idx:end_idx]

    query_time = (time.time() - start_time) * 1000

    # 获取当前用户并记录行为
    current_user = get_current_user(req)
    if current_user:
        track_user_activity(
            user_id=current_user["id"],
            activity_type="search",
            activity_data={
                "query": request.query,
                "ai_understanding": intent.dict(),
                "results_count": len(paginated_results)
            }
        )

    return SearchResponse(
        total=total,
        ai_understanding=intent,
        results=paginated_results,
        query_time_ms=round(query_time, 2),
        ai_method="enhanced_rules"
    )


@app.get("/api/opportunities/{opportunity_id}")
async def get_opportunity(opportunity_id: int, req: Request):
    """获取单个商机详情"""
    for opp in OPPORTUNITIES:
        if opp["id"] == opportunity_id:
            current_user = get_current_user(req)
            if current_user:
                track_user_activity(
                    user_id=current_user["id"],
                    activity_type="view",
                    activity_data={"opportunity_id": opportunity_id}
                )
            return opp
    raise HTTPException(status_code=404, detail="商机不存在")


# ==================== 机会池API ====================

@app.post("/api/opportunity-pool/add")
async def add_to_pool(request_data: AddToPoolRequest, req: Request):
    """添加到机会池"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    opportunity_exists = any(opp["id"] == request_data.opportunity_id for opp in OPPORTUNITIES)
    if not opportunity_exists:
        raise HTTPException(status_code=404, detail="商机不存在")

    if user_id not in _opportunity_pools:
        _opportunity_pools[user_id] = []

    for item in _opportunity_pools[user_id]:
        if item["opportunity_id"] == request_data.opportunity_id:
            raise HTTPException(status_code=400, detail="商机已在机会池中")

    pool_item = {
        "id": create_pool_id(),
        "opportunity_id": request_data.opportunity_id,
        "user_id": user_id,
        "status": request_data.status,
        "notes": request_data.notes or "",
        "match_score": 0.0,
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }

    _opportunity_pools[user_id].append(pool_item)

    track_user_activity(
        user_id=user_id,
        activity_type="add_pool",
        activity_data={
            "opportunity_id": request_data.opportunity_id,
            "status": request_data.status
        }
    )

    return {
        "success": True,
        "message": "已添加到机会池",
        "data": {"pool_item_id": pool_item["id"]}
    }


@app.get("/api/opportunity-pool/")
async def get_opportunity_pool(
    req: Request,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 10
):
    """获取机会池列表"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _opportunity_pools:
        return {
            "success": True,
            "message": "获取机会池成功",
            "data": {"total": 0, "page": page, "page_size": page_size, "items": []}
        }

    items = _opportunity_pools[user_id]
    if status:
        items = [item for item in items if item["status"] == status]

    items.sort(key=lambda x: x["created_at"], reverse=True)

    total = len(items)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = items[start_idx:end_idx]

    result_items = []
    for item in paginated_items:
        opportunity = None
        for opp in OPPORTUNITIES:
            if opp["id"] == item["opportunity_id"]:
                opportunity = opp
                break

        if opportunity:
            result_items.append({
                "id": item["id"],
                "opportunity_id": item["opportunity_id"],
                "status": item["status"],
                "notes": item["notes"],
                "match_score": item["match_score"],
                "created_at": item["created_at"],
                "updated_at": item["updated_at"],
                "opportunity": {
                    "id": opportunity["id"],
                    "title": opportunity["title"],
                    "region": opportunity["region"],
                    "industry": opportunity["industry"],
                    "budget": opportunity["budget"],
                    "purchaser": opportunity["purchaser"],
                    "deadline": opportunity["deadline"]
                }
            })

    return {
        "success": True,
        "message": "获取机会池成功",
        "data": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": result_items
        }
    }


@app.put("/api/opportunity-pool/{pool_item_id}")
async def update_pool_item(
    pool_item_id: int,
    request_data: UpdatePoolItemRequest,
    req: Request
):
    """更新机会池项"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _opportunity_pools:
        raise HTTPException(status_code=404, detail="机会池项不存在")

    for item in _opportunity_pools[user_id]:
        if item["id"] == pool_item_id:
            if request_data.status is not None:
                item["status"] = request_data.status
            if request_data.notes is not None:
                item["notes"] = request_data.notes
            item["updated_at"] = datetime.utcnow().isoformat()

            return {
                "success": True,
                "message": "更新成功"
            }

    raise HTTPException(status_code=404, detail="机会池项不存在")


@app.delete("/api/opportunity-pool/{pool_item_id}")
async def remove_from_pool(pool_item_id: int, req: Request):
    """从机会池移除"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _opportunity_pools:
        raise HTTPException(status_code=404, detail="机会池项不存在")

    for i, item in enumerate(_opportunity_pools[user_id]):
        if item["id"] == pool_item_id:
            _opportunity_pools[user_id].pop(i)
            return {
                "success": True,
                "message": "已从机会池移除"
            }

    raise HTTPException(status_code=404, detail="机会池项不存在")


@app.post("/api/opportunity-pool/batch-add")
async def batch_add_to_pool(request_data: BatchAddRequest, req: Request):
    """批量添加到机会池"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _opportunity_pools:
        _opportunity_pools[user_id] = []

    added_count = 0
    for opp_id in request_data.opportunity_ids:
        opportunity_exists = any(opp["id"] == opp_id for opp in OPPORTUNITIES)
        if not opportunity_exists:
            continue

        already_exists = any(
            item["opportunity_id"] == opp_id
            for item in _opportunity_pools[user_id]
        )
        if already_exists:
            continue

        pool_item = {
            "id": create_pool_id(),
            "opportunity_id": opp_id,
            "user_id": user_id,
            "status": "new",
            "notes": "",
            "match_score": 0.0,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        _opportunity_pools[user_id].append(pool_item)
        added_count += 1

        track_user_activity(
            user_id=user_id,
            activity_type="add_pool",
            activity_data={"opportunity_id": opp_id, "status": "new"}
        )

    return {
        "success": True,
        "message": f"已添加 {added_count} 个商机到机会池",
        "data": {"added_count": added_count}
    }


@app.get("/api/opportunity-pool/stats")
async def get_pool_stats(req: Request):
    """获取机会池统计"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _opportunity_pools:
        return {
            "success": True,
            "message": "获取统计成功",
            "data": {"total": 0, "by_status": {}}
        }

    items = _opportunity_pools[user_id]
    by_status = {}
    for item in items:
        status = item["status"]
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
    limit: int = 10
):
    """获取每日个性化推荐"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    recommendations = get_personalized_recommendations(user_id, limit)

    track_user_activity(
        user_id=user_id,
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


@app.get("/api/recommendations/similar/{opportunity_id}")
async def get_similar_opportunities_api(
    opportunity_id: int,
    req: Request,
    limit: int = 5
):
    """获取相似商机"""
    similar = get_similar_opportunities(opportunity_id, limit)

    result = []
    for item in similar:
        opp = item["opportunity"]
        result.append({
            "opportunity": {
                "id": opp["id"],
                "title": opp["title"],
                "region": opp["region"],
                "industry": opp["industry"],
                "budget": opp["budget"],
                "purchaser": opp["purchaser"],
                "deadline": opp["deadline"]
            },
            "similarity": item["similarity"]
        })

    return {
        "success": True,
        "message": f"找到 {len(result)} 个相似商机",
        "data": {
            "opportunity_id": opportunity_id,
            "similar": result
        }
    }


@app.get("/api/recommendations/profile")
async def get_user_profile_api(req: Request):
    """获取用户画像"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _user_profiles:
        return {
            "success": True,
            "message": "获取用户画像成功",
            "data": {
                "user_id": user_id,
                "username": user["username"],
                "preferences": {
                    "regions": [],
                    "industries": [],
                    "purchaser_types": []
                },
                "stats": {
                    "total_searches": 0,
                    "total_adds": 0,
                    "total_views": 0
                }
            }
        }

    profile = _user_profiles[user_id]

    formatted_regions = [
        {"value": k, "weight": v["weight"], "count": v["count"]}
        for k, v in profile["regions"].items()
    ]
    formatted_regions.sort(key=lambda x: x["weight"], reverse=True)

    formatted_industries = [
        {"value": k, "weight": v["weight"], "count": v["count"]}
        for k, v in profile["industries"].items()
    ]
    formatted_industries.sort(key=lambda x: x["weight"], reverse=True)

    formatted_purchaser_types = [
        {"value": k, "weight": v["weight"], "count": v["count"]}
        for k, v in profile["purchaser_types"].items()
    ]
    formatted_purchaser_types.sort(key=lambda x: x["weight"], reverse=True)

    return {
        "success": True,
        "message": "获取用户画像成功",
        "data": {
            "user_id": user_id,
            "username": user["username"],
            "preferences": {
                "regions": formatted_regions[:5],
                "industries": formatted_industries[:5],
                "purchaser_types": formatted_purchaser_types[:5]
            },
            "stats": profile["stats"]
        }
    }


@app.get("/api/recommendations/preferences")
async def get_user_preferences(
    req: Request,
    tag_type: str,
    limit: int = 5
):
    """获取用户某类别的顶级偏好"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    if user_id not in _user_profiles:
        return {
            "success": True,
            "message": f"获取{tag_type}偏好成功",
            "data": {"type": tag_type, "preferences": []}
        }

    profile = _user_profiles[user_id]

    tag_map = {
        "region": profile["regions"],
        "industry": profile["industries"],
        "purchaser_type": profile["purchaser_types"]
    }

    if tag_type not in tag_map:
        raise HTTPException(status_code=400, detail=f"无效的标签类型: {tag_type}")

    tags = tag_map[tag_type]
    formatted = [
        {"value": k, "weight": v["weight"], "count": v["count"]}
        for k, v in tags.items()
    ]
    formatted.sort(key=lambda x: x["weight"], reverse=True)

    return {
        "success": True,
        "message": f"获取{tag_type}偏好成功",
        "data": {
            "type": tag_type,
            "preferences": formatted[:limit]
        }
    }


@app.post("/api/recommendations/feedback")
async def submit_feedback(
    opportunity_id: int,
    feedback: int,
    added_to_pool: bool = False,
    req: Request = None
):
    """提交推荐反馈"""
    user = get_current_user(req)
    if not user:
        raise HTTPException(status_code=401, detail="未认证")

    user_id = user["id"]

    track_user_activity(
        user_id=user_id,
        activity_type="feedback",
        activity_data={
            "opportunity_id": opportunity_id,
            "feedback": feedback,
            "added_to_pool": added_to_pool
        }
    )

    return {
        "success": True,
        "message": "反馈已提交，谢谢你的反馈！"
    }


# ==================== 统计API ====================

@app.get("/api/stats")
async def get_stats():
    """获取统计数据"""
    return {
        "total_opportunities": len(OPPORTUNITIES),
        "total_users": len(_users_db),
        "regions": list(set(opp["region"] for opp in OPPORTUNITIES)),
        "industries": list(set(opp["industry"] for opp in OPPORTUNITIES)),
        "avg_budget": sum(opp["budget"] for opp in OPPORTUNITIES) / len(OPPORTUNITIES)
    }


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🧠 BidBrain Phase 2.2                                  ║
    ║   智能商机发现平台 - 用户画像 + 智能推荐                  ║
    ║                                                           ║
    ║   新功能：                                                 ║
    ║   ✓ 用户认证（JWT注册/登录）                              ║
    ║   ✓ 机会池管理（完整CRUD）                                ║
    ║   ✓ AI智能搜索（支持"华东"、"左右"等语义）                 ║
    ║   ✓ 用户画像（自动记录偏好）                              ║
    ║   ✓ 智能推荐（基于画像个性化推荐）                        ║
    ║   ✓ 相似商机（智能匹配相似项目）                          ║
    ║                                                           ║
    ║   API文档: http://localhost:8000/docs                    ║
    ║   前端页面: 打开 prototype.html                          ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "main_v2_2:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
