# API参考

<cite>
**本文档中引用的文件**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [main.py](file://slb-controller/app/main.py)
</cite>

## 目录
1. [简介](#简介)
2. [集群管理API](#集群管理api)
3. [SLB配置API](#slb配置api)
4. [健康检查API](#健康检查api)
5. [认证机制与错误处理](#认证机制与错误处理)
6. [API版本控制与兼容性](#api版本控制与兼容性)

## 简介
slb-controller服务提供了一套RESTful API，用于管理负载均衡集群、节点、真实服务器以及SLB配置。API基于FastAPI框架构建，通过etcd作为后端存储，实现了集群配置的持久化和版本管理。本API参考文档详细描述了所有公开的API端点，包括HTTP方法、URL路径、请求参数、请求体结构、响应格式和状态码。

API服务默认运行在8000端口，所有API端点均以`/api/v1`为前缀。服务通过CORS中间件配置了允许的源，支持跨域请求。API设计遵循REST原则，使用标准的HTTP状态码来表示请求结果。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L1-L31)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L1-L451)

## 集群管理API
集群管理API提供了对负载均衡集群的完整生命周期管理，包括创建、查询、更新和删除集群，以及对集群内节点和真实服务器的管理。

### 集群操作
集群操作API允许用户管理集群的基本信息和生命周期。

#### 列出所有集群
获取系统中所有集群的名称列表。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters`
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
["cluster1", "cluster2", "cluster3"]
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L27-L35)

#### 创建集群
创建一个新的负载均衡集群。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `400 Bad Request` - 集群已存在
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "name": "string",
  "environment": "string",
  "description": "string"
}
```

**响应示例**:
```json
{
  "name": "my-cluster",
  "status": "created"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-cluster", "environment": "production", "description": "Production cluster"}'
```

**Python请求示例**:
```python
import requests
data = {
    "name": "my-cluster",
    "environment": "production",
    "description": "Production cluster"
}
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L37-L53)

#### 获取集群信息
获取指定集群的详细信息。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 集群不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "name": "my-cluster",
  "environment": "production",
  "description": "Production cluster",
  "nodes": [
    {
      "name": "192.168.1.10",
      "address": "192.168.1.10",
      "role": "MASTER",
      "isLeader": "leader"
    }
  ],
  "real_servers": [
    {
      "ip": "192.168.1.101",
      "port": 8080,
      "weight": 1,
      "health_check_enabled": true
    }
  ]
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L55-L65)

#### 更新集群
更新指定集群的信息。

- **HTTP方法**: `PUT`
- **URL路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 集群不存在
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "name": "string",
  "environment": "string",
  "description": "string"
}
```

**响应示例**:
```json
{
  "name": "my-cluster",
  "status": "updated"
}
```

**curl命令示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/clusters/my-cluster" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-cluster", "environment": "production", "description": "Updated description"}'
```

**Python请求示例**:
```python
import requests
data = {
    "name": "my-cluster",
    "environment": "production",
    "description": "Updated description"
}
response = requests.put("http://localhost:8000/api/v1/clusters/my-cluster", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L67-L77)

#### 删除集群
删除指定的集群。

- **HTTP方法**: `DELETE`
- **URL路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `400 Bad Request` - 集群非空，包含节点
  - `404 Not Found` - 集群不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "name": "my-cluster",
  "status": "deleted"
}
```

**curl命令示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster"
```

**Python请求示例**:
```python
import requests
response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L101)

### 节点管理
节点管理API提供了对集群中节点的增删改查操作。

#### 获取集群节点列表
获取指定集群中所有节点的信息。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/nodes`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
[
  {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "MASTER",
    "isLeader": "leader"
  },
  {
    "name": "192.168.1.11",
    "address": "192.168.1.11",
    "role": "BACKUP",
    "isLeader": "standby"
  }
]
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/nodes"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/nodes")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L103-L111)

#### 获取节点信息
获取指定集群中特定节点的详细信息。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `node_name` (string): 节点名称（IP地址）
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "name": "192.168.1.10",
  "address": "192.168.1.10",
  "role": "MASTER",
  "isLeader": "leader"
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L113-L125)

#### 添加节点
为指定集群添加一个节点。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/nodes`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "name": "string",
  "address": "string",
  "role": "string"
}
```

**响应示例**:
```json
{
  "message": "Node 192.168.1.10 added to cluster my-cluster"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/nodes" \
  -H "Content-Type: application/json" \
  -d '{"name": "192.168.1.10", "address": "192.168.1.10", "role": "MASTER"}'
```

