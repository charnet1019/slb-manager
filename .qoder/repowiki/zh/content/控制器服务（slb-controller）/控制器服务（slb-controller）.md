# 控制器服务（slb-controller）

<cite>
**本文档引用文件**   
- [main.py](file://slb-controller/app/main.py)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [config.py](file://slb-controller/app/core/config.py)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概述](#架构概述)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)

## 简介
slb-controller 是负载均衡管理系统的核心控制平面服务，负责管理集群配置、处理业务逻辑并生成 keepalived 配置。该服务通过 RESTful API 暴露功能，支持集群管理、SLB 配置创建与应用、健康检查等核心功能。它与 etcd 分布式键值存储协同工作，实现配置的持久化和节点间同步。控制器服务还实现了配置版本控制和回滚机制，确保系统配置的安全性和可恢复性。

## 项目结构
slb-controller 服务采用模块化设计，主要包含 API 路由、核心配置、数据模型、业务服务和工具函数等组件。服务通过 FastAPI 框架构建，实现了清晰的分层架构。

```mermaid
graph TD
subgraph "API 路由"
A[clusters.py]
B[slb.py]
C[health.py]
end
subgraph "核心模块"
D[main.py]
E[config.py]
F[schemas/slb.py]
end
subgraph "业务逻辑"
G[slb_service.py]
H[cluster_service.py]
end
subgraph "工具函数"
I[keepalived_generator.py]
end
A --> D
B --> D
C --> D
G --> B
H --> A
I --> G
F --> G
F --> H
E --> D
E --> G
E --> H
```

**图表来源**
- [main.py](file://slb-controller/app/main.py)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

**章节来源**
- [main.py](file://slb-controller/app/main.py)
- [app](file://slb-controller/app)

## 核心组件
slb-controller 的核心组件包括 API 路由处理器、业务逻辑服务和配置生成器。API 路由组件负责接收和响应 HTTP 请求，业务逻辑服务处理核心功能如集群管理和 SLB 配置，配置生成器则负责将高级配置转换为具体的 keepalived.conf 文件。这些组件通过依赖注入机制协同工作，确保代码的可测试性和可维护性。

**章节来源**
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

## 架构概述
slb-controller 采用分层架构设计，从上到下分为 API 层、服务层和数据访问层。API 层暴露 RESTful 接口，服务层实现业务逻辑，数据访问层与 etcd 交互。这种分层设计实现了关注点分离，提高了代码的可维护性。

```mermaid
graph TD
A[前端] --> B[API 层]
B --> C[服务层]
C --> D[数据访问层]
D --> E[etcd]
B --> F[配置生成器]
F --> C
C --> G[日志记录]
C --> H[错误处理]
```

**图表来源**
- [main.py](file://slb-controller/app/main.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

## 详细组件分析

### API 路由分析
slb-controller 提供了三个主要的 API 端点：/api/v1/clusters、/api/v1/slb 和 /api/v1/health。这些端点分别处理集群管理、SLB 配置和健康检查功能。

#### 集群管理 API
集群管理 API 提供了对集群的完整生命周期管理，包括创建、读取、更新和删除操作。

```mermaid
classDiagram
class ClustersAPI {
+list_clusters() List[str]
+create_cluster(cluster_name : str, cluster_info : ClusterInfo)
+get_cluster(cluster_name : str) Dict
+update_cluster(cluster_name : str, cluster_info : ClusterInfo)
+delete_cluster(cluster_name : str)
+get_nodes(cluster_name : str) List[NodeInfo]
+add_node(cluster_name : str, node_info : NodeInfo)
+delete_node(cluster_name : str, node_name : str)
}
```

**图表来源**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)

#### SLB 配置 API
SLB 配置 API 提供了对负载均衡配置的管理功能，包括创建、应用和回滚配置。

```mermaid
classDiagram
class SLBAPI {
+create_slb(cluster_name : str, slb_config : SLBConfig)
+get_slb(cluster_name : str) SLBConfig
+apply_slb_config(cluster_name : str)
+apply_slb_config_to_node(cluster_name : str, node_name : str)
+rollback(cluster_name : str, version_id : str)
+list_versions(cluster_name : str) List[str]
+delete_version(cluster_name : str, version_id : str)
}
```

**图表来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py)

#### 健康检查 API
健康检查 API 提供了一个简单的端点来检查服务的运行状态。

```mermaid
classDiagram
class HealthAPI {
+health_check() Dict
}
```

**图表来源**
- [health.py](file://slb-controller/app/api/v1/health.py)

### 业务逻辑分析
业务逻辑主要由 slb_service.py 和 cluster_service.py 两个模块实现，它们封装了核心的业务规则和数据处理逻辑。

#### SLB 服务分析
SLB 服务负责处理与负载均衡相关的所有业务逻辑，包括配置管理、版本控制和配置应用。

```mermaid
classDiagram
class SLBService {
-etcd : etcd3.Etcd3Client
+create_slb(cluster_name : str, config : SLBConfig)
+get_slb_config(cluster_name : str) Optional[SLBConfig]
+apply_slb_config_to_nodes(cluster_name : str)
+apply_slb_config_to_node(cluster_name : str, node_name : str)
+rollback_slb(cluster_name : str, version_id : str)
+list_versions(cluster_name : str) List[str]
+get_version_config(cluster_name : str, version_id : str) Optional[SLBConfig]
+_save_version(cluster_name : str, config : SLBConfig)
+_cleanup_excess_versions(cluster_name : str)
+delete_version(cluster_name : str, version_id : str)
+create_default_slb_config(cluster_name : str)
+_get_cluster_nodes(cluster_name : str) List[NodeInfo]
+_serialize_ip_addresses(obj)
+_deserialize_ip_addresses(obj)
}
```

**图表来源**
- [slb_service.py](file://slb-controller/app/services/slb_service.py)

#### 集群服务分析
集群服务负责管理集群及其节点的生命周期，包括节点的分配和状态查询。

```mermaid
classDiagram
class ClusterService {
-etcd : etcd3.Etcd3Client
+list_clusters() List[str]
+get_cluster(name : str) Dict
+create_cluster(cluster_info : ClusterInfo) Dict
+update_cluster(name : str, cluster_info : ClusterInfo) Dict
+delete_cluster(name : str) Dict
+get_nodes(cluster_name : str) List[NodeInfo]
+get_node(cluster_name : str, node_name : str) Optional[NodeInfo]
+get_node_status(cluster_name : str, node_name : str) Optional[Dict]
+get_rs(cluster_name : str) List[RealServer]
+get_real_server(cluster_name : str, rs_ip : str, rs_port : int) Optional[RealServer]
+list_all_nodes() List[Dict]
+assign_node_to_cluster(cluster_name : str, node_name : str, role : str) Dict
}
```

**图表来源**
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)

### 配置生成分析
配置生成器负责将高级的 SLB 配置转换为具体的 keepalived.conf 文件，这是控制器服务的关键功能之一。

#### 配置生成流程
配置生成过程涉及将 Python 对象转换为 keepalived 配置文件的文本表示。

```mermaid
flowchart TD
Start([开始]) --> ValidateInput["验证输入参数"]
ValidateInput --> InputValid{"输入有效?"}
InputValid --> |否| ReturnError["返回错误响应"]
InputValid --> |是| CreateConfig["创建配置对象"]
CreateConfig --> AddGlobal["添加全局配置"]
AddGlobal --> AddVRRP["添加VRRP实例"]
AddVRRP --> AddVirtualServer["添加虚拟服务器"]
AddVirtualServer --> AddRealServers["添加真实服务器"]
AddRealServers --> GenerateText["生成配置文本"]
GenerateText --> AddComments["添加头部注释"]
AddComments --> FormatOutput["格式化输出"]
FormatOutput --> End([结束])
```

**图表来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

#### 配置生成器类
配置生成器实现了将 SLB 配置对象转换为 keepalived 配置文件的逻辑。

```mermaid
classDiagram
class KeepalivedGenerator {
+generate_keepalived_config(slb_config : SLBConfig, node_role : str, interface : str) str
}
```

**图表来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

## 依赖分析
slb-controller 服务依赖于多个外部组件和内部模块，这些依赖关系确保了服务的功能完整性和可扩展性。

```mermaid
graph TD
A[slb-controller] --> B[FastAPI]
A --> C[etcd3]
A --> D[Pydantic]
A --> E[ipaddress]
A --> F[keepalived-config]
B --> G[Python]
C --> H[etcd]
D --> G
E --> G
F --> G
A --> I[slb-agent]
A --> J[slb-frontend]
```

**图表来源**
- [pyproject.toml](file://slb-controller/pyproject.toml)
- [main.py](file://slb-controller/app/main.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)

## 性能考虑
slb-controller 在设计时考虑了性能因素，通过合理的缓存策略、异步处理和资源管理来确保服务的高效运行。配置版本控制机制限制了历史版本的数量，避免了存储空间的无限增长。服务还实现了适当的错误处理和日志记录，便于性能监控和问题排查。

## 故障排除指南
当遇到 slb-controller 服务问题时，可以按照以下步骤进行排查：
1. 检查服务是否正常运行
2. 验证 etcd 连接是否正常
3. 检查 API 端点是否可访问
4. 查看日志文件中的错误信息
5. 验证配置数据的完整性
6. 检查网络连接和防火墙设置

**章节来源**
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [main.py](file://slb-controller/app/main.py)

## 结论
slb-controller 服务作为负载均衡管理系统的核心控制平面，提供了完整的集群管理和 SLB 配置功能。通过清晰的 API 设计、模块化的业务逻辑和高效的配置生成机制，该服务能够有效地管理负载均衡配置，并与 agent 和 frontend 组件协同工作。服务的架构设计考虑了可扩展性、可维护性和性能，为系统的稳定运行提供了保障。