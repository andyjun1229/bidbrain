"""
BidBrain - Phase 2
智能商机发现平台

升级功能：
- 真实OpenAI API集成
- 向量搜索
- 用户认证
- 机会池管理
"""

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import json
import os
import time
from datetime import datetime

# 导入AI服务
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.ai.openai_service import (
    understand_intent,
    generate_embedding,
    explain_recommendation
)
from app.services.search.vector_search import (
    hybrid_search,
    get_search_engine
)

# 创建FastAPI应用
app = FastAPI(
    title="BidBrain - Phase 2",
    description="智能商机发现平台 - AI驱动版",
    version="0.2.0"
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
    query: str = Field(..., min_length=1, description="自然语言搜索查询")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=10, ge=1, le=100, description="每页数量")
    use_vector_search: bool = Field(default=True, description="是否使用向量搜索")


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


class MatchDetails(BaseModel):
    region_match: bool = False
    industry_match: bool = False
    budget_match: bool = False
    purchaser_match: bool = False
    keyword_match: int = 0


class SearchResult(BaseModel):
    opportunity: Opportunity
    score: float = Field(..., ge=0, le=1, description="匹配度分数 0-1")
    reason: str = Field(..., description="推荐理由")
    match_details: MatchDetails = Field(..., description="匹配详情")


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
    search_method: str  # "vector", "keyword", "hybrid"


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
]

# 向量搜索引擎
search_engine = None


# ==================== 启动事件 ====================

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    global search_engine

    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🧠 BidBrain - Phase 2                                   ║
    ║   智能商机发现平台 - AI驱动版                              ║
    ║                                                           ║
    ║   ✨ 新功能：                                              ║
    ║   - OpenAI GPT-4 意图理解                                 ║
    ║   - 向量搜索（sentence-transformers）                     ║
    ║   - 混合搜索算法                                           ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    # 初始化向量搜索引擎
    try:
        search_engine = await get_search_engine()
        await search_engine.initialize(OPPORTUNITIES)
        print("✅ 向量搜索引擎初始化成功")
    except Exception as e:
        print(f"⚠️  向量搜索引擎初始化失败: {e}")
        print("   将使用关键词搜索模式")
        search_engine = None

    # 检查OpenAI API
    if os.getenv("OPENAI_API_KEY"):
        print("✅ OpenAI API已配置")
    else:
        print("⚠️  未检测到OPENAI_API_KEY，将使用规则引擎")


# ==================== API端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "BidBrain - Phase 2",
        "version": "0.2.0",
        "features": [
            "OpenAI GPT-4 意图理解",
            "向量搜索",
            "混合搜索算法"
        ],
        "status": "running"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "vector_search": search_engine is not None,
        "openai_configured": bool(os.getenv("OPENAI_API_KEY"))
    }


@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    智能搜索接口

    Phase 2 新功能：
    - 使用GPT-4理解意图
    - 向量搜索 + 关键词混合
    - 更准确的推荐理由
    """
    start_time = time.time()

    # 1. AI理解意图
    intent = await understand_intent(request.query)

    # 2. 执行搜索
    if request.use_vector_search and search_engine:
        # 混合搜索（向量 + 关键词）
        search_method = "hybrid"
        raw_results = await hybrid_search(
            query=request.query,
            opportunities=OPPORTUNITIES,
            intent=intent,
            vector_weight=0.4,
            keyword_weight=0.6
        )
    else:
        # 纯关键词搜索
        search_method = "keyword"
        raw_results = []
        for opp in OPPUNITIES:
            score, details = _calculate_keyword_score(opp, intent)
            if score > 0:
                raw_results.append((opp, score, details))

        raw_results.sort(key=lambda x: x[1], reverse=True)

    # 3. 生成推荐理由并构建响应
    results = []
    for opp, score, match_details in raw_results:
        # 使用GPT-4生成推荐理由（如果可用）
        reason = await explain_recommendation(opp, intent, match_details)

        results.append(SearchResult(
            opportunity=Opportunity(**opp),
            score=round(score, 3),
            reason=reason,
            match_details=MatchDetails(**match_details)
        ))

    # 4. 分页
    total = len(results)
    start_idx = (request.page - 1) * request.page_size
    end_idx = start_idx + request.page_size
    paginated_results = results[start_idx:end_idx]

    query_time = (time.time() - start_time) * 1000

    return SearchResponse(
        total=total,
        page=request.page,
        page_size=request.page_size,
        ai_understanding=AIUnderstanding(**intent),
        results=paginated_results,
        query_time_ms=round(query_time, 2),
        search_method=search_method
    )


@app.get("/api/opportunities/{opportunity_id}")
async def get_opportunity(opportunity_id: int):
    """获取单个商机详情"""
    for opp in OPPUNITIES:
        if opp["id"] == opportunity_id:
            return opp
    raise HTTPException(status_code=404, detail="商机不存在")


@app.get("/api/stats")
async def get_stats():
    """获取统计数据"""
    return {
        "total_opportunities": len(OPPORTUNITIES),
        "regions": list(set(opp["region"] for opp in OPPORTUNITIES)),
        "industries": list(set(opp["industry"] for opp in OPPORTUNITIES)),
        "avg_budget": sum(opp["budget"] for opp in OPPUNITIES) / len(OPPORTUNITIES),
        "vector_search_available": search_engine is not None,
        "openai_configured": bool(os.getenv("OPENAI_API_KEY"))
    }


# ==================== 辅助函数 ====================

def _calculate_keyword_score(opp: dict, intent: dict) -> tuple[float, Dict]:
    """计算关键词匹配分数"""
    score = 0.0
    details = {
        "region_match": False,
        "industry_match": False,
        "budget_match": False,
        "purchaser_match": False,
        "keyword_match": 0
    }

    # 地区匹配 (30%)
    if intent.get("regions") and opp["region"] in intent["regions"]:
        score += 0.3
        details["region_match"] = True

    # 行业匹配 (40%)
    if intent.get("industries"):
        for industry in intent["industries"]:
            if industry in opp.get("industry", "") or industry in opp.get("sector", ""):
                score += 0.4
                details["industry_match"] = True
                break

    # 预算匹配 (20%)
    if intent.get("budget_range"):
        budget_min = intent["budget_range"].get("min", 0)
        budget_max = intent["budget_range"].get("max", float("inf"))
        if budget_min <= opp["budget"] <= budget_max:
            score += 0.2
            details["budget_match"] = True

    # 采购方类型匹配 (5%)
    if intent.get("purchaser_types") and opp.get("purchaser_type") in intent["purchaser_types"]:
        score += 0.05
        details["purchaser_match"] = True

    # 关键词匹配 (5%)
    keyword_score = 0
    for keyword in intent.get("keywords", []):
        if keyword in opp.get("title", "") or keyword in opp.get("procurement_method", ""):
            keyword_score += 0.05
    score += min(keyword_score, 0.05)
    details["keyword_match"] = int(keyword_score / 0.05)

    return (min(score, 1.0), details)


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main_v2:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
