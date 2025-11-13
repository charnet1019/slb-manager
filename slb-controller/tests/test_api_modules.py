import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import json

from app.main import app
from app.services.cluster_service import ClusterService

client = TestClient(app)

# 集群API测试
@patch('app.api.v1.clusters.get_etcd_client')
def test_get_clusters(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'list_clusters', return_value=["cluster1", "cluster2"]) as mock_list:
        response = client.get("/api/v1/clusters")
        assert response.status_code == 200
        assert response.json() == ["cluster1", "cluster2"]

@patch('app.api.v1.clusters.get_etcd_client')
def test_create_cluster(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'create_cluster', return_value={"name": "new-cluster", "status": "created"}) as mock_create:
        response = client.post("/api/v1/clusters/new-cluster")
        assert response.status_code == 200
        assert response.json() == {"name": "new-cluster", "status": "created"}

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_cluster(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_cluster', return_value={
        "name": "test-cluster",
        "nodes": [],
        "real_servers": []
    }) as mock_get:
        response = client.get("/api/v1/clusters/test-cluster")
        assert response.status_code == 200
        assert response.json()["name"] == "test-cluster"

@patch('app.api.v1.clusters.get_etcd_client')
def test_delete_cluster(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'delete_cluster', return_value={"name": "test-cluster", "status": "deleted"}) as mock_delete:
        response = client.delete("/api/v1/clusters/test-cluster")
        assert response.status_code == 200
        assert response.json() == {"name": "test-cluster", "status": "deleted"}

# 节点API测试
@patch('app.api.v1.clusters.get_etcd_client')
def test_get_nodes(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_nodes', return_value=[
        {"name": "node1", "address": "192.168.1.10", "role": "master"}
    ]) as mock_get_nodes:
        response = client.get("/api/v1/clusters/test-cluster/nodes")
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["name"] == "node1"

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_node(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_node', return_value={
        "name": "node1", 
        "address": "192.168.1.10", 
        "role": "master"
    }) as mock_get_node:
        response = client.get("/api/v1/clusters/test-cluster/nodes/node1")
        assert response.status_code == 200
        assert response.json()["name"] == "node1"

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_nonexistent_node(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_node', return_value=None) as mock_get_node:
        response = client.get("/api/v1/clusters/test-cluster/nodes/nonexistent")
        assert response.status_code == 404

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_node_status(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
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
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_node_status', return_value=status_data) as mock_get_status:
        response = client.get("/api/v1/clusters/test-cluster/nodes/node1/status")
        assert response.status_code == 200
        assert response.json()["timestamp"] == 1634567890.123
        assert response.json()["keepalived_running"] == True

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_nonexistent_node_status(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_node_status', return_value=None) as mock_get_status:
        response = client.get("/api/v1/clusters/test-cluster/nodes/nonexistent/status")
        assert response.status_code == 404

# 真实服务器API测试
@patch('app.api.v1.clusters.get_etcd_client')
def test_get_real_servers(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_rs', return_value=[
        {"ip": "10.0.0.1", "port": 8080, "weight": 1}
    ]) as mock_get_rs:
        response = client.get("/api/v1/clusters/test-cluster/rs")
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["ip"] == "10.0.0.1"

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_real_server(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_real_server', return_value={
        "ip": "10.0.0.1", 
        "port": 8080, 
        "weight": 1
    }) as mock_get_rs:
        response = client.get("/api/v1/clusters/test-cluster/rs/10.0.0.1/8080")
        assert response.status_code == 200
        assert response.json()["ip"] == "10.0.0.1"

@patch('app.api.v1.clusters.get_etcd_client')
def test_get_nonexistent_real_server(mock_get_etcd):
    # 模拟etcd客户端
    mock_etcd_client = Mock()
    mock_get_etcd.return_value = mock_etcd_client
    
    # 模拟ClusterService的行为
    with patch.object(ClusterService, 'get_real_server', return_value=None) as mock_get_rs:
        response = client.get("/api/v1/clusters/test-cluster/rs/10.0.0.99/8080")
        assert response.status_code == 404