# BidBrain Phase 2.2 - 完整版使用指南

> 🧠 智能商机发现平台 - 用户画像 + 智能推荐

---

## ✨ Phase 2.2 新功能

### 从Phase 2.1升级到Phase 2.2

| 功能 | Phase 2.1 | Phase 2.2 |
|------|-----------|-----------|
| **用户认证** | ✅ | ✅ JWT注册/登录 |
| **机会池管理** | ✅ | ✅ 完整CRUD |
| **AI搜索** | ✅ | ✅ 增强（支持华东、左右等语义） |
| **用户画像** | ❌ | ✅ 自动记录偏好 |
| **智能推荐** | ❌ | ✅ 基于画像个性化推荐 |
| **相似商机** | ❌ | ✅ 智能匹配相似项目 |

---

## 🚀 快速开始

### 启动服务

```bash
# 方式1: 使用启动脚本
chmod +x start-phase2_2.sh
./start-phase2_2.sh

# 方式2: 手动启动
cd backend
source venv/bin/activate
pip install fastapi uvicorn pyjwt pydantic email-validator
python3 main_v2_2.py
```

### 访问API文档

在浏览器打开：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 📚 API文档

### 认证相关 API

#### 1. 用户注册

```http
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "password123",
  "full_name": "John Doe",
  "company_name": "ACME Corp"
}
```

**响应：**
```json
{
  "success": true,
  "message": "注册成功",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "email": "user@example.com",
      "username": "johndoe",
      "full_name": "John Doe",
      "company_name": "ACME Corp",
      "role": "member"
    }
  }
}
```

#### 2. 用户登录

```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "johndoe",
  "password": "password123"
}
```

#### 3. 获取用户信息（需要认证）

```http
GET /api/auth/me
Authorization: Bearer <token>
```

---

### 搜索 API

#### 智能搜索（支持语义理解）

```http
POST /api/search
Content-Type: application/json
Authorization: Bearer <token>  // 可选，不认证不记录画像

{
  "query": "华东地区的智慧城市项目",
  "page": 1,
  "page_size": 10
}
```

**响应：**
```json
{
  "total": 3,
  "ai_understanding": {
    "regions": ["江苏", "浙江", "上海"],
    "industries": ["智慧城市"],
    "budget_range": null,
    "purchaser_types": [],
    "keywords": [],
    "confidence": 0.85
  },
  "results": [
    {
      "opportunity": {
        "id": 4,
        "title": "江苏省智慧医疗平台建设",
        "region": "江苏",
        "industry": "医疗信息化",
        ...
      },
      "score": 0.3,
      "reason": "地区匹配(江苏)",
      "match_details": {
        "region_match": true,
        "industry_match": false,
        "budget_match": false,
        "purchaser_match": false,
        "keyword_match": 0
      }
    }
  ],
  "query_time_ms": 0.12,
  "ai_method": "enhanced_rules"
}
```

**支持的语义：**
- "华东" → 自动扩展为江苏、浙江、上海
- "100万左右" → 预算范围70-130万
- "500-800万" → 预算范围500-800万

---

### 机会池管理 API

#### 1. 添加到机会池

```http
POST /api/opportunity-pool/add
Authorization: Bearer <token>
Content-Type: application/json

{
  "opportunity_id": 1,
  "notes": "这个项目很有价值",
  "status": "new"
}
```

**状态选项：**
- `new` - 新增
- `evaluating` - 评估中
- `pursuing` - 跟进中
- `on_hold` - 暂停
- `won` - 已中标
- `lost` - 未中标
- `abandoned` - 已放弃

#### 2. 获取机会池列表

```http
GET /api/opportunity-pool/?status=new&page=1&page_size=10
Authorization: Bearer <token>
```

#### 3. 批量添加

```http
POST /api/opportunity-pool/batch-add
Authorization: Bearer <token>
Content-Type: application/json

{
  "opportunity_ids": [1, 2, 3, 4, 5]
}
```

---

### 推荐系统 API

#### 1. 每日个性化推荐

```http
GET /api/recommendations/daily?limit=10
Authorization: Bearer <token>
```

**响应：**
```json
{
  "success": true,
  "message": "为你推荐 5 个商机",
  "data": {
    "recommendations": [
      {
        "opportunity": {
          "id": 4,
          "title": "江苏省智慧医疗平台建设",
          "region": "江苏",
          "industry": "医疗信息化",
          ...
        },
        "score": 0.9,
        "reason": "地区偏好(江苏)、行业偏好(医疗信息化)",
        "recommendation_type": "content_based"
      }
    ],
    "total": 5
  }
}
```

#### 2. 获取相似商机

```http
GET /api/recommendations/similar/{opportunity_id}?limit=5
Authorization: Bearer <token>
```

#### 3. 查看用户画像

```http
GET /api/recommendations/profile
Authorization: Bearer <token>
```

**响应：**
```json
{
  "success": true,
  "message": "获取用户画像成功",
  "data": {
    "user_id": 1,
    "username": "sales01",
    "preferences": {
      "regions": [
        {"value": "江苏", "weight": 0.8, "count": 3},
        {"value": "上海", "weight": 0.5, "count": 1}
      ],
      "industries": [
        {"value": "医疗信息化", "weight": 0.9, "count": 2},
        {"value": "智慧城市", "weight": 0.5, "count": 1}
      ],
      "purchaser_types": [
        {"value": "政府", "weight": 0.3, "count": 2}
      ]
    },
    "stats": {
      "total_searches": 3,
      "total_adds": 2,
      "total_views": 5
    }
  }
}
```

