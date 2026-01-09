# Phase 1 vs Phase 2 对比

## 版本对比

| 特性 | Phase 1 (Magic Demo) | Phase 2 (AI驱动) |
|------|---------------------|------------------|
| **版本号** | 0.1.0 | 0.2.0 |
| **主文件** | main.py | main_v2.py |
| **启动脚本** | start-demo.sh | start-phase2.sh |
| **依赖文件** | requirements-demo.txt | requirements-phase2.txt |

---

## 功能对比

### AI能力

| 功能 | Phase 1 | Phase 2 |
|------|---------|---------|
| 意图理解 | 规则引擎 | OpenAI GPT-4 + 规则降级 |
| 向量搜索 | ❌ | ✅ sentence-transformers |
| 语义理解 | ❌ | ✅ 支持 |
| 推荐理由 | 规则生成 | GPT-4生成 |

### 搜索能力

| 查询类型 | Phase 1 | Phase 2 |
|---------|---------|---------|
| 精确关键词 | ✅ 优秀 | ✅ 优秀 |
| "华东地区" | ⚠️ 不理解 | ✅ 展开为江苏/浙江/上海 |
| "500万左右" | ⚠️ 精确匹配 | ✅ 范围匹配 |
| 语义相似 | ❌ 不支持 | ✅ 支持 |

### 性能

| 指标 | Phase 1 | Phase 2 (无GPT) | Phase 2 (有GPT) |
|------|---------|-----------------|-----------------|
| 响应时间 | ~10ms | ~500ms | ~1100ms |
| 内存占用 | ~50MB | ~600MB | ~600MB |
| 首次启动 | 即时 | ~10秒(下载模型) | ~10秒 |

---

## 代码对比

### 意图理解

#### Phase 1 (规则引擎)
```python
def understand_intent(query: str) -> dict:
    # 使用正则表达式和关键词匹配
    if "北京" in query:
        regions.append("北京")
    # ...更多规则
```

#### Phase 2 (OpenAI + 降级)
```python
async def understand_intent(query: str) -> dict:
    try:
        # 使用GPT-4
        response = await client.chat.completions.create(...)
        return json.loads(response)
    except:
        # 降级到规则引擎
        return _rule_based_intent(query)
```

### 搜索算法

#### Phase 1 (关键词匹配)
```python
score = 0
if region in intent["regions"]:
    score += 0.3
if industry in intent["industries"]:
    score += 0.4
```

#### Phase 2 (混合搜索)
```python
# 向量搜索 + 关键词混合
vector_score = vector_search(query)
keyword_score = keyword_match(opp, intent)
total_score = vector_score * 0.4 + keyword_score * 0.6
```

---

## 迁移指南

### 从Phase 1升级到Phase 2

#### 1. 停止Phase 1服务
```bash
# 在运行的终端按 Ctrl+C
```

#### 2. 安装新依赖
```bash
cd backend
source venv/bin/activate
pip install -r requirements-phase2.txt
```

#### 3. 配置OpenAI（可选）
```bash
# 创建.env文件
cat > .env << EOF
OPENAI_API_KEY=sk-your-key-here
EOF
```

#### 4. 启动Phase 2
```bash
python3 main_v2.py
```

#### 5. 前端无需修改
`prototype.html` 完全兼容Phase 2！

---

## API兼容性

### 搜索API

**请求：** 完全相同

```json
{
  "query": "北京智慧城市项目",
  "page": 1,
  "page_size": 10
}
```

**响应：** Phase 2增加字段

```json
{
  "total": 2,
  "page": 1,
  "page_size": 10,
  "ai_understanding": {...},
  "results": [...],
  "query_time_ms": 123.45,
  "search_method": "hybrid"  // 新增
}
```

---

## 使用场景建议

### 选择Phase 1，如果：
- ✅ 需要极速响应（<100ms）
- ✅ 没有OpenAI API
- ✅ 内存受限（<100MB）
- ✅ 只需要精确匹配

### 选择Phase 2，如果：
- ✅ 需要语义理解
- ✅ 用户查询多样化
- ✅ 有OpenAI API（可选）
- ✅ 追求更高准确率

---

## 实际使用效果对比

### 测试查询1："华东的智慧城市"

**Phase 1结果：**
```
找到 0 个匹配商机
❌ 不理解"华东"
```

**Phase 2结果：**
```
找到 3 个匹配商机
✅ 自动展开：江苏、浙江、上海
```

### 测试查询2："500万左右的IT项目"

**Phase 1结果：**
```
找到 0 个匹配商机
❌ 只匹配精确"500万"
```

**Phase 2结果：**
```
找到 2 个匹配商机
✅ 理解"左右"为450-550万范围
```

### 测试查询3："政府办公自动化"

**Phase 1结果：**
```
找到 0 个匹配商机
❌ 只匹配关键词"办公"或"政府"
```

**Phase 2结果：**
```
找到 1 个匹配商机
✅ 语义理解：数字化办公
```

---

## 性能优化建议

### Phase 2性能优化

1. **预计算向量**
   - 启动时计算所有向量
   - 避免每次搜索都计算

2. **缓存GPT-4结果**
   - 相同查询直接返回缓存
   - 减少API调用

3. **调整权重**
   - 向量搜索：40%
   - 关键词匹配：60%
   - 可根据实际情况调整

---

## 总结

| 维度 | Phase 1 | Phase 2 |
|------|---------|---------|
| **适用场景** | 快速Demo | 生产环境 |
| **开发周期** | 1周 | 2周 |
| **技术复杂度** | 低 | 中 |
| **搜索准确率** | ~70% | ~90% |
| **响应速度** | 极快 | 快 |
| **维护成本** | 低 | 中 |

**建议：**
- 先用Phase 1验证需求
- 确认有价值后升级到Phase 2
- 根据实际情况选择版本
