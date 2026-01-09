#!/bin/bash

# BidBrain Phase 2.2 + PostgreSQL 功能测试

echo "═══════════════════════════════════════════════════════════"
echo "   🧪 BidBrain Phase 2.2 + PostgreSQL 功能测试"
echo "═══════════════════════════════════════════════════════════"
echo ""

BASE_URL="http://localhost:8000"

# 测试1: 系统状态
echo "📍 测试1: 系统健康检查"
echo ""
curl -s $BASE_URL/health | python3 -m json.tool
echo ""
echo ""

# 测试2: 用户注册
echo "📍 测试2: 用户注册"
echo ""
REGISTER_RESPONSE=$(curl -s -X POST "$BASE_URL/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testdb@company.com",
    "username": "testdb",
    "password": "pass123",
    "company_name": "Test DB Corp"
  }')

echo "$REGISTER_RESPONSE" | python3 -m json.tool
echo ""
echo ""

# 提取token
TOKEN=$(echo "$REGISTER_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])" 2>/dev/null)

if [ -z "$TOKEN" ]; then
    echo "❌ 注册失败，可能用户已存在"
    echo "尝试登录..."
    echo ""

    # 测试3: 用户登录
    echo "📍 测试3: 用户登录并获取Token"
    echo ""
    LOGIN_RESPONSE=$(curl -s -X POST "$BASE_URL/api/auth/login" \
      -H "Content-Type: application/json" \
      -d '{"username": "testdb", "password": "pass123"}')

    echo "$LOGIN_RESPONSE" | python3 -m json.tool
    echo ""

    TOKEN=$(echo "$LOGIN_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])" 2>/dev/null)
fi

if [ -n "$TOKEN" ]; then
    echo "✓ Token获取成功: ${TOKEN:0:50}..."
    echo ""
    echo ""

    # 测试4: 智能搜索（带认证，触发用户画像记录）
    echo "📍 测试4: 智能搜索 - 华东地区智慧城市"
    echo "   （会记录用户偏好：华东地区、智慧城市）"
    echo ""
    curl -s -X POST "$BASE_URL/api/search" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer $TOKEN" \
      -d '{"query": "华东地区的智慧城市项目"}' | python3 -m json.tool | head -60
    echo ""
    echo ""

    # 测试5: 智能搜索（记录行业偏好）
    echo "📍 测试5: 智能搜索 - 医疗信息化"
    echo "   （会记录用户偏好：医疗信息化）"
    echo ""
    curl -s -X POST "$BASE_URL/api/search" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer $TOKEN" \
      -d '{"query": "江苏的医疗信息化项目"}' | python3 -m json.tool | head -60
    echo ""
    echo ""

    # 测试6: 添加到机会池
    echo "📍 测试6: 添加商机到机会池"
    echo ""
    curl -s -X POST "$BASE_URL/api/opportunity-pool/add" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer $TOKEN" \
      -d '{
        "opportunity_id": 1,
        "notes": "这个项目很有价值，值得跟进",
        "status": "new"
      }' | python3 -m json.tool
    echo ""
    echo ""

    # 测试7: 查看机会池
    echo "📍 测试7: 查看机会池"
    echo ""
    curl -s "$BASE_URL/api/opportunity-pool/" \
      -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
    echo ""
    echo ""

    # 测试8: 每日推荐
    echo "📍 测试8: 每日个性化推荐"
    echo "   （基于刚才的搜索记录，推荐匹配的商机）"
    echo ""
    curl -s "$BASE_URL/api/recommendations/daily?limit=3" \
      -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
    echo ""
    echo ""

    # 测试9: 用户画像
    echo "📍 测试9: 查看用户画像"
    echo "   （展示系统记录的用户偏好）"
    echo ""
    curl -s "$BASE_URL/api/recommendations/profile" \
      -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
    echo ""
    echo ""

    # 测试10: 机会池统计
    echo "📍 测试10: 机会池统计"
    echo ""
    curl -s "$BASE_URL/api/opportunity-pool/stats" \
      -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
    echo ""
    echo ""
fi

# 测试11: 统计信息
echo "📍 测试11: 系统统计"
echo ""
curl -s $BASE_URL/api/stats | python3 -m json.tool
echo ""
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "   ✅ Phase 2.2 + PostgreSQL 测试完成"
echo ""
echo "   🎯 数据库功能演示："
echo "   ✓ 用户认证（JWT注册/登录）"
echo "   ✓ 机会池管理（完整CRUD）"
echo "   ✓ 智能搜索（理解华东、左右等语义）"
echo "   ✓ 用户画像（自动记录偏好到数据库）"
echo "   ✓ 每日推荐（基于数据库画像个性化推荐）"
echo "   ✓ PostgreSQL数据持久化"
echo ""
echo "   📊 功能流程："
echo "   1. 注册/登录 → 数据库存储用户信息"
echo "   2. 搜索 → 数据库记录偏好标签"
echo "   3. 添加到机会池 → 数据库存储并更新画像"
echo "   4. 查看推荐 → 从数据库读取画像并推荐"
echo "═══════════════════════════════════════════════════════════"
