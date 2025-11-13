import unittest
from unittest.mock import Mock, patch
import json
from ipaddress import IPv4Address
from app.services.slb_service import SLBService
from app.schemas.slb import SLBConfig, GlobalConfig, VRRPConfig, VirtualServer, RealServer, HealthCheck

class TestSLBServiceKeepalivedConfig(unittest.TestCase):
    
    def setUp(self):
        """设置测试环境"""
        self.mock_etcd_client = Mock()
        self.slb_service = SLBService(self.mock_etcd_client)
        
        # 创建测试用的SLB配置
        self.test_slb_config = SLBConfig(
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
    
    @patch("app.services.slb_service.generate_keepalived_config")
    def test_get_keepalived_config_for_node(self, mock_generate):
        """测试为特定节点获取keepalived配置"""
        # 设置mock返回值
        mock_generate.return_value = "generated keepalived config content"
        
        # 模拟etcd中的SLB配置
        config_dict = self.test_slb_config.model_dump()
        # 处理IPv4Address序列化
        config_dict['rs'][0]['ip'] = str(config_dict['rs'][0]['ip'])
        config_dict['rs'][1]['ip'] = str(config_dict['rs'][1]['ip'])
        self.mock_etcd_client.get.side_effect = [
            (json.dumps(config_dict).encode(), Mock()),  # SLB配置
            (json.dumps({"address": "192.168.1.10", "role": "master"}).encode(), Mock())  # 节点信息
        ]
        
        # 调用被测试的方法
        result = self.slb_service.get_keepalived_config("test-cluster", "node1")
        
        # 验证结果
        self.assertEqual(result, "generated keepalived config content")
        mock_generate.assert_called_once()
        
        # 验证etcd调用
        self.assertEqual(self.mock_etcd_client.get.call_count, 2)
    
    @patch("app.services.slb_service.generate_keepalived_config")
    def test_create_slb_generates_keepalived_configs(self, mock_generate):
        """测试创建SLB配置时生成keepalived配置"""
        # 设置mock返回值
        mock_generate.return_value = "generated keepalived config content"
        
        # 模拟集群节点
        self.slb_service._get_cluster_nodes = Mock(return_value=[
            Mock(name="node1", role="master"),
            Mock(name="node2", role="backup")
        ])
        
        # 模拟etcd客户端方法
        self.mock_etcd_client.get.return_value = (None, Mock())
        self.mock_etcd_client.put.return_value = None
        
        # 调用被测试的方法
        result = self.slb_service.create_slb("test-cluster", self.test_slb_config)
        
        # 验证结果
        self.assertEqual(result["message"], "SLB configuration created")
        # 验证为每个节点都调用了配置生成函数
        self.assertEqual(mock_generate.call_count, 2)
    
    def test_get_keepalived_config_no_slb_config(self):
        """测试没有SLB配置时获取keepalived配置"""
        # 模拟etcd中没有SLB配置
        self.mock_etcd_client.get.return_value = (None, Mock())
        
        # 调用被测试的方法
        result = self.slb_service.get_keepalived_config("test-cluster", "node1")
        
        # 验证结果
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()