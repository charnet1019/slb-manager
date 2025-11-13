from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Optional
from ipaddress import IPv4Address

class GlobalConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    router_id: str = "LVS01"
    # 全局配置中不再包含vip和port，这些信息将从VRRP配置中获取
    lvs_sync_daemon_enabled: bool = False  # 是否启用lvs_sync_daemon

class VRRPConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    state: str = "MASTER"  # MASTER 或 BACKUP
    interface: str = "enp1s0"
    virtual_router_id: int = Field(51, ge=1, le=255)
    priority: int = Field(120, ge=1, le=255)
    advert_int: int = Field(1, ge=1, le=255)
    authentication: str = "PASS"  # PASS 或 NONE
    password: Optional[str] = "888888"  # 当authentication为PASS时使用
    virtual_ipaddress: List[str] = Field(default_factory=list)  # VIP地址列表
    nopreempt: Optional[bool] = None  # 当state为BACKUP时可配置
    unicast_src_ip: Optional[str] = None  # 单播源IP地址
    unicast_peer: List[str] = Field(default_factory=list)  # 单播对端IP地址列表

class RealServer(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    ip: IPv4Address
    port: int = Field(..., ge=1, le=65535)
    weight: int = Field(1, ge=0)
    health_check_enabled: bool = True  # 是否启用健康检查

class HealthCheck(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    type: str = "TCP"  # TCP 或 UDP
    connect_timeout: int = Field(3, ge=1)
    delay_before_retry: int = Field(3, ge=1)

class VirtualServer(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    port: Optional[int] = Field(None, ge=1, le=65535)  # 虚拟服务器端口
    delay_loop: int = Field(6, ge=1)
    lb_algo: str = "rr"  # 负载均衡算法 (rr, wrr, lc, wlc等)
    lb_kind: str = "DR"  # 负载均衡模式 (NAT, DR, TUN)
    protocol: str = "TCP"  # 协议 (TCP, UDP)
    persistence_timeout: int = Field(360, ge=0)  # 会话保持时间(秒)
    alpha: bool = True  # 默认启用alpha
    quorum: int = Field(1, ge=1)  # 默认值为1
    hysteresis: int = Field(0, ge=0)  # 默认值为0

class SLBConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    global_: GlobalConfig = Field(alias="global")
    vrrp: VRRPConfig
    virtual_server: VirtualServer
    rs: List[RealServer]
    health_check: HealthCheck

class NodeInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    name: str
    address: IPv4Address
    role: str  # "MASTER" 或 "BACKUP"
    isLeader: Optional[str] = ""  # "leader" 或 "standby" 或空字符串

class ClusterInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    name: str
    environment: Optional[str] = ""
    description: Optional[str] = ""