#### 4. 获取某类别偏好

```http
GET /api/recommendations/preferences?tag_type=region&limit=5
Authorization: Bearer <token>
```

**tag_type选项：**
- `region` - 地区偏好
- `industry` - 行业偏好
- `purchaser_type` - 采购方偏好

#### 5. 提交推荐反馈

```http
POST /api/recommendations/feedback?opportunity_id=1&feedback=1&added_to_pool=true
Authorization: Bearer <token>
```

**feedback选项：**
- `1` - 喜欢
- `0` - 中立
- `-1` - 不喜欢

---

## 🧪 使用示例

### 完整工作流示例

#### Step 1: 注册并登录

```bash
# 注册
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "sales@company.com",
    "username": "sales01",
    "password": "pass123",
    "company_name": "Example Corp"
  }'

# 登录并获取token
TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "sales01", "password": "pass123"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])")
```

#### Step 2: 智能搜索（自动记录偏好）

```bash
# 搜索华东地区的智慧城市项目
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"query": "华东地区的智慧城市项目"}'
```

#### Step 3: 查看用户画像

```bash
curl -X GET "http://localhost:8000/api/recommendations/profile" \
  -H "Authorization: Bearer $TOKEN"
```

#### Step 4: 获取个性化推荐

```bash
curl -X GET "http://localhost:8000/api/recommendations/daily?limit=5" \
  -H "Authorization: Bearer $TOKEN"
```

#### Step 5: 添加到机会池

```bash
curl -X POST "http://localhost:8000/api/opportunity-pool/add" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "opportunity_id": 1,
    "notes": "预算匹配，值得跟进",
    "status": "new"
  }'
```

---

## 🎯 用户画像系统

### 如何工作

1. **搜索行为**
   - 每次搜索自动提取偏好
   - 地区、行业、预算、采购方类型
   - 权重随搜索次数增加

2. **添加到机会池**
   - 更高的权重（0.8-0.9）
   - 表示强烈偏好

3. **查看商机**
   - 较低权重（0.3-0.4）
   - 表示一般兴趣

### 偏好权重

- **地区偏好**
  - 搜索触发: 0.5
  - 添加到池: 0.8

- **行业偏好**
  - 搜索触发: 0.6
  - 添加到池: 0.9

- **采购方偏好**
  - 搜索触发: 0.3
  - 添加到池: 0.7

---

## 🔐 认证机制

### JWT Token结构

```json
{
  "sub": 1,           // 用户ID
  "username": "johndoe",
  "email": "john@example.com",
  "role": "member",   // member/admin/owner
  "exp": 1234567890   // 过期时间（7天）
}
```

### Token使用

所有需要认证的API请求都需要在Header中携带token：

```http
Authorization: Bearer <your_token_here>
```

---

## 📊 数据模型

### 用户画像数据结构

```python
{
  "user_id": 1,
  "regions": {
    "江苏": {"weight": 0.8, "count": 3},
    "上海": {"weight": 0.5, "count": 1}
  },
  "industries": {
    "医疗信息化": {"weight": 0.9, "count": 2},
    "智慧城市": {"weight": 0.5, "count": 1}
  },
  "purchaser_types": {
    "政府": {"weight": 0.3, "count": 2}
  },
  "budget_range": {
    "min": 1000000,
    "max": 5000000
  },
  "stats": {
    "total_searches": 3,
    "total_adds": 2,
    "total_views": 5
  }
}
```

---

## 🛠️ 技术架构

### 后端技术栈

```
FastAPI
├── Pydantic          # 数据验证
├── PyJWT            # JWT处理
├── Uvicorn          # ASGI服务器
└── Python 3.11+
```

### 推荐算法

**混合推荐策略：**
- **40% 基于内容推荐** - 匹配用户画像
- **30% 协同过滤** - 相似用户喜欢
- **30% 热门推荐** - 最近关注多

---

## 🧪 API测试

### 使用测试脚本

```bash
chmod +x test_phase2_2.sh
./test_phase2_2.sh
```

### 使用Swagger UI

1. 访问 http://localhost:8000/docs
2. 点击 `/api/auth/register` 展开API
3. 点击 "Try it out"
4. 填写请求体
5. 点击 "Execute"
6. 复制返回的 `access_token`
7. 点击页面顶部的 "Authorize" 按钮
8. 输入 `Bearer <token>`
9. 测试其他需要认证的API

---

## 📝 开发状态

### ✅ 已完成

- [x] 用户注册/登录
- [x] JWT认证中间件
- [x] 机会池CRUD API
- [x] 批量操作
- [x] 机会池统计
- [x] AI智能搜索（语义理解）
- [x] 用户画像系统
- [x] 行为追踪
- [x] 智能推荐引擎
- [x] 相似商机匹配
- [x] Swagger API文档

### 🚧 下一步计划

- [ ] PostgreSQL数据库集成
- [ ] 实时推荐更新
- [ ] A/B测试框架
- [ ] 推荐效果分析
- [ ] 用户反馈闭环

---

**Made with ❤️ using Best Minds methodology**