**Python请求示例**:
```python
import requests
data = {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "MASTER"
}
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/nodes", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L219)

#### 更新节点
更新指定集群中特定节点的信息。

- **HTTP方法**: `PUT`
- **URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `node_name` (string): 节点名称（IP地址）
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "name": "string",
  "address": "string",
  "role": "string"
}
```

**响应示例**:
```json
{
  "message": "Node 192.168.1.10 updated"
}
```

**curl命令示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10" \
  -H "Content-Type: application/json" \
  -d '{"name": "192.168.1.10", "address": "192.168.1.10", "role": "BACKUP"}'
```

**Python请求示例**:
```python
import requests
data = {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "BACKUP"
}
response = requests.put("http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L221-L241)

#### 删除节点
从指定集群中删除一个节点。

- **HTTP方法**: `DELETE`
- **URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `node_name` (string): 节点名称（IP地址）
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "Node 192.168.1.10 deleted from cluster my-cluster"
}
```

**curl命令示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10"
```

**Python请求示例**:
```python
import requests
response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L243-L299)

### 真实服务器管理
真实服务器管理API提供了对集群中真实服务器的增删改查操作。

#### 获取真实服务器列表
获取指定集群中所有真实服务器的信息。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rs`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
[
  {
    "ip": "192.168.1.101",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": true
  },
  {
    "ip": "192.168.1.102",
    "port": 8080,
    "weight": 2,
    "health_check_enabled": true
  }
]
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/rs"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/rs")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L302-L310)

#### 获取真实服务器信息
获取指定集群中特定真实服务器的详细信息。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `rs_ip` (string): 真实服务器IP地址
  - `rs_port` (integer): 真实服务器端口
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "ip": "192.168.1.101",
  "port": 8080,
  "weight": 1,
  "health_check_enabled": true
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L312-L324)

#### 添加真实服务器
为指定集群添加一个真实服务器。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rs`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "ip": "string",
  "port": 0,
  "weight": 0,
  "health_check_enabled": true
}
```

**响应示例**:
```json
{
  "message": "Real server 192.168.1.101:8080 added to cluster my-cluster"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/rs" \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.101", "port": 8080, "weight": 1, "health_check_enabled": true}'
```

**Python请求示例**:
```python
import requests
data = {
    "ip": "192.168.1.101",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": True
}
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/rs", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L327-L362)

#### 更新真实服务器
更新指定集群中特定真实服务器的信息。

- **HTTP方法**: `PUT`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `rs_ip` (string): 真实服务器IP地址
  - `rs_port` (integer): 真实服务器端口
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "ip": "string",
  "port": 0,
  "weight": 0,
  "health_check_enabled": true
}
```

**响应示例**:
```json
{
  "message": "Real server 192.168.1.101:8080 updated"
}
```

**curl命令示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080" \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.101", "port": 8080, "weight": 2, "health_check_enabled": true}'
```

**Python请求示例**:
```python
import requests
data = {
    "ip": "192.168.1.101",
    "port": 8080,
    "weight": 2,
    "health_check_enabled": True
}
response = requests.put("http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080", json=data)
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L364-L382)

#### 删除真实服务器
从指定集群中删除一个真实服务器。

- **HTTP方法**: `DELETE`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `rs_ip` (string): 真实服务器IP地址
  - `rs_port` (integer): 真实服务器端口
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "Real server 192.168.1.101:8080 deleted from cluster my-cluster"
}
```

**curl命令示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080"
```

**Python请求示例**:
```python
import requests
response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster/rs/192.168.1.101/8080")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L384-L427)

## SLB配置API
SLB配置API提供了对负载均衡配置的完整管理功能，包括配置的创建、应用、回滚和版本管理。

### 配置管理
配置管理API允许用户创建和获取SLB配置。

#### 创建SLB配置
为指定集群创建SLB配置。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/slb`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: `application/json`
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**请求体结构**:
```json
{
  "global": {
    "router_id": "string",
    "lvs_sync_daemon_enabled": false
  },
  "vrrp": {
    "state": "string",
    "interface": "string",
    "virtual_router_id": 0,
    "priority": 0,
    "advert_int": 0,
    "authentication": "string",
    "password": "string",
    "virtual_ipaddress": [
      "string"
    ],
    "nopreempt": true,
    "unicast_src_ip": "string",
    "unicast_peer": [
      "string"
    ]
  },
  "virtual_server": {
    "port": 0,
    "delay_loop": 0,
    "lb_algo": "string",
    "lb_kind": "string",
    "protocol": "string",
    "persistence_timeout": 0,
    "alpha": true,
    "quorum": 0,
    "hysteresis": 0
  },
  "rs": [
    {
      "ip": "string",
      "port": 0,
      "weight": 0,
      "health_check_enabled": true
    }
  ],
  "health_check": {
    "type": "string",
    "connect_timeout": 0,
    "delay_before_retry": 0
  }
}
```

