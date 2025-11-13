# API参考

<cite>
**Referenced Files in This Document**   
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [main.py](file://slb-controller/app/main.py)
- [config.py](file://slb-controller/app/core/config.py)
</cite>

## 目录
1. [介绍](#介绍)
2. [认证机制](#认证机制)
3. [速率限制](#速率限制)
4. [API版本控制](#api版本控制)
5. [数据模型](#数据模型)
6. [/clusters端点](#clusters端点)
7. [/slb端点](#slb端点)
8. [/health端点](#health端点)
9. [客户端实现指南](#客户端实现指南)

## 介绍
本API参考文档详细描述了slb-controller提供的RESTful API端点。API提供了对负载均衡集群的完整管理功能，包括集群的CRUD操作、SLB配置管理以及健康检查。所有API端点都通过HTTP方法、URL路径、请求参数、请求体模式、响应格式和可能的错误码进行详细说明。文档使用slb.py中的Pydantic模型精确描述了所有请求和响应的数据结构。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L1-L31)
- [config.py](file://slb-controller/app/core/config.py#L1-L32)

## 认证机制
当前API实现中未包含显式的认证机制。API依赖于网络层面的安全措施和etcd的访问控制来保护资源。所有API端点都可以在没有身份验证的情况下访问，这适用于受信任的内部网络环境。在生产部署中，建议在API前端添加身份验证代理或使用etcd的认证功能来增强安全性。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L8-L15)

## 速率限制
当前API实现中未包含速率限制机制。系统依赖于底层etcd存储的性能和容量来处理请求负载。在高并发场景下，可以通过在API网关层添加速率限制策略来保护后端服务。建议的速率限制策略包括：
- 每个客户端IP每分钟最多100个请求
- 每个集群每分钟最多10个配置更新请求
- 突发限制为正常速率的2倍

**Section sources**
- [main.py](file://slb-controller/app/main.py#L8-L15)

## API版本控制
API通过URL路径进行版本控制，所有端点都位于`/api/v1/`前缀下。这种版本控制策略允许在不破坏现有客户端的情况下进行向后不兼容的更改。当需要引入重大变更时，可以创建新的版本路径（如`/api/v2/`），同时保持旧版本的兼容性。当前版本（v1）被认为是稳定的，并将保持向后兼容，除非有安全或架构上的必要变更。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L18-L20)
- [config.py](file://slb-controller/app/core/config.py#L23)

## 数据模型
本节详细描述了API中使用的核心数据模型，这些模型基于Pydantic定义，确保了数据的类型安全和验证。

### SLBConfig
`SLBConfig`模型定义了负载均衡器的完整配置，包括全局设置、VRRP配置、虚拟服务器设置、真实服务器列表和健康检查配置。

```mermaid
classDiagram
class SLBConfig {
+GlobalConfig global_
+VRRPConfig vrrp
+VirtualServer virtual_server
+List[RealServer] rs
+HealthCheck health_check
}
class GlobalConfig {
+str router_id
+bool lvs_sync_daemon_enabled
}
class VRRPConfig {
+str state
+str interface
+int virtual_router_id
+int priority
+int advert_int
+str authentication
+Optional[str] password
+List[str] virtual_ipaddress
+Optional[bool] nopreempt
+Optional[str] unicast_src_ip
+List[str] unicast_peer
}
class VirtualServer {
+Optional[int] port
+int delay_loop
+str lb_algo
+str lb_kind
+str protocol
+int persistence_timeout
+bool alpha
+int quorum
+int hysteresis
}
class RealServer {
+IPv4Address ip
+int port
+int weight
+bool health_check_enabled
}
class HealthCheck {
+str type
+int connect_timeout
+int delay_before_retry
}
SLBConfig --> GlobalConfig : "包含"
SLBConfig --> VRRPConfig : "包含"
SLBConfig --> VirtualServer : "包含"
SLBConfig --> RealServer : "包含多个"
SLBConfig --> HealthCheck : "包含"
```

**Diagram sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L54-L61)

### ClusterInfo
`ClusterInfo`模型定义了集群的基本信息，包括名称、环境和描述。

```mermaid
classDiagram
class ClusterInfo {
+str name
+Optional[str] environment
+Optional[str] description
}
```

**Diagram sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L71-L76)

### NodeInfo
`NodeInfo`模型定义了集群节点的信息，包括名称、地址、角色和领导状态。

```mermaid
classDiagram
class NodeInfo {
+str name
+IPv4Address address
+str role
+Optional[str] isLeader
}
```

**Diagram sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L63-L69)

## /clusters端点
`/clusters`端点提供了对负载均衡集群的完整CRUD操作，包括集群的创建、读取、更新和删除，以及集群内节点和真实服务器的管理。

### 列出所有集群
列出系统中所有存在的集群。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters`

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters
```

#### 响应格式
```json
[
    "cluster1",
    "cluster2",
    "cluster3"
]
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L27-L34)

### 创建集群
创建一个新的负载均衡集群。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求体模式
```json
{
    "name": "string",
    "environment": "string",
    "description": "string"
}
```

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-cluster",
    "environment": "production",
    "description": "Production load balancer cluster"
  }'
```

#### 响应格式
```json
{
    "name": "my-cluster",
    "status": "created"
}
```

#### 可能的错误码
- `400 Bad Request`: 集群已存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L37-L52)

### 获取集群信息
获取指定集群的详细信息。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster
```

#### 响应格式
```json
{
    "name": "my-cluster",
    "environment": "production",
    "description": "Production load balancer cluster",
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
            "ip": "10.0.0.1",
            "port": 8080,
            "weight": 1,
            "health_check_enabled": true
        }
    ]
}
```

#### 可能的错误码
- `404 Not Found`: 集群不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L55-L64)

### 更新集群
更新指定集群的信息。

**HTTP方法**: `PUT`  
**URL路径**: `/api/v1/clusters/{cluster_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求体模式
```json
{
    "name": "string",
    "environment": "string",
    "description": "string"
}
```

#### 请求示例
```bash
curl -X PUT http://localhost:8000/api/v1/clusters/my-cluster \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-cluster",
    "environment": "production",
    "description": "Updated production load balancer cluster"
  }'
```

#### 响应格式
```json
{
    "name": "my-cluster",
    "status": "updated"
}
```

#### 可能的错误码
- `404 Not Found`: 集群不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L67-L76)

### 删除集群
删除指定的集群。

**HTTP方法**: `DELETE`  
**URL路径**: `/api/v1/clusters/{cluster_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X DELETE http://localhost:8000/api/v1/clusters/my-cluster
```

#### 响应格式
```json
{
    "name": "my-cluster",
    "status": "deleted"
}
```

#### 可能的错误码
- `400 Bad Request`: 集群不为空，包含节点
- `404 Not Found`: 集群不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L100)

### 获取集群节点
获取指定集群的所有节点信息。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/nodes
```

#### 响应格式
```json
[
    {
        "name": "192.168.1.10",
        "address": "192.168.1.10",
        "role": "MASTER",
        "isLeader": "leader"
    }
]
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L103-L110)

### 获取节点状态
获取指定集群中特定节点的详细状态信息。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}/status`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10/status
```

#### 响应格式
```json
{
    "timestamp": 1634567890.123,
    "keepalived_running": true,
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
```

#### 可能的错误码
- `404 Not Found`: 节点状态不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L127-L140)

### 获取节点真实服务器状态
获取指定集群中特定节点的真实服务器状态信息。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}/rs-status`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10/rs-status
```

