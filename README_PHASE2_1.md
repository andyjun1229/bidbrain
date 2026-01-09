# BidBrain Phase 2.1 - 完整版使用指南

> 🧠 智能商机发现平台 - 用户认证 + 机会池管理

---

## ✨ Phase 2.1 新功能

### 从Phase 2 Lite升级到Phase 2.1

| 功能 | Phase 2 Lite | Phase 2.1 |
|------|--------------|-----------|
| **用户认证** | ❌ | ✅ JWT注册/登录 |
| **机会池管理** | ❌ | ✅ 完整CRUD |
| **AI搜索** | ✅ | ✅ |
| **API文档** | 基础 | ✅ Swagger/ReDoc |

---

## 🚀 快速开始

### 启动服务

```bash
cd backend
source venv/bin/activate
pip install 'python-jose[cryptography]' 'passlib[bcrypt]'
python3 main_v2_1.py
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

**响应：** 同注册响应

#### 3. 获取用户信息（需要认证）

```http
GET /api/auth/me
Authorization: Bearer <token>
```

#### 4. 用户登出

```http
POST /api/auth/logout
Authorization: Bearer <token>
```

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

**响应：**
```json
{
  "success": true,
  "message": "获取机会池成功",
  "data": {
    "total": 5,
    "page": 1,
    "page_size": 10,
    "items": [
      {
        "id": 1,
        "opportunity_id": 1,
        "status": "new",
        "notes": "这个项目很有价值",
        "match_score": 0.0,
        "created_at": "2026-01-09T12:00:00",
        "updated_at": "2026-01-09T12:00:00",
        "opportunity": {
          "id": 1,
          "title": "北京市智慧城市建设项目（二期）",
          "region": "北京",
          "industry": "智慧城市",
          "budget": 5000000,
          "purchaser": "北京市人民政府",
          "deadline": "2026-02-01"
        }
      }
    ]
  }
}
```

#### 3. 更新机会池项

```http
PUT /api/opportunity-pool/{pool_item_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "status": "evaluating",
  "notes": "已与甲方取得联系，正在评估"
}
```

#### 4. 从机会池移除

```http
DELETE /api/opportunity-pool/{pool_item_id}
Authorization: Bearer <token>
```

#### 5. 批量添加到机会池

```http
POST /api/opportunity-pool/batch-add
Authorization: Bearer <token>
Content-Type: application/json

{
  "opportunity_ids": [1, 2, 3, 4, 5]
}
```

#### 6. 机会池统计

```http
GET /api/opportunity-pool/stats
Authorization: Bearer <token>
```

**响应：**
```json
{
  "success": true,
  "message": "获取统计成功",
  "data": {
    "total": 15,
    "by_status": {
      "new": 5,
      "evaluating": 3,
      "pursuing": 4,
      "won": 2,
      "lost": 1
    }
  }
}
```

---

### 搜索 API

#### 智能搜索

```http
POST /api/search
Content-Type: application/json

{
  "query": "华东地区的智慧城市项目",
  "page": 1,
  "page_size": 10
}
```

**响应：**
```json
{
  "total": 4,
  "ai_understanding": {
    "regions": ["江苏", "浙江", "上海"],
    "industries": ["智慧城市"],
    "budget_range": null,
    "confidence": 0.85
  },
  "results": [
    {
      "opportunity": {...},
      "score": 0.7,
      "reason": "地区匹配(江苏)、行业匹配(智慧城市)",
      "match_details": {
        "region_match": true,
        "industry_match": true,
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

#### Step 2: 搜索商机

```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "500万左右的智慧城市项目"}'
```

#### Step 3: 添加到机会池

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

#### Step 4: 查看机会池

```bash
curl -X GET "http://localhost:8000/api/opportunity-pool/" \
  -H "Authorization: Bearer $TOKEN"
```

#### Step 5: 更新状态

```bash
curl -X PUT "http://localhost:8000/api/opportunity-pool/1" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "evaluating",
    "notes": "已联系甲方，等待回复"
  }'
```

---

## 🔐 认证机制

### JWT Token结构

```json
{
  "sub": 1,           // 用户ID
  "username": "johndoe",
  "email": "john@example.com",
  "role": "member",   // member/admin/owner
  "exp": 1234567890   // 过期时间
}
```

### Token使用

所有需要认证的API请求都需要在Header中携带token：

```http
Authorization: Bearer <your_token_here>
```

### Token过期

- 默认有效期：7天
- 过期后需要重新登录
- 客户端应妥善存储token

---

## 📊 数据模型

### 用户模型

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 用户ID |
| email | string | 邮箱（唯一）|
| username | string | 用户名（唯一）|
| hashed_password | string | 密码哈希 |
| full_name | string | 真实姓名 |
| company_name | string | 公司名称 |
| role | string | 角色：member/admin/owner |
| is_active | bool | 是否激活 |
| is_verified | bool | 是否验证 |
| created_at | datetime | 创建时间 |

### 机会池模型

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 机会池项ID |
| opportunity_id | int | 商机ID |
| user_id | int | 用户ID |
| status | string | 状态：new/evaluating/... |
| notes | string | 备注 |
| match_score | float | 匹配分数 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

---

## 🛠️ 技术架构

### 后端技术栈

```
FastAPI 0.109.0
├── Pydantic 2.5.3        # 数据验证
├── python-jose           # JWT处理
├── passlib               # 密码哈希
├── uvicorn               # ASGI服务器
└── python 3.11+
```

### API设计原则

1. **RESTful设计** - 符合REST规范
2. **JWT认证** - 无状态认证
3. **统一响应格式** - success/message/data
4. **错误处理** - HTTP状态码 + 错误信息
5. **分页支持** - page/page_size参数

---

## 📝 开发状态

### ✅ 已完成

- [x] 用户注册/登录
- [x] JWT认证中间件
- [x] 机会池CRUD API
- [x] 批量操作
- [x] 机会池统计
- [x] AI智能搜索
- [x] Swagger API文档

### 🚧 开发中

- [ ] PostgreSQL数据库集成
- [ ] 用户画像系统
- [ ] 行为追踪
- [ ] 智能推荐引擎

---

## 🔮 下一步

### Phase 2.2 计划

1. **PostgreSQL集成**
   - 数据持久化
   - Alembic迁移
   - 数据关系

2. **用户画像系统**
   - 搜索历史记录
   - 点击行为追踪
   - 偏好标签提取

3. **智能推荐引擎**
   - 基于画像推荐
   - 协同过滤
   - 实时推送

---

## 📞 API测试

### 使用测试脚本

```bash
chmod +x test_phase2_1.sh
./test_phase2_1.sh
```

### 使用Swagger UI

1. 访问 http://localhost:8000/docs
2. 点击 `/api/auth/register` 展开API
3. 点击 "Try it out"
4. 填写请求体
5. 点击 "Execute"
6. 查看响应结果

---

**Made with ❤️ using Best Minds methodology**
