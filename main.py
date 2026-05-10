from pathlib import Path

from sqlalchemy import text

try:
    from dotenv import load_dotenv

    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    else:
        print("⚠️  未找到 .env 文件，请从 .env.example 复制并填入密钥。", flush=True)
except ImportError:
    print(
        "⚠️  未安装 python-dotenv，将仅从系统环境变量读取配置。\n"
        "   安装: pip install python-dotenv  (或从 requirements.txt 安装)",
        flush=True,
    )

from fastapi import FastAPI
from database import engine, Base, run_startup_migrations
from routers import auth, assessment, admin

Base.metadata.create_all(bind=engine)
run_startup_migrations()

app = FastAPI(title="认知健康综合管理平台 API", version="2.0")

app.include_router(auth.router)
app.include_router(assessment.router)
app.include_router(admin.router)


@app.get("/")
def read_root():
    return {"message": "🧠 认知健康管理平台后端服务已就绪！欢迎调用。"}


@app.get("/health")
def health():
    import database as db_mod
    import services as svc_mod

    ok_db = True
    try:
        with db_mod.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        ok_db = False

    return {
        "status": "ok" if ok_db else "degraded",
        "database": ok_db,
        "has_local_model": svc_mod.HAS_LOCAL_MODEL,
        "model_path": svc_mod.MODEL_PATH,
    }
