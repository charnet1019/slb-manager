import pytest
from unittest.mock import Mock, patch
from app.services.cluster_service import ClusterService
from app.services.slb_service import SLBService
from app.schemas.slb import NodeInfo, RealServer, GlobalConfig, VRRPConfig, HealthCheck, SLBConfig, VirtualServer
from ipaddress import IPv4Address
import json

@pytest.fixture
def mock_etcd_client():
    return Mock()

# ClusterService测试
def test_cluster_service_list_clusters(mock_etcd_client):
    # 模拟etcd响应
    mock_metadata1 = Mock()
    mock_metadata1.key.decode.return_value = "/keepalived/clusters/cluster1"
    
    mock_metadata2 = Mock()
    mock_metadata2.key.decode.return_value = "/keepalived/clusters/cluster2"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'', mock_metadata1),
        (b'', mock_metadata2)
    ]
    
    service = ClusterService(mock_etcd_client)
    clusters = service.list_clusters()
    
    assert len(clusters) == 2
    assert "cluster1" in clusters
    assert "cluster2" in clusters

def test_cluster_service_get_cluster(mock_etcd_client):
    # 模拟集群存在
    mock_etcd_client.get.return_value = (b'', None)
    
    # 模拟节点数据和真实服务器数据
    mock_metadata1 = Mock()
    mock_metadata1.key.decode.return_value = "/keepalived/clusters/test-cluster/nodes/node1"
    
    mock_metadata2 = Mock()
    mock_metadata2.key.decode.return_value = "/keepalived/clusters/test-cluster/rs/10.0.0.1:8080"
    
    mock_etcd_client.get_prefix.side_effect = [
        [(b'{"address": "192.168.1.10", "role": "master"}', mock_metadata1)],  # 节点数据
        [(b'{"ip": "10.0.0.1", "port": 8080, "weight": 1}', mock_metadata2)]  # 真实服务器数据
    ]
    
    service = ClusterService(mock_etcd_client)
    cluster = service.get_cluster("test-cluster")
    
    assert cluster["name"] == "test-cluster"
    assert len(cluster["nodes"]) == 1
    assert len(cluster["real_servers"]) == 1

def test_cluster_service_create_cluster(mock_etcd_client):
    # 模拟集群不存在
    mock_etcd_client.get.return_value = (None, None)
    
    service = ClusterService(mock_etcd_client)
    result = service.create_cluster("new-cluster")
    
    assert result["name"] == "new-cluster"
    assert result["status"] == "created"
    mock_etcd_client.put.assert_called_once()

def test_cluster_service_create_existing_cluster(mock_etcd_client):
    # 模拟集群已存在
    mock_etcd_client.get.return_value = (b'existing', None)
    
    service = ClusterService(mock_etcd_client)
    
    with pytest.raises(ValueError, match="Cluster already exists"):
        service.create_cluster("existing-cluster")

def test_cluster_service_delete_cluster(mock_etcd_client):
    # 模拟集群存在
    mock_etcd_client.get.return_value = (b'', None)
    
    service = ClusterService(mock_etcd_client)
    result = service.delete_cluster("test-cluster")
    
    assert result["name"] == "test-cluster"
    assert result["status"] == "deleted"
    mock_etcd_client.delete_prefix.assert_called_once()

def test_cluster_service_get_nodes(mock_etcd_client):
    # 模拟集群存在检查
    mock_etcd_client.get.return_value = (b'', Mock())
    
    # 模拟节点数据
    mock_metadata = Mock()
    mock_metadata.key.decode.return_value = "/keepalived/clusters/test-cluster/nodes/node1"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'{"address": "192.168.1.10", "role": "master"}', mock_metadata)
    ]
    
    service = ClusterService(mock_etcd_client)
    nodes = service.get_nodes("test-cluster")
    
    assert len(nodes) == 1
    assert nodes[0].name == "node1"
    assert str(nodes[0].address) == "192.168.1.10"
    assert nodes[0].role == "master"

def test_cluster_service_get_node(mock_etcd_client):
    # 模拟节点数据存在
    mock_etcd_client.get.return_value = (b'{"address": "192.168.1.10", "role": "master"}', None)
    
    service = ClusterService(mock_etcd_client)
    node = service.get_node("test-cluster", "node1")
    
    assert node is not None
    assert node.name == "node1"
    assert str(node.address) == "192.168.1.10"
    assert node.role == "master"

