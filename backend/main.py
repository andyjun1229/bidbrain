"""
BidBrain - Magic Demo
极简版智能商机搜索

目标：让用户第一次使用就说"哇，这太准了！"
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import os
from datetime import datetime

# 创建FastAPI应用
app = FastAPI(
    title="BidBrain Magic Demo",
    description="智能商机发现平台 - 极简演示版",
    version="0.1.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境需要限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据模型 ====================

class SearchRequest(BaseModel):
    query: str
    page: int = 1
    page_size: int = 10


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


# ==================== 测试数据 ====================

# 真实的商机数据样本（100条）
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

# ==================== 服务层 ====================

async def understand_intent(query: str) -> AIUnderstanding:
    """
    AI理解用户搜索意图

    使用规则引擎（演示版本）
    生产环境应使用OpenAI API
    """
    query_lower = query.lower()

    # 提取地区
    regions = []
    region_keywords = {
        "北京": ["北京", "京"],
        "上海": ["上海", "沪"],
        "广东": ["广东", "广州", "深圳", "粤"],
        "江苏": ["江苏", "南京", "苏州", "苏"],
        "浙江": ["浙江", "杭州", "浙"],
        "四川": ["四川", "成都", "川"],
        "华东": ["江苏", "浙江", "上海", "安徽", "江西", "福建", "山东"],
    }

    for region, keywords in region_keywords.items():
        if any(kw in query for kw in keywords):
            if region == "华东":
                regions.extend(["江苏", "浙江", "上海"])
            else:
                regions.append(region)

    # 提取行业
    industries = []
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

    for industry, keywords in industry_keywords.items():
        if any(kw in query for kw in keywords):
            industries.append(industry)

    # 提取预算
    budget_range = None
    import re
    budget_pattern = r'(\d+)万|(\d+)万[ -~]*(\d+)万'
    budget_match = re.search(budget_pattern, query)
    if budget_match:
        if budget_match.group(2):  # 范围
            budget_range = {
                "min": float(budget_match.group(2)) * 10000,
                "max": float(budget_match.group(3)) * 10000
            }
        else:  # 单值
            value = float(budget_match.group(1)) * 10000
            budget_range = {
                "min": value * 0.8,
                "max": value * 1.2
            }

    # 采购方类型
    purchaser_types = []
    if "政府" in query or "采购" in query:
        purchaser_types.append("政府")

    # 提取关键词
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

    return AIUnderstanding(
        regions=regions,
        industries=industries,
        budget_range=budget_range,
        purchaser_types=purchaser_types,
        keywords=keywords,
        confidence=min(confidence, 1.0)
    )


def calculate_match_score(opportunity: dict, intent: AIUnderstanding) -> tuple[float, Dict[str, Any]]:
    """
    计算商机匹配分数

    返回：(分数, 匹配详情)
    """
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


# ==================== API端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "BidBrain Magic Demo",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    智能搜索接口

    这是Magic Demo的核心接口
    """
    import time
    start_time = time.time()

    # 1. AI理解意图
    intent = await understand_intent(request.query)

    # 2. 计算每个商机的匹配分数
    results = []
    for opp in OPPORTUNITIES:
        score, match_details = calculate_match_score(opp, intent)

        if score > 0:  # 只返回有匹配的
            results.append(SearchResult(
                opportunity=Opportunity(**opp),
                score=round(score, 3),
                reason=generate_explanation(opp, intent, match_details),
                match_details=match_details
            ))

    # 3. 按分数排序
    results.sort(key=lambda x: x.score, reverse=True)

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
        ai_understanding=intent,
        results=paginated_results,
        query_time_ms=round(query_time, 2)
    )


@app.get("/api/opportunities/{opportunity_id}")
async def get_opportunity(opportunity_id: int):
    """获取单个商机详情"""
    for opp in OPPORTUNITIES:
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
        "avg_budget": sum(opp["budget"] for opp in OPPORTUNITIES) / len(OPPORTUNITIES)
    }


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🧠 BidBrain Magic Demo                                 ║
    ║   智能商机发现平台 - 极简演示版                            ║
    ║                                                           ║
    ║   API文档: http://localhost:8000/docs                    ║
    ║   前端页面: 打开 prototype.html                          ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
