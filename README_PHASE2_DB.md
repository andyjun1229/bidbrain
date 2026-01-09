# BidBrain Phase 2.2 + PostgreSQL - 数据库版使用指南

> 🧠 智能商机发现平台 - 用户画像 + 智能推荐 + PostgreSQL持久化

---

## ✨ PostgreSQL集成新功能

### 从内存版升级到数据库版

| 功能 | 内存版 (main_v2_2.py) | 数据库版 (main_db.py) |
|------|------------------------|---------------------|
| **数据存储** | 内存（重启丢失） | PostgreSQL（持久化） |
| **用户认证** | ✅ | ✅ JWT注册/登录 |
| **机会池管理** | ✅ | ✅ 完整CRUD |
| **用户画像** | ✅ 内存字典 | ✅ 数据库表 |
| **行为追踪** | ✅ 内存列表 | ✅ 数据库日志 |
| **搜索历史** | ❌ | ✅ 永久存储 |
| **推荐记录** | ❌ | ✅ 可追溯 |

---

## 🚀 快速开始

### 前置要求

1. **安装PostgreSQL**

```bash
# macOS
brew install postgresql@14
brew services start postgresql@14

# 创建数据库用户
createuser -s bidbrain
createdb -U bidbrain bidbrain
```

2. **安装Python依赖**

```bash
pip install fastapi uvicorn[standard] pydantic pydantic-settings pyjwt email-validator asyncpg sqlalchemy
```

### 初始化数据库

```bash
cd backend
python3 scripts/init_db.py
```

**输出：**
```
═══════════════════════════════════════════════════════════
   🗄️  BidBrain 数据库初始化
═══════════════════════════════════════════════════════════

数据库配置:
  主机: localhost:5432
  用户: bidbrain
  数据库: bidbrain

✓ 数据库 bidbrain 创建成功
✓ 所有表创建成功
✓ 创建了 10 个商机
✓ 创建了管理员账户: admin@bidbrain.com / admin123
```

### 启动服务

```bash
# 方式1: 使用启动脚本
chmod +x start-phase2-db.sh
./start-phase2-db.sh

# 方式2: 直接启动
cd backend
python3 main_db.py
```

### 访问API文档

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 📊 数据库架构

### 数据表设计

```sql
-- 用户表
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(200),
    preferences JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 商机表
CREATE TABLE opportunities (
    id SERIAL PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    region VARCHAR(100),
    industry VARCHAR(100),
    budget_amount FLOAT,
    purchaser VARCHAR(200),
    deadline TIMESTAMP,
    ...
);

-- 用户-商机关联表（机会池）
CREATE TABLE user_opportunities (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    opportunity_id INTEGER REFERENCES opportunities(id),
    status VARCHAR(20) DEFAULT 'new',
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 用户标签表（用户画像）
CREATE TABLE user_tags (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    tag_type VARCHAR(50),  -- region/industry/purchaser_type
    tag_value VARCHAR(100),
    weight FLOAT DEFAULT 1.0,
    count INTEGER DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 用户行为日志表
CREATE TABLE user_activities (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    activity_type VARCHAR(50),  -- search/view/add_pool
    activity_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

## 🧪 功能测试

### 运行测试脚本

```bash
chmod +x test_phase2_db.sh
./test_phase2_db.sh
```

### 测试覆盖

| 测试项 | 说明 |
|--------|------|
| 1. 健康检查 | 验证服务状态 |
| 2. 用户注册 | 创建新用户（存储到数据库） |
| 3. 用户登录 | JWT认证 |
| 4. 智能搜索 | AI理解并记录偏好 |
| 5. 添加机会池 | 数据库关联 |
| 6. 查看机会池 | 从数据库读取 |
| 7. 个性化推荐 | 基于数据库画像 |
| 8. 用户画像 | 查看偏好标签 |

---

## 📚 API使用示例

### 1. 注册用户

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@company.com",
    "username": "sales01",
    "password": "pass123",
    "company_name": "Sales Corp"
  }'
```

**数据库写入：**
```sql
INSERT INTO users (email, username, hashed_password) VALUES (...);
```

### 2. 智能搜索（记录画像）

```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"query": "华东地区的智慧城市项目"}'
```

**数据库写入：**
```sql
-- 记录行为日志
INSERT INTO user_activities (user_id, activity_type, activity_data)
VALUES (1, 'search', '{"query": "...", "ai_understanding": {...}}');

-- 更新用户画像
INSERT INTO user_tags (user_id, tag_type, tag_value, weight)
VALUES
  (1, 'region', '江苏', 0.5),
  (1, 'region', '浙江', 0.5),
  (1, 'region', '上海', 0.5),
  (1, 'industry', '智慧城市', 0.6);
```

### 3. 添加到机会池

```bash
curl -X POST "http://localhost:8000/api/opportunity-pool/add" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "opportunity_id": 1,
    "status": "new",
    "notes": "值得跟进"
  }'
```

