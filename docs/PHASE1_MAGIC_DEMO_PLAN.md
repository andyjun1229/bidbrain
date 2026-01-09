# Phase 1: Magic Demo 技术方案

> 目标：让用户第一次使用就说"哇，这太准了！"

---

## 🎯 Magic Demo 的核心原则

### 来自 Sam Altman：最好的产品感觉像魔法

```
✅ Magic Demo 的特征：
1. 极简输入：用自然语言描述需求
2. 智能理解：AI真正理解意图
3. 精准输出：只返回最相关的结果
4. 即时反馈：秒级响应

❌ 避免：
1. 复杂的筛选器
2. 需要学习如何使用
3. 返回一堆不相关的结果
4. 加载时间过长
```

### 来自 John Carmack：性能就是一切

```
性能目标：
- 搜索响应 < 100ms（感知门槛）
- 页面加载 < 500ms
- 首次渲染 < 1s

为什么重要：
- 100ms vs 1000ms：用户感觉是"智能" vs "慢"
- 快 = 高级
- 快 = 魔法
```

---

## 🏗️ 技术架构（极简版）

### 架构图

```
用户输入
   │
   ▼
┌─────────────┐
│  前端（单页）│
└─────────────┘
   │ HTTP POST
   ▼
┌─────────────────────────────────────┐
│  FastAPI（50行核心代码）            │
│  ┌─────────────────────────────┐   │
│  │ 1. AI理解意图               │   │
│  │    调用OpenAI API           │   │
│  └─────────────────────────────┘   │
│  ┌─────────────────────────────┐   │
│  │ 2. 向量搜索                 │   │
│  │    计算相似度               │   │
│  └─────────────────────────────┘   │
│  ┌─────────────────────────────┐   │
│  │ 3. 重排序                   │   │
│  │    按匹配度排序             │   │
│  └─────────────────────────────┘   │
└─────────────────────────────────────┘
   │ JSON返回
   ▼
┌─────────────┐
│  结果渲染   │
└─────────────┘
```

---

## 💾 数据方案

### 选项A：硬编码数据（最简单，推荐）

```python
opportunities = [
    {
        "id": 1,
        "title": "北京市智慧城市建设项目（二期）",
        "region": "北京",
        "industry": "智慧城市",
        "budget": 5000000,
        "purchaser": "北京市人民政府",
        "deadline": "2026-02-01",
        "embedding": [0.1, 0.2, ...]  # 预计算的向量
    },
    # ... 100条真实商机数据
]
```

**优点：**
- 无需数据库
- 启动极快
- 专注于AI能力验证

**缺点：**
- 数据量有限
- 需要手动更新

### 选项B：SQLite（稍复杂）

```python
import sqlite3

# 创建数据库
conn = sqlite3.connect('opportunities.db')
# ... 创建表和插入数据
```

**优点：**
- 可以用SQL查询
- 数据持久化

**缺点：**
- 需要数据库设置
- 增加复杂度

**推荐：先用选项A，验证后再升级到B**

---

## 🤖 AI能力集成

### OpenAI API 调用方案

```python
from openai import OpenAI

client = OpenAI(api_key="your-api-key")

def understand_intent(query: str) -> dict:
    """理解用户搜索意图"""
    response = client.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[{
            "role": "system",
            "content": """你是一个招投标信息分析专家。
分析用户的搜索查询，提取关键信息。
返回JSON格式：{
    "regions": ["地区列表"],
    "industries": ["行业列表"],
    "budget_range": {"min": 最小预算, "max": 最大预算},
    "keywords": ["其他关键词"]
}"""
        }, {
            "role": "user",
            "content": query
        }],
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

def generate_embedding(text: str) -> list:
    """生成文本向量"""
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding
```

---

## 🔍 搜索算法

### 简单但有效的搜索策略

