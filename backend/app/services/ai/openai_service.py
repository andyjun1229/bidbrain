"""
OpenAI AI服务

使用真实的GPT-4 API进行意图理解
"""

import os
import json
from typing import Dict, List, Optional, Any
from openai import AsyncOpenAI
from app.core.config import get_settings

settings = get_settings()

# 初始化OpenAI客户端
client = AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
)


async def understand_intent(query: str) -> Dict[str, Any]:
    """
    使用GPT-4理解用户搜索意图

    Args:
        query: 用户的自然语言查询

    Returns:
        解析后的意图字典
    """
    if not settings.OPENAI_API_KEY:
        # 如果没有API key，使用规则引擎（降级）
        return _rule_based_intent(query)

    try:
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": """你是一个招投标信息分析专家。分析用户的搜索查询，提取关键信息。

返回JSON格式（必须严格按照这个格式）：
{
    "regions": ["地区列表，如：北京、上海、广东"],
    "industries": ["行业列表，如：智慧城市、医疗信息化"],
    "budget_range": {"min": 最小预算（数字）, "max": 最大预算（数字）},
    "purchaser_types": ["采购方类型，如：政府、企业、事业单位"],
    "keywords": ["其他重要关键词"],
    "confidence": 0.0-1.0 的置信度分数
}

规则：
1. 地区：如果是"华东"，展开为["江苏", "浙江", "上海"]
2. 预算：用户说"500万"左右，则min=4000000, max=6000000
3. 如果某项信息不明确，返回空数组或null
4. confidence表示你对整体理解的确信程度"""
                },
                {
                    "role": "user",
                    "content": query
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=500
        )

        result = json.loads(response.choices[0].message.content)

        # 后处理：展开"华东"等地区
        if "regions" in result and result["regions"]:
            result["regions"] = _expand_regions(result["regions"])

        return result

    except Exception as e:
        print(f"OpenAI API错误: {e}")
        # 降级到规则引擎
        return _rule_based_intent(query)


def _expand_regions(regions: List[str]) -> List[str]:
    """展开地区别名"""
    region_map = {
        "华东": ["江苏", "浙江", "上海", "安徽", "江西", "福建", "山东"],
        "华南": ["广东", "广西", "海南"],
        "华北": ["北京", "天津", "河北", "山西", "内蒙古"],
        "华中": ["河南", "湖北", "湖南"],
        "西南": ["重庆", "四川", "贵州", "云南", "西藏"],
        "西北": ["陕西", "甘肃", "青海", "宁夏", "新疆"],
        "东北": ["辽宁", "吉林", "黑龙江"],
    }

    expanded = []
    for region in regions:
        if region in region_map:
            expanded.extend(region_map[region])
        else:
            expanded.append(region)

    return expanded


def _rule_based_intent(query: str) -> Dict[str, Any]:
    """
    规则引擎（降级方案）

    当OpenAI API不可用时使用
    """
    import re
    from typing import Dict, List, Any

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
    }

    for region, keywords in region_keywords.items():
        if any(kw in query for kw in keywords):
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
    budget_patterns = [
        r'(\d+)万[ ~\-至到]*(\d+)?万?',  # 500万 或 500-600万
        r'(\d+)万[左右上下大约]',       # 500万左右
    ]

    for pattern in budget_patterns:
        match = re.search(pattern, query)
        if match:
            value1 = float(match.group(1)) * 10000
            value2 = float(match.group(2)) * 10000 if match.group(2) else value1

            if match.group(2):
                budget_range = {"min": min(value1, value2), "max": max(value1, value2)}
            else:
                budget_range = {"min": value1 * 0.8, "max": value1 * 1.2}
            break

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

    return {
        "regions": regions,
        "industries": industries,
        "budget_range": budget_range,
        "purchaser_types": purchaser_types,
        "keywords": keywords,
        "confidence": min(confidence, 1.0)
    }


async def generate_embedding(text: str) -> List[float]:
    """
    生成文本向量

    Args:
        text: 要向量化的文本

    Returns:
        向量列表
    """
    if not settings.OPENAI_API_KEY:
        # 降级：返回零向量
        return [0.0] * 1536

    try:
        response = await client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Embedding生成错误: {e}")
        return [0.0] * 1536


async def explain_recommendation(opportunity: dict, intent: dict, match_details: dict) -> str:
    """
    使用GPT-4生成推荐理由

    Args:
        opportunity: 商机信息
        intent: 用户意图
        match_details: 匹配详情

    Returns:
        推荐理由文本
    """
    if not settings.OPENAI_API_KEY:
        # 降级：使用规则生成理由
        reasons = []
        if match_details.get("region_match"):
            reasons.append(f"地区匹配({opportunity['region']})")
        if match_details.get("industry_match"):
            reasons.append(f"行业匹配({opportunity['industry']})")
        if match_details.get("budget_match"):
            budget = opportunity['budget'] / 10000
            reasons.append(f"预算匹配({budget:.0f}万)")
        return "、".join(reasons) if reasons else "综合匹配"

    try:
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个推荐系统专家。根据商机信息和用户需求，生成简洁的推荐理由（不超过20字）。"
                },
                {
                    "role": "user",
                    "content": f"""商机：{opportunity['title']}
地区：{opportunity['region']}
行业：{opportunity['industry']}
预算：{opportunity['budget']/10000:.0f}万

用户需求：{intent}

匹配详情：{match_details}

生成推荐理由（简洁，不超过20字）："""
                }
            ],
            temperature=0.5,
            max_tokens=100
        )

        return response.choices[0].message.content.strip()

    except Exception as e:
        print(f"推荐理由生成错误: {e}")
        return "综合匹配"
