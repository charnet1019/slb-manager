# SLB配置管理API

<cite>
**本文档引用的文件**   
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [config.py](file://slb-controller/app/core/config.py)
</cite>

## 目录
1. [简介](#简介)
2. [核心API端点](#核心api端点)
3. [SLB配置数据结构](#slb配置数据结构)
4. [配置版本控制机制](#配置版本控制机制)
5. [配置应用流程](#配置应用流程)
6. [Keepalived配置生成](#keepalived配置生成)
7. [错误处理](#错误处理)

## 简介
SLB配置管理API提供了一套完整的负载均衡配置管理功能，支持SLB配置的创建、获取、应用、回滚和版本控制。该API通过etcd作为配置存储后端，实现了高可用的配置管理。系统支持为集群创建和管理SLB配置，包括全局配置、VRRP配置、虚拟服务器配置、真实服务器配置和健康检查配置等。API提供了完整的版本控制功能，支持配置回滚和历史版本清理。

## 核心API端点

### create_slb端点
`POST /clusters/{cluster_name}/slb`端点用于为指定集群创建SLB配置。该端点接收SLBConfig模型作为请求体，将配置保存到etcd中，并创建相应的版本记录。如果配置中未指定unicast_src_ip，系统会自动从集群节点信息中获取第一个节点的地址作为默认值。

**API端点详情**
- **方法**: POST
- **路径**: `/clusters/{cluster_name}/slb`
- **请求体**: SLBConfig模型
- **成功响应**: 200 OK，返回{"message": "SLB configuration created"}
- **错误响应**: 500 Internal Server Error，返回错误详情

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L24-L31)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L143-L168)

### get_slb端点
`GET /clusters/{cluster_name}/slb`端点用于获取指定集群的当前SLB配置。该端点从etcd中读取当前配置，并将其反序列化为SLBConfig模型返回。如果配置不存在，返回404错误。

**API端点详情**
- **方法**: GET
- **路径**: `/clusters/{cluster_name}/slb`
- **成功响应**: 200 OK，返回SLBConfig模型
- **错误响应**: 404 Not Found（配置不存在），500 Internal Server Error（其他错误）

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L33-L46)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L276-L298)

### apply_slb_config端点
`POST /clusters/{cluster_name}/apply`端点用于将SLB配置应用到集群中的所有节点。该端点首先获取当前SLB配置，然后为每个节点生成相应的keepalived配置并保存到etcd中。

**API端点详情**
- **方法**: POST
- **路径**: `/clusters/{cluster_name}/apply`
- **成功响应**: 200 OK，返回应用结果
- **错误响应**: 404 Not Found（配置不存在），500 Internal Server Error（应用失败）

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L63-L74)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L194-L231)

### rollback端点
`POST /clusters/{cluster_name}/rollback/{version_id}`端点用于将配置回滚到指定版本。该端点从版本存储中获取指定版本的配置，将其设置为当前配置，并为所有节点重新生成keepalived配置。

**API端点详情**
- **方法**: POST
- **路径**: `/clusters/{cluster_name}/rollback/{version_id}`
- **成功响应**: 200 OK，返回回滚成功消息
- **错误响应**: 404 Not Found（版本不存在），500 Internal Server Error（回滚失败）

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L90-L100)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L325-L365)

### list_versions端点
`GET /clusters/{cluster_name}/versions`端点用于列出指定集群的所有配置版本。该端点返回版本ID列表，按时间顺序排列。

**API端点详情**
- **方法**: GET
- **路径**: `/clusters/{cluster_name}/versions`
- **成功响应**: 200 OK，返回版本ID列表
- **错误响应**: 500 Internal Server Error

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L102-L110)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L301-L310)

## SLB配置数据结构

### SLBConfig模型
SLBConfig是核心配置模型，包含负载均衡器的所有配置参数。该模型使用Pydantic定义，确保了数据验证和类型安全。

```mermaid
classDiagram
class SLBConfig {
+global_ : GlobalConfig
+vrrp : VRRPConfig
+virtual_server : VirtualServer
+rs : List[RealServer]
+health_check : HealthCheck
}
class GlobalConfig {
+router_id : str
+lvs_sync_daemon_enabled : bool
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
+nopreempt : Optional[bool]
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
class HealthCheck {
+type : str
+connect_timeout : int
+delay_before_retry : int
}
SLBConfig --> GlobalConfig : "包含"
SLBConfig --> VRRPConfig : "包含"
SLBConfig --> VirtualServer : "包含"
SLBConfig --> RealServer : "包含多个"
SLBConfig --> HealthCheck : "包含"
```

