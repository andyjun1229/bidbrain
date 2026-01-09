#!/bin/bash

# BidBrain Phase 2.2 + PostgreSQL 启动脚本

echo "═══════════════════════════════════════════════════════════"
echo "   🚀 启动 BidBrain Phase 2.2 + PostgreSQL"
echo "═══════════════════════════════════════════════════════════"
echo ""

cd backend

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "检查依赖..."
pip install -q fastapi uvicorn[standard] pydantic pydantic-settings pyjwt email-validator asyncpg sqlalchemy

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   📋 启动前检查"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 检查PostgreSQL
echo "检查PostgreSQL连接..."
if ! psql -h localhost -U bidbrain -d bidbrain -c "SELECT 1;" &>/dev/null; then
    echo "⚠️  PostgreSQL连接失败"
    echo ""
    echo "请确保PostgreSQL已安装并运行："
    echo "  1. 安装PostgreSQL: brew install postgresql@14"
    echo "  2. 启动服务: brew services start postgresql@14"
    echo "  3. 创建数据库: createdb -U bidbrain bidbrain"
    echo ""
    echo "或运行初始化脚本:"
    echo "  python3 scripts/init_db.py"
    echo ""
    read -p "是否继续启动服务? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ PostgreSQL连接成功"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   🎯 BidBrain Phase 2.2 + PostgreSQL 已启动"
echo ""
echo "   API文档: http://localhost:8000/docs"
echo "   前端页面: 打开 prototype.html"
echo ""
echo "   按 Ctrl+C 停止服务"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 启动服务
python3 main_db.py
