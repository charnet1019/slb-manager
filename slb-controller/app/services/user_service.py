"""用户管理服务"""
import json
import logging
from datetime import datetime
from typing import List, Optional
import etcd3

from app.utils.auth import hash_password, verify_password
from app.utils.etcd_helper import get_json, put_json

logger = logging.getLogger(__name__)

# etcd存储路径
USERS_PREFIX = "/keepalived/users"


class UserService:
    """用户管理服务"""
    
    def __init__(self, etcd_client: etcd3.Etcd3Client):
        self.etcd = etcd_client
    
    def is_system_initialized(self) -> bool:
        """检查系统是否已初始化（是否有admin用户）"""
        admin_key = f"{USERS_PREFIX}/admin"
        result = self.etcd.get(admin_key)
        return result[0] is not None
    
    def init_admin(self, username: str, password: str) -> dict:
        """初始化管理员账户"""
        if self.is_system_initialized():
            raise ValueError("系统已初始化，管理员账户已存在")
        
        admin_key = f"{USERS_PREFIX}/admin"
        user_data = {
            "username": username,
            "password": hash_password(password),
            "is_admin": True,
            "created_at": datetime.now().isoformat()
        }
        
        if not put_json(self.etcd, admin_key, user_data):
            raise Exception("创建管理员账户失败")
        
        logger.info(f"Admin user initialized: {username}")
        return {"message": "管理员账户初始化成功", "username": username}
    
    def authenticate(self, username: str, password: str) -> Optional[dict]:
        """验证用户凭证"""
        # 检查是否是admin
        admin_key = f"{USERS_PREFIX}/admin"
        admin_data = get_json(self.etcd, admin_key)
        
        if admin_data and admin_data["username"] == username:
            if verify_password(password, admin_data["password"]):
                return {
                    "username": admin_data["username"],
                    "is_admin": True
                }
            return None
        
        # 检查普通用户
        user_key = f"{USERS_PREFIX}/users/{username}"
        user_data = get_json(self.etcd, user_key)
        
        if user_data and verify_password(password, user_data["password"]):
            return {
                "username": user_data["username"],
                "is_admin": False
            }
        
        return None
    
    def create_user(self, username: str, password: str, is_admin: bool = False) -> dict:
        """创建用户（支持指定角色）"""
        # 如果是管理员，检查是否已存在管理员
        if is_admin:
            admin_key = f"{USERS_PREFIX}/admin"
            existing_admin = get_json(self.etcd, admin_key)
            if existing_admin:
                raise ValueError("系统已存在管理员账户，不能创建多个管理员")
            
            user_data = {
                "username": username,
                "password": hash_password(password),
                "is_admin": True,
                "created_at": datetime.now().isoformat()
            }
            
            if not put_json(self.etcd, admin_key, user_data):
                raise Exception("创建管理员失败")
            
            logger.info(f"Admin created: {username}")
            return {
                "username": username,
                "created_at": user_data["created_at"],
                "is_admin": True
            }
        else:
            # 创建普通用户
            user_key = f"{USERS_PREFIX}/users/{username}"
            
            # 检查用户是否已存在
            if get_json(self.etcd, user_key):
                raise ValueError(f"用户 {username} 已存在")
            
            # 检查是否与admin同名
            admin_data = get_json(self.etcd, f"{USERS_PREFIX}/admin")
            if admin_data and admin_data["username"] == username:
                raise ValueError(f"用户名 {username} 已被使用")
            
            user_data = {
                "username": username,
                "password": hash_password(password),
                "is_admin": False,
                "created_at": datetime.now().isoformat()
            }
            
            if not put_json(self.etcd, user_key, user_data):
                raise Exception("创建用户失败")
            
            logger.info(f"User created: {username}")
            return {
                "username": username,
                "created_at": user_data["created_at"],
                "is_admin": False
            }
    
    def change_password(self, username: str, old_password: str, new_password: str, is_admin: bool) -> dict:
        """修改密码"""
        if is_admin:
            user_key = f"{USERS_PREFIX}/admin"
        else:
            user_key = f"{USERS_PREFIX}/users/{username}"
        
        user_data = get_json(self.etcd, user_key)
        if not user_data:
            raise ValueError("用户不存在")
        
        # 验证旧密码
        if not verify_password(old_password, user_data["password"]):
            raise ValueError("原密码错误")
        
        # 更新密码
        user_data["password"] = hash_password(new_password)
        user_data["updated_at"] = datetime.now().isoformat()
        
        if not put_json(self.etcd, user_key, user_data):
            raise Exception("修改密码失败")
        
        logger.info(f"Password changed for user: {username}")
        return {"message": "密码修改成功"}
    
    def list_users(self) -> List[dict]:
        """列出所有用户"""
        users = []
        
        # 获取admin用户
        admin_data = get_json(self.etcd, f"{USERS_PREFIX}/admin")
        if admin_data:
            users.append({
                "username": admin_data["username"],
                "is_admin": True,
                "created_at": admin_data["created_at"]
            })
        
        # 获取普通用户
        users_prefix = f"{USERS_PREFIX}/users/"
        for value, metadata in self.etcd.get_prefix(users_prefix):
            if value:
                user_data = json.loads(value.decode())
                users.append({
                    "username": user_data["username"],
                    "is_admin": user_data.get("is_admin", False),
                    "created_at": user_data["created_at"]
                })
        
        return users
    
    def delete_user(self, username: str) -> dict:
        """删除用户（不能删除admin）"""
        # 不允许删除admin
        admin_data = get_json(self.etcd, f"{USERS_PREFIX}/admin")
        if admin_data and admin_data["username"] == username:
            raise ValueError("不能删除管理员账户")
        
        user_key = f"{USERS_PREFIX}/users/{username}"
        user_data = get_json(self.etcd, user_key)
        
        if not user_data:
            raise ValueError(f"用户 {username} 不存在")
        
        self.etcd.delete(user_key)
        logger.info(f"User deleted: {username}")
        return {"message": f"用户 {username} 已删除"}
    
    def reset_user_password(self, username: str, new_password: str) -> dict:
        """管理员重置用户密码"""
        # 验证密码长度
        if len(new_password) < 6:
            raise ValueError("密码长度不能少于6个字符")
        
        # 查找用户
        user_key = f"{USERS_PREFIX}/users/{username}"
        user_data = get_json(self.etcd, user_key)
        
        # 如果不是普通用户，检查是否是admin
        if not user_data:
            admin_data = get_json(self.etcd, f"{USERS_PREFIX}/admin")
            if admin_data and admin_data["username"] == username:
                user_data = admin_data
                user_key = f"{USERS_PREFIX}/admin"
            else:
                raise ValueError(f"用户 {username} 不存在")
        
        # 更新密码
        user_data["password"] = hash_password(new_password)
        put_json(self.etcd, user_key, user_data)
        
        logger.info(f"Password reset for user: {username}")
        return {"message": f"用户 {username} 的密码已重置"}
    
    def update_user_role(self, username: str, is_admin: bool) -> dict:
        """管理员修改用户角色"""
        # 查找用户
        user_key = f"{USERS_PREFIX}/users/{username}"
        user_data = get_json(self.etcd, user_key)
        
        if not user_data:
            raise ValueError(f"用户 {username} 不存在")
        
        # 检查角色是否有变化
        current_is_admin = user_data.get("is_admin", False)
        if current_is_admin == is_admin:
            # 角色没有变化，直接返回
            return {"message": f"用户 {username} 的角色未变化"}
        
        # 如果要升级为管理员，检查是否已存在管理员
        if is_admin:
            admin_data = get_json(self.etcd, f"{USERS_PREFIX}/admin")
            if admin_data:
                raise ValueError("系统已存在管理员账户，不能创建多个管理员")
            
            # 删除普通用户记录
            self.etcd.delete(user_key)
            
            # 创建管理员记录
            admin_key = f"{USERS_PREFIX}/admin"
            user_data["is_admin"] = True
            put_json(self.etcd, admin_key, user_data)
            
            logger.info(f"User {username} upgraded to admin")
            return {"message": f"用户 {username} 已升级为管理员"}
        else:
            # 修改为普通用户（只更新is_admin字段）
            user_data["is_admin"] = False
            put_json(self.etcd, user_key, user_data)
            
            logger.info(f"User {username} role updated to regular user")
            return {"message": f"用户 {username} 的角色已更新"}
