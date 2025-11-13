# SLB服务

<cite>
**本文档引用的文件**   
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [config.py](file://slb-controller/app/core/config.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
</cite>

## 目录
1. [SLBService类概述](#slbservice类概述)
2. [核心功能详解](#核心功能详解)
3. [配置版本控制机制](#配置版本控制机制)
4. [配置序列化与反序列化](#配置序列化与反序列化)
5. [异常处理与日志记录](#异常处理与日志记录)
6. [API接口映射](#api接口映射)

## SLBService类概述

SLBService类是slb-controller中的核心组件，负责SLB配置的管理、版本控制和节点配置分发。该类通过etcd作为配置存储后端，实现了高可用的配置管理服务。SLBService不仅管理SLB的配置生命周期，还负责将高层配置转化为节点级的keepalived配置，并通过etcd分发到各个节点。

该服务类的主要职责包括：
- 创建和持久化SLB配置
- 管理配置版本历史
- 将配置应用到集群节点
- 生成和分发keepalived配置
- 提供配置回滚功能

**Section sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L16-L464)

## 核心功能详解

### create_slb方法

`create_slb`方法是SLB配置管理的核心入口，负责创建和持久化SLB配置。该方法首先检查unicast_src_ip是否为空，如果为空则从集群节点信息中获取第一个节点的地址作为默认值。然后将配置保存到etcd的当前配置键中，同时触发版本保存机制。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant SLBService as "SLBService"
participant Etcd as "etcd"
Client->>SLBService : create_slb(cluster_name, config)
SLBService->>SLBService : 检查unicast_src_ip
alt unicast_src_ip为空
SLBService->>SLBService : 获取集群节点
SLBService->>SLBService : 使用第一个节点地址
end
SLBService->>Etcd : 保存当前配置
SLBService->>SLBService : _save_version()
SLBService->>SLBService : _cleanup_excess_versions()
SLBService-->>Client : 返回成功消息
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L143-L168)

### 配置应用方法

SLBService提供了两个关键方法来将配置应用到节点：`apply_slb_config_to_nodes`和`apply_slb_config_to_node`。这两个方法负责将高层SLB配置转化为节点级的keepalived配置。

`apply_slb_config_to_nodes`方法将配置应用到集群中的所有节点，而`apply_slb_config_to_node`则针对特定节点。两个方法都遵循相同的处理流程：获取当前SLB配置，获取节点信息，更新节点角色，生成keepalived配置，并通过etcd分发。

```mermaid
flowchart TD
A[开始] --> B{获取SLB配置}
B --> C{配置存在?}
C --> |否| D[返回错误]
C --> |是| E{获取节点信息}
E --> F{节点存在?}
F --> |否| G[返回错误]
F --> |是| H[更新节点角色]
H --> I[生成keepalived配置]
I --> J[通过etcd分发配置]
J --> K[记录日志]
K --> L[返回成功]
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L194-L231)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L233-L274)

### _get_keepalived_config方法

`_get_keepalived_config`方法利用`keepalived_generator`模块生成实际的keepalived配置文件。该方法首先获取SLB配置，如果配置不存在则创建默认配置。然后获取节点信息以确定节点角色，最后调用`generate_keepalived_config`函数生成配置。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant SLBService as "SLBService"
participant Generator as "keepalived_generator"
Client->>SLBService : get_keepalived_config(cluster_name, node_name)
SLBService->>SLBService : get_slb_config()
alt 配置不存在
SLBService->>SLBService : create_default_slb_config()
end
SLBService->>SLBService : 获取节点信息
SLBService->>Generator : generate_keepalived_config()
Generator-->>SLBService : 返回配置字符串
SLBService-->>Client : 返回配置
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L367-L395)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L12-L184)

## 配置版本控制机制

SLBService实现了完整的配置版本控制机制，包括版本保存、清理、回滚等功能。

### 版本保存与清理

`_save_version`方法负责保存配置版本，最多保留`SLB_CONFIG_VERSIONS_LIMIT`个版本。当版本数量达到上限时，自动删除最旧的版本。`_cleanup_excess_versions`方法用于清理超出限制的历史版本。

```mermaid
flowchart TD
A[开始] --> B[获取现有版本列表]
B --> C{版本数 >= 限制?}
C --> |是| D[删除最旧版本]
D --> E[更新版本列表]
C --> |否| F[生成新版本ID]
F --> G[保存配置版本]
G --> H[更新版本列表]
H --> I[结束]
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L20-L51)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L53-L78)

### 版本管理方法

SLBService提供了完整的版本管理API：

- `list_versions`: 列出集群的所有配置版本
- `get_version_config`: 获取指定版本的配置
- `rollback_slb`: 回滚到指定版本的配置
- `delete_version`: 删除指定的配置版本

`rollback_slb`方法是版本控制的核心，它首先获取指定版本的配置，然后应用到所有节点，最后将回滚后的配置保存为新版本。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant SLBService as "SLBService"
participant Etcd as "etcd"
Client->>SLBService : rollback_slb(cluster_name, version_id)
SLBService->>SLBService : get_version_config()
SLBService->>Etcd : 应用配置到current键
SLBService->>SLBService : 获取集群节点
loop 每个节点
SLBService->>SLBService : 更新节点角色
SLBService->>SLBService : 生成keepalived配置
SLBService->>Etcd : 分发配置
end
SLBService->>SLBService : _save_version()
SLBService-->>Client : 返回成功消息
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L300-L309)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L311-L322)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L324-L365)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L80-L100)