#### 响应格式
```json
[
    {
        "ip": "192.168.1.100",
        "weight": "1",
        "state": "UP"
    }
]
```

#### 可能的错误码
- `404 Not Found`: 节点状态不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L142-L159)

### 添加节点
为指定集群添加一个节点。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求体模式
```json
{
    "name": "string",
    "address": "string",
    "role": "string"
}
```

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "MASTER"
  }'
```

#### 响应格式
```json
{
    "message": "Node 192.168.1.10 added to cluster my-cluster"
}
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L218)

### 更新节点
更新指定集群中特定节点的信息。

**HTTP方法**: `PUT`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求体模式
```json
{
    "name": "string",
    "address": "string",
    "role": "string"
}
```

#### 请求示例
```bash
curl -X PUT http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10 \
  -H "Content-Type: application/json" \
  -d '{
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "BACKUP"
  }'
```

#### 响应格式
```json
{
    "message": "Node 192.168.1.10 updated"
}
```

#### 可能的错误码
- `404 Not Found`: 节点不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L221-L240)

### 删除节点
从指定集群中删除一个节点。

**HTTP方法**: `DELETE`  
**URL路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求示例
```bash
curl -X DELETE http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10
```

#### 响应格式
```json
{
    "message": "Node 192.168.1.10 deleted from cluster my-cluster"
}
```

#### 可能的错误码
- `404 Not Found`: 节点不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L243-L299)

### 获取真实服务器
获取指定集群的所有真实服务器。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rs`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/rs
```

#### 响应格式
```json
[
    {
        "ip": "10.0.0.1",
        "port": 8080,
        "weight": 1,
        "health_check_enabled": true
    }
]
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L302-L309)

### 获取真实服务器详情
获取指定集群中特定真实服务器的详细信息。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `rs_ip` (路径参数): 真实服务器IP地址
- `rs_port` (路径参数): 真实服务器端口

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/rs/10.0.0.1/8080
```

#### 响应格式
```json
{
    "ip": "10.0.0.1",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": true
}
```

