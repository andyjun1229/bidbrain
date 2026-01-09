#!/bin/bash

# BidBrain Phase 2 启动脚本

echo "🧠 BidBrain Phase 2 启动中..."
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

# 检查.env文件
if [ ! -f ".env" ]; then
    echo "📝 创建.env配置文件..."
    cat > .env << 'EOF'
# OpenAI API配置（可选，不填则使用规则引擎）
OPENAI_API_KEY=

# 数据库配置（Phase 2后期使用）
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=bidbrain
POSTGRES_PASSWORD=bidbrain_password
POSTGRES_DB=bidbrain

# Redis配置（可选）
REDIS_HOST=localhost
REDIS_PORT=6379
EOF
    echo "✅ .env文件已创建"
    echo "   如需使用OpenAI API，请在.env中添加OPENAI_API_KEY"
fi

# 安装依赖
echo "📥 安装Phase 2依赖..."
echo "   (这可能需要几分钟，因为要下载sentence-transformers模型)"
pip install -r requirements-phase2.txt -q

# 启动服务
echo ""
echo "✅ 启动服务..."
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   🧠 BidBrain - Phase 2"
echo "   智能商机发现平台 - AI驱动版"
echo ""
echo "   ✨ 新功能："
echo "   - OpenAI GPT-4 意图理解"
echo "   - 向量搜索（sentence-transformers）"
echo "   - 混合搜索算法"
echo ""
echo "   📍 API文档: http://localhost:8000/docs"
echo "   📍 前端页面: 在浏览器打开 prototype.html"
echo ""
echo "   按 Ctrl+C 停止服务"
echo "═══════════════════════════════════════════════════════════"
echo ""

python3 main_v2.py
