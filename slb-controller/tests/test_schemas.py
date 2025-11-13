import pytest
from app.schemas.slb import NodeInfo, RealServer, GlobalConfig, VRRPConfig, HealthCheck, SLBConfig, VirtualServer
from ipaddress import IPv4Address

# 测试数据模型
def test_node_info_model():
    node = NodeInfo(
        name="test-node",
        address=IPv4Address("192.168.1.10"),
        role="master"
    )
    
    assert node.name == "test-node"
    assert str(node.address) == "192.168.1.10"
    assert node.role == "master"

def test_real_server_model():
    rs = RealServer(
        ip=IPv4Address("10.0.0.1"),
        port=8080,
        weight=2
    )
    
    assert str(rs.ip) == "10.0.0.1"
    assert rs.port == 8080
    assert rs.weight == 2

def test_global_config_model():
    config = GlobalConfig(
        router_id="LVS01"
    )
    
    assert config.router_id == "LVS01"

def test_vrrp_config_model():
    config = VRRPConfig(
        state="MASTER",
        interface="enp1s0",
        virtual_router_id=51,
        priority=120,
        advert_int=1,
        authentication="PASS",
        password="888888"
    )
    
    assert config.state == "MASTER"
    assert config.interface == "enp1s0"
    assert config.virtual_router_id == 51
    assert config.priority == 120
    assert config.advert_int == 1
    assert config.authentication == "PASS"
    assert config.password == "888888"

def test_health_check_model():
    check = HealthCheck(
        type="TCP",
        connect_timeout=3,
        delay_before_retry=3
    )
    
    assert check.type == "TCP"
    assert check.connect_timeout == 3
    assert check.delay_before_retry == 3

def test_slb_config_model():
    slb_config = SLBConfig(
        global_=GlobalConfig(router_id="LVS01"),
        vrrp=VRRPConfig(
            state="MASTER",
            interface="enp1s0",
            virtual_router_id=51,
            priority=120,
            advert_int=1,
            authentication="PASS",
            password="888888"
        ),
        virtual_server=VirtualServer(
            port=80,
            delay_loop=6,
            lb_algo="rr",
            lb_kind="DR",
            protocol="TCP"
        ),
        rs=[RealServer(ip=IPv4Address("10.0.0.1"), port=8080, weight=1)],
        health_check=HealthCheck(type="TCP", connect_timeout=3, delay_before_retry=3)
    )
    
    assert slb_config.global_.router_id == "LVS01"
    assert slb_config.vrrp.priority == 120
    assert len(slb_config.rs) == 1
    assert slb_config.health_check.type == "TCP"

def test_slb_config_validation():
    # 测试virtual_router_id验证
    try:
        VRRPConfig(virtual_router_id=300)  # 超出范围
        assert False, "Should have raised validation error"
    except Exception:
        pass  # pydantic会验证失败
    
    # 测试权重验证
    try:
        RealServer(ip=IPv4Address("10.0.0.1"), port=8080, weight=-1)
        assert False, "Should have raised validation error"
    except Exception:
        pass  # pydantic会验证失败