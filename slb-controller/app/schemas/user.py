"""用户相关数据模型"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """用户基础信息"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    
    
class UserCreate(UserBase):
    """创建用户"""
    password: str = Field(..., min_length=6, description="密码")
    is_admin: bool = Field(default=False, description="是否为管理员")


class UserUpdate(BaseModel):
    """更新用户信息"""
    password: Optional[str] = Field(None, min_length=6, description="新密码")


class UserResponse(UserBase):
    """用户响应"""
    created_at: str
    is_admin: bool = False
    
    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    """登录请求"""
    username: str
    password: str


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    username: str
    is_admin: bool
    is_super_admin: bool = False


class PasswordChangeRequest(BaseModel):
    """修改密码请求"""
    old_password: str
    new_password: str = Field(..., min_length=6)


class InitAdminRequest(BaseModel):
    """初始化管理员请求"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
