# 集群管理API

<cite>
**本文档引用的文件**   
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [config.py](file://slb-controller/app/core/config.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [main.py](file://slb-controller/app/main.py)
</cite>

## 目录
1. [简介](#简介)
2. [集群生命周期管理](#集群生命周期管理)
3. [节点管理接口](#节点管理接口)
4. [真实服务器管理接口](#真实服务器管理接口)
5. [集群与节点关系管理](#集群与节点关系管理)
6. [错误码说明](#错误码说明)

## 简介
集群管理API提供了完整的集群生命周期管理功能，包括集群的创建、查询、更新和删除操作。同时支持对集群内节点和真实服务器（Real Server）的管理。所有API端点均通过etcd作为后端存储，确保配置的一致性和高可用性。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L1-L31)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L1-L451)

## 集群生命周期管理
集群生命周期管理API提供对集群的完整CRUD操作，包括创建、查询、更新和删除。

### 创建集群
创建新的负载均衡集群。

**端点**: `POST /api/v1/clusters/{cluster_name}`

**请求体**:
```json
{
  "name": "string",
  "environment": "string",
  "description": "string"
}
```

**curl示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-cluster",
    "environment": "production",
    "description": "Production load balancer cluster"
  }'
```

**Python请求示例**:
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster"
data = {
    "name": "my-cluster",
    "environment": "production",
    "description": "Production load balancer cluster"
}
response = requests.post(url, json=data)
print(response.json())
```

**响应格式**:
```json
{
  "name": "my-cluster",
  "status": "created"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L37-L53)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L73-L101)

### 查询集群
获取集群列表或特定集群的详细信息。

**获取所有集群**:
- **端点**: `GET /api/v1/clusters`
- **响应格式**: `["cluster1", "cluster2"]`

**获取特定集群**:
- **端点**: `GET /api/v1/clusters/{cluster_name}`
- **响应格式**:
```json
{
  "name": "string",
  "environment": "string",
  "description": "string",
  "nodes": [],
  "real_servers": []
}
```

**curl示例**:
```bash
# 获取所有集群
curl -X GET "http://localhost:8000/api/v1/clusters"

# 获取特定集群
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster"
```

**Python请求示例**:
```python
import requests

# 获取所有集群
response = requests.get("http://localhost:8000/api/v1/clusters")
print(response.json())

# 获取特定集群
response = requests.get("http://localhost:8000/api/v1/clusters/my-cluster")
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L27-L35)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L55-L66)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L35-L72)

### 更新集群
更新现有集群的信息。

**端点**: `PUT /api/v1/clusters/{cluster_name}`

**请求体**:
```json
{
  "name": "string",
  "environment": "string",
  "description": "string"
}
```

**curl示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/clusters/my-cluster" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-cluster",
    "environment": "production",
    "description": "Updated description"
  }'
```

**Python请求示例**:
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster"
data = {
    "name": "my-cluster",
    "environment": "production",
    "description": "Updated description"
}
response = requests.put(url, json=data)
print(response.json())
```

**响应格式**:
```json
{
  "name": "my-cluster",
  "status": "updated"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L67-L77)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L103-L121)

### 删除集群
删除指定的集群。

**端点**: `DELETE /api/v1/clusters/{cluster_name}`

**约束条件**: 删除集群前必须清空所有节点，否则会返回400错误。

**curl示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster"
```

**Python请求示例**:
```python
import requests

response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster")
print(response.json())
```

**响应格式**:
```json
{
  "name": "my-cluster",
  "status": "deleted"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L101)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L123-L137)

## 节点管理接口
节点管理API用于管理集群中的负载均衡节点。

### 添加节点
将节点添加到指定集群。

**端点**: `POST /api/v1/clusters/{cluster_name}/nodes`

**请求体**:
```json
{
  "name": "string",
  "address": "string",
  "role": "string"
}
```

**curl示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/nodes" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "master"
  }'
```

**Python请求示例**:
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/nodes"
data = {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "master"
}
response = requests.post(url, json=data)
print(response.json())
```

**响应格式**:
```json
{
  "message": "Node 192.168.1.10 added to cluster my-cluster"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L219)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L139-L202)

### 获取节点列表
获取集群中所有节点的信息。

