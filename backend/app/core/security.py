"""
JWT认证和权限管理
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import get_settings

settings = get_settings()

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer认证
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    创建访问令牌

    Args:
        data: 要编码的数据（通常包含user_id和username）
        expires_delta: 过期时间增量

    Returns:
        JWT token字符串
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    解码访问令牌

    Args:
        token: JWT token字符串

    Returns:
        解码后的数据字典

    Raises:
        HTTPException: 如果token无效或过期
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭据",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    获取当前认证用户

    Args:
        credentials: HTTP Bearer认证凭据

    Returns:
        用户信息字典

    Raises:
        HTTPException: 如果未认证或token无效
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    user_id: Optional[int] = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭据",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 这里可以从数据库获取完整用户信息
    # 简化版本：直接返回payload中的信息
    return {
        "user_id": user_id,
        "username": payload.get("username"),
        "email": payload.get("email"),
        "role": payload.get("role", "member")
    }


async def get_current_active_user(current_user: Dict = Depends(get_current_user)) -> Dict:
    """
    获取当前活跃用户

    Args:
        current_user: 当前用户

    Returns:
        用户信息

    Raises:
        HTTPException: 如果用户未激活
    """
    if not current_user.get("is_active", True):
        raise HTTPException(status_code=400, detail="用户未激活")
    return current_user


def require_role(*allowed_roles: str):
    """
    角色权限装饰器

    Args:
        *allowed_roles: 允许的角色列表

    Returns:
        依赖函数
    """
    async def role_checker(current_user: Dict = Depends(get_current_user)) -> Dict:
        user_role = current_user.get("role", "member")
        if user_role not in allowed_roles and user_role != "owner":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要以下角色之一：{', '.join(allowed_roles)}"
            )
        return current_user

    return role_checker


# 权限检查快捷方式
require_admin = require_role("admin")
require_owner = require_role("owner")
require_admin_or_owner = require_role("admin", "owner")
