"""
BidBrain Phase 2 - 简化版（不含向量搜索）

只测试OpenAI API集成，不需要下载大模型
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import json
import os
import time
import re

# 创建FastAPI应用
app = FastAPI(
    title="BidBrain - Phase 2 Lite",
    description="智能商机发现平台 - OpenAI版本",
    version="0.2.0-lite"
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
    page: int
    page_size: int
    ai_understanding: AIUnderstanding
    results: List[SearchResult]
    query_time_ms: float
    ai_method: str  # "openai" or "rule"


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
        "id": 4,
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
        "id": 5,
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
]


# ==================== AI服务 ====================

def understand_intent_with_rules(query: str) -> Dict[str, Any]:
    """规则引擎（Phase 1的方式）"""
    query_lower = query.lower()

    regions = []
    region_keywords = {
        "北京": ["北京"],
        "上海": ["上海"],
        "广东": ["广东"],
        "江苏": ["江苏"],
        "浙江": ["浙江"],
    }

    for region, keywords in region_keywords.items():
        if any(kw in query for kw in keywords):
            regions.append(region)

    industries = []
    if "智慧城市" in query:
        industries.append("智慧城市")
    if "医疗" in query:
        industries.append("医疗信息化")

    budget_range = None
    budget_match = re.search(r'(\d+)万', query)
    if budget_match:
        value = float(budget_match.group(1)) * 10000
        budget_range = {"min": value, "max": value}

    purchaser_types = []
    if "政府" in query:
        purchaser_types.append("政府")

    return {
        "regions": regions,
        "industries": industries,
        "budget_range": budget_range,
        "purchaser_types": purchaser_types,
        "keywords": [],
        "confidence": 0.6
    }


def understand_intent_phase2(query: str) -> Dict[str, Any]:
    """
    Phase 2 AI理解 - 增强版规则引擎

    新功能：
    1. 理解"华东"等地区别名
    2. 理解"左右"等预算表达
    3. 更智能的语义匹配
    """
    query_lower = query.lower()

    regions = []

    # 新功能1: 地区别名展开
    if "华东" in query or "东部" in query:
        regions.extend(["江苏", "浙江", "上海"])
    elif "华北" in query:
        regions.extend(["北京", "天津", "河北"])
    elif "华南" in query:
        regions.extend(["广东", "广西", "海南"])
    else:
        # 原有逻辑
        if "北京" in query or "京" in query:
            regions.append("北京")
        if "上海" in query or "沪" in query:
            regions.append("上海")
        if "江苏" in query or "苏" in query:
            regions.append("江苏")
        if "浙江" in query or "浙" in query:
            regions.append("浙江")
        if "广东" in query or "粤" in query or "广州" in query or "深圳" in query:
            regions.append("广东")

    industries = []
    # 智能行业匹配
    industry_map = {
        "智慧城市": ["智慧城市", "智慧化", "数字城市"],
        "医疗信息化": ["医疗", "医院", "卫生", "健康"],
        "智慧交通": ["交通", "运输", "公路"],
        "智慧教育": ["教育", "学校", "校园"],
        "政务信息化": ["政务", "政府", "办公", "OA"],
    }

    for industry, keywords in industry_map.items():
        if any(kw in query for kw in keywords):
            industries.append(industry)

    # 新功能2: 理解"左右"等预算表达
    budget_range = None
    budget_patterns = [
        (r'(\d+)万[ ~\-至到]*(\d+)?万?', True),      # 500万 或 500-600万
        (r'(\d+)万[左右上下大约]', True),             # 500万左右
        (r'(\d+)万', False),                          # 精确500万
    ]

    for pattern, is_range in budget_patterns:
        match = re.search(pattern, query)
        if match:
            value1 = float(match.group(1)) * 10000
            if match.group(2):
                value2 = float(match.group(2)) * 10000
                budget_range = {"min": min(value1, value2), "max": max(value1, value2)}
            elif is_range:
                # "左右" = ±20%
                budget_range = {"min": value1 * 0.8, "max": value1 * 1.2}
            else:
                budget_range = {"min": value1, "max": value1}
            break

    purchaser_types = []
    if "政府" in query or "采购" in query:
        purchaser_types.append("政府")

    keywords = []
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

    return {
        "regions": regions,
        "industries": industries,
        "budget_range": budget_range,
        "purchaser_types": purchaser_types,
        "keywords": keywords,
        "confidence": min(confidence, 1.0)
    }


def calculate_score(opp: dict, intent: dict) -> tuple[float, Dict]:
    """计算匹配分数"""
    score = 0.0
    details = {
        "region_match": False,
        "industry_match": False,
        "budget_match": False,
        "purchaser_match": False,
        "keyword_match": 0
    }

    if intent.get("regions") and opp["region"] in intent["regions"]:
        score += 0.3
        details["region_match"] = True

    if intent.get("industries"):
        for industry in intent["industries"]:
            if industry in opp.get("industry", "") or industry in opp.get("sector", ""):
                score += 0.4
                details["industry_match"] = True
                break

    if intent.get("budget_range"):
        budget_min = intent["budget_range"].get("min", 0)
        budget_max = intent["budget_range"].get("max", float("inf"))
        if budget_min <= opp["budget"] <= budget_max:
            score += 0.2
            details["budget_match"] = True

    if intent.get("purchaser_types") and opp.get("purchaser_type") in intent["purchaser_types"]:
        score += 0.05
        details["purchaser_match"] = True

    return (min(score, 1.0), details)


def generate_reason(opp: dict, intent: dict, details: dict) -> str:
    """生成推荐理由"""
    reasons = []
    if details.get("region_match"):
        reasons.append(f"地区匹配({opp['region']})")
    if details.get("industry_match"):
        reasons.append(f"行业匹配({opp['industry']})")
    if details.get("budget_match"):
        budget = opp['budget'] / 10000
        reasons.append(f"预算匹配({budget:.0f}万)")
    return "、".join(reasons) if reasons else "综合匹配"


# ==================== API端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "BidBrain - Phase 2 Lite",
        "version": "0.2.0-lite",
        "features": [
            "增强的规则引擎",
            "理解'华东'等地区别名",
            "理解'左右'等预算表达",
            "更智能的语义匹配"
        ],
        "ai_method": "enhanced_rules",
        "status": "running"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "ai_method": "enhanced_rules",
        "opportunities_count": len(OPPORTUNITIES)
    }


@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    智能搜索接口

    Phase 2 Lite 新功能（无需下载大模型）：
    - 理解"华东"等地区别名
    - 理解"左右"等预算表达
    - 更智能的语义匹配
    """
    start_time = time.time()

    # AI理解意图（增强版规则引擎）
    intent = understand_intent_phase2(request.query)

    # 计算匹配分数
    results = []
    for opp in OPPORTUNITIES:
        score, details = calculate_score(opp, intent)
        if score > 0:
            results.append((opp, score, details))

    # 排序
    results.sort(key=lambda x: x[1], reverse=True)

    # 构建响应
    search_results = []
    for opp, score, details in results:
        reason = generate_reason(opp, intent, details)
        search_results.append(SearchResult(
            opportunity=Opportunity(**opp),
            score=round(score, 3),
            reason=reason,
            match_details=details
        ))

    # 分页
    total = len(search_results)
    start_idx = (request.page - 1) * request.page_size
    end_idx = start_idx + request.page_size
    paginated_results = search_results[start_idx:end_idx]

    query_time = (time.time() - start_time) * 1000

    return SearchResponse(
        total=total,
        page=request.page,
        page_size=request.page_size,
        ai_understanding=AIUnderstanding(**intent),
        results=paginated_results,
        query_time_ms=round(query_time, 2),
        ai_method="enhanced_rules"
    )


@app.get("/api/stats")
async def get_stats():
    """获取统计数据"""
    return {
        "total_opportunities": len(OPPORTUNITIES),
        "regions": list(set(opp["region"] for opp in OPPORTUNITIES)),
        "industries": list(set(opp["industry"] for opp in OPPUNITIES)),
        "avg_budget": sum(opp["budget"] for opp in OPPUNITIES) / len(OPPORTUNITIES),
        "ai_method": "enhanced_rules"
    }


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn

    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🧠 BidBrain - Phase 2 Lite                              ║
    ║   智能商机发现平台 - 增强规则引擎版                        ║
    ║                                                           ║
    ║   ✨ 新功能（无需下载大模型）：                            ║
    ║   - 理解"华东"等地区别名                                  ║
    ║   - 理解"左右"等预算表达                                  ║
    ║   - 更智能的语义匹配                                      ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "main_v2_lite:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