**图示来源**
- [slb.py](file://slb-controller/app/schemas/slb.py#L54-L61)

### 嵌套对象详解

#### GlobalConfig
GlobalConfig包含全局配置参数：
- **router_id**: 路由器ID，用于标识负载均衡器
- **lvs_sync_daemon_enabled**: 是否启用LVS同步守护进程

#### VRRPConfig
VRRPConfig包含VRRP协议配置参数：
- **state**: 节点状态（MASTER/BACKUP）
- **interface**: 网络接口名称
- **virtual_router_id**: 虚拟路由器ID（1-255）
- **priority**: 优先级（1-255）
- **advert_int**: 广告间隔（秒）
- **authentication**: 认证方式（PASS/NONE）
- **password**: 认证密码
- **virtual_ipaddress**: 虚拟IP地址列表
- **unicast_src_ip**: 单播源IP地址
- **unicast_peer**: 单播对端IP地址列表

#### VirtualServer
VirtualServer包含虚拟服务器配置参数：
- **port**: 虚拟服务器端口
- **delay_loop**: 检查间隔（秒）
- **lb_algo**: 负载均衡算法（rr, wrr, lc, wlc等）
- **lb_kind**: 负载均衡模式（DR, NAT, TUN）
- **protocol**: 协议类型（TCP, UDP）
- **persistence_timeout**: 会话保持时间

#### RealServer
RealServer包含真实服务器配置参数：
- **ip**: 真实服务器IP地址
- **port**: 真实服务器端口
- **weight**: 权重
- **health_check_enabled**: 是否启用健康检查

#### HealthCheck
HealthCheck包含健康检查配置参数：
- **type**: 检查类型（TCP, UDP）
- **connect_timeout**: 连接超时时间
- **delay_before_retry**: 重试延迟时间

**节段来源**
- [slb.py](file://slb-controller/app/schemas/slb.py)

## 配置版本控制机制

### 版本存储结构
系统使用etcd作为配置存储后端，采用分层的键值结构存储配置和版本信息。每个集群的配置存储在独立的命名空间下。

```mermaid
graph TD
A[etcd根目录] --> B[/keepalived/clusters]
B --> C[cluster_name]
C --> D[config/current]
C --> E[config/keepalived/node_name]
C --> F[versions]
C --> G[nodes]
D --> H[当前SLB配置]
E --> I[节点keepalived配置]
F --> J[版本ID列表]
F --> K[version_id/配置数据]
G --> L[节点信息]
```

**图示来源**
- [config.py](file://slb-controller/app/core/config.py)
- [slb_service.py](file://slb-controller/app/services/slb_service.py)

### 版本管理流程
系统在创建或更新配置时自动创建新版本。版本ID使用时间戳生成，确保唯一性。系统维护一个版本ID列表，按时间顺序存储所有版本ID。

```mermaid
flowchart TD
Start([创建或更新配置]) --> SaveCurrent["保存为当前配置"]
SaveCurrent --> SaveVersion["保存为新版本"]
SaveVersion --> GetVersionList["获取版本列表"]
GetVersionList --> CheckLimit{"版本数量超过限制?"}
CheckLimit --> |是| RemoveOldest["删除最旧版本"]
RemoveOldest --> UpdateList["更新版本列表"]
CheckLimit --> |否| UpdateList
UpdateList --> End([完成])
```

**节段来源**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L21-L52)

### 自动清理策略
系统实现了自动清理策略，确保版本数量不超过预设限制。默认限制为10个版本，可通过环境变量SLB_CONFIG_VERSIONS_LIMIT配置。

```python
def _cleanup_excess_versions(self, cluster_name: str):
    """
    清理超出限制的历史版本
    """
    versions_key = CLUSTER_VERSIONS.format(cluster_name=cluster_name)
    
    # 获取现有版本列表
    version_list_data = self.etcd.get(versions_key)[0]
    if not version_list_data:
        return
        
    version_list = json.loads(version_list_data.decode())
    
    # 删除超出限制的最旧版本
    deleted_count = 0
    while len(version_list) > SLB_CONFIG_VERSIONS_LIMIT:
        oldest_version = version_list.pop(0)
        oldest_version_key = f"{versions_key}/{oldest_version}"
        self.etcd.delete(oldest_version_key)
        deleted_count += 1
        logger.info(f"Deleted excess version {oldest_version} for cluster {cluster_name}")
    
    # 如果有删除，更新版本列表
    if deleted_count > 0:
        self.etcd.put(versions_key, json.dumps(version_list))
        logger.info(f"Cleaned up {deleted_count} excess versions for cluster {cluster_name}")
```

**节段来源**
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L54-L88)
- [config.py](file://slb-controller/app/core/config.py#L29-L30)

## 配置应用流程

### 全局应用流程
当调用apply_slb_config端点时，系统执行以下流程将配置应用到所有节点：

```mermaid
sequenceDiagram
participant API as API客户端
participant Controller as API控制器
participant Service as SLB服务
participant Etcd as etcd存储
participant Nodes as 集群节点
API->>Controller : POST /clusters/{cluster_name}/apply
Controller->>Service : apply_slb_config_to_nodes()
Service->>Etcd : 获取当前SLB配置
Etcd-->>Service : 返回配置数据
Service->>Etcd : 获取集群节点列表
Etcd-->>Service : 返回节点信息
loop 每个节点
Service->>Service : 确定节点角色
Service->>Service : 更新节点角色信息
Service->>Service : 生成keepalived配置
Service->>Etcd : 保存节点配置
Etcd-->>Service : 确认保存
end
Service-->>Controller : 返回应用结果
Controller-->>API : 返回成功响应
```

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L63-L74)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L194-L231)

### 单节点应用流程
系统也支持将配置应用到单个指定节点，流程类似但只针对特定节点：

```mermaid
sequenceDiagram
participant API as API客户端
participant Controller as API控制器
participant Service as SLB服务
participant Etcd as etcd存储
API->>Controller : POST /clusters/{cluster_name}/apply/{node_name}
Controller->>Service : apply_slb_config_to_node()
Service->>Etcd : 获取当前SLB配置
Etcd-->>Service : 返回配置数据
Service->>Etcd : 获取指定节点信息
Etcd-->>Service : 返回节点数据
Service->>Service : 更新节点角色
Service->>Service : 生成keepalived配置
Service->>Etcd : 保存节点配置
Etcd-->>Service : 确认保存
Service-->>Controller : 返回应用结果
Controller-->>API : 返回成功响应
```

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L76-L87)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L233-L274)

