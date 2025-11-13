import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'slb-controller'))

from app.schemas.slb import GlobalConfig, VRRPConfig, VirtualServer, HealthCheck, SLBConfig
from app.utils.keepalived_generator import generate_keepalived_config

# 创建测试配置
test_config = SLBConfig(
    global_=GlobalConfig(router_id="LVS_TEST"),
    vrrp=VRRPConfig(
        state="MASTER",
        interface="enp1s0",
        virtual_router_id=51,
        priority=120,
        advert_int=1,
        authentication="PASS",
        password="888888",
        virtual_ipaddress=["192.168.1.100/24", "192.168.2.100/24"]
    ),
    virtual_server=VirtualServer(
        port=80,
        delay_loop=6,
        lb_algo="rr",
        lb_kind="DR",
        protocol="TCP"
    ),
    rs=[],
    health_check=HealthCheck(
        type="TCP",
        connect_timeout=3,
        delay_before_retry=3
    )
)

# 生成配置
config_str = generate_keepalived_config(test_config, "MASTER", "enp1s0")
print(config_str)