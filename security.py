import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-set-SECRET_KEY-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24小时有效

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def decode_token_payload(token: str) -> dict:
    """校验 JWT，抛出明确的 HTTP 异常。"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="令牌已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="令牌失效")


def verify_password(plain_password, hashed_password):
    """验证明文密码和数据库里的哈希值是否匹配"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    """将明文密码转换成不可逆的哈希字符串"""
    return pwd_context.hash(password)


def create_access_token(data: dict):
    """制作 JWT 门禁卡"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
