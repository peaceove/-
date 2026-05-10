from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship # 💡 引入关系映射，用来绑定老人和他们的测试记录
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(100), nullable=False)

    real_name = Column(String(50), nullable=True)
    phone = Column(String(20), nullable=True)
    
    # 💡 新增：角色字段，区分普通用户（"user"）和管理员（"admin"）
    role = Column(String(20), default="user", nullable=False)  # "user" or "admin"

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 💡 新增：建立一对多关联，一个用户可以查询自己名下的所有历史评估记录
    assessments = relationship("AssessmentHistory", back_populates="owner")


# 🚀 全新核心表：认知健康评估历史
class AssessmentHistory(Base):
    __tablename__ = "assessment_history"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id")) # 绑定测试者

    # --- 1. 基本信息与生理指标 (14项) ---
    age = Column(Float)
    ragender = Column(Float)
    education_years = Column(Float)
    city = Column(String(50))
    province = Column(String(50))
    rural2 = Column(Float)
    retire = Column(Float)
    ea001s1 = Column(Float)
    srh = Column(Float)
    slfmem = Column(Float)
    satlifez = Column(Float)
    hobby = Column(Float)
    dependency = Column(Float)
    da042s4 = Column(Float)

    # --- 2. 心理量表频率 (10项) ---
    goingl = Column(Float)
    mindtsl = Column(Float)
    whappyl = Column(Float)
    depresl = Column(Float)
    fearll = Column(Float)
    sleeprl = Column(Float)
    botherl = Column(Float)
    fhopel = Column(Float)
    flonel = Column(Float)
    effortl = Column(Float)

    # --- 3. 自动计算的心理总分 (1项) ---
    cesd10 = Column(Float)

    # --- 4. 模型预测输出结果 ---
    risk_evaluation = Column(String(50))  # 例如："正常健康", "轻度风险"
    # 💡 将概率数组转成字符串存储 (如 "[0.8, 0.1, 0.05, 0.05]")，兼容 SQLite 且方便前端读取
    probabilities = Column(String(200))
    # Coze 干预建议全文（长文本）
    ai_analysis = Column(Text, nullable=True)

    # --- 归属信息 ---
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    owner = relationship("User", back_populates="assessments")


# 💡 新增：API 调用日志表（用于管理端统计）
class APIUsageLog(Base):
    __tablename__ = "api_usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(String(100))  # 例如："/predict_risk"
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # 调用者（老年人用户）
    status_code = Column(Integer)  # 200, 400, 500 等
    call_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    response_time_ms = Column(Integer, nullable=True)  # 响应时间（毫秒）