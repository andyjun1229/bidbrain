"""
用户认证API

处理用户注册、登录、个人信息
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime

from app.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
    get_current_active_user
)

router = APIRouter(prefix="/api/auth", tags=["认证"])


# ==================== 数据模型 ====================

class UserRegister(BaseModel):
    """用户注册请求"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: Optional[str] = None
    company_name: Optional[str] = None


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str
    password: str


class Token(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserInfo(BaseModel):
    """用户信息"""
    id: int
    email: str
    username: str
    full_name: Optional[str]
    company_name: Optional[str]
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime


class UserResponse(BaseModel):
    """API响应"""
    success: bool
    message: str
    data: Optional[dict] = None


# ==================== 内存数据存储（演示用）====================

# 简化版本：使用内存存储
# 生产环境应该使用数据库
_users_db = {}
_user_id_counter = 1


def get_user_by_username(username: str) -> Optional[dict]:
    """根据用户名获取用户"""
    return _users_db.get(username)


def get_user_by_email(email: str) -> Optional[dict]:
    """根据邮箱获取用户"""
    for user in _users_db.values():
        if user["email"] == email:
            return user
    return None


def create_user(user_data: dict) -> dict:
    """创建新用户"""
    global _user_id_counter

    user_id = _user_id_counter
    _user_id_counter += 1

    user = {
        "id": user_id,
        "email": user_data["email"],
        "username": user_data["username"],
        "full_name": user_data.get("full_name", ""),
        "hashed_password": get_password_hash(user_data["password"]),
        "company_name": user_data.get("company_name", ""),
        "role": "member",
        "is_active": True,
        "is_verified": False,
        "created_at": datetime.utcnow()
    }

    _users_db[user_data["username"]] = user
    return user


def authenticate_user(username: str, password: str) -> Optional[dict]:
    """验证用户"""
    user = get_user_by_username(username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user


# ==================== API端点 ====================

@router.post("/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    """
    用户注册

    - **email**: 邮箱地址（必须唯一）
    - **username**: 用户名（3-50字符，必须唯一）
    - **password**: 密码（至少6个字符）
    - **full_name**: 真实姓名（可选）
    - **company_name**: 公司名称（可选）
    """
    # 检查用户名是否已存在
    if get_user_by_username(user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已被使用"
        )

    # 检查邮箱是否已存在
    if get_user_by_email(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已被注册"
        )

    # 创建用户
    user = create_user(user_data.dict())

    # 生成token
    access_token = create_access_token(
        data={
            "sub": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"]
        }
    )

    return UserResponse(
        success=True,
        message="注册成功",
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"],
                "full_name": user["full_name"],
                "company_name": user["company_name"],
                "role": user["role"]
            }
        }
    )


@router.post("/login", response_model=UserResponse)
async def login(login_data: UserLogin):
    """
    用户登录

    - **username**: 用户名或邮箱
    - **password**: 密码
    """
    # 尝试用用户名登录
    user = authenticate_user(login_data.username, login_data.password)

    # 如果失败，尝试用邮箱登录
    if not user:
        user = get_user_by_email(login_data.username)
        if user and verify_password(login_data.password, user["hashed_password"]):
            pass  # 验证成功
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
                headers={"WWW-Authenticate": "Bearer"},
            )

    if not user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账号已被禁用"
        )

    # 生成token
    access_token = create_access_token(
        data={
            "sub": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"]
        }
    )

    return UserResponse(
        success=True,
        message="登录成功",
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"],
                "full_name": user["full_name"],
                "company_name": user["company_name"],
                "role": user["role"]
            }
        }
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_active_user)):
    """
    获取当前用户信息

    需要认证：Bearer Token
    """
    return UserResponse(
        success=True,
        message="获取用户信息成功",
        data={
            "id": current_user["user_id"],
            "username": current_user["username"],
            "email": current_user["email"],
            "role": current_user["role"]
        }
    )


@router.post("/logout", response_model=UserResponse)
async def logout():
    """
    用户登出

    注意：JWT是无状态的，客户端只需删除token即可
    """
    return UserResponse(
        success=True,
        message="登出成功（请客户端删除token）"
    )


# ==================== 辅助函数 ====================

@router.get("/users/count")
async def get_users_count():
    """获取用户总数（用于统计）"""
    return {
        "total_users": len(_users_db),
        "active_users": sum(1 for u in _users_db.values() if u.get("is_active"))
    }