def test_cluster_service_get_nonexistent_node(mock_etcd_client):
    # 模拟节点不存在
    mock_etcd_client.get.return_value = (None, None)
    
    service = ClusterService(mock_etcd_client)
    node = service.get_node("test-cluster", "node1")
    
    assert node is None

def test_cluster_service_get_node_status(mock_etcd_client):
    # 模拟节点状态数据存在
    status_data = {
        "timestamp": 1634567890.123,
        "keepalived_running": True,
        "vrrp_status": {
            "VI_1": "MASTER"
        },
        "real_server_status": [
            {
                "ip": "192.168.1.100",
                "weight": "1",
                "state": "UP"
            }
        ]
    }
    
    mock_etcd_client.get.return_value = (bytes(json.dumps(status_data), 'utf-8'), None)
    
    service = ClusterService(mock_etcd_client)
    status = service.get_node_status("test-cluster", "node1")
    
    assert status is not None
    assert status["timestamp"] == 1634567890.123
    assert status["keepalived_running"] == True
    assert status["vrrp_status"]["VI_1"] == "MASTER"
    assert len(status["real_server_status"]) == 1

def test_cluster_service_get_node_status_invalid_json(mock_etcd_client):
    # 模拟节点状态数据为无效JSON
    mock_etcd_client.get.return_value = (b'invalid json data', None)
    
    service = ClusterService(mock_etcd_client)
    status = service.get_node_status("test-cluster", "node1")
    
    assert status is not None
    assert "raw_data" in status
    assert status["raw_data"] == "invalid json data"

def test_cluster_service_get_nonexistent_node_status(mock_etcd_client):
    # 模拟节点状态不存在
    mock_etcd_client.get.return_value = (None, None)
    
    service = ClusterService(mock_etcd_client)
    status = service.get_node_status("test-cluster", "node1")
    
    assert status is None

def test_cluster_service_get_real_servers(mock_etcd_client):
    # 模拟集群存在检查
    mock_etcd_client.get.return_value = (b'', Mock())
    
    # 模拟真实服务器数据
    mock_metadata = Mock()
    mock_metadata.key.decode.return_value = "/keepalived/clusters/test-cluster/rs/10.0.0.1:8080"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'{"ip": "10.0.0.1", "port": 8080, "weight": 1}', mock_metadata)
    ]
    
    service = ClusterService(mock_etcd_client)
    real_servers = service.get_rs("test-cluster")
    
    assert len(real_servers) == 1
    assert str(real_servers[0].ip) == "10.0.0.1"
    assert real_servers[0].port == 8080
    assert real_servers[0].weight == 1

def test_cluster_service_get_real_server(mock_etcd_client):
    # 模拟真实服务器数据存在
    mock_etcd_client.get.return_value = (b'{"ip": "10.0.0.1", "port": 8080, "weight": 1}', None)
    
    service = ClusterService(mock_etcd_client)
    rs = service.get_real_server("test-cluster", "10.0.0.1", 8080)
    
    assert rs is not None
    assert str(rs.ip) == "10.0.0.1"
    assert rs.port == 8080
    assert rs.weight == 1

def test_cluster_service_get_nonexistent_real_server(mock_etcd_client):
    # 模拟真实服务器不存在
    mock_etcd_client.get.return_value = (None, None)
    
    service = ClusterService(mock_etcd_client)
    rs = service.get_real_server("test-cluster", "10.0.0.1", 8080)
    
    assert rs is None

# SLBService测试
def test_slb_service_create_slb(mock_etcd_client):
    # 模拟节点数据
    mock_node_metadata = Mock()
    mock_node_metadata.key.decode.return_value = "/keepalived/clusters/test-cluster/nodes/node1"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'{"address": "192.168.1.10", "role": "master"}', mock_node_metadata)
    ]
    
    mock_etcd_client.get.return_value = (None, Mock())
    
    service = SLBService(mock_etcd_client)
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
    
    result = service.create_slb("test-cluster", slb_config)
    
    assert result["message"] == "SLB configuration created"
    # create_slb会调用put方法至少3次:
    # 1. 保存当前配置
    # 2. 保存keepalived配置
    # 3. 保存版本配置
    # 4. 更新版本列表
    assert mock_etcd_client.put.call_count >= 3

