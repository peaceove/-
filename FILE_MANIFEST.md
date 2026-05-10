# 📚 项目文件完全说明

## 📂 根目录文件

### 🔴 必须文件（核心功能）

| 文件 | 用途 | 状态 |
|------|------|------|
| `main.py` | FastAPI 主程序（后端入口） | ✅ 正常 |
| `app.py` | Streamlit 统一前端应用 | ✅ 正常 |
| `models.py` | SQLAlchemy ORM 数据库模型 | ✅ 正常 |
| `database.py` | 数据库连接配置 | ✅ 正常 |
| `schemas.py` | Pydantic 数据验证模型 | ✅ 正常 |
| `security.py` | 密码加密和 JWT 认证 | ✅ 正常 |
| `services.py` | 业务逻辑（ML 模型调用等） | ✅ 正常 |
| `init_db.py` | 数据库初始化脚本 | ✅ 正常 |
| `cognitive_health.db` | SQLite 数据库文件 | ✅ 正常 |

### 🟡 可选文件（旧版本，已被替代）

| 文件 | 原用途 | 替代品 | 建议 |
|------|-------|-------|------|
| `frontend.py` | 用户端（旧） | `app.py` | 可删除 |
| `admin_frontend.py` | 管理端（旧） | `app.py` | 可删除 |
| `check_db.py` | 数据库检查工具 | 无 | 可删除 |

### 🟢 工具脚本

| 文件 | 用途 | 使用方法 |
|------|------|--------|
| `start_all.sh` | 一键启动所有服务 | `./start_all.sh` |
| `check_system.sh` | 系统完整性检查 | `./check_system.sh` |

### 📖 文档文件

| 文件 | 用途 | 何时阅读 |
|------|------|--------|
| `README.md` | 项目总览 | 第一次了解项目 |
| `QUICK_START.md` | 详细启动指南 | 准备启动项目 |
| `QUICK_START_5MIN.md` | 5分钟快速版 | ⭐ **答辩前快速查阅** |
| `FINAL_CHECKLIST.md` | 项目完成清单 | 验证所有功能 |
| `README_FINAL.md` | 最终总结 | 答辩前复习 |

---

## 📂 routers 目录（后端路由）

### 🟢 必须文件

| 文件 | API 端点 | 功能 |
|------|---------|------|
| `auth.py` | `/register`, `/token` | 用户注册、登录 |
| `assessment.py` | `/predict_risk`, `/get_history` | 评估接口、历史查询 |
| `admin.py` | `/admin/*` | 管理端 API（6个端点） |
| `__init__.py` | 无 | Python 包标记 |

### 📋 admin.py 提供的 6 个 API

```
GET  /admin/customers
     ↳ 获取所有客户列表

GET  /admin/statistics/risk
     ↳ 风险分布统计

GET  /admin/alerts/high-risk-customers
     ↳ 高风险客户预警

GET  /admin/statistics/api-usage
     ↳ API 调用统计

GET  /admin/dashboard/latest-assessments
     ↳ 最新评估记录

POST /admin/users/{user_id}/set-role/{role}
     ↳ 用户角色管理
```

---

## 💾 数据库表说明

### users 表
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    province VARCHAR(100),
    city VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user',  ← 新增字段，区分 'user' 和 'admin'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

### assessment_history 表
```sql
CREATE TABLE assessment_history (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    basic_info JSON,  ← 基本信息（年龄、性别、教育年限等）
    lifestyle JSON,   ← 生活方式数据（25个维度）
    psychology JSON,  ← 心理健康数据
    risk_level VARCHAR(20),  ← 风险等级：正常健康/轻度/中度/重度
    assessment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
```

### api_usage_logs 表
```sql
CREATE TABLE api_usage_logs (
    id INTEGER PRIMARY KEY,
    endpoint VARCHAR(100),     ← API 端点 （如 /predict_risk）
    user_id INTEGER,
    status_code INTEGER,       ← HTTP 状态码 (200, 401, 500 等)
    call_timestamp TIMESTAMP,
    response_time_ms INTEGER,  ← 响应时间（毫秒）
    FOREIGN KEY (user_id) REFERENCES users(id)
)
```

---

## 🔧 配置文件

### pyproject.toml
- Python 依赖管理
- 项目元数据
- 包含所有必需的包（fastapi, streamlit, sqlalchemy 等）

### uv.lock
- 依赖版本锁定文件
- 用于确保环境一致性

### .python-version
- Python 版本指定
- 当前使用的 Python 版本

