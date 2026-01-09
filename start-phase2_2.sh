#!/bin/bash

# BidBrain Phase 2.2 启动脚本

echo "═══════════════════════════════════════════════════════════"
echo "   🚀 启动 BidBrain Phase 2.2"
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
pip install -q fastapi uvicorn pyjwt pydantic email-validator

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   🎯 BidBrain Phase 2.2 已启动"
echo ""
echo "   API文档: http://localhost:8000/docs"
echo "   前端页面: 打开 prototype.html"
echo ""
echo "   按 Ctrl+C 停止服务"
echo "═══════════════════════════════════════════════════════════"
echo ""

# 启动服务
python3 main_v2_2.py