**数据库写入：**
```sql
-- 添加到机会池
INSERT INTO user_opportunities (user_id, opportunity_id, status, notes)
VALUES (1, 1, 'new', '值得跟进');

-- 更新画像权重（更高权重）
UPDATE user_tags
SET weight = 0.8, count = count + 1
WHERE user_id = 1 AND tag_value = '江苏';
```

### 4. 获取个性化推荐

```bash
curl -X GET "http://localhost:8000/api/recommendations/daily?limit=5" \
  -H "Authorization: Bearer <token>"
```

**数据库查询：**
```sql
-- 获取用户画像
SELECT * FROM user_tags WHERE user_id = 1;

-- 匹配商机
SELECT o.*,
  (CASE WHEN o.region = '江苏' THEN 0.3 ELSE 0 END) +
  (CASE WHEN o.industry = '智慧城市' THEN 0.4 ELSE 0 END) AS score
FROM opportunities o
WHERE o.region = '江苏' OR o.industry = '智慧城市'
ORDER BY score DESC;
```

---

## 🔍 数据查询示例

### 查看用户画像

```sql
-- 查看某用户的所有偏好标签
SELECT
  tag_type,
  tag_value,
  weight,
  count
FROM user_tags
WHERE user_id = 1
ORDER BY weight DESC;
```

**结果：**
| tag_type | tag_value | weight | count |
|----------|-----------|--------|-------|
| region | 江苏 | 0.8 | 3 |
| industry | 医疗信息化 | 0.9 | 2 |
| region | 上海 | 0.5 | 1 |

### 查看用户行为历史

```sql
-- 查看最近10次搜索
SELECT
  activity_data->>'query' AS query,
  activity_data->'ai_understanding'->>'regions' AS regions,
  created_at
FROM user_activities
WHERE user_id = 1 AND activity_type = 'search'
ORDER BY created_at DESC
LIMIT 10;
```

### 查看机会池状态

```sql
-- 统计各状态商机数量
SELECT
  status,
  COUNT(*) AS count
FROM user_opportunities
WHERE user_id = 1
GROUP BY status;
```

---

## 🛠️ 数据库管理

### 备份数据库

```bash
pg_dump -U bidbrain -h localhost bidbrain > backup_$(date +%Y%m%d).sql
```

### 恢复数据库

```bash
psql -U bidbrain -h localhost bidbrain < backup_20260109.sql
```

### 查看表大小

```sql
SELECT
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

---

## 📈 性能优化

### 索引优化

```sql
-- 用户搜索索引
CREATE INDEX idx_user_tags_user_type ON user_tags(user_id, tag_type);
CREATE INDEX idx_user_activities_user_type ON user_activities(user_id, activity_type);

-- 商机搜索索引
CREATE INDEX idx_opportunities_region ON opportunities(region);
CREATE INDEX idx_opportunities_industry ON opportunities(industry);
CREATE INDEX idx_opportunities_deadline ON opportunities(deadline);

-- 机会池索引
CREATE INDEX idx_user_opportunities_user_status ON user_opportunities(user_id, status);
```

### 查询优化

```python
# 使用JOIN减少查询次数
async def get_opportunity_pool_with_details(user_id: int):
    query = (
        select(UserOpportunity, Opportunity)
        .join(Opportunity, UserOpportunity.opportunity_id == Opportunity.id)
        .where(UserOpportunity.user_id == user_id)
    )
    result = await db.execute(query)
    return result.all()
```

---

## 📝 开发状态

### ✅ 已完成

- [x] PostgreSQL数据库集成
- [x] SQLAlchemy ORM模型
- [x] 数据库初始化脚本
- [x] 用户认证（数据库版）
- [x] 机会池管理（数据库版）
- [x] 用户画像系统（数据库版）
- [x] 行为追踪（数据库版）
- [x] 智能推荐（基于数据库画像）
- [x] API测试脚本

### 🚧 计划中

- [ ] Alembic数据库迁移
- [ ] Redis缓存集成
- [ ] 查询性能优化
- [ ] 数据分析看板

---

## 🐛 常见问题

### Q: 启动时提示连接数据库失败

**A:** 检查PostgreSQL是否运行：
```bash
# 检查PostgreSQL状态
brew services list | grep postgresql

# 启动PostgreSQL
brew services start postgresql@14

# 检查数据库是否存在
psql -U bidbrain -h localhost -c "\l"
```

### Q: 初始化脚本失败

**A:** 检查数据库用户权限：
```bash
# 创建数据库用户
createuser -s bidbrain

# 设置密码
psql -U postgres
ALTER USER bidbrain WITH PASSWORD 'bidbrain_password';
```

### Q: 推荐结果不准确

**A:** 用户画像需要积累数据：
1. 多次搜索不同的地区和行业
2. 添加商机到机会池（权重更高）
3. 查看用户画像确认偏好已记录

---

**Made with ❤️ using Best Minds methodology**
