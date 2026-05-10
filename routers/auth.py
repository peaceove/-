from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import database, models, schemas, security

# 获取当前登录用户 (这部分逻辑非常完美，原样保留)
def get_current_user_from_db(token: str = Depends(security.oauth2_scheme), db: Session = Depends(database.get_db)):
    """验证 Token 并返回当前数据库中的用户对象"""
    payload = security.decode_token_payload(token)
    username: str = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=401, detail="非法令牌")

    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None: raise HTTPException(status_code=401, detail="用户不存在")
    return user

# 1. 创建路由对象
router = APIRouter(
    tags=["用户认证"]  # 在 Swagger 文档中自动归类
)


# 【接口 1】注册
@router.post("/register")
def register(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    # 检查用户名是否已存在
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="该用户名已被占用")

    # 加密密码并入库
    hashed_pwd = security.get_password_hash(user.password)
    new_user = models.User(
        username=user.username,
        hashed_password=hashed_pwd,
        real_name=user.real_name,
        phone=user.phone,
    )

    db.add(new_user)
    db.commit()
    return {"message": "注册成功"}


# 【接口 2】登录 (换取 Token)
# 💡 修改点 2：将 "/login" 改为了 "/token"
@router.post("/token", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    # 查找用户
    user = db.query(models.User).filter(models.User.username == form_data.username).first()

    # 验证账号和密码
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 签发门禁卡
    access_token = security.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer", "role": user.role}

@router.get("/profile", response_model=schemas.UserProfileInfo)
def get_profile(current_user: models.User = Depends(get_current_user_from_db)):
    """获取当前登录用户的个人资料"""
    return current_user


@router.put("/profile/update")
def update_profile(
        profile_data: schemas.UserUpdateProfile,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user_from_db)
):
    """修改个人资料"""
    current_user.real_name = profile_data.real_name
    current_user.phone = profile_data.phone
    db.commit()
    return {"message": "个人资料更新成功"}


@router.put("/profile/password")
def change_password(
        pwd_data: schemas.UserChangePassword,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user_from_db)
):
    """修改密码"""
    # 1. 验证旧密码对不对
    if not security.verify_password(pwd_data.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="旧密码输入错误")

    # 2. 生成新密码的哈希值并保存
    current_user.hashed_password = security.get_password_hash(pwd_data.new_password)
    db.commit()
    return {"message": "密码修改成功，请重新登录"}