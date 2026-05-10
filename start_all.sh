#!/bin/bash

# 启动脚本：启动后端和统一的前端应用

echo "🚀 启动认知健康管理平台全套服务..."
echo ""

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "❌ 虚拟环境不存在，请先运行: python3 -m venv .venv"
    exit 1
fi

echo "✅ 虚拟环境检查完成"
echo ""

# 设置后台运行
trap 'kill $(jobs -p) 2>/dev/null' EXIT

echo "📍 启动 FastAPI 后端服务（端口 8000）..."
.venv/bin/uvicorn main:app --reload --host 127.0.0.1 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!
sleep 2
echo "   ✅ 后端进程 PID: $BACKEND_PID"

echo ""
echo "📍 启动统一前端应用（用户端 + 管理端）（端口 8501）..."
.venv/bin/streamlit run app.py --logger.level=warning > app.log 2>&1 &
APP_PID=$!
sleep 2
echo "   ✅ 前端进程 PID: $APP_PID"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 所有服务已启动！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📱 服务地址："
echo "   🏥 后端 API：        http://127.0.0.1:8000"
echo "   🌐 统一应用：       http://localhost:8501"
echo ""
echo "🔍 查看日志："
echo "   后端：   tail -f backend.log"
echo "   前端：   tail -f app.log"
echo ""
echo "📝 使用说明："
echo "   1. 打开 http://localhost:8501"
echo "   2. 在侧边栏选择身份：普通用户 or 管理员"
echo "   3. 输入账号和密码登录"
echo ""
echo "🔑 演示账户："
echo "   管理员：admin / admin123"
echo "   用户：任意用户名，自己注册"
echo ""
echo "🛑 要停止所有服务，按 Ctrl+C"
echo ""

# 保持脚本运行
wait