## Keepalived配置生成

### get_keepalived_config端点
`GET /clusters/{cluster_name}/slb/keepalived/{node_name}`端点用于获取为特定节点生成的keepalived配置。该端点根据集群的SLB配置和节点角色动态生成配置文件。

**API端点详情**
- **方法**: GET
- **路径**: `/clusters/{cluster_name}/slb/keepalived/{node_name}`
- **成功响应**: 200 OK，返回{"config": "keepalived配置内容"}
- **错误响应**: 404 Not Found（配置不存在），500 Internal Server Error（生成失败）

```python
def get_keepalived_config(self, cluster_name: str, node_name: str) -> Optional[str]:
    """
    为特定节点获取生成的keepalived配置
    """
    # 获取SLB配置
    slb_config = self.get_slb_config(cluster_name)
    if not slb_config:
        # 如果SLB配置不存在，创建一个默认配置
        logger.info(f"SLB configuration not found for cluster {cluster_name}, creating default configuration")
        self.create_default_slb_config(cluster_name)
        slb_config = self.get_slb_config(cluster_name)
        if not slb_config:
            logger.error(f"Failed to create default SLB configuration for cluster {cluster_name}")
            return None
    
    # 获取节点信息以确定节点角色
    nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
    node_key = f"{nodes_key}/{node_name}"
    node_data = self.etcd.get(node_key)[0]
    
    node_role = "BACKUP"  # 默认角色
    interface = slb_config.vrrp.interface or "enp1s0"  # 使用配置中的接口或默认接口
    if node_data:
        node_info = json.loads(node_data.decode())
        node_role = node_info.get("role", "BACKUP")
    
    # 生成keepalived配置
    return generate_keepalived_config(slb_config, node_role.upper(), interface)
```

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L49-L62)
- [slb_service.py](file://slb-controller/app/services/slb_service.py#L368-L396)

### 配置生成逻辑
keepalived配置生成器根据SLB配置模型生成符合keepalived语法的配置文件。生成过程包括：

1. **全局配置**: 生成global_defs块，包含router_id和可选的lvs_sync_daemon配置
2. **VRRP实例**: 生成vrrp_instance块，包含状态、接口、虚拟路由器ID等参数
3. **虚拟服务器**: 生成virtual_server块，包含负载均衡算法、模式、协议等参数
4. **真实服务器**: 为每个真实服务器生成real_server块，包含IP、端口、权重等参数
5. **健康检查**: 为启用健康检查的真实服务器生成相应的健康检查块

```python
def generate_keepalived_config(slb_config: SLBConfig, node_role: str = "BACKUP", interface: str = "enp1s0") -> str:
    """
    根据SLB配置生成keepalived配置
    """
    # 创建配置对象
    config = KeepAlivedConfig()
    
    # 处理全局配置
    global_block = KeepAlivedConfigBlock("global_defs")
    router_id_param = KeepAlivedConfigParam("router_id", slb_config.global_.router_id)
    global_block.add_param(router_id_param)
    
    # 处理VRRP实例
    instance_name = f"VI_{instance_name_ip}"
    vrrp_block = KeepAlivedConfigBlock("vrrp_instance", instance_name)
    vrrp_block.add_param(KeepAlivedConfigParam("state", node_role))
    vrrp_block.add_param(KeepAlivedConfigParam("interface", slb_config.vrrp.interface or interface))
    vrrp_block.add_param(KeepAlivedConfigParam("virtual_router_id", str(slb_config.vrrp.virtual_router_id)))
    
    # 处理虚拟服务器
    if slb_config.virtual_server.port and virtual_ipaddresses:
        vs_block = KeepAlivedConfigBlock("virtual_server", f"{virtual_server_ip} {slb_config.virtual_server.port}")
        vs_block.add_param(KeepAlivedConfigParam("lb_algo", slb_config.virtual_server.lb_algo))
        vs_block.add_param(KeepAlivedConfigParam("lb_kind", slb_config.virtual_server.lb_kind))
        
        # 添加真实服务器
        for rs in slb_config.rs:
            rs_block = KeepAlivedConfigBlock("real_server", f"{rs.ip} {rs.port}")
            rs_block.add_param(KeepAlivedConfigParam("weight", str(rs.weight)))
            
            # 添加健康检查
            if rs.health_check_enabled:
                health_check_block = KeepAlivedConfigBlock(slb_config.health_check.type.upper() + "_CHECK")
                health_check_block.add_param(KeepAlivedConfigParam("connect_timeout", str(slb_config.health_check.connect_timeout)))
                health_check_block.add_param(KeepAlivedConfigParam("delay_before_retry", str(slb_config.health_check.delay_before_retry)))
                rs_block.add_param(health_check_block)
            
            vs_block.add_param(rs_block)
        
        config.params.append(vs_block)
    
    # 返回配置内容
    config_str = "# Generated from SLB cluster configuration\n"
    config_str += f"# Generated at {timestamp}\n"
    config_str += f"# Node role: {node_role}\n"
    config_str += f"# Interface: {slb_config.vrrp.interface or interface}\n"
    
    return config_str
```

**图示来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)

