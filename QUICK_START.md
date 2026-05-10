# 快速开始指南

## 环境准备

```bash
# 1. 进入项目目录
cd /Users/gx/insurance_backend

# 2. 激活虚拟环境
source .venv/bin/activate

# 3. （可选）安装依赖（首次或新增依赖时）
pip install -r requirements.txt

# 4. 配置密钥（复制示例后编辑）
cp .env.example .env
# 编辑 .env：SECRET_KEY、COZE_TOKEN、COZE_BOT_ID（勿提交 .env 到版本库）
```

## 一键启动（推荐）

```bash
chmod +x start_all.sh
./start_all.sh
```

- 后端 API：http://127.0.0.1:8000
- 统一前端（用户端 + 管理端）：http://localhost:8501

在统一前端侧边栏选择身份后登录。

---

## 手动启动（等价拆分）

### 终端 1：后端服务
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 终端 2：统一前端
```bash
streamlit run app.py
# 访问：http://localhost:8501
```

---

## 演示账户

### 普通用户账户
- **账号**：user001
- **密码**：123456
- **功能**：进行健康评估、查看个人档案、编辑个人信息

### 管理员账户
- **账号**：admin
- **密码**：admin123
- **功能**：查看所有客户、风险分析、预警、API 统计

---

## 功能测试

### 1. 测试统一登录流程

```
步骤：
1. 打开统一前端应用 (app.py / http://localhost:8501)
2. 在侧边栏选择身份（普通用户 / 管理员）
3. 输入账号和密码登录
4. 登录后自动进入对应界面
```

**预期效果：**
- 登录界面简洁统一
- 普通用户登录后显示评估与档案界面
- 管理员登录后显示管理看板

### 2. 测试个人信息编辑

```
步骤：
1. 使用普通用户账号登录 (user001/123456)
2. 在主页面点击"个人信息"展开框
3. 编辑真实姓名和联系电话
4. 点击"保存修改"按钮
5. 刷新页面验证信息是否保存
```

**预期效果：**
- 显示当前账户信息
- 支持编辑姓名和电话
- 点击保存后立即更新显示

### 3. 测试管理界面悬停效果

```
步骤：
1. 使用管理员账号登录 (admin/admin123)
2. 进入"风险看板"标签页
3. 将鼠标悬停在以下元素上：
   - 数字卡片（总客户数、总评估次数等）
   - 图表区域（饼图、柱状图）
   - 数据表格行
   - 按钮和输入框
```

**预期效果：**
- 卡片向上浮起并放大，数字放大
- 图表有阴影增强效果
- 表格行高亮显示
- 按钮和输入框有平滑过渡效果
- 所有动画流畅自然

### 4. 测试认知健康评估

```
步骤：
1. 使用普通用户账号登录
2. 填入 25 维问卷信息（年龄、性别、受教育年限、各项心理量表等）
3. 提交评估
4. 查看本地模型预测的认知等级和 Coze AI 干预建议
```

**预期效果：**
- 本地模型返回"正常健康"、"轻度风险"等评级及概率
- Coze 返回个性化的干预建议文案
- 评估结果自动存入历史记录

---

## 数据库验证

### 检查数据库结构

```bash
# 进入 Python 环境
python3

# 检查用户表
from database import Base, engine
from models import User

# 查看表结构
print(User.__table__.columns)

# 应该包含：
# - id
# - username
# - hashed_password
# - real_name
# - phone
# - role
# - created_at
# - assessments（关系）
```

---

## 故障排除

### 问题 1：个人信息无法保存

```bash
# 检查 API 是否正确运行
curl -X PUT http://127.0.0.1:8000/profile/update \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"real_name": "张三", "phone": "13800138000"}'
```

### 问题 2：管理界面样式不显示

```bash
# 清除浏览器缓存
# 或在浏览器按 Ctrl+Shift+R 强制刷新
```

### 问题 3：管理员检测不工作

```bash
# 确认数据库中 admin 用户的 role 字段为 "admin"
python3
from database import SessionLocal
from models import User

db = SessionLocal()
admin = db.query(User).filter(User.username == "admin").first()
print(f"Admin role: {admin.role}")  # 应该输出 "admin"
```

### 问题 4：本地模型未加载

默认会从项目内 **`model_assets/best_classification_pipeline_25.pkl`** 加载（可将 `.pkl` 放到该目录）。

```bash
# 确认默认路径下是否有模型文件
ls -la model_assets/best_classification_pipeline_25.pkl

# 或指定任意路径
export MODEL_PATH="/your/pipeline.pkl"
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

也可调用 **`GET /health`** 查看 `has_local_model` 与 `model_path`。

**说明**：`scikit-learn` / `joblib` 版本需与训练该 `.pkl` 时一致，否则可能无法反序列化（见 `requirements.txt` 注释）。

### 问题 5：Coze AI 接口调用失败

- 确认 `COZE_TOKEN` 和 `COZE_BOT_ID` 环境变量已设置
- 去 Coze 平台确认 Bot 已发布且勾选了 "Bot as API"
- 检查网络连通性和账号额度

---

## 技术联系

有任何问题或需要进一步优化，请随时联系技术团队！

**最后修改**：2026-05-09
**版本**：2.0