@patch("app.services.slb_service.generate_keepalived_config")
def test_slb_service_create_slb_with_keepalived_generation(mock_generate, mock_etcd_client):
    # 模拟集群存在检查
    mock_etcd_client.get.side_effect = [
        (b'', Mock()),  # 用于检查集群是否存在
        (None, Mock())   # 用于其他调用
    ]
    
    # 模拟节点数据
    mock_node_metadata = Mock()
    mock_node_metadata.key.decode.return_value = "/keepalived/clusters/test-cluster/nodes/node1"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'{"address": "192.168.1.10", "role": "master"}', mock_node_metadata)
    ]
    
    mock_generate.return_value = "generated keepalived config"
    
    service = SLBService(mock_etcd_client)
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
    
    result = service.create_slb("test-cluster", slb_config)
    
    assert result["message"] == "SLB configuration created"
    assert mock_generate.call_count >= 1

def test_slb_service_get_slb_config(mock_etcd_client):
    slb_config_dict = {
        "global": {"router_id": "LVS01"},
        "vrrp": {
            "state": "MASTER",
            "interface": "enp1s0",
            "virtual_router_id": 51,
            "priority": 120,
            "advert_int": 1,
            "authentication": "PASS",
            "password": "888888"
        },
        "virtual_server": {
            "port": 80,
            "delay_loop": 6,
            "lb_algo": "rr",
            "lb_kind": "DR",
            "protocol": "TCP"
        },
        "rs": [{"ip": "10.0.0.1", "port": 8080, "weight": 1, "health_check_enabled": True}],
        "health_check": {"type": "TCP", "connect_timeout": 3, "delay_before_retry": 3}
    }
    
    mock_etcd_client.get.return_value = (bytes(json.dumps(slb_config_dict), 'utf-8'), Mock())
    
    service = SLBService(mock_etcd_client)
    config = service.get_slb_config("test-cluster")
    
    assert config is not None
    assert config.global_.router_id == "LVS01"
    assert config.vrrp.priority == 120

def test_slb_service_get_nonexistent_slb_config(mock_etcd_client):
    mock_etcd_client.get.return_value = (None, Mock())
    
    service = SLBService(mock_etcd_client)
    config = service.get_slb_config("test-cluster")
    
    assert config is None

def test_slb_service_list_versions(mock_etcd_client):
    mock_etcd_client.get.return_value = (b'["123", "456"]', Mock())
    
    service = SLBService(mock_etcd_client)
    versions = service.list_versions("test-cluster")
    
    assert len(versions) == 2
    assert "123" in versions
    assert "456" in versions

def test_slb_service_get_version_config(mock_etcd_client):
    slb_config_dict = {
        "global": {"router_id": "LVS01"},
        "vrrp": {
            "state": "MASTER",
            "interface": "enp1s0",
            "virtual_router_id": 51,
            "priority": 120,
            "advert_int": 1,
            "authentication": "PASS",
            "password": "888888"
        },
        "virtual_server": {
            "port": 80,
            "delay_loop": 6,
            "lb_algo": "rr",
            "lb_kind": "DR",
            "protocol": "TCP"
        },
        "rs": [{"ip": "10.0.0.1", "port": 8080, "weight": 1, "health_check_enabled": True}],
        "health_check": {"type": "TCP", "connect_timeout": 3, "delay_before_retry": 3}
    }
    
    mock_etcd_client.get.return_value = (bytes(json.dumps(slb_config_dict), 'utf-8'), Mock())
    
    service = SLBService(mock_etcd_client)
    config = service.get_version_config("test-cluster", "123")
    
    assert config is not None
    assert config.global_.router_id == "LVS01"