### SLB_CONFIG_VERSIONS_LIMIT配置项

`SLB_CONFIG_VERSIONS_LIMIT`配置项定义了保留的配置版本数量限制，默认值为10。该配置从环境变量`SLB_CONFIG_VERSIONS_LIMIT`中读取，允许在部署时进行自定义。

```mermaid
classDiagram
class Settings {
+ETCD_HOST : str
+ETCD_PORT : int
+API_V1_STR : str
+PROJECT_NAME : str
+KEEPALIVED_CONFIG_PATH : str
+SLB_CONFIG_VERSIONS_LIMIT : int
}
class Config {
+ETCD_PREFIX : str
+CLUSTERS_PREFIX : str
+CLUSTER_CONFIG : str
+CLUSTER_NODES : str
+CLUSTER_RS : str
+CLUSTER_VERSIONS : str
}
Settings --> Config : "包含"
```

**Diagram sources**
- [config.py](file://slb-controller/app/core/config.py#L17-L31)

## 配置序列化与反序列化

SLBService实现了IPv4Address类型的序列化和反序列化处理，确保配置在存储和读取时的正确性。

### IPv4Address处理逻辑

```mermaid
flowchart TD
A[开始] --> B{是字典?}
B --> |是| C[遍历键值对]
C --> D{值是字典?}
D --> |是| E[递归处理]
D --> |否| F{值是列表?}
F --> |是| G[遍历列表项]
G --> H{项是字典?}
H --> |是| I[递归处理]
H --> |否| J{是IPv4Address?}
J --> |是| K[转换为字符串]
J --> |否| L[检查特定字段]
L --> M{键在['vip','ip','address']?}
M --> |是| N[尝试转换为IPv4Address]
M --> |否| O[保持原值]
```

**Diagram sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L432-L445)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L447-L464)

## 异常处理与日志记录

SLBService实现了完善的异常处理和日志记录策略，确保系统的稳定性和可维护性。

### 异常处理策略

- 在关键操作中使用try-catch块捕获异常
- 对于节点配置应用，单个节点失败不会影响其他节点
- 提供清晰的错误消息，便于问题排查
- 记录详细的日志信息，包括操作上下文

### 日志记录策略

- 使用标准的Python logging模块
- 记录关键操作的开始和结束
- 记录配置变更、版本操作等重要事件
- 包含集群名称、节点名称等上下文信息
- 记录错误堆栈，便于调试

**Section sources**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L14-L464)

## API接口映射

SLBService的功能通过REST API暴露给外部系统，主要API端点包括：

```mermaid
classDiagram
class SLBConfig {
+global_ : GlobalConfig
+vrrp : VRRPConfig
+virtual_server : VirtualServer
+rs : List[RealServer]
+health_check : HealthCheck
}
class VRRPConfig {
+state : str
+interface : str
+virtual_router_id : int
+priority : int
+advert_int : int
+authentication : str
+password : Optional[str]
+virtual_ipaddress : List[str]
+unicast_src_ip : Optional[str]
+unicast_peer : List[str]
}
class VirtualServer {
+port : Optional[int]
+delay_loop : int
+lb_algo : str
+lb_kind : str
+protocol : str
+persistence_timeout : int
+alpha : bool
+quorum : int
+hysteresis : int
}
class RealServer {
+ip : IPv4Address
+port : int
+weight : int
+health_check_enabled : bool
}
SLBConfig --> VRRPConfig : "包含"
SLBConfig --> VirtualServer : "包含"
SLBConfig --> RealServer : "包含"
```

**Diagram sources**
- [slb.py](file://slb-controller/app/schemas/slb.py#L54-L61)
- [slb.py](file://slb-controller/app/api/v1/slb.py#L24-L31)
- [slb.py](file://slb-controller/app/api/v1/slb.py#L77-L87)
- [slb.py](file://slb-controller/app/api/v1/slb.py#L102-L109)