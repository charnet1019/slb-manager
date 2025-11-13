#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-controller')

# 从正确的路径导入
from app.utils.keepalived_generator import generate_keepalived_config
from app.schemas.slb import SLBConfig, GlobalConfig, VRRPConfig, VirtualServer, RealServer, HealthCheck

# 测试用例1: 有RS配置的情况
def test_config_with_rs():
    print("=== 测试用例1: 有RS配置的情况 ===")
    
    # 创建SLB配置对象
    slb_config = SLBConfig(
        global_=GlobalConfig(router_id="LVS_01"),
        vrrp=VRRPConfig(
            state="MASTER",
            interface="enp1s0",
            virtual_router_id=51,
            priority=120,
            advert_int=1,
            authentication="PASS",
            password="888888",
            virtual_ipaddress=["192.168.16.10/24"]
        ),
        virtual_server=VirtualServer(
            port=80,
            delay_loop=6,
            lb_algo="rr",
            lb_kind="DR",
            protocol="TCP",
            persistence_timeout=360,
            alpha=True,
            quorum=1,
            hysteresis=0
        ),
        rs=[
            RealServer(
                ip="192.168.16.2",
                port=80,
                weight=1,
                health_check_enabled=True
            )
        ],
        health_check=HealthCheck(
            type="TCP",
            connect_timeout=3,
            delay_before_retry=3
        )
    )
    
    # 生成配置
    config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
    print("生成的配置内容:")
    print(config_content)
    
    # 检查是否包含virtual_server块
    has_virtual_server = "virtual_server" in config_content
    print(f"包含virtual_server块: {has_virtual_server}")
    
    # 检查是否包含real_server块
    has_real_server = "real_server" in config_content
    print(f"包含real_server块: {has_real_server}")
    
    print()

# 测试用例2: 没有RS配置的情况
def test_config_without_rs():
    print("=== 测试用例2: 没有RS配置的情况 ===")
    
    # 创建SLB配置对象（没有RS）
    slb_config = SLBConfig(
        global_=GlobalConfig(router_id="LVS_01"),
        vrrp=VRRPConfig(
            state="MASTER",
            interface="enp1s0",
            virtual_router_id=51,
            priority=120,
            advert_int=1,
            authentication="PASS",
            password="888888",
            virtual_ipaddress=["192.168.16.10/24"]
        ),
        virtual_server=VirtualServer(
            port=80,
            delay_loop=6,
            lb_algo="rr",
            lb_kind="DR",
            protocol="TCP",
            persistence_timeout=360,
            alpha=True,
            quorum=1,
            hysteresis=0
        ),
        rs=[],  # 空的RS列表
        health_check=HealthCheck(
            type="TCP",
            connect_timeout=3,
            delay_before_retry=3
        )
    )
    
    # 生成配置
    config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
    print("生成的配置内容:")
    print(config_content)
    
    # 检查是否包含virtual_server块
    has_virtual_server = "virtual_server" in config_content
    print(f"包含virtual_server块: {has_virtual_server}")
    
    # 检查是否包含real_server块
    has_real_server = "real_server" in config_content
    print(f"包含real_server块: {has_real_server}")
    
    print()

# 测试用例3: 没有端口配置的情况
def test_config_without_port():
    print("=== 测试用例3: 没有端口配置的情况 ===")
    
    # 创建SLB配置对象（没有端口）
    slb_config = SLBConfig(
        global_=GlobalConfig(router_id="LVS_01"),
        vrrp=VRRPConfig(
            state="MASTER",
            interface="enp1s0",
            virtual_router_id=51,
            priority=120,
            advert_int=1,
            authentication="PASS",
            password="888888",
            virtual_ipaddress=["192.168.16.10/24"]
        ),
        virtual_server=VirtualServer(
            port=None,  # 没有端口
            delay_loop=6,
            lb_algo="rr",
            lb_kind="DR",
            protocol="TCP",
            persistence_timeout=360,
            alpha=True,
            quorum=1,
            hysteresis=0
        ),
        rs=[
            RealServer(
                ip="192.168.16.2",
                port=80,
                weight=1,
                health_check_enabled=True
            )
        ],
        health_check=HealthCheck(
            type="TCP",
            connect_timeout=3,
            delay_before_retry=3
        )
    )
    
    # 生成配置
    config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
    print("生成的配置内容:")
    print(config_content)
    
    # 检查是否包含virtual_server块
    has_virtual_server = "virtual_server" in config_content
    print(f"包含virtual_server块: {has_virtual_server}")
    
    # 检查是否包含real_server块
    has_real_server = "real_server" in config_content
    print(f"包含real_server块: {has_real_server}")
    
    print()

if __name__ == "__main__":
    test_config_with_rs()
    test_config_without_rs()
    test_config_without_port()