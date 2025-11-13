# 集群管理API

<cite>
**本文档引用的文件**   
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [config.py](file://slb-controller/app/core/config.py)
</cite>

## 目录
1. [简介](#简介)
2. [核心数据模型](#核心数据模型)
3. [集群CRUD操作](#集群crud操作)
4. [节点管理功能](#节点管理功能)
5. [etcd存储交互逻辑](#etcd存储交互逻辑)
6. [异常处理策略](#异常处理策略)
7. [使用示例](#使用示例)

## 简介
集群管理API提供了对负载均衡集群的完整生命周期管理功能，包括集群的创建、查询、更新和删除操作，以及集群内节点的添加、删除和状态查询。API通过etcd作为后端存储，实现了集群配置的持久化和分布式协调。所有API端点均位于`/api/v1/clusters`路径下，遵循RESTful设计原则。

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L1-L451)

## 核心数据模型
API使用Pydantic模型来定义请求和响应的数据结构，确保类型安全和数据验证。

### ClusterInfo 模型
`ClusterInfo`模型用于描述集群的基本信息，包含以下字段：

| 字段 | 类型 | 是否必需 | 描述 |
|------|------|----------|------|
| name | str | 是 | 集群名称 |
| environment | str | 否 | 集群环境（如生产、测试） |
| description | str | 否 | 集群描述 |

**Section sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L72-L78)

### NodeInfo 模型
`NodeInfo`模型用于描述节点的信息，包含以下字段：

| 字段 | 类型 | 是否必需 | 描述 |
|------|------|----------|------|
| name | str | 是 | 节点名称（通常为IP地址） |
| address | IPv4Address | 是 | 节点IP地址 |
| role | str | 是 | 节点角色（"MASTER" 或 "BACKUP"） |
| isLeader | str | 否 | 节点领导状态（"leader"、"standby" 或空字符串） |

**Section sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L64-L70)

## 集群CRUD操作
集群CRUD操作提供了对集群资源的完整管理功能。

### list_clusters
列出所有集群

- **HTTP方法**: GET
- **请求路径**: `/api/v1/clusters`
- **参数**: 无
- **响应格式**: `List[str]`
- **示例响应**: `["cluster1", "cluster2"]`

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L27-L34)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L15-L32)

### create_cluster
创建新集群

- **HTTP方法**: POST
- **请求路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **请求体**: `ClusterInfo` 对象
- **响应格式**: `Dict`
- **示例响应**: `{"name": "new-cluster", "status": "created"}`

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L37-L52)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L73-L100)

### get_cluster
获取集群详细信息

- **HTTP方法**: GET
- **请求路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **响应格式**: `Dict` 包含集群信息、节点列表和真实服务器列表
- **示例响应**: 
```json
{
  "name": "test-cluster",
  "environment": "",
  "description": "",
  "nodes": [],
  "real_servers": []
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L55-L64)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L35-L70)

### update_cluster
更新集群信息

- **HTTP方法**: PUT
- **请求路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **请求体**: `ClusterInfo` 对象
- **响应格式**: `Dict`
- **示例响应**: `{"name": "test-cluster", "status": "updated"}`

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L67-L76)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L103-L120)

### delete_cluster
删除集群

- **HTTP方法**: DELETE
- **请求路径**: `/api/v1/clusters/{cluster_name}`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **响应格式**: `Dict`
- **示例响应**: `{"name": "test-cluster", "status": "deleted"}`
- **约束**: 只有当集群不包含任何节点时才能删除

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L100)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L123-L136)

## 节点管理功能
节点管理功能提供了对集群内节点的增删查操作。

### get_nodes
获取集群下的所有节点

- **HTTP方法**: GET
- **请求路径**: `/api/v1/clusters/{cluster_name}/nodes`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **响应格式**: `List[NodeInfo]`
- **示例响应**: 
```json
[
  {
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "master",
    "isLeader": "leader"
  }
]
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L103-L110)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py#L139-L200)

### add_node
为集群添加节点

- **HTTP方法**: POST
- **请求路径**: `/api/v1/clusters/{cluster_name}/nodes`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
- **请求体**: `NodeInfo` 对象
- **响应格式**: `Dict`
- **示例响应**: `{"message": "Node 192.168.1.10 added to cluster test-cluster"}`
- **行为**: 
  1. 检查集群是否存在，不存在则创建
  2. 更新全局节点信息，标记归属集群
  3. 在集群中创建节点条目
  4. 如果不存在SLB配置，则创建默认配置

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L218)

### delete_node
从集群中删除节点

- **HTTP方法**: DELETE
- **请求路径**: `/api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **路径参数**: 
  - `cluster_name` (str): 集群名称
  - `node_name` (str): 节点名称
- **响应格式**: `Dict`
- **示例响应**: `{"message": "Node 192.168.1.10 deleted from cluster test-cluster"}`
- **行为**: 
  1. 更新全局节点信息，标记为未分配
  2. 删除节点状态信息
  3. 清空节点的keepalived配置
  4. 删除节点本身

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L243-L299)

## etcd存储交互逻辑
API通过etcd实现数据的持久化存储和分布式协调，使用预定义的路径结构来组织数据。

### 存储路径结构
```mermaid
graph TD
etcd_root[/keepalived] --> clusters[clusters]
etcd_root --> nodes[nodes]
clusters --> cluster_name[cluster_name]
cluster_name --> config[config]
cluster_name --> nodes[nodes]
cluster_name --> rs[rs]
cluster_name --> versions[versions]
nodes --> node_ip[node_ip]
```

**Diagram sources**
- [config.py](file://slb-controller/app/core/config.py#L5-L15)

### 数据同步机制
当节点被添加到集群时，系统会同步更新两个位置的数据：
1. **全局节点信息**: 在`/keepalived/nodes/{node_ip}`路径下更新节点的集群归属和状态
2. **集群节点信息**: 在`/keepalived/clusters/{cluster_name}/nodes/{node_ip}`路径下创建节点条目

这种双重存储机制确保了节点信息的一致性和可追溯性。

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L218)
- [config.py](file://slb-controller/app/core/config.py#L8-L14)

## 异常处理策略
API实现了分层的异常处理策略，确保错误信息的准确性和系统的稳定性。

### 400错误（业务逻辑验证）
- **触发条件**:
  - 尝试删除非空集群
  - 访问不存在的集群或节点
  - 提供无效的请求数据
- **响应示例**: 
```json
{
  "detail": "Cluster test-cluster is not empty. It contains 1 node(s). Please remove all nodes before deleting the cluster."
}
```

### 500错误（系统异常）
- **触发条件**:
  - etcd连接失败
  - 数据解析错误
  - 内部服务异常
- **响应示例**: 
```json
{
  "detail": "Internal server error"
}
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L34-L35)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L50-L51)

## 使用示例
以下示例展示了集群创建、节点分配和状态查询的完整流程。

### 创建集群
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-cluster",
    "environment": "production",
    "description": "Production load balancer cluster"
  }'
```

### 添加节点
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/nodes" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "192.168.1.10",
    "address": "192.168.1.10",
    "role": "MASTER"
  }'
```

### 查询集群状态
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster"
```

### 删除节点
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/nodes/192.168.1.10"
```

### 删除集群
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster"
```

**Section sources**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L37-L52)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L162-L218)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L100)