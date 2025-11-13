import unittest
from unittest.mock import Mock, patch
import json
from ipaddress import IPv4Address
from app.services.cluster_service import ClusterService
from app.services.slb_service import SLBService
from app.schemas.slb import SLBConfig, GlobalConfig, VRRPConfig, VirtualServer, RealServer, HealthCheck

class TestIntegration(unittest.TestCase):
    
    def setUp(self):
        """设置测试环境"""
        self.mock_etcd_client = Mock()
        self.cluster_service = ClusterService(self.mock_etcd_client)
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
    
    def test_full_workflow(self):
        """测试完整的工作流程：创建集群 -> 注册节点 -> 分配节点 -> 创建SLB配置"""
        # 模拟etcd客户端行为
        cluster_exists = [False]  # 用于跟踪集群是否已创建
        
        def mock_get(key):
            if key == "/keepalived/clusters/test-cluster":
                if cluster_exists[0]:
                    return (b"", Mock())
                else:
                    return (None, Mock())
            elif key == "/keepalived/nodes/node1":
                return (json.dumps({
                    "hostname": "test-host",
                    "ip": "192.168.1.10",
                    "status": "unassigned",
                    "cluster": ""
                }).encode(), Mock())
            else:
                return (None, Mock())
        
        def mock_put(key, value):
            if key == "/keepalived/clusters/test-cluster":
                cluster_exists[0] = True
            return Mock()
        
        self.mock_etcd_client.get.side_effect = mock_get
        self.mock_etcd_client.put.side_effect = mock_put
        self.mock_etcd_client.get_prefix.return_value = []
        
        # 1. 创建集群
        result = self.cluster_service.create_cluster("test-cluster")
        self.assertEqual(result["name"], "test-cluster")
        self.assertEqual(result["status"], "created")
        
        # 2. 分配节点到集群
        with patch.object(self.cluster_service, 'list_clusters', return_value=["test-cluster"]):
            result = self.cluster_service.assign_node_to_cluster("test-cluster", "node1", "master")
            self.assertIn("Node node1 assigned to cluster test-cluster", result["message"])
        
        # 3. 创建SLB配置
        with patch.object(self.slb_service, '_get_cluster_nodes', return_value=[
            Mock(name="node1", role="master")
        ]):
            result = self.slb_service.create_slb("test-cluster", self.test_slb_config)
            self.assertEqual(result["message"], "SLB configuration created")

if __name__ == '__main__':
    unittest.main()