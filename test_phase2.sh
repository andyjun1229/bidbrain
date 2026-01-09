#!/bin/bash

# Phase 2 测试脚本

echo "═══════════════════════════════════════════════════════════"
echo "   🧪 BidBrain Phase 2 测试"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 测试1: 健康检查
echo "📍 测试1: 健康检查"
echo "   GET /health"
echo ""
curl -s http://localhost:8000/health | python3 -m json.tool
echo ""
echo ""

# 测试2: 华东地区（Phase 1不支持，Phase 2应该支持）
echo "📍 测试2: 华东地区智慧城市"
echo "   查询: \"华东地区的智慧城市项目\""
echo ""
echo "   Phase 1: ❌ 不理解'华东'"
echo "   Phase 2: ✅ 应该展开为江苏/浙江/上海"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "华东地区的智慧城市项目"}' | python3 -m json.tool | head -60
echo ""
echo ""

# 测试3: 预算范围（"左右"）
echo "📍 测试3: 预算范围理解"
echo "   查询: \"500万左右的项目\""
echo ""
echo "   Phase 1: ❌ 只匹配精确500万"
echo "   Phase 2: ✅ 应该理解为450-550万"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "500万左右的项目"}' | python3 -m json.tool | head -60
echo ""
echo ""

# 测试4: 语义理解
echo "📍 测试4: 语义理解"
echo "   查询: \"政府办公自动化\""
echo ""
echo "   Phase 1: ❌ 只匹配关键词"
echo "   Phase 2: ✅ 应该理解语义"
echo ""
curl -s -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "政府办公自动化系统"}' | python3 -m json.tool | head -60
echo ""
echo ""

# 测试5: 统计信息
echo "📍 测试5: 系统状态"
echo "   GET /api/stats"
echo ""
curl -s http://localhost:8000/api/stats | python3 -m json.tool
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "   ✅ 测试完成"
echo "═══════════════════════════════════════════════════════════"
