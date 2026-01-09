#!/bin/bash

# BidBrain Phase 2.2 完整功能测试

echo "═══════════════════════════════════════════════════════════"
echo "   🧪 BidBrain Phase 2.2 完整功能测试"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 测试1: 系统状态
echo "📍 测试1: 系统健康检查"
echo ""
curl -s http://localhost:8000/health | python3 -m json.tool
echo ""
echo ""

# 测试2: 用户注册
echo "📍 测试2: 用户注册"
echo ""
curl -s -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "sales@company.com",
    "username": "sales01",
    "password": "pass123",
    "company_name": "Example Corp"
  }' | python3 -m json.tool
echo ""
echo ""

# 获取token
echo "📍 测试3: 用户登录并获取Token"
echo ""
TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "sales01", "password": "pass123"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])")

echo "Token获取成功: ${TOKEN:0:50}..."
echo ""
echo ""

# 测试4: 智能搜索（带认证，触发用户画像记录）
echo "📍 测试4: 智能搜索 - 华东地区智慧城市"
echo "   （会记录用户偏好：华东地区、智慧城市）"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"query": "华东地区的智慧城市项目"}' | python3 -m json.tool | head -60
echo ""
echo ""

# 测试5: 智能搜索（记录行业偏好）
echo "📍 测试5: 智能搜索 - 医疗信息化"
echo "   （会记录用户偏好：医疗信息化）"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"query": "江苏的医疗信息化项目"}' | python3 -m json.tool | head -60
echo ""
echo ""

# 测试6: 添加到机会池
echo "📍 测试6: 添加商机到机会池"
echo ""
curl -s -X POST "http://localhost:8000/api/opportunity-pool/add" \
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
curl -s "http://localhost:8000/api/opportunity-pool/" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试8: 每日推荐
echo "📍 测试8: 每日个性化推荐"
echo "   （基于刚才的搜索记录，推荐匹配的商机）"
echo ""
curl -s "http://localhost:8000/api/recommendations/daily?limit=3" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试9: 用户画像
echo "📍 测试9: 查看用户画像"
echo "   （展示系统记录的用户偏好）"
echo ""
curl -s "http://localhost:8000/api/recommendations/profile" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试10: 相似商机
echo "📍 测试10: 获取相似商机"
echo ""
curl -s "http://localhost:8000/api/recommendations/similar/1?limit=3" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""
echo ""

# 测试11: 统计信息
echo "📍 测试11: 系统统计"
echo ""
curl -s http://localhost:8000/api/stats | python3 -m json.tool
echo ""
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "   ✅ Phase 2.2 测试完成"
echo ""
echo "   🎯 新功能演示："
echo "   ✓ 用户认证（JWT注册/登录）"
echo "   ✓ 机会池管理（完整CRUD）"
echo "   ✓ 智能搜索（理解华东、左右等语义）"
echo "   ✓ 用户画像（自动记录偏好）"
echo "   ✓ 每日推荐（个性化推荐）"
echo "   ✓ 相似商机（基于特征匹配）"
echo ""
echo "   📊 功能流程："
echo "   1. 注册/登录 → 获取Token"
echo "   2. 搜索 → 系统记录你的偏好"
echo "   3. 添加到机会池 → 更新画像权重"
echo "   4. 查看推荐 → 基于画像推荐"
echo "═══════════════════════════════════════════════════════════"
