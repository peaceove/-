"""
管理端 API 路由
提供数据统计、客户列表、预警等接口供 Streamlit 管理前端调用
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc
from typing import List
from datetime import datetime, timedelta
import json

import database, models, schemas, security


router = APIRouter(
    prefix="/admin",
    tags=["管理端（上帝视角）"]
)


def _latest_assessment_per_user_records(db: Session) -> list[models.AssessmentHistory]:
    """
    每个 owner_id 仅返回一条评估记录：created_at 最大；若并列则取 id 更大者。
    与风险统计 / 看板「最新一次」口径一致。
    """
    from sqlalchemy import and_

    subquery = db.query(
        models.AssessmentHistory.owner_id,
        func.max(models.AssessmentHistory.created_at).label("max_created_at"),
    ).group_by(models.AssessmentHistory.owner_id).subquery()

    candidates = (
        db.query(models.AssessmentHistory)
        .options(joinedload(models.AssessmentHistory.owner))
        .join(
            subquery,
            and_(
                models.AssessmentHistory.owner_id == subquery.c.owner_id,
                models.AssessmentHistory.created_at == subquery.c.max_created_at,
            ),
        )
        .all()
    )

    best_by_owner: dict[int, models.AssessmentHistory] = {}
    for rec in candidates:
        oid = rec.owner_id
        prev = best_by_owner.get(oid)
        if prev is None or rec.id > prev.id:
            best_by_owner[oid] = rec
    return list(best_by_owner.values())


# 权限检查：只有管理员才能访问
def get_admin_user(token: str = Depends(security.oauth2_scheme), db: Session = Depends(database.get_db)):
    """验证当前用户是否是管理员"""
    payload = security.decode_token_payload(token)
    username: str = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=401, detail="非法令牌")

    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    # 检查角色
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="您没有权限访问管理端")
    
    return user


# 【接口 1】获取所有客户列表
@router.get("/customers", response_model=List[schemas.CustomerInfo])
def get_all_customers(
    db: Session = Depends(database.get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    """
    获取所有已注册用户（除了管理员）的信息
    包括最新评估等级和总评估次数
    """
    # 查询所有非管理员用户
    users = db.query(models.User).filter(models.User.role == "user").all()
    
    result = []
    for user in users:
        # 获取该用户的最新评估
        latest_assessment = db.query(models.AssessmentHistory) \
            .filter(models.AssessmentHistory.owner_id == user.id) \
            .order_by(desc(models.AssessmentHistory.created_at)) \
            .first()
        
        # 获取该用户的总评估次数
        total_assessments = db.query(func.count(models.AssessmentHistory.id)) \
            .filter(models.AssessmentHistory.owner_id == user.id) \
            .scalar()
        
        customer = schemas.CustomerInfo(
            id=user.id,
            username=user.username,
            real_name=user.real_name,
            phone=user.phone,
            created_at=user.created_at,
            latest_assessment=latest_assessment.created_at if latest_assessment else None,
            latest_risk_level=latest_assessment.risk_evaluation if latest_assessment else None,
            total_assessments=total_assessments or 0
        )
        result.append(customer)
    
    return result


# 【接口 2】获取风险统计（基于每个用户的最新评估结果）
@router.get("/statistics/risk", response_model=schemas.RiskStatistics)
def get_risk_statistics(
    db: Session = Depends(database.get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    """
    获取全局的风险等级分布统计
    基于每个客户的"最新一次"评估结果，而非所有历史记录。
    """
    # 总客户数
    total_customers = db.query(func.count(models.User.id)) \
        .filter(models.User.role == "user").scalar() or 0
    
    # 总评估次数
    total_assessments = db.query(func.count(models.AssessmentHistory.id)).scalar() or 0
    
    # ---- 基于最新评估的分布 ----
    # 子查询：每个用户的最新评估时间
    subq = db.query(
        models.AssessmentHistory.owner_id,
        func.max(models.AssessmentHistory.created_at).label("max_ts")
    ).group_by(models.AssessmentHistory.owner_id).subquery("t")

    from sqlalchemy import and_

    # 根据子查询取到最新记录，然后按 risk_evaluation 分组计数
    latest_level_counts = db.query(
        models.AssessmentHistory.risk_evaluation,
        func.count(models.AssessmentHistory.id).label("cnt")
    ).join(
        subq,
        and_(
            models.AssessmentHistory.owner_id == subq.c.owner_id,
            models.AssessmentHistory.created_at == subq.c.max_ts
        )
    ).group_by(models.AssessmentHistory.risk_evaluation).all()

    level_distribution = {
        row.risk_evaluation: row.cnt for row in latest_level_counts
    }

    # 保证 4 个等级都出现在结果中（前端图表需要）
    ALL_LEVELS = ["正常健康", "轻度风险", "中度风险", "重度认知受损"]
    for lv in ALL_LEVELS:
        level_distribution.setdefault(lv, 0)

    return schemas.RiskStatistics(
        total_customers=total_customers,
        total_assessments=total_assessments,
        level_distribution=level_distribution
    )


# 【接口 4】获取高风险客户列表（用于预警）
@router.get("/alerts/high-risk-customers")
def get_high_risk_customers(
    risk_level: str = "重度认知受损",  # 默认查询最严重的等级
    db: Session = Depends(database.get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    """
    获取特定风险等级及以上的客户列表（用于预警）。

    仅以每位客户的「最新一次」认知评级为准（与 /statistics/risk、/dashboard/latest-assessments 同源逻辑）；
    不在此接口内扫描历史评估记录。
    """
    risk_order = ["正常健康", "轻度风险", "中度风险", "重度认知受损"]
    risk_index = risk_order.index(risk_level) if risk_level in risk_order else 3

    target_levels = risk_order[risk_index:]

    result = []
    for latest in _latest_assessment_per_user_records(db):
        owner = latest.owner
        if owner is None or owner.role != "user":
            continue
        if latest.risk_evaluation not in target_levels:
            continue
        result.append({
            "assessment_id": latest.id,
            "customer_username": owner.username,
            "customer_name": owner.real_name or "未填写",
            "customer_phone": owner.phone or "未填写",
            "risk_level": latest.risk_evaluation,
            "assessment_date": latest.created_at.isoformat(),
            "age": latest.age,
            "province": latest.province,
            "city": latest.city,
        })

    result.sort(key=lambda x: x["assessment_date"], reverse=True)
    return result


def _feature_snapshot(record: models.AssessmentHistory) -> dict:
    """最新评估问卷 25 维特征快照（供管理端画像弹窗）"""
    keys = (
        "age", "ragender", "education_years", "province", "city", "rural2", "retire", "ea001s1",
        "srh", "slfmem", "satlifez", "hobby", "dependency", "da042s4",
        "goingl", "mindtsl", "whappyl", "depresl", "fearll", "sleeprl", "botherl", "fhopel", "flonel", "effortl",
        "cesd10",
    )
    out: dict = {}
    for k in keys:
        v = getattr(record, k, None)
        if hasattr(v, "item"):
            try:
                v = float(v.item())
            except (TypeError, ValueError, AttributeError):
                pass
        out[k] = v
    return out


# 【接口 5】获取所有客户的最新评估记录（用于风险看板）
@router.get("/dashboard/latest-assessments")
def get_latest_assessments(
    db: Session = Depends(database.get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    """
    获取每个客户的最新一次评估结果
    用于绘制趋势图表
    """
    latest_records = _latest_assessment_per_user_records(db)

    result = []
    for record in latest_records:
        probs_list: list = []
        if record.probabilities:
            try:
                parsed = json.loads(record.probabilities)
                if isinstance(parsed, list):
                    probs_list = [float(x) for x in parsed]
            except (json.JSONDecodeError, TypeError, ValueError):
                probs_list = []

        owner = record.owner
        result.append({
            "customer_id": record.owner_id,
            "username": owner.username if owner else "",
            "customer_name": owner.real_name or owner.username if owner else "",
            "customer_phone": (owner.phone or "") if owner else "",
            "risk_level": record.risk_evaluation,
            "created_at": record.created_at.isoformat(),
            "age": record.age,
            "province": record.province,
            "city": record.city,
            "cesd10": record.cesd10,
            "ai_analysis": record.ai_analysis or "",
            "probabilities": probs_list,
            "feature_snapshot": _feature_snapshot(record),
        })

    return result


# 【接口 6】管理员修改用户角色（演示用，实际可删除或限制）
@router.post("/users/{user_id}/set-role/{role}")
def set_user_role(
    user_id: int,
    role: str,  # "user" or "admin"
    db: Session = Depends(database.get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    """
    改变用户的角色（仅限管理员）
    用于快速创建或撤销管理员账户
    """
    if role not in ["user", "admin"]:
        raise HTTPException(status_code=400, detail="角色必须是 'user' 或 'admin'")
    
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user.role = role
    db.commit()
    
    return {"message": f"用户角色已更新为 {role}"}
