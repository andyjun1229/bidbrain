#!/bin/bash

# BidBrain Magic Demo 启动脚本

echo "🧠 BidBrain Magic Demo 启动中..."
echo ""

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到Python3，请先安装Python"
    exit 1
fi

# 进入后端目录
cd backend

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖..."
pip install -r requirements-demo.txt -q

# 启动服务
echo ""
echo "✅ 启动服务..."
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   🧠 BidBrain Magic Demo"
echo "   智能商机发现平台"
echo ""
echo "   📍 API文档: http://localhost:8000/docs"
echo "   📍 前端页面: 在浏览器打开 prototype.html"
echo ""
echo "   按 Ctrl+C 停止服务"
echo "═══════════════════════════════════════════════════════════"
echo ""

python3 main.py
