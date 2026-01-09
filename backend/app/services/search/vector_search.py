"""
向量搜索服务

使用sentence-transformers进行语义搜索
"""

import numpy as np
from typing import List, Dict, Tuple
from sentence_transformers import SentenceTransformer
import asyncio
from functools import lru_cache

# 全局模型实例
_model = None


def get_model():
    """获取sentence-transformers模型（懒加载）"""
    global _model
    if _model is None:
        # 使用中文友好的模型
        _model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _model


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """计算余弦相似度"""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


class VectorSearchEngine:
    """向量搜索引擎"""

    def __init__(self):
        self.embeddings_cache: Dict[int, np.ndarray] = {}
        self.model = None

    async def initialize(self, opportunities: List[dict]):
        """
        初始化搜索引擎，预计算向量

        Args:
            opportunities: 商机列表
        """
        print("正在初始化向量搜索引擎...")
        self.model = get_model()

        # 异步计算向量
        for opp in opportunities:
            text = self._create_search_text(opp)
            embedding = await self._encode_text(text)
            self.embeddings_cache[opp['id']] = {
                'embedding': embedding,
                'opportunity': opp
            }

        print(f"向量搜索引擎初始化完成，共 {len(self.embeddings_cache)} 个商机")

    def _create_search_text(self, opp: dict) -> str:
        """创建用于向量化的搜索文本"""
        parts = [
            opp.get('title', ''),
            opp.get('industry', ''),
            opp.get('sector', ''),
            opp.get('region', ''),
            opp.get('province', ''),
            opp.get('purchaser', ''),
        ]
        return ' '.join([p for p in parts if p])

    async def _encode_text(self, text: str) -> np.ndarray:
        """异步编码文本"""
        # 在线程池中执行（CPU密集型）
        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None,
            self.model.encode,
            text
        )
        return embedding

    async def search(
        self,
        query: str,
        top_k: int = 10,
        min_score: float = 0.3
    ) -> List[Tuple[dict, float]]:
        """
        向量搜索

        Args:
            query: 搜索查询
            top_k: 返回前k个结果
            min_score: 最小相似度分数

        Returns:
            [(商机, 分数), ...] 按分数降序排序
        """
        if not self.model:
            await self.initialize([])

        # 编码查询
        query_embedding = await self._encode_text(query)

        # 计算相似度
        results = []
        for item in self.embeddings_cache.values():
            opp = item['opportunity']
            opp_embedding = item['embedding']

            # 计算余弦相似度
            similarity = cosine_similarity(query_embedding, opp_embedding)

            if similarity >= min_score:
                results.append((opp, similarity))

        # 按相似度排序
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]

    async def add_opportunity(self, opp: dict):
        """添加新的商机到索引"""
        if not self.model:
            await self.initialize([])

        text = self._create_search_text(opp)
        embedding = await self._encode_text(text)

        self.embeddings_cache[opp['id']] = {
            'embedding': embedding,
            'opportunity': opp
        }

    def remove_opportunity(self, opp_id: int):
        """从索引中移除商机"""
        if opp_id in self.embeddings_cache:
            del self.embeddings_cache[opp_id]


# 全局搜索引擎实例
search_engine = VectorSearchEngine()


async def get_search_engine() -> VectorSearchEngine:
    """获取搜索引擎实例"""
    return search_engine


@lru_cache(maxsize=1000)
def cached_encode(text: str) -> np.ndarray:
    """缓存的文本编码（同步版本）"""
    model = get_model()
    return model.encode(text)


async def hybrid_search(
    query: str,
    opportunities: List[dict],
    intent: dict,
    vector_weight: float = 0.4,
    keyword_weight: float = 0.6
) -> List[Tuple[dict, float, Dict]]:
    """
    混合搜索：向量搜索 + 关键词匹配

    Args:
        query: 搜索查询
        opportunities: 商机列表
        intent: AI理解的意图
        vector_weight: 向量搜索权重
        keyword_weight: 关键词匹配权重

    Returns:
        [(商机, 总分, 详情), ...]
    """
    results = []

    # 向量搜索分数
    vector_results = await search_engine.search(query, top_k=len(opportunities))
    vector_scores = {opp['id']: score for opp, score in vector_results}

    # 关键词匹配分数
    for opp in opportunities:
        # 向量分数
        vector_score = vector_scores.get(opp['id'], 0.0)

        # 关键词分数
        keyword_score, match_details = _calculate_keyword_score(opp, intent)

        # 加权总分
        total_score = (
            vector_score * vector_weight +
            keyword_score * keyword_weight
        )

        results.append((opp, total_score, match_details))

    # 排序
    results.sort(key=lambda x: x[1], reverse=True)

    return results


def _calculate_keyword_score(opp: dict, intent: dict) -> Tuple[float, Dict]:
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
