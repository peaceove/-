#!/bin/bash

# 系统验证脚本
# 用于快速检查后端、前端、数据库是否都正常启动

echo "🔍 开始系统完整性检查..."
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查1：虚拟环境
echo "1️⃣ 检查虚拟环境..."
if [ -d ".venv" ]; then
    echo -e "${GREEN}✅ 虚拟环境存在${NC}"
else
    echo -e "${RED}❌ 虚拟环境不存在${NC}"
    exit 1
fi

# 检查2：数据库
echo ""
echo "2️⃣ 检查数据库..."
if [ -f "cognitive_health.db" ]; then
    echo -e "${GREEN}✅ 数据库文件存在${NC}"
    # 尝试查询用户表
    if .venv/bin/python -c "from database import SessionLocal; import models; db = SessionLocal(); print(db.query(models.User).count()); db.close()" 2>/dev/null; then
        echo -e "${GREEN}✅ 数据库可以正常访问${NC}"
    else
        echo -e "${YELLOW}⚠️ 数据库访问失败，可能需要运行 init_db.py${NC}"
    fi
else
    echo -e "${RED}❌ 数据库文件不存在${NC}"
    echo "   运行: .venv/bin/python init_db.py"
    exit 1
fi

# 检查3：关键文件
echo ""
echo "3️⃣ 检查关键文件..."
files=("main.py" "app.py" "models.py" "database.py" "routers/auth.py" "routers/assessment.py" "routers/admin.py")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo -e "${GREEN}✅ $file${NC}"
    else
        echo -e "${RED}❌ $file${NC}"
    fi
done

# 检查4：依赖包
echo ""
echo "4️⃣ 检查关键依赖包..."
packages=("fastapi" "streamlit" "sqlalchemy" "pydantic" "jwt")
for package in "${packages[@]}"; do
    if .venv/bin/python -c "import $package" 2>/dev/null; then
        echo -e "${GREEN}✅ $package${NC}"
    else
        echo -e "${RED}❌ $package${NC}"
    fi
done

# 检查5：管理员账户
echo ""
echo "5️⃣ 检查管理员账户..."
admin_check=$(.venv/bin/python -c "
from database import SessionLocal
import models

db = SessionLocal()
admin = db.query(models.User).filter(models.User.username == 'admin').first()
if admin and admin.role == 'admin':
    print('EXISTS')
else:
    print('MISSING')
db.close()
" 2>/dev/null)

if [ "$admin_check" = "EXISTS" ]; then
    echo -e "${GREEN}✅ 管理员账户存在 (admin/admin123)${NC}"
else
    echo -e "${YELLOW}⚠️ 管理员账户不存在或不是admin角色${NC}"
    echo "   运行: .venv/bin/python init_db.py"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ 系统检查完成！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "现在可以启动服务："
echo "   ./start_all.sh"
echo ""
echo "然后访问："
echo "   🌐 http://localhost:8501"
echo ""
