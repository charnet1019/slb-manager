# SLB Controller

SLB Controller是SLB Manager系统的控制平面组件，负责接收用户请求，生成配置，并将配置写入etcd。

## 功能特性

- 集群管理（创建、删除、查询）
- 节点管理（添加、删除、查询）
- 真实服务器管理（添加、删除、查询）
- SLB配置管理（创建、回滚、查询）
- 节点状态监控（查询节点运行状态）

## 系统架构

```
User -> SLB Controller -> etcd <- (Watch) -> SLB Agent -> keepalived
                                   |
                                   -> (Status Reporting) -> etcd
```

## API接口

### 集群管理接口

#### 列出所有集群
- **URL**: `GET /api/v1/clusters`
- **描述**: 获取系统中所有集群的列表
- **响应**: `200 OK`
  ```json
  [
    "cluster1",
    "cluster2"
  ]
  ```

#### 创建集群
- **URL**: `POST /api/v1/clusters/{cluster_name}`
- **描述**: 创建一个新的集群
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: 
  - `200 OK` - 成功创建
  - `400 Bad Request` - 集群已存在
  - `500 Internal Server Error` - 服务器内部错误

#### 获取集群详情
- **URL**: `GET /api/v1/clusters/{cluster_name}`
- **描述**: 获取指定集群的详细信息
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: 
  - `200 OK` - 返回集群信息
  - `404 Not Found` - 集群不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 删除集群
- **URL**: `DELETE /api/v1/clusters/{cluster_name}`
- **描述**: 删除指定的集群及其所有相关数据
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: 
  - `200 OK` - 成功删除
  - `404 Not Found` - 集群不存在
  - `500 Internal Server Error` - 服务器内部错误

### 节点管理接口

#### 列出所有节点
- **URL**: `GET /api/v1/nodes`
- **描述**: 获取系统中所有节点的信息（无论是否分配到集群）
- **响应**: `200 OK`
  ```json
  [
    {
      "name": "node1",
      "hostname": "host1",
      "ip": "192.168.1.10",
      "status": "active",
      "cluster": "cluster1"
    }
  ]
  ```

#### 将节点分配到集群
- **URL**: `POST /api/v1/clusters/{cluster_name}/assign/{node_name}`
- **描述**: 将指定节点分配到集群
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
  - `role` (query): 节点角色，可选值为"master"或"backup"，默认为"backup"
- **响应**: 
  - `200 OK` - 成功分配
  - `400 Bad Request` - 集群或节点不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 列出集群中的所有节点
- **URL**: `GET /api/v1/clusters/{cluster_name}/nodes`
- **描述**: 获取指定集群下所有节点的信息
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: `200 OK`
  ```json
  [
    {
      "name": "node1",
      "address": "192.168.1.10",
      "role": "master"
    },
    {
      "name": "node2", 
      "address": "192.168.1.11",
      "role": "backup"
    }
  ]
  ```

#### 添加节点
- **URL**: `POST /api/v1/clusters/{cluster_name}/nodes`
- **描述**: 向指定集群添加新节点
- **参数**:
  - `cluster_name` (path): 集群名称
  - 请求体:
    ```json
    {
      "name": "node3",
      "address": "192.168.1.12",
      "role": "backup"
    }
    ```
- **响应**: 
  - `200 OK` - 成功添加
  - `500 Internal Server Error` - 服务器内部错误

#### 获取节点详情
- **URL**: `GET /api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **描述**: 获取指定节点的详细信息
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
- **响应**: 
  - `200 OK` - 返回节点信息
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 更新节点信息
- **URL**: `PUT /api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **描述**: 更新指定节点的信息
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
  - 请求体:
    ```json
    {
      "name": "node1",
      "address": "192.168.1.20",
      "role": "master"
    }
    ```
- **响应**: 
  - `200 OK` - 成功更新
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 删除节点
- **URL**: `DELETE /api/v1/clusters/{cluster_name}/nodes/{node_name}`
- **描述**: 从集群中删除指定节点
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
- **响应**: 
  - `200 OK` - 成功删除
  - `404 Not Found` - 节点不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 获取节点状态
- **URL**: `GET /api/v1/clusters/{cluster_name}/nodes/{node_name}/status`
- **描述**: 获取指定节点的运行状态信息
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
- **响应**: `200 OK`
  ```json
  {
    "timestamp": 1623456789.123,
    "node_name": "node1",
    "cluster_name": "cluster1",
    "keepalived_running": true,
    "vrrp_status": {
      "VI_1": "MASTER"
    },
    "real_server_status": [
      {
        "vip": "192.168.1.100",
        "vip_port": 80,
        "ip": "10.0.0.1",
        "port": 8080,
        "weight": "1",
        "state": "UP"
      }
    ],
    "config_vrrp_instances": ["VI_1"],
    "config_real_servers": [
      {
        "ip": "192.168.1.100",
        "port": "80"
      }
    ]
  }
  ```
  - `404 Not Found` - 节点状态不存在
  - `500 Internal Server Error` - 服务器内部错误

### 真实服务器管理接口

#### 列出集群中的所有真实服务器
- **URL**: `GET /api/v1/clusters/{cluster_name}/rs`
- **描述**: 获取指定集群下所有真实服务器的信息
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: `200 OK`
  ```json
  [
    {
      "ip": "10.0.0.1",
      "port": 8080,
      "weight": 1
    },
    {
      "ip": "10.0.0.2",
      "port": 8080,
      "weight": 2
    }
  ]
  ```

