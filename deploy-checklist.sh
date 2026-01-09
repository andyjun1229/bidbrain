#!/bin/bash

# BidBrain 快速部署检查清单

echo "═══════════════════════════════════════════════════════════"
echo "   🚀 BidBrain 部署前检查"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 检查Git
echo "1️⃣  检查Git仓库状态..."
if git rev-parse --git-dir > /dev/null 2>&1; then
    echo "   ✓ Git已初始化"
else
    echo "   ❌ 需要初始化Git: git init"
fi
echo ""

# 检查环境变量文件
echo "2️⃣  检查环境变量配置..."
if [ -f "backend/.env" ]; then
    echo "   ✓ .env文件存在"
    if grep -q "SECRET_KEY=your-secret-key-change" backend/.env 2>/dev/null; then
        echo "   ⚠️  警告: SECRET_KEY未修改"
    fi
else
    echo "   ❌ 缺少backend/.env文件"
    echo "   复制: cp backend/.env.example backend/.env"
fi
echo ""

# 检查部署文件
echo "3️⃣  检查部署配置文件..."
files=("backend/Dockerfile" "backend/render.yaml" "backend/requirements-deploy.txt")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "   ✓ $file"
    else
        echo "   ❌ 缺少 $file"
    fi
done
echo ""

# 测试本地运行
echo "4️⃣  本地运行测试..."
echo "   运行以下命令测试:"
echo "   cd backend && python3 main_v2_2.py"
echo ""

# Git仓库状态
if git rev-parse --git-dir > /dev/null 2>&1; then
    echo "5️⃣  Git状态:"
    git status --short
    echo ""
fi

echo "═══════════════════════════════════════════════════════════"
echo "   📋 下一步操作"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "【免费部署方案 - 15分钟】"
echo "1. 推送代码到GitHub"
echo "2. 在 Render.com 创建Web Service"
echo "3. 在 Supabase.com 创建数据库"
echo "4. 更新前端API地址"
echo ""
echo "详细步骤请查看: DEPLOYMENT.md"
echo ""
