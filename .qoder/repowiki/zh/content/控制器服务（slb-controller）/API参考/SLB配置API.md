# SLB配置API

<cite>
**本文档中引用的文件**   
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [api.ts](file://slb-frontend/src/services/api.ts)
</cite>

## 目录
1. [简介](#简介)
2. [创建SLB配置](#创建slb配置)
3. [获取当前配置](#获取当前配置)
4. [配置应用机制](#配置应用机制)
5. [配置版本控制](#配置版本控制)
6. [配置版本存储策略](#配置版本存储策略)

## 简介
SLB配置API提供了一套完整的负载均衡配置管理功能，支持配置的全生命周期管理。该API允许用户为集群创建SLB配置、获取当前配置、将配置应用到节点、以及管理配置版本。系统通过etcd存储配置数据，并为每个配置变更创建版本记录，支持回滚到任意历史版本。

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L1-L135)

## 创建SLB配置
创建SLB配置的API端点为 `POST /clusters/{cluster_name}/slb`，用于为指定集群创建或更新SLB配置。请求体包含完整的SLB配置结构，系统会自动保存当前配置并创建一个新的版本记录。

### 请求参数
请求体为JSON格式，包含以下配置结构：

- **global_**: 全局配置
  - `router_id`: 路由器ID，用于标识集群
  - `lvs_sync_daemon_enabled`: 是否启用LVS同步守护进程

- **vrrp**: VRRP协议配置
  - `state`: 节点状态（MASTER/BACKUP）
  - `interface`: 网络接口名称
  - `virtual_router_id`: 虚拟路由器ID（1-255）
  - `priority`: 优先级（1-255）
  - `advert_int`: 通告间隔（秒）
  - `authentication`: 认证方式（PASS/NONE）
  - `password`: 认证密码
  - `virtual_ipaddress`: 虚拟IP地址列表
  - `unicast_src_ip`: 单播源IP地址
  - `unicast_peer`: 单播对端IP地址列表

- **virtual_server**: 虚拟服务器配置
  - `port`: 虚拟服务器端口（1-65535）
  - `delay_loop`: 健康检查延迟（秒）
  - `lb_algo`: 负载均衡算法（rr, wrr, lc, wlc等）
  - `lb_kind`: 负载均衡模式（NAT, DR, TUN）
  - `protocol`: 协议类型（TCP/UDP）
  - `persistence_timeout`: 会话保持时间（秒）

- **rs**: 真实服务器列表
  - `ip`: 真实服务器IP地址
  - `port`: 真实服务器端口（1-65535）
  - `weight`: 权重（0+）
  - `health_check_enabled`: 是否启用健康检查

- **health_check**: 健康检查配置
  - `type`: 检查类型（TCP/UDP）
  - `connect_timeout`: 连接超时时间（秒）
  - `delay_before_retry`: 重试前延迟（秒）

### 示例请求
使用curl命令创建SLB配置：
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

使用Python代码创建SLB配置：
```python
import requests
import json

url = "http://localhost:8000/api/v1/clusters/my-cluster/slb"
headers = {"Content-Type": "application/json"}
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
}

response = requests.post(url, headers=headers, data=json.dumps(data))
print(response.json())
```

### 成功响应
```json
{
  "message": "SLB configuration created"
}
```

### 错误处理
- **500 Internal Server Error**: 当配置创建过程中发生内部错误时返回
- **404 Not Found**: 当指定的集群不存在时返回

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L24-L31)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L143-L168)
- [slb.py](file://slb-controller/app/schemas/slb.py#L54-L61)

## 获取当前配置
获取当前SLB配置的API端点为 `GET /clusters/{cluster_name}/slb`，用于获取指定集群的当前SLB配置。

### 响应格式
成功响应返回完整的SLB配置JSON对象：
```json
{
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
    "virtual_ipaddress": ["192.168.1.100/24"],
    "unicast_src_ip": "192.168.1.10"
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

### 示例请求
使用curl命令获取当前配置：
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/slb"
```

使用Python代码获取当前配置：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/slb"
response = requests.get(url)
print(response.json())
```

### 错误处理
- **404 Not Found**: 当指定的集群不存在或没有配置时返回
- **500 Internal Server Error**: 当获取配置过程中发生内部错误时返回

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L34-L46)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L276-L298)

## 配置应用机制
SLB配置提供两种应用方式：应用到所有节点和应用到指定节点，以满足不同的运维需求。

### 应用到所有节点
API端点为 `POST /clusters/{cluster_name}/apply`，将当前SLB配置应用到集群中的所有节点。

#### 使用场景
- 集群初始化后首次部署配置
- 配置变更后需要同步到所有节点
- 故障恢复后重新应用配置

#### 示例请求
使用curl命令应用配置到所有节点：
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/apply"
```

使用Python代码应用配置到所有节点：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/apply"
response = requests.post(url)
print(response.json())
```

#### 成功响应
```json
{
  "message": "SLB configuration applied to 2 nodes",
  "nodes": ["node1", "node2"]
}
```

### 应用到指定节点
API端点为 `POST /clusters/{cluster_name}/apply/{node_name}`，将当前SLB配置应用到指定节点。

#### 使用场景
- 单个节点故障修复后重新应用配置
- 节点升级后需要重新加载配置
- 调试特定节点的配置问题

#### 示例请求
使用curl命令应用配置到指定节点：
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/apply/node1"
```

使用Python代码应用配置到指定节点：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/apply/node1"
response = requests.post(url)
print(response.json())
```

#### 成功响应
```json
{
  "message": "SLB configuration applied to node node1"
}
```

### 差异对比
| 特性 | 应用到所有节点 | 应用到指定节点 |
|------|----------------|----------------|
| API端点 | `/clusters/{cluster_name}/apply` | `/clusters/{cluster_name}/apply/{node_name}` |
| 影响范围 | 集群中所有节点 | 单个指定节点 |
| 使用频率 | 较高（批量操作） | 较低（特定场景） |
| 执行时间 | 较长（多节点） | 较短（单节点） |
| 故障影响 | 影响整个集群 | 仅影响单个节点 |

### 错误处理
两种应用方式共享相同的错误处理模式：
- **404 Not Found**: 当指定的集群或节点不存在时返回
- **500 Internal Server Error**: 当应用配置过程中发生内部错误时返回

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L64-L87)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L194-L231)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L233-L274)

## 配置版本控制
SLB配置系统提供完整的版本控制功能，支持配置的版本管理、回滚、清理等操作。

### 回滚到指定版本
API端点为 `POST /clusters/{cluster_name}/rollback/{version_id}`，用于将配置回滚到指定的历史版本。

#### 示例请求
使用curl命令回滚到指定版本：
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/rollback/1234567890"
```

使用Python代码回滚到指定版本：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/rollback/1234567890"
response = requests.post(url)
print(response.json())
```

#### 成功响应
```json
{
  "message": "SLB configuration rolled back to version 1234567890"
}
```

### 列出所有版本
API端点为 `GET /clusters/{cluster_name}/versions`，用于获取集群的所有配置版本ID列表。

#### 示例请求
使用curl命令列出所有版本：
```bash
curl -X GET "http://localhost:8000/api/v1/clusters/my-cluster/versions"
```

使用Python代码列出所有版本：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/versions"
response = requests.get(url)
print(response.json())
```

#### 成功响应
```json
["1234567890", "1234567891", "1234567892"]
```

### 删除特定版本
API端点为 `DELETE /clusters/{cluster_name}/versions/{version_id}`，用于删除指定的配置版本。

#### 示例请求
使用curl命令删除特定版本：
```bash
curl -X DELETE "http://localhost:8000/api/v1/clusters/my-cluster/versions/1234567890"
```

使用Python代码删除特定版本：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/versions/1234567890"
response = requests.delete(url)
print(response.json())
```

#### 成功响应
```json
{
  "message": "Version 1234567890 deleted"
}
```

### 清理过期版本
API端点为 `POST /clusters/{cluster_name}/versions/cleanup`，用于清理超出保留数量限制的历史版本。

#### 示例请求
使用curl命令清理过期版本：
```bash
curl -X POST "http://localhost:8000/api/v1/clusters/my-cluster/versions/cleanup"
```

使用Python代码清理过期版本：
```python
import requests

url = "http://localhost:8000/api/v1/clusters/my-cluster/versions/cleanup"
response = requests.post(url)
print(response.json())
```

#### 成功响应
```json
{
  "message": "Excess versions cleaned up for cluster my-cluster"
}
```

### 错误处理
- **404 Not Found**: 当指定的版本不存在时返回
- **500 Internal Server Error**: 当版本操作过程中发生内部错误时返回

**Section sources**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L90-L134)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L324-L365)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L300-L309)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L80-L100)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L53-L78)

## 配置版本存储策略
SLB配置系统采用基于etcd的版本存储策略，确保配置历史的安全性和可追溯性。

### 存储机制
系统使用etcd作为配置存储后端，每个配置版本都以独立的键值对形式存储。配置版本的存储路径遵循以下模式：
- 当前配置: `/keepalived/clusters/{cluster_name}/config/current`
- 版本列表: `/keepalived/clusters/{cluster_name}/config/versions`
- 版本配置: `/keepalived/clusters/{cluster_name}/config/versions/{version_id}`

### 默认保留数量
系统默认保留最近的10个配置版本。当版本数量超过此限制时，最旧的版本将被自动清理。此限制可通过环境变量 `SLB_CONFIG_VERSIONS_LIMIT` 进行配置。

### 版本ID生成
版本ID基于时间戳生成，确保唯一性和可排序性。每个版本ID都是创建时刻的Unix时间戳（毫秒级精度），便于按时间顺序排列和查找。

### 存储优化
系统在保存新配置时会自动执行以下优化操作：
1. 序列化IPv4Address对象为字符串格式
2. 清理超出限制的过期版本
3. 更新版本列表的元数据

这些机制确保了配置存储的高效性和可靠性，同时避免了存储空间的无限增长。

**Section sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L20-L51)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L53-L78)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L16-L464)
- [core/config.py](file://slb-controller/app/core/config.py#L29-L29)