**端点**: `GET /api/v1/clusters/{cluster_name}/nodes`

**响应格式**:
```json
[
  {
    "name": "string",
    "address": "string",
    "role": "string",
    "isLeader": "string"
  }
]
```

**curl示例**:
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
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L139-L202)

### 更新节点
更新集群中节点的信息。

**端点**: `PUT /api/v1/clusters/{cluster_name}/nodes/{node_name}`

**请求体**:
```json
{
  "name": "string",
  "address": "string",
  "role": "string"
}
```

**curl示例**:
```bash
curl -X PUT "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "backup"
  }'
```

**Python请求示例**:
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10"
data = {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "backup"
}
response = requests.put(url, json=data)
print(response.json())
```

**响应格式**:
```json
{
  "message": "Node 192.168.1.10 updated"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L221-L241)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L221-L242)

### 删除节点
从集群中删除节点。

**端点**: `DELETE /api/v1/clusters/{cluster_name}/nodes/{node_name}`

**curl示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10"
```

**Python请求示例**:
```python
import requests

response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10")
print(response.json())
```

**响应格式**:
```json
{
  "message": "Node 192.168.1.10 deleted from cluster my-cluster"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L243-L300)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L243-L299)

## 真实服务器管理接口
真实服务器管理API用于管理负载均衡后端的真实服务器。

### 添加真实服务器
为集群添加真实服务器。

**端点**: `POST /api/v1/clusters/{cluster_name}/rs`

**请求体**:
```json
{
  "ip": "string",
  "port": 0,
  "weight": 0,
  "health_check_enabled": true
}
```

**curl示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/rs" \
  -H "Content-Type: application/json" \
  -d '{
    "ip": "10.0.0.1",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": true
  }'
```

**Python请求示例**:
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/rs"
data = {
    "ip": "10.0.0.1",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": True
}
response = requests.post(url, json=data)
print(response.json())
```

**响应格式**:
```json
{
  "message": "Real server 10.0.0.1:8080 added to cluster my-cluster"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L327-L362)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L275-L294)

### 获取真实服务器列表
获取集群中所有真实服务器的信息。

**端点**: `GET /api/v1/clusters/{cluster_name}/rs`

**响应格式**:
```json
[
  {
    "ip": "string",
    "port": 0,
    "weight": 0,
    "health_check_enabled": true
  }
]
```

**curl示例**:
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
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L275-L294)

### 删除真实服务器
从集群中删除真实服务器。

**端点**: `DELETE /api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`

**curl示例**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/rs/10.0.0.1/8080"
```

**Python请求示例**:
```python
import requests

response = requests.delete("http://localhost:8000/api/v1/clusters/my-cluster/rs/10.0.0.1/8080")
print(response.json())
```

**响应格式**:
```json
{
  "message": "Real server 10.0.0.1:8080 deleted from cluster my-cluster"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L384-L427)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L384-L426)

## 集群与节点关系管理
集群与节点之间的归属关系通过etcd中的键值对进行管理。

### 归属关系机制
- **全局节点信息**: 存储在 `/keepalived/nodes/{node_ip}` 路径下，包含节点的集群归属信息
- **集群节点信息**: 存储在 `/keepalived/clusters/{cluster_name}/nodes/{node_name}` 路径下，包含节点在集群中的角色等信息
- **状态同步**: 当节点被添加到集群时，会同时更新全局节点信息和集群节点信息

### 分配节点到集群
通过专用API将节点分配到集群。

**端点**: `POST /api/v1/clusters/{cluster_name}/assign/{node_name}`

**curl示例**:
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/assign/192.168.1.10?role=master"
```

**Python请求示例**:
```python
import requests

response = requests.post("http://localhost:8000/api/v1/clusters/my-cluster/assign/192.168.1.10", params={"role": "master"})
print(response.json())
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L431-L450)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L377-L449)

## 错误码说明
API操作可能返回的错误码及其含义。

| 错误码 | 含义 | 示例场景 |
|--------|------|----------|
| 400 | 请求错误 | 删除非空集群 |
| 404 | 资源未找到 | 操作不存在的集群或节点 |
| 500 | 服务器内部错误 | etcd连接失败或配置解析错误 |

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L34-L35)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L62-L64)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L89-L91)