**响应示例**:
```json
{
  "message": "SLB configuration created"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/slb" \
  -H "Content-Type: application/json" \
  -d '{
    "global": {
      "router_id": "LVS_my-cluster"
    },
    "vrrp": {
      "state": "MASTER",
      "interface": "enp1s0",
      "virtual_router_id": 51,
      "priority": 120,
      "advert_int": 1,
      "authentication": "PASS",
      "password": "888888",
      "virtual_ipaddress": ["192.168.1.100/24"]
    },
    "virtual_server": {
      "port": 80,
      "delay_loop": 6,
      "lb_algo": "rr",
      "lb_kind": "DR",
      "protocol": "TCP"
    },
    "rs": [],
    "health_check": {
      "type": "TCP",
      "connect_timeout": 3,
      "delay_before_retry": 3
    }
  }'
```

**Python请求示例**:
```python
import requests
data = {
    "global": {
        "router_id": "LVS_my-cluster"
    },
    "vrrp": {
        "state": "MASTER",
        "interface": "enp1s0",
        "virtual_router_id": 51,
        "priority": 120,
        "advert_int": 1,
        "authentication": "PASS",
        "password": "888888",
        "virtual_ipaddress": ["192.168.1.100/24"]
    },
    "virtual_server": {
        "port": 80,
        "delay_loop": 6,
        "lb_algo": "rr",
        "lb_kind": "DR",
        "protocol": "TCP"
    },
    "rs": [],
    "health_check": {
        "type": "TCP",
        "connect_timeout": 3,
        "delay_before_retry": 3
    }
}
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/slb", json=data)
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L24-L32)

#### 获取SLB配置
获取指定集群的当前SLB配置。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/slb`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - SLB配置不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "global": {
    "router_id": "LVS_my-cluster",
    "lvs_sync_daemon_enabled": false
  },
  "vrrp": {
    "state": "MASTER",
    "interface": "enp1s0",
    "virtual_router_id": 51,
    "priority": 120,
    "advert_int": 1,
    "authentication": "PASS",
    "password": "888888",
    "virtual_ipaddress": ["192.168.1.100/24"],
    "unicast_src_ip": "192.168.1.10",
    "unicast_peer": []
  },
  "virtual_server": {
    "port": 80,
    "delay_loop": 6,
    "lb_algo": "rr",
    "lb_kind": "DR",
    "protocol": "TCP",
    "persistence_timeout": 360,
    "alpha": true,
    "quorum": 1,
    "hysteresis": 0
  },
  "rs": [],
  "health_check": {
    "type": "TCP",
    "connect_timeout": 3,
    "delay_before_retry": 3
  }
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/slb"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/slb")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L34-L47)

#### 获取节点的Keepalived配置
获取为指定节点生成的keepalived配置。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/slb/keepalived/{node_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `node_name` (string): 节点名称（IP地址）
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - SLB配置不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "config": "global_defs {\n    router_id LVS_my-cluster\n}\n\nvrrp_instance VI_1 {\n    state MASTER\n    interface enp1s0\n    virtual_router_id 51\n    priority 120\n    advert_int 1\n    authentication {\n        auth_type PASS\n        auth_pass 888888\n    }\n    virtual_ipaddress {\n        192.168.1.100/24\n    }\n}\n"
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/slb/keepalived/192.168.1.10"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/slb/keepalived/192.168.1.10")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L49-L62)

### 配置应用
配置应用API允许用户将SLB配置应用到集群中的节点。

#### 应用配置到所有节点
将SLB配置应用到指定集群中的所有节点。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/apply`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - SLB配置不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "SLB configuration applied to 2 nodes",
  "nodes": [
    "192.168.1.10",
    "192.168.1.11"
  ]
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/apply"
```

