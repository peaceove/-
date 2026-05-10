from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# --- 1. 用户认证与资料 (原样保留，非常规范) ---
class UserCreate(BaseModel):
    username: str
    password: str
    real_name: Optional[str] = None
    phone: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str
    role: Optional[str] = None  # "user" 或 "admin"


class UserProfileInfo(BaseModel):
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None


class UserUpdateProfile(BaseModel):
    real_name: Optional[str] = None
    phone: Optional[str] = None


class UserChangePassword(BaseModel):
    old_password: str
    new_password: str


# --- 2. 🚀 全新核心：25维健康评估问卷 ---
class AssessmentCreate(BaseModel):
    # 基础 14 项
    age: float = Field(..., example=65.0)
    ragender: float = Field(..., example=1.0)
    education_years: float = Field(..., example=9.0)
    city: str = Field(..., example="西安市")
    province: str = Field(..., example="陕西省")
    rural2: float
    retire: float
    ea001s1: float
    srh: float
    slfmem: float
    satlifez: float = Field(..., ge=-3, le=3, description="生活满意度 z 分，前端 −3～3")
    hobby: float
    dependency: float = Field(..., ge=0, le=1, description="功能依赖性：0 独立 / 1 需协助（与训练数据一致）")
    da042s4: float
    # 心理 10 项
    goingl: float
    mindtsl: float
    whappyl: float
    depresl: float
    fearll: float
    sleeprl: float
    botherl: float
    fhopel: float
    flonel: float
    effortl: float
    # 可选的总分
    cesd10: float = 0.0


# --- 3. 🚀 全新输出：评估结果与历史记录 ---
class AssessmentResponse(BaseModel):
    status: str
    risk_evaluation: str
    probabilities: List[float] = []
    ai_analysis: Optional[str] = None  # 存放由 Coze 生成的自然语言解读


class HistoryResponse(BaseModel):
    id: int
    created_at: datetime
    risk_evaluation: str
    cesd10: Optional[float] = None
    probabilities: List[float] = []
    ai_analysis: Optional[str] = None

    class Config:
        from_attributes = True


# --- 4. 💡 管理端 schema ---

class CustomerInfo(BaseModel):
    """客户列表展示"""
    id: int
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    created_at: datetime
    latest_assessment: Optional[datetime] = None
    latest_risk_level: Optional[str] = None
    total_assessments: int
    
    class Config:
        from_attributes = True


class RiskStatistics(BaseModel):
    """风险等级统计"""
    total_customers: int
    total_assessments: int
    level_distribution: dict  # {"正常健康": 10, "轻度风险": 5, "中度风险": 2, "重度认知受损": 1}
    

class APIUsageStatistics(BaseModel):
    """API 使用统计"""
    total_calls: int
    success_rate: float  # 0-1
    daily_calls: dict  # {"2026-04-29": 15, "2026-04-28": 22, ...}
    monthly_calls: dict  # {"2026-04": 450, "2026-03": 320, ...}