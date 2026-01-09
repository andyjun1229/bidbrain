#!/bin/bash

# BidBrain Phase 2.1 完整测试

echo "═══════════════════════════════════════════════════════════"
echo "   🧪 BidBrain Phase 2.1 完整测试"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 测试1: 用户注册
echo "📍 测试1: 用户注册"
echo "   POST /api/auth/register"
echo ""
curl -s -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "test123456",
    "full_name": "测试用户",
    "company_name": "测试公司"
  }' | python3 -m json.tool
echo ""
echo ""

# 测试2: 用户登录
echo "📍 测试2: 用户登录"
echo "   POST /api/auth/login"
echo ""
LOGIN_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "test123456"
  }')

echo "$LOGIN_RESPONSE" | python3 -m json.tool

# 提取token
TOKEN=$(echo "$LOGIN_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])")
echo ""
echo "🔑 获得Token: ${TOKEN:0:50}..."
echo ""
echo ""

# 测试3: 获取用户信息（需要认证）
echo "📍 测试3: 获取用户信息（需要认证）"
echo "   GET /api/auth/me"
echo "   Authorization: Bearer $TOKEN"
echo ""
curl -s -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试4: 添加到机会池
echo "📍 测试4: 添加商机到机会池（需要认证）"
echo "   POST /api/opportunity-pool/add"
echo ""
curl -s -X POST "http://localhost:8000/api/opportunity-pool/add" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "opportunity_id": 1,
    "notes": "这个项目很有价值，需要跟进",
    "status": "new"
  }' | python3 -m json.tool
echo ""
echo ""

# 测试5: 获取机会池
echo "📍 测试5: 获取机会池列表（需要认证）"
echo "   GET /api/opportunity-pool/"
echo ""
curl -s -X GET "http://localhost:8000/api/opportunity-pool/" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool | head -50
echo ""
echo ""

# 测试6: 机会池统计
echo "📍 测试6: 获取机会池统计（需要认证）"
echo "   GET /api/opportunity-pool/stats"
echo ""
curl -s -X GET "http://localhost:8000/api/opportunity-pool/stats" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试7: 智能搜索
echo "📍 测试7: AI智能搜索（华东地区）"
echo "   POST /api/search"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "华东地区的智慧城市项目"}' | python3 -m json.tool | head -80
echo ""
echo ""

# 测试8: API文档
echo "📍 测试8: API文档"
echo "   访问 http://localhost:8000/docs 查看完整API文档"
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "   ✅ Phase 2.1 测试完成"
echo ""
echo "   🔑 Token保存到环境变量: \$TOKEN"
echo "═══════════════════════════════════════════════════════════"