## 错误处理

### 配置不存在（404错误）
当请求的配置不存在时，系统返回404错误。这通常发生在以下情况：
- 请求的集群不存在
- 集群的SLB配置尚未创建
- 请求的版本ID不存在

```python
@router.get("/clusters/{cluster_name}/slb")
def get_slb(cluster_name: str, service: SLBService = Depends(get_slb_service)):
    """
    获取集群的当前SLB配置
    """
    try:
        config = service.get_slb_config(cluster_name)
        if not config:
            raise HTTPException(status_code=404, detail="SLB configuration not found")
        return config
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**诊断方法**:
1. 检查集群名称是否正确
2. 确认集群是否存在
3. 检查是否已为集群创建SLB配置
4. 查看etcd中对应路径是否存在数据

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L33-L46)

### 应用失败（500错误）
当配置应用失败时，系统返回500错误。这通常发生在以下情况：
- etcd连接失败
- 配置序列化/反序列化错误
- 节点信息获取失败
- keepalived配置生成失败

```python
@router.post("/clusters/{cluster_name}/apply")
def apply_slb_config(cluster_name: str, service: SLBService = Depends(get_slb_service)):
    """
    将SLB配置应用到集群中的所有节点
    """
    try:
        result = service.apply_slb_config_to_nodes(cluster_name)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**诊断方法**:
1. 检查etcd服务是否正常运行
2. 查看API服务日志，定位具体错误信息
3. 验证SLB配置是否有效
4. 检查集群节点信息是否完整
5. 确认网络连接是否正常

**节段来源**
- [slb.py](file://slb-controller/app/api/v1/slb.py#L63-L74)