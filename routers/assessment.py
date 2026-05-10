from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
import json  # 用于将概率数组转成字符串存入 SQLite
import time
import database, models, schemas, security, services
from routers.auth import get_current_user_from_db

# 💡 去掉了 prefix="/api"，让它和前端直连，标签也换成医疗级的
router = APIRouter(
    tags=["智能认知健康评估"]
)


def _history_response(row: models.AssessmentHistory) -> schemas.HistoryResponse:
    probs: List[float] = []
    if row.probabilities:
        try:
            parsed = json.loads(row.probabilities)
            if isinstance(parsed, list):
                probs = [float(x) for x in parsed]
        except (json.JSONDecodeError, TypeError, ValueError):
            probs = []
    return schemas.HistoryResponse(
        id=row.id,
        created_at=row.created_at,
        risk_evaluation=row.risk_evaluation or "",
        cesd10=row.cesd10,
        probabilities=probs,
        ai_analysis=row.ai_analysis,
    )


# 【核心接口 1】提交 25 维问卷并调用 AI
@router.post("/predict_risk", response_model=schemas.AssessmentResponse)
async def create_assessment(
        data: schemas.AssessmentCreate,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user_from_db)
):
    start_time = time.time()
    try:
        # 1. 呼叫 services 里的"双擎大脑"（本地 MLP 预测 + Coze 建议）
        coze_uid = f"{current_user.id}_{current_user.username}"
        result = await services.evaluate_cognitive_health(data.model_dump(), coze_uid)

        # 2. 将这次包含 25 个特征的体检报告存入数据库（不再覆盖，每次都新增，方便追踪趋势）
        new_record = models.AssessmentHistory(
            owner_id=current_user.id,
            # --- 基础与生理特征 ---
            age=data.age, ragender=data.ragender, education_years=data.education_years,
            city=data.city, province=data.province, rural2=data.rural2,
            retire=data.retire, ea001s1=data.ea001s1, srh=data.srh,
            slfmem=data.slfmem, satlifez=data.satlifez, hobby=data.hobby,
            dependency=data.dependency, da042s4=data.da042s4,
            # --- 心理特征 ---
            goingl=data.goingl, mindtsl=data.mindtsl, whappyl=data.whappyl,
            depresl=data.depresl, fearll=data.fearll, sleeprl=data.sleeprl,
            botherl=data.botherl, fhopel=data.fhopel, flonel=data.flonel,
            effortl=data.effortl,
            # --- 结果与评估 ---
            cesd10=result.get("cesd10_calculated", data.cesd10),  # 保存后端算好的分数
            risk_evaluation=result.get("risk_evaluation"),
            # SQLite 不支持直接存 List，我们将它转成 JSON 字符串存进去
            probabilities=json.dumps(result.get("probabilities", [])),
            ai_analysis=result.get("ai_analysis"),
        )

        db.add(new_record)
        
        # 💡 记录 API 调用日志
        response_time_ms = int((time.time() - start_time) * 1000)
        api_log = models.APIUsageLog(
            endpoint="/predict_risk",
            user_id=current_user.id,
            status_code=200,
            response_time_ms=response_time_ms
        )
        db.add(api_log)
        db.commit()

        # 3. 按 schemas 规定的格式返回给前端
        return schemas.AssessmentResponse(
            status="success",
            risk_evaluation=result.get("risk_evaluation"),
            probabilities=result.get("probabilities", []),
            ai_analysis=result.get("ai_analysis")
        )
    except Exception as e:
        # 记录失败的调用
        response_time_ms = int((time.time() - start_time) * 1000)
        api_log = models.APIUsageLog(
            endpoint="/predict_risk",
            user_id=current_user.id,
            status_code=500,
            response_time_ms=response_time_ms
        )
        db.add(api_log)
        db.commit()
        raise


# 【核心接口 2】查询当前用户的所有动态健康历史
@router.get("/get_history", response_model=List[schemas.HistoryResponse])
def get_history(
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user_from_db)
):
    # 💡 按时间倒序查询，确保前端画出的折线图或表格是最新的在前面
    records = db.query(models.AssessmentHistory) \
        .filter(models.AssessmentHistory.owner_id == current_user.id) \
        .order_by(models.AssessmentHistory.created_at.desc()) \
        .all()

    return [_history_response(r) for r in records]