**Python请求示例**:
```python
import requests
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/apply")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L64-L75)

#### 应用配置到指定节点
将SLB配置应用到指定集群中的特定节点。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/apply/{node_name}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `node_name` (string): 节点名称（IP地址）
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - SLB配置或节点不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "SLB configuration applied to node 192.168.1.10"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/apply/192.168.1.10"
```

**Python请求示例**:
```python
import requests
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/apply/192.168.1.10")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L77-L88)

### 配置版本管理
配置版本管理API提供了对SLB配置的历史版本管理功能，包括回滚、查看版本列表和删除版本。

#### 回滚配置
将指定集群的SLB配置回滚到历史版本。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/rollback/{version_id}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `version_id` (string): 版本ID
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 版本不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "SLB configuration rolled back to version 1698765432.123456"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/rollback/1698765432.123456"
```

**Python请求示例**:
```python
import requests
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/rollback/1698765432.123456")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L90-L100)

#### 获取配置版本列表
获取指定集群的所有SLB配置版本ID列表。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/clusters/{cluster_name}/versions`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
[
  "1698765432.123456",
  "1698765433.789012",
  "1698765434.345678"
]
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/versions"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster/versions")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L102-L110)

#### 删除配置版本
删除指定集群的特定SLB配置版本。

- **HTTP方法**: `DELETE`
- **URL路径**: `/api/v1/clusters/{cluster_name}/versions/{version_id}`
- **路径参数**:
  - `cluster_name` (string): 集群名称
  - `version_id` (string): 版本ID
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `404 Not Found` - 版本不存在
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "Version 1698765432.123456 deleted"
}
```

**curl命令示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/versions/1698765432.123456"
```

**Python请求示例**:
```python
import requests
response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster/versions/1698765432.123456")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L112-L123)

#### 清理历史版本
清理指定集群超出限制的历史SLB配置版本。

- **HTTP方法**: `POST`
- **URL路径**: `/api/v1/clusters/{cluster_name}/versions/cleanup`
- **路径参数**:
  - `cluster_name` (string): 集群名称
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 
  - `500 Internal Server Error` - 服务器内部错误

**响应示例**:
```json
{
  "message": "Excess versions cleaned up for cluster my-cluster"
}
```

**curl命令示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/versions/cleanup"
```

**Python请求示例**:
```python
import requests
response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/versions/cleanup")
print(response.json())
```

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L125-L134)

## 健康检查API
健康检查API提供了服务健康状态的检查功能。

### 健康检查
健康检查端点用于检查slb-controller服务的运行状态。

- **HTTP方法**: `GET`
- **URL路径**: `/api/v1/health`
- **请求参数**: 无
- **请求体**: 无
- **响应格式**: `application/json`
- **成功状态码**: `200 OK`
- **错误状态码**: 无

**响应示例**:
```json
{
  "status": "healthy"
}
```

**curl命令示例**:
```bash
curl -X GET "http://localhost:8000/api/v1/health"
```

**Python请求示例**:
```python
import requests
response = requests.get("http://localhost:8000/api/v1/health")
print(response.json())
```

**Section sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L5-L9)

## 认证机制与错误处理
slb-controller服务目前未实现认证机制，所有API端点均为公开访问。在生产环境中，建议通过反向代理或API网关添加认证和授权层。

### 错误处理模式
API使用标准的HTTP状态码来表示请求结果，并在响应体中提供详细的错误信息。

#### 错误响应格式
当请求失败时，API返回以下格式的JSON响应：

```json
{
  "detail": "错误描述信息"
}
```

#### 常见错误状态码
- `400 Bad Request`: 请求参数或请求体格式错误
- `404 Not Found`: 请求的资源不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L34-L35)
- [slb.py](file://slb-controller/app/api/v1/slb.py#L30-L32)

## API版本控制与兼容性
slb-controller服务采用语义化版本控制策略，API版本通过URL路径中的`/api/v1`前缀进行管理。

### 版本控制策略
- 主版本号（v1）：表示API的重大变更，可能包含不兼容的修改
- 次版本号：表示向后兼容的功能新增
- 修订版本号：表示向后兼容的问题修正

当前API版本为v1，未来如有重大变更，将通过新的版本号（如v2）提供，同时保持旧版本的兼容性。

### 兼容性考虑
- 新增API端点不会影响现有功能
- 修改现有API端点时，将保持向后兼容性
- 废弃的API端点将保留一段时间，并在文档中明确标注
- 通过版本前缀隔离不同版本的API

**Section sources**
- [main.py](file://slb-controller/app/main.py#L18-L20)