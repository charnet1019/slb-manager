"""用户认证和管理API"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
import etcd3

from app.schemas.user import (
    LoginRequest, LoginResponse, UserCreate, UserResponse,
    PasswordChangeRequest, InitAdminRequest
)
from app.services.user_service import UserService
from app.utils.auth import create_access_token, get_current_user, require_admin, require_super_admin
from app.core.etcd_client import get_etcd_client

logger = logging.getLogger(__name__)
router = APIRouter()


def get_user_service(etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """获取用户服务实例"""
    return UserService(etcd_client)


@router.get("/auth/init-status")
def check_init_status(service: UserService = Depends(get_user_service)):
    """检查系统是否已初始化"""
    return {"initialized": service.is_system_initialized()}


@router.post("/auth/init")
def init_admin(
    request: InitAdminRequest,
    service: UserService = Depends(get_user_service)
):
    """初始化管理员账户"""
    try:
        result = service.init_admin(request.username, request.password)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Init admin failed: {e}")
        raise HTTPException(status_code=500, detail="初始化失败")


@router.post("/auth/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    service: UserService = Depends(get_user_service)
):
    """用户登录"""
    user = service.authenticate(request.username, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 创建access token，包含is_super_admin字段
    access_token = create_access_token(
        data={
            "sub": user["username"], 
            "is_admin": user["is_admin"],
            "is_super_admin": user.get("is_super_admin", False)
        }
    )
    
    return LoginResponse(
        access_token=access_token,
        username=user["username"],
        is_admin=user["is_admin"],
        is_super_admin=user.get("is_super_admin", False)
    )


@router.post("/auth/change-password")
def change_password(
    request: PasswordChangeRequest,
    current_user: dict = Depends(get_current_user),
    service: UserService = Depends(get_user_service)
):
    """修改密码"""
    try:
        result = service.change_password(
            current_user["sub"],
            request.old_password,
            request.new_password,
            current_user.get("is_admin", False)
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Change password failed: {e}")
        raise HTTPException(status_code=500, detail="修改密码失败")


@router.get("/users", response_model=List[UserResponse])
def list_users(
    current_user: dict = Depends(require_super_admin),
    service: UserService = Depends(get_user_service)
):
    """列出所有用户（需要超级管理员权限）"""
    return service.list_users()


@router.post("/users", response_model=UserResponse)
def create_user(
    user: UserCreate,
    current_user: dict = Depends(require_super_admin),
    service: UserService = Depends(get_user_service)
):
    """创建用户（需要超级管理员权限）"""
    try:
        result = service.create_user(user.username, user.password, user.is_admin)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Create user failed: {e}")
        raise HTTPException(status_code=500, detail="创建用户失败")


@router.delete("/users/{username}")
def delete_user(
    username: str,
    current_user: dict = Depends(require_super_admin),
    service: UserService = Depends(get_user_service)
):
    """删除用户（需要超级管理员权限）"""
    try:
        result = service.delete_user(username)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Delete user failed: {e}")
        raise HTTPException(status_code=500, detail="删除用户失败")


@router.get("/auth/me")
def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    return {
        "username": current_user["sub"],
        "is_admin": current_user.get("is_admin", False)
    }


@router.post("/users/{username}/reset-password")
def reset_user_password(
    username: str,
    request: dict,
    current_user: dict = Depends(require_super_admin),
    service: UserService = Depends(get_user_service)
):
    """管理员重置用户密码（需要超级管理员权限）"""
    try:
        new_password = request.get("new_password")
        if not new_password:
            raise HTTPException(status_code=400, detail="请提供新密码")
        
        result = service.reset_user_password(username, new_password)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Reset password failed: {e}")
        raise HTTPException(status_code=500, detail="重置密码失败")


@router.put("/users/{username}/role")
def update_user_role(
    username: str,
    request: dict,
    current_user: dict = Depends(require_super_admin),
    service: UserService = Depends(get_user_service)
):
    """管理员修改用户角色（需要超级管理员权限）"""
    try:
        is_admin = request.get("is_admin")
        if is_admin is None:
            raise HTTPException(status_code=400, detail="请提供角色信息")
        
        result = service.update_user_role(username, is_admin)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Update user role failed: {e}")
        raise HTTPException(status_code=500, detail="修改用户角色失败")