---

## 🚀 启动流程说明

### 方式 1：一键启动（推荐）
```bash
./start_all.sh
```

**脚本内容**：
- 激活虚拟环境
- 启动后端：`uvicorn main:app --reload --host 127.0.0.1 --port 8000`
- 启动前端：`streamlit run app.py --logger.level=warning`
- 显示服务地址

### 方式 2：手动启动
```bash
# 终端 1：后端
.venv/bin/uvicorn main:app --reload --host 127.0.0.1 --port 8000

# 终端 2：前端
.venv/bin/streamlit run app.py
```

---

## 📊 数据流向

```
┌─────────────────────────────────────────────┐
│       Streamlit 前端 (app.py)              │
│  - 用户界面（评估表单）                      │
│  - 管理界面（数据看板）                      │
└────────────────┬────────────────────────────┘
                 │ HTTP 请求
                 ↓
┌─────────────────────────────────────────────┐
│        FastAPI 后端 (main.py)              │
│  - 认证路由 (routers/auth.py)              │
│  - 评估路由 (routers/assessment.py)        │
│  - 管理路由 (routers/admin.py)             │
└────────────────┬────────────────────────────┘
                 │ SQL 查询
                 ↓
┌─────────────────────────────────────────────┐
│    SQLite 数据库 (cognitive_health.db)     │
│  - users 表                                 │
│  - assessment_history 表                    │
│  - api_usage_logs 表                        │
└─────────────────────────────────────────────┘
```

---

## 🎯 答辩时的文件引用

### 如果问"系统架构"
👉 查看：`main.py`, `routers/`, `app.py`

### 如果问"数据库设计"
👉 查看：`models.py`

### 如果问"如何运行"
👉 查看：`QUICK_START_5MIN.md`

### 如果问"权限管理"
👉 查看：`routers/admin.py`, `security.py`

### 如果问"To B 商业模式"
👉 查看：`routers/admin.py` 中的 API 统计功能

---

## 🔐 安全相关

### 敏感信息位置

| 内容 | 位置 | 部署前修改 |
|------|------|---------|
| JWT 密钥 | `security.py` | ✅ 必须改 |
| 管理员密码 | `init_db.py` | ✅ 必须改 |
| 数据库路径 | `database.py` | ✅ 生产环境改 |

### 部署前清单
```
[ ] 修改 security.py 中的 SECRET_KEY
[ ] 修改 init_db.py 中的管理员默认密码
[ ] 更换数据库为 PostgreSQL（可选）
[ ] 启用 HTTPS
[ ] 配置 CORS 白名单
```

---

## 📞 快速命令参考

```bash
# 启动相关
./start_all.sh                          # 一键启动
./check_system.sh                       # 系统检查

# 后端相关
.venv/bin/uvicorn main:app --reload    # 启动后端
http://127.0.0.1:8000/docs             # 查看 API 文档

# 前端相关
.venv/bin/streamlit run app.py         # 启动前端
streamlit cache clear                  # 清除缓存

# 数据库相关
.venv/bin/python init_db.py            # 初始化/重置数据库
sqlite3 cognitive_health.db            # 直接操作数据库

# 查看日志
tail -f backend.log                     # 后端日志
tail -f app.log                         # 前端日志
```

---

## 🎁 项目大小估计

```
代码行数：
  - main.py:        ~100 行
  - app.py:         ~850 行
  - models.py:      ~100 行
  - routers/:       ~800 行
  总计:             ~1800 行 (纯业务逻辑)

数据库大小：
  - 初始：          ~100 KB
  - 完整演示数据：  ~500 KB

内存占用：
  - 后端：          ~200 MB
  - 前端：          ~300 MB
  - 数据库：        <50 MB
```

---

## ✅ 文件完整性检查

所有必须文件的状态：

- ✅ main.py
- ✅ app.py
- ✅ models.py
- ✅ database.py
- ✅ schemas.py
- ✅ security.py
- ✅ services.py
- ✅ init_db.py
- ✅ routers/auth.py
- ✅ routers/assessment.py
- ✅ routers/admin.py
- ✅ cognitive_health.db
- ✅ start_all.sh
- ✅ check_system.sh
- ✅ QUICK_START.md
- ✅ QUICK_START_5MIN.md
- ✅ FINAL_CHECKLIST.md
- ✅ README_FINAL.md

**所有文件都已准备就绪！**

---

**现在可以按照 QUICK_START_5MIN.md 快速启动项目。** 🚀