#### 添加真实服务器
- **URL**: `POST /api/v1/clusters/{cluster_name}/rs`
- **描述**: 向指定集群添加新的真实服务器
- **参数**:
  - `cluster_name` (path): 集群名称
  - 请求体:
    ```json
    {
      "ip": "10.0.0.3",
      "port": 8080,
      "weight": 1
    }
    ```
- **响应**: 
  - `200 OK` - 成功添加
  - `500 Internal Server Error` - 服务器内部错误

#### 获取真实服务器详情
- **URL**: `GET /api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **描述**: 获取指定真实服务器的详细信息
- **参数**:
  - `cluster_name` (path): 集群名称
  - `rs_ip` (path): 真实服务器IP地址
  - `rs_port` (path): 真实服务器端口
- **响应**: 
  - `200 OK` - 返回真实服务器信息
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 更新真实服务器
- **URL**: `PUT /api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **描述**: 更新指定真实服务器的信息
- **参数**:
  - `cluster_name` (path): 集群名称
  - `rs_ip` (path): 真实服务器IP地址
  - `rs_port` (path): 真实服务器端口
  - 请求体:
    ```json
    {
      "ip": "10.0.0.1",
      "port": 8080,
      "weight": 3
    }
    ```
- **响应**: 
  - `200 OK` - 成功更新
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 删除真实服务器
- **URL**: `DELETE /api/v1/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}`
- **描述**: 从集群中删除指定的真实服务器
- **参数**:
  - `cluster_name` (path): 集群名称
  - `rs_ip` (path): 真实服务器IP地址
  - `rs_port` (path): 真实服务器端口
- **响应**: 
  - `200 OK` - 成功删除
  - `404 Not Found` - 真实服务器不存在
  - `500 Internal Server Error` - 服务器内部错误

### SLB配置管理接口

#### 创建SLB配置
- **URL**: `POST /api/v1/clusters/{cluster_name}/slb`
- **描述**: 为指定集群创建SLB配置
- **参数**:
  - `cluster_name` (path): 集群名称
  - 请求体:
    ```json
    {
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
        "virtual_ipaddress": [
          "192.168.1.100/24"
        ],
        "nopreempt": null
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
- **响应**: 
  - `200 OK` - 成功创建
  - `500 Internal Server Error` - 服务器内部错误

#### 获取当前SLB配置
- **URL**: `GET /api/v1/clusters/{cluster_name}/slb`
- **描述**: 获取指定集群的当前SLB配置
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: 
  - `200 OK` - 返回当前配置
  - `404 Not Found` - 配置不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 获取节点的Keepalived配置
- **URL**: `GET /api/v1/clusters/{cluster_name}/slb/keepalived/{node_name}`
- **描述**: 获取为指定节点生成的Keepalived配置
- **参数**:
  - `cluster_name` (path): 集群名称
  - `node_name` (path): 节点名称
- **响应**: 
  - `200 OK` - 返回配置内容
    ```json
    {
      "config": "generated keepalived config content"
    }
    ```
  - `404 Not Found` - 配置不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 回滚SLB配置
- **URL**: `POST /api/v1/clusters/{cluster_name}/rollback/{version_id}`
- **描述**: 将指定集群的SLB配置回滚到指定版本
- **参数**:
  - `cluster_name` (path): 集群名称
  - `version_id` (path): 版本ID
- **响应**: 
  - `200 OK` - 成功回滚
  - `404 Not Found` - 版本不存在
  - `500 Internal Server Error` - 服务器内部错误

#### 列出配置版本
- **URL**: `GET /api/v1/clusters/{cluster_name}/versions`
- **描述**: 获取指定集群的所有配置版本列表
- **参数**:
  - `cluster_name` (path): 集群名称
- **响应**: `200 OK`
  ```json
  [
    "1623456789.123",
    "1623456790.456"
  ]
  ```

#### 删除配置版本
- **URL**: `DELETE /api/v1/clusters/{cluster_name}/versions/{version_id}`
- **描述**: 删除指定的配置版本
- **参数**:
  - `cluster_name` (path): 集群名称
  - `version_id` (path): 版本ID
- **响应**: 
  - `200 OK` - 成功删除
  - `404 Not Found` - 版本不存在
  - `500 Internal Server Error` - 服务器内部错误

## 配置

Controller通过环境变量进行配置：

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| ETCD_HOST | 192.168.0.10 | etcd服务器地址 |
| ETCD_PORT | 2379 | etcd服务器端口 |

## 运行方式

```bash
# 设置环境变量
export ETCD_HOST=192.168.0.10
export ETCD_PORT=2379

# 运行Controller
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 节点状态监控

Controller可以查询slb-agent上报的节点状态信息，包括：
- keepalived服务运行状态
- VRRP实例状态（MASTER/BACKUP等）
- 真实服务器健康状态
- 配置中的VRRP实例信息
- 配置中的真实服务器信息

状态信息由slb-agent定期上报到etcd，Controller通过API接口提供查询功能。

## 依赖

- Python 3.7+
- FastAPI
- etcd3 Python库
- Uvicorn

## 测试

运行单元测试：

```bash
python3 -m pytest tests/
```