#### 可能的错误码
- `404 Not Found`: 真实服务器不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L311-L324)

### 添加真实服务器
为指定集群添加一个真实服务器。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rs`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求体模式
```json
{
    "ip": "string",
    "port": 0,
    "weight": 0,
    "health_check_enabled": false
}
```

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/rs \
  -H "Content-Type: application/json" \
  -d '{
    "ip": "10.0.0.1",
    "port": 8080,
    "weight": 1,
    "health_check_enabled": true
  }'
```

#### 响应格式
```json
{
    "message": "Real server 10.0.0.1:8080 added to cluster my-cluster"
}
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L327-L361)

### 更新真实服务器
更新指定集群中特定真实服务器的信息。

**HTTP方法**: `PUT`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `rs_ip` (路径参数): 真实服务器IP地址
- `rs_port` (路径参数): 真实服务器端口

#### 请求体模式
```json
{
    "ip": "string",
    "port": 0,
    "weight": 0,
    "health_check_enabled": false
}
```

#### 请求示例
```bash
curl -X PUT http://localhost:8000/api/v1/clusters/my-cluster/rs/10.0.0.1/8080 \
  -H "Content-Type: application/json" \
  -d '{
    "ip": "10.0.0.1",
    "port": 8080,
    "weight": 2,
    "health_check_enabled": true
  }'
```

#### 响应格式
```json
{
    "message": "Real server 10.0.0.1:8080 updated"
}
```

#### 可能的错误码
- `404 Not Found`: 真实服务器不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L364-L381)

### 删除真实服务器
从指定集群中删除一个真实服务器。

**HTTP方法**: `DELETE`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `rs_ip` (路径参数): 真实服务器IP地址
- `rs_port` (路径参数): 真实服务器端口

#### 请求示例
```bash
curl -X DELETE http://localhost:8000/api/v1/clusters/my-cluster/rs/10.0.0.1/8080
```

#### 响应格式
```json
{
    "message": "Real server 10.0.0.1:8080 deleted from cluster my-cluster"
}
```

#### 可能的错误码
- `404 Not Found`: 真实服务器不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L384-L426)

## /slb端点
`/slb`端点提供了对SLB配置的管理功能，包括配置的创建、获取、应用、回滚和版本管理。

### 创建SLB配置
为指定集群创建SLB配置。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/slb`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求体模式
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
        "virtual_ipaddress": [],
        "nopreempt": false,
        "unicast_src_ip": "string",
        "unicast_peer": []
    },
    "virtual_server": {
        "port": 0,
        "delay_loop": 0,
        "lb_algo": "string",
        "lb_kind": "string",
        "protocol": "string",
        "persistence_timeout": 0,
        "alpha": false,
        "quorum": 0,
        "hysteresis": 0
    },
    "rs": [
        {
            "ip": "string",
            "port": 0,
            "weight": 0,
            "health_check_enabled": false
        }
    ],
    "health_check": {
        "type": "string",
        "connect_timeout": 0,
        "delay_before_retry": 0
    }
}
```

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/slb \
  -H "Content-Type: application/json" \
  -d '{
    "global": {
        "router_id": "LVS01"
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
    "rs": [
        {
            "ip": "10.0.0.1",
            "port": 8080,
            "weight": 1
        }
    ],
    "health_check": {
        "type": "TCP",
        "connect_timeout": 3,
        "delay_before_retry": 3
    }
  }'
```

#### 响应格式
```json
{
    "message": "SLB configuration created"
}
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L24-L31)

### 获取SLB配置
获取指定集群的当前SLB配置。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/slb`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/slb
```

#### 响应格式
```json
{
    "global": {
        "router_id": "LVS01",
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
    "rs": [
        {
            "ip": "10.0.0.1",
            "port": 8080,
            "weight": 1,
            "health_check_enabled": true
        }
    ],
    "health_check": {
        "type": "TCP",
        "connect_timeout": 3,
        "delay_before_retry": 3
    }
}
```

#### 可能的错误码
- `404 Not Found`: SLB配置不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L34-L47)

### 获取keepalived配置
获取为特定节点生成的keepalived配置。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/slb/keepalived/{node_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/slb/keepalived/192.168.1.10
```

#### 响应格式
```json
{
    "config": "global_defs {\n    router_id LVS01\n}\n\nvrrp_instance VI_1 {\n    state MASTER\n    interface enp1s0\n    virtual_router_id 51\n    priority 120\n    advert_int 1\n    authentication {\n        auth_type PASS\n        auth_pass 888888\n    }\n    virtual_ipaddress {\n        192.168.1.100/24\n    }\n}\n\nvirtual_server 192.168.1.100 80 {\n    delay_loop 6\n    lb_algo rr\n    lb_kind DR\n    protocol TCP\n    persistence_timeout 360\n    \n    real_server 10.0.0.1 8080 {\n        weight 1\n        TCP_CHECK {\n            connect_timeout 3\n            delay_before_retry 3\n        }\n    }\n}"
}
```

#### 可能的错误码
- `404 Not Found`: SLB配置不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L49-L62)