```python
import numpy as np

def search_opportunities(query: str, opportunities: list) -> list:
    """搜索商机"""

    # 1. AI理解意图
    intent = understand_intent(query)

    # 2. 为每个商机计算匹配分数
    results = []
    for opp in opportunities:
        score = 0.0

        # 地区匹配 (30%)
        if intent["regions"] and opp["region"] in intent["regions"]:
            score += 0.3

        # 行业匹配 (40%)
        if intent["industries"] and opp["industry"] in intent["industries"]:
            score += 0.4

        # 预算匹配 (20%)
        if intent["budget_range"]:
            budget_min = intent["budget_range"].get("min", 0)
            budget_max = intent["budget_range"].get("max", float("inf"))
            if budget_min <= opp["budget"] <= budget_max:
                score += 0.2

        # 向量相似度 (10%)
        query_embedding = generate_embedding(query)
        opp_embedding = opp.get("embedding", [0]*1536)
        similarity = cosine_similarity(query_embedding, opp_embedding)
        score += similarity * 0.1

        if score > 0:
            results.append({
                "opportunity": opp,
                "score": score,
                "reason": generate_explanation(opp, intent)
            })

    # 3. 按分数排序
    results.sort(key=lambda x: x["score"], reverse=True)

    # 4. 返回Top 10
    return results[:10]

def cosine_similarity(a: list, b: list) -> float:
    """计算余弦相似度"""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def generate_explanation(opp: dict, intent: dict) -> str:
    """生成推荐理由"""
    reasons = []
    if opp["region"] in intent.get("regions", []):
        reasons.append(f"地区匹配({opp['region']})")
    if opp["industry"] in intent.get("industries", []):
        reasons.append(f"行业匹配({opp['industry']})")
    return "、".join(reasons)
```

---

## 🌐 API设计

### 单一端点设计（极简）

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class SearchRequest(BaseModel):
    query: str

class SearchResponse(BaseModel):
    total: int
    ai_understanding: dict
    results: list

@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """搜索接口"""
    results = search_opportunities(request.query, OPPORTUNITIES)
    intent = understand_intent(request.query)

    return SearchResponse(
        total=len(results),
        ai_understanding=intent,
        results=[
            {
                "opportunity": r["opportunity"],
                "score": r["score"],
                "reason": r["reason"]
            }
            for r in results
        ]
    )
```

**就这么简单！一个接口搞定一切。**

---

## 🎨 前端集成

### 使用已有的 prototype.html

```javascript
async function performSearch() {
    const query = document.getElementById('search-input').value;

    const response = await fetch('/api/search', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({query})
    });

    const data = await response.json();

    // 显示AI理解
    showAIUnderstanding(data.ai_understanding);

    // 显示结果
    showResults(data.results);
}
```

---

## 📊 准备测试数据

### 真实的商机数据样本

```python
SAMPLE_OPPORTUNITIES = [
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
        "source_url": "http://www.ccgp.gov.cn/..."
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
        "source_url": "http://www.ccgp.gov.cn/..."
    },
    # ... 添加更多数据
]
```

---

## ⚡ 性能优化

### John Carmack 的建议

```python
# 1. 预计算向量（在启动时）
EMBEDDINGS_CACHE = {}

def precompute_embeddings():
    """预计算所有商机的向量"""
    for opp in OPPORTUNITIES:
        text = f"{opp['title']} {opp['industry']} {opp['region']}"
        opp['embedding'] = generate_embedding(text)

# 在应用启动时调用
precompute_embeddings()

# 2. 使用缓存
from functools import lru_cache

@lru_cache(maxsize=100)
def get_intent(query: str):
    """缓存AI理解结果"""
    return understand_intent(query)

# 3. 异步处理
import asyncio

async def search_async(query: str):
    """异步搜索"""
    loop = asyncio.get_event_loop()
    intent = await loop.run_in_executor(None, get_intent, query)
    # ...
```

---

## 🧪 测试场景

### 准备这些测试查询：

```python
TEST_QUERIES = [
    "北京地区智慧城市项目，预算500万左右",
    "我想找华东地区的医疗信息化项目",
    "政府采购的IT项目，预算200-300万",
    "广东智慧交通相关的采购",
    "上海政府的数字化转型项目"
]
```

### 预期结果：

- 响应时间 < 1秒
- Top 3结果相关性 ≥ 80%
- AI理解准确

---

## 📅 2周开发计划

### Week 1: 核心功能
- Day 1-2: 搭建FastAPI + OpenAI集成
- Day 3-4: 实现搜索算法
- Day 5: 准备100条测试数据

### Week 2: 前端 + 测试
- Day 1-2: 前端集成
- Day 3-4: 与5个用户测试
- Day 5: 迭代优化

---

## ✅ 成功标准

### Magic Demo 的"哇"时刻

```
用户反应：
- "这太准了！"
- "它真的听懂我了"
- "我要的就是这个"

技术指标：
- 响应 < 1秒
- Top 3准确率 ≥ 80%
- 用户满意度 ≥ 4/5

商业指标：
- ≥ 3/5用户说"愿意用"
- ≥ 2/5用户问"什么时候能上线"
```

---

## 🚀 下一步

如果Magic Demo成功，准备进入Phase 2：
- [ ] 数据采集爬虫
- [ ] 用户画像系统
- [ ] 智能推荐引擎

---

**记住：目标是创造"魔法时刻"，而不是完整产品。**