def test_slb_service_rollback_slb(mock_etcd_client):
    # 模拟获取版本配置
    slb_config_dict = {
        "global": {"router_id": "LVS01"},
        "vrrp": {
            "state": "MASTER",
            "interface": "enp1s0",
            "virtual_router_id": 51,
            "priority": 120,
            "advert_int": 1,
            "authentication": "PASS",
            "password": "888888"
        },
        "virtual_server": {
            "port": 80,
            "delay_loop": 6,
            "lb_algo": "rr",
            "lb_kind": "DR",
            "protocol": "TCP"
        },
        "rs": [{"ip": "10.0.0.1", "port": 8080, "weight": 1, "health_check_enabled": True}],
        "health_check": {"type": "TCP", "connect_timeout": 3, "delay_before_retry": 3}
    }
    
    # 模拟节点数据
    mock_node_metadata = Mock()
    mock_node_metadata.key.decode.return_value = "/keepalived/clusters/test-cluster/nodes/node1"
    
    mock_etcd_client.get_prefix.return_value = [
        (b'{"address": "192.168.1.10", "role": "master"}', mock_node_metadata)
    ]
    
    mock_etcd_client.get.side_effect = [
        (bytes(json.dumps(slb_config_dict), 'utf-8'), Mock()),  # get version config
        (b'["123"]', Mock()),  # get version list
        (None, Mock())  # for put operations
    ]
    
    service = SLBService(mock_etcd_client)
    result = service.rollback_slb("test-cluster", "123")
    
    assert "rolled back to version 123" in result["message"]
    # rollback_slb会调用put方法至少3次:
    # 1. 保存当前配置
    # 2. 保存keepalived配置
    # 3. 保存版本配置
    # 4. 更新版本列表
    assert mock_etcd_client.put.call_count >= 3

def test_slb_service_rollback_nonexistent_version(mock_etcd_client):
    mock_etcd_client.get.return_value = (None, Mock())
    
    service = SLBService(mock_etcd_client)
    
    with pytest.raises(ValueError, match="Version not found"):
        service.rollback_slb("test-cluster", "999")

def test_slb_service_delete_version(mock_etcd_client):
    # 模拟版本列表数据
    mock_etcd_client.get.side_effect = [
        (b'config_data', Mock()),      # 版本配置存在
        (b'["123", "456"]', Mock())   # 版本列表
    ]
    
    service = SLBService(mock_etcd_client)
    service.delete_version("test-cluster", "123")
    
    # 验证删除操作
    assert mock_etcd_client.delete.call_count == 1
    assert mock_etcd_client.put.call_count == 1

def test_slb_service_delete_nonexistent_version(mock_etcd_client):
    # 模拟版本不存在
    mock_etcd_client.get.return_value = (None, Mock())
    
    service = SLBService(mock_etcd_client)
    
    with pytest.raises(ValueError, match="Version not found"):
        service.delete_version("test-cluster", "999")

@patch("app.services.slb_service.generate_keepalived_config")
def test_slb_service_get_keepalived_config(mock_generate, mock_etcd_client):
    # 模拟SLB配置存在
    slb_config_dict = {
        "global": {"router_id": "LVS01"},
        "vrrp": {
            "state": "MASTER",
            "interface": "enp1s0",
            "virtual_router_id": 51,
            "priority": 120,
            "advert_int": 1,
            "authentication": "PASS",
            "password": "888888"
        },
        "virtual_server": {
            "port": 80,
            "delay_loop": 6,
            "lb_algo": "rr",
            "lb_kind": "DR",
            "protocol": "TCP"
        },
        "rs": [{"ip": "10.0.0.1", "port": 8080, "weight": 1, "health_check_enabled": True}],
        "health_check": {"type": "TCP", "connect_timeout": 3, "delay_before_retry": 3}
    }
    
    mock_etcd_client.get.side_effect = [
        (bytes(json.dumps(slb_config_dict), 'utf-8'), Mock()),  # SLB config
        (b'{"address": "192.168.1.10", "role": "master"}', Mock())  # Node info
    ]
    
    mock_generate.return_value = "generated keepalived config"
    
    service = SLBService(mock_etcd_client)
    config = service.get_keepalived_config("test-cluster", "node1")
    
    assert config == "generated keepalived config"
    mock_generate.assert_called_once()

def test_slb_service_get_keepalived_config_no_slb_config(mock_etcd_client):
    # 模拟SLB配置不存在
    mock_etcd_client.get.return_value = (None, Mock())
    
    service = SLBService(mock_etcd_client)
    config = service.get_keepalived_config("test-cluster", "node1")
    
    assert config is None