### 应用SLB配置到所有节点
将SLB配置应用到指定集群的所有节点。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/apply`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/apply
```

#### 响应格式
```json
{
    "message": "SLB configuration applied to 2 nodes",
    "nodes": ["192.168.1.10", "192.168.1.11"]
}
```

#### 可能的错误码
- `404 Not Found`: 集群或SLB配置不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L64-L75)

### 应用SLB配置到指定节点
将SLB配置应用到指定集群的特定节点。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/apply/{node_name}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `node_name` (路径参数): 节点名称（IP地址）

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/apply/192.168.1.10
```

#### 响应格式
```json
{
    "message": "SLB configuration applied to node 192.168.1.10"
}
```

#### 可能的错误码
- `404 Not Found`: 集群、节点或SLB配置不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L77-L87)

### 回滚SLB配置
将SLB配置回滚到指定的版本。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/rollback/{version_id}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `version_id` (路径参数): 版本ID

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/rollback/1634567890.123
```

#### 响应格式
```json
{
    "message": "SLB configuration rolled back to version 1634567890.123"
}
```

#### 可能的错误码
- `404 Not Found`: 版本不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L90-L99)

### 列出配置版本
列出指定集群的所有SLB配置版本。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/clusters/{cluster_name}/versions`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/clusters/my-cluster/versions
```

#### 响应格式
```json
[
    "1634567890.123",
    "1634567891.456",
    "1634567892.789"
]
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L102-L110)

### 删除配置版本
删除指定的SLB配置版本。

**HTTP方法**: `DELETE`  
**URL路径**: `/api/v1/clusters/{cluster_name}/versions/{version_id}`

#### 请求参数
- `cluster_name` (路径参数): 集群名称
- `version_id` (路径参数): 版本ID

#### 请求示例
```bash
curl -X DELETE http://localhost:8000/api/v1/clusters/my-cluster/versions/1634567890.123
```

#### 响应格式
```json
{
    "message": "Version 1634567890.123 deleted"
}
```

#### 可能的错误码
- `404 Not Found`: 版本不存在
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L112-L122)

### 清理历史版本
清理超出限制的历史配置版本。

**HTTP方法**: `POST`  
**URL路径**: `/api/v1/clusters/{cluster_name}/versions/cleanup`

#### 请求参数
- `cluster_name` (路径参数): 集群名称

#### 请求示例
```bash
curl -X POST http://localhost:8000/api/v1/clusters/my-cluster/versions/cleanup
```

#### 响应格式
```json
{
    "message": "Excess versions cleaned up for cluster my-cluster"
}
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L125-L133)

## /health端点
`/health`端点提供了系统的健康检查功能，用于监控API服务的运行状态。

### 健康检查
执行系统的健康检查。

**HTTP方法**: `GET`  
**URL路径**: `/api/v1/health`

#### 请求示例
```bash
curl -X GET http://localhost:8000/api/v1/health
```

#### 响应格式
```json
{
    "status": "healthy"
}
```

#### 可能的错误码
- `500 Internal Server Error`: 服务器内部错误

**Section sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L5-L10)

## 客户端实现指南
本节为开发者提供了实现slb-controller API客户端的指南。

### 基本连接
所有API请求都应发送到API服务器的根URL，例如`http://localhost:8000`。API版本通过URL路径中的`/api/v1/`前缀进行管理。

### 错误处理
客户端应实现适当的错误处理机制，以处理API返回的各种HTTP状态码。特别是：
- `400 Bad Request`: 验证请求参数和请求体
- `404 Not Found`: 检查资源是否存在
- `500 Internal Server Error`: 实现重试逻辑

### 配置管理最佳实践
1. **版本控制**: 利用API的版本管理功能，在应用配置变更前先创建版本快照。
2. **回滚策略**: 在自动化部署流程中实现回滚机制，以便在配置出现问题时快速恢复。
3. **批量操作**: 使用`apply`端点将配置批量应用到所有节点，而不是逐个节点应用。

### 监控和日志
客户端应记录所有API调用的结果，包括请求和响应，以便于故障排除和审计。建议实现以下监控：
- API调用成功率
- 响应时间
- 配置变更历史

**Section sources**
- [main.py](file://slb-controller/app/main.py#L1-L31)
- [config.py](file://slb-controller/app/core/config.py#L1-L32)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L1-L451)
- [slb.py](file://slb-controller/app/api/v1/slb.py#L1-L135)
- [health.py](file://slb-controller/app/api/v1/health.py#L1-L10)