import unittest
from ipaddress import IPv4Address
from app.schemas.slb import SLBConfig, GlobalConfig, VRRPConfig, VirtualServer, RealServer, HealthCheck
from app.utils.keepalived_generator import generate_keepalived_config

class TestKeepalivedGenerator(unittest.TestCase):
    
    def test_generate_keepalived_config_master(self):
        """测试生成MASTER节点的keepalived配置"""
        # 创建SLB配置
        slb_config = SLBConfig(
            global_=GlobalConfig(router_id="LVS01"),
            vrrp=VRRPConfig(
                state="MASTER",
                interface="enp1s0",
                virtual_router_id=51,
                priority=120,
                advert_int=1,
                authentication="PASS",
                password="888888",
                virtual_ipaddress=["192.168.1.100/24"]
            ),
            virtual_server=VirtualServer(
                port=80,
                delay_loop=6,
                lb_algo="rr",
                lb_kind="DR",
                protocol="TCP"
            ),
            rs=[
                RealServer(ip=IPv4Address("10.0.0.1"), port=8080, weight=1, health_check_enabled=True),
                RealServer(ip=IPv4Address("10.0.0.2"), port=8080, weight=1, health_check_enabled=True)
            ],
            health_check=HealthCheck(
                type="TCP",
                connect_timeout=3,
                delay_before_retry=3
            )
        )
        
        # 生成配置
        config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
        
        # 验证配置内容
        self.assertIn("router_id LVS01", config_content)
        self.assertIn("state MASTER", config_content)
        self.assertIn("interface enp1s0", config_content)
        self.assertIn("virtual_router_id 51", config_content)
        self.assertIn("priority 120", config_content)
        self.assertIn("advert_int 1", config_content)
        self.assertIn("auth_type PASS", config_content)
        self.assertIn("auth_pass 888888", config_content)
        self.assertIn("192.168.1.100/24", config_content)
        self.assertIn("virtual_server 192.168.1.100 80", config_content)
        self.assertIn("real_server 10.0.0.1 8080", config_content)
        self.assertIn("real_server 10.0.0.2 8080", config_content)
        self.assertIn("TCP_CHECK", config_content)
        self.assertIn("connect_timeout 3", config_content)
        self.assertIn("delay_before_retry 3", config_content)
    
    def test_generate_keepalived_config_backup_with_nopreempt(self):
        """测试生成BACKUP节点带nopreempt的keepalived配置"""
        # 创建SLB配置
        slb_config = SLBConfig(
            global_=GlobalConfig(router_id="LVS01"),
            vrrp=VRRPConfig(
                state="BACKUP",
                interface="enp1s0",
                virtual_router_id=51,
                priority=100,
                advert_int=1,
                authentication="PASS",
                password="888888",
                virtual_ipaddress=["192.168.1.100/24"],
                nopreempt=True
            ),
            virtual_server=VirtualServer(
                port=80,
                delay_loop=6,
                lb_algo="rr",
                lb_kind="DR",
                protocol="TCP"
            ),
            rs=[
                RealServer(ip=IPv4Address("10.0.0.1"), port=8080, weight=1, health_check_enabled=True)
            ],
            health_check=HealthCheck(
                type="UDP",
                connect_timeout=3,
                delay_before_retry=3
            )
        )
        
        # 生成配置
        config_content = generate_keepalived_config(slb_config, "BACKUP", "enp1s0")
        
        # 验证配置内容
        self.assertIn("router_id LVS01", config_content)
        self.assertIn("state BACKUP", config_content)
        self.assertIn("interface enp1s0", config_content)
        self.assertIn("virtual_router_id 51", config_content)
        self.assertIn("priority 100", config_content)
        self.assertIn("advert_int 1", config_content)
        self.assertIn("auth_type PASS", config_content)
        self.assertIn("auth_pass 888888", config_content)
        self.assertIn("192.168.1.100/24", config_content)
        self.assertIn("nopreempt", config_content)  # nopreempt应该存在
        self.assertIn("virtual_server 192.168.1.100 80", config_content)
        self.assertIn("real_server 10.0.0.1 8080", config_content)
        self.assertIn("UDP_CHECK", config_content)
        self.assertIn("connect_timeout 3", config_content)
        self.assertIn("delay_before_retry 3", config_content)
    
    def test_generate_keepalived_config_without_auth(self):
        """测试生成无认证的keepalived配置"""
        # 创建SLB配置
        slb_config = SLBConfig(
            global_=GlobalConfig(router_id="LVS01"),
            vrrp=VRRPConfig(
                state="MASTER",
                interface="enp1s0",
                virtual_router_id=51,
                priority=120,
                advert_int=1,
                authentication="NONE",  # 无认证
                virtual_ipaddress=["192.168.1.100/24"]
            ),
            virtual_server=VirtualServer(
                port=80,
                delay_loop=6,
                lb_algo="rr",
                lb_kind="DR",
                protocol="TCP"
            ),
            rs=[
                RealServer(ip=IPv4Address("10.0.0.1"), port=8080, weight=1, health_check_enabled=True)
            ],
            health_check=HealthCheck(
                type="TCP",
                connect_timeout=3,
                delay_before_retry=3
            )
        )
        
        # 生成配置
        config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
        
        # 验证配置内容
        self.assertIn("router_id LVS01", config_content)
        self.assertIn("state MASTER", config_content)
        self.assertIn("interface enp1s0", config_content)
        self.assertIn("virtual_router_id 51", config_content)
        self.assertIn("priority 120", config_content)
        self.assertIn("advert_int 1", config_content)
        self.assertNotIn("auth_type", config_content)  # 应该没有认证配置
        self.assertNotIn("auth_pass", config_content)  # 应该没有密码配置
        self.assertIn("192.168.1.100/24", config_content)
        self.assertIn("virtual_server 192.168.1.100 80", config_content)
        self.assertIn("real_server 10.0.0.1 8080", config_content)
    
    def test_generate_keepalived_config_without_virtual_server(self):
        """测试生成没有虚拟服务器的keepalived配置"""
        # 创建SLB配置（没有虚拟服务器端口）
        slb_config = SLBConfig(
            global_=GlobalConfig(router_id="LVS01"),
            vrrp=VRRPConfig(
                state="MASTER",
                interface="enp1s0",
                virtual_router_id=51,
                priority=120,
                advert_int=1,
                authentication="PASS",
                password="888888",
                virtual_ipaddress=["192.168.1.100/24"]
            ),
            virtual_server=VirtualServer(
                port=None,  # 没有端口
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
        config_content = generate_keepalived_config(slb_config, "MASTER", "enp1s0")
        
        # 验证配置内容
        self.assertIn("router_id LVS01", config_content)
        self.assertIn("state MASTER", config_content)
        self.assertIn("interface enp1s0", config_content)
        self.assertIn("virtual_router_id 51", config_content)
        self.assertIn("priority 120", config_content)
        self.assertIn("advert_int 1", config_content)
        self.assertIn("auth_type PASS", config_content)
        self.assertIn("auth_pass 888888", config_content)
        self.assertIn("192.168.1.100/24", config_content)
        self.assertNotIn("virtual_server", config_content)  # 应该没有虚拟服务器配置

if __name__ == '__main__':
    unittest.main()