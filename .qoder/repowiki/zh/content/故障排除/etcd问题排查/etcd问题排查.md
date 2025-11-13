# etcd问题排查

<cite>
**本文档引用的文件**   
- [check_etcd_status.py](file://check_etcd_status.py)
- [debug_etcd_status.py](file://debug_etcd_status.py)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py)
- [slb-agent/app/main.py](file://slb-agent/app/main.py)
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py)
- [slb-controller/app/services/cluster_service.py](file://slb-controller/app/services/cluster_service.py)
</cite>

## 目录
1. [简介](#简介)
2. [etcd连接问题排查](#etcd连接问题排查)
3. [键值监听异常分析](#键值监听异常分析)
4. [集群状态不一致问题](#集群状态不一致问题)
5. [健康状态检查脚本使用](#健康状态检查脚本使用)
6. [配置参数影响分析](#配置参数影响分析)
7. [网络与认证检查](#网络与认证检查)
8. [watch机制调试方法](#watch机制调试方法)
9. [异常场景与处理策略](#异常场景与处理策略)

## 简介
本指南详细说明了在SLB Manager系统中etcd相关问题的排查方法。系统使用etcd作为分布式配置存储，slb-agent通过etcd3客户端监听配置变更并上报节点状态。核心功能包括配置变更监听、节点状态上报和集群成员管理。当出现连接失败、键值监听异常或集群状态不一致等问题时，可通过本指南提供的方法进行系统性排查。

## etcd连接问题排查

etcd连接问题通常表现为agent无法连接到etcd服务器或连接中断。主要排查点包括：

1. **连接配置检查**：确认`ETCD_HOST`和`ETCD_PORT`环境变量配置正确，这些参数在`slb-agent/app/core/config.py`中定义，默认值为`172.22.239.202:2379`。

2. **连接测试**：`ConfigWatcher`类的`connect_etcd`方法通过`etcd3.client()`创建连接，并调用`status()`方法测试连接可用性。连接失败时会抛出`EtcdConnectionError`异常。

3. **重试机制**：在`main.py`的主循环中，系统会捕获`ConnectionFailedError`异常并进行重试，最多允许`max_consecutive_errors`次连续错误后退出。

```mermaid
flowchart TD
Start([启动连接]) --> CheckConfig["检查ETCD_HOST/PORT配置"]
CheckConfig --> CreateClient["创建etcd客户端"]
CreateClient --> TestStatus["测试连接状态"]
TestStatus --> |成功| Connected["连接成功"]
TestStatus --> |失败| HandleError["处理连接错误"]
HandleError --> Retry["等待5秒后重试"]
Retry --> CreateClient
Connected --> End([连接建立])
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L76-L109)
- [slb-agent/app/main.py](file://slb-agent/app/main.py#L249-L278)

## 键值监听异常分析

键值监听异常主要表现为配置变更无法及时感知或监听中断。系统通过`watch_config_changes`方法实现键值监听：

1. **监听初始化**：`initialize_watching`方法检查节点分配状态，获取`cluster_name`和`is_watch`标志，设置`watch_key`和`status_key`。

2. **事件监听**：使用`etcd_client.watch(watch_key)`监听特定键的变化，通过`events_iterator`处理事件流。

3. **异常处理**：当监听过程中发生异常时，会调用`report_status`上报状态，并在`finally`块中检查`is_watching`状态，若为`False`则抛出`RuntimeError`通知主循环。

```mermaid
sequenceDiagram
participant Agent as SLB Agent
participant Etcd as etcd服务器
participant Watcher as ConfigWatcher
Agent->>Watcher : 启动watch_config_changes
Watcher->>Watcher : initialize_watching()
Watcher->>Etcd : watch(watch_key)
loop 事件监听循环
Etcd->>Watcher : 发送变更事件
Watcher->>Watcher : 处理config_change_handler
Watcher->>Etcd : get(watch_key)获取新配置
alt 配置存在
Watcher->>Watcher : 应用新配置
else 配置不存在
Watcher->>Watcher : 上报状态
end
end
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L499-L529)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L638-L665)

## 集群状态不一致问题

集群状态不一致问题通常表现为节点状态信息不同步或集群成员信息不一致。系统通过以下机制维护状态一致性：

1. **状态上报**：`report_status`方法定期将节点状态上报到etcd，状态键路径为`{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}/status`。

2. **状态获取**：`cluster_service.py`中的`get_node_status`方法从etcd获取节点状态信息，用于验证状态一致性。

3. **节点管理**：当节点被移出集群时，`watch_config_changes`会在`finally`块中检测到`is_watching=False`，抛出异常通知主循环重新等待节点分配。

```mermaid
flowchart TD
A[节点状态变化] --> B["report_status()"]
B --> C["etcd.put(status_key, status_data)"]
C --> D[状态写入etcd]
D --> E["get_node_status()"]
E --> F[获取节点状态]
F --> G{状态一致?}
G --> |是| H[状态正常]
G --> |否| I[触发状态同步]
I --> B
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L76-L109)
- [slb-controller/app/services/cluster_service.py](file://slb-controller/app/services/cluster_service.py#L253-L273)

## 健康状态检查脚本使用

系统提供了两个脚本用于检查etcd状态健康情况：

### check_etcd_status.py
该脚本用于检查指定节点的状态信息，主要功能包括：
- 连接到etcd服务器（默认localhost:2379）
- 获取指定节点的状态键`/keepalived/clusters/test/nodes/192.168.16.2/status`
- 解析状态数据并输出详细信息
- 检查`real_server_status`字段和流量统计信息

### debug_etcd_status.py
该脚本用于调试etcd中的状态信息，主要特点：
- 连接到特定etcd服务器（192.168.0.10:2379）
- 添加了项目路径以便导入内部模块
- 输出完整的状态信息和真实服务器状态详情
- 提供中文输出和详细调试信息

```mermaid
graph TD
A[运行脚本] --> B{选择脚本类型}
B --> |check_etcd_status.py| C["连接localhost:2379"]
B --> |debug_etcd_status.py| D["连接192.168.0.10:2379"]
C --> E["获取状态键数据"]
D --> E
E --> F["解析JSON数据"]
F --> G["输出状态详情"]
G --> H["检查real_server_status"]
H --> I[显示结果]
```

**图示来源**
- [check_etcd_status.py](file://check_etcd_status.py#L1-L57)
- [debug_etcd_status.py](file://debug_etcd_status.py#L1-L48)

## 配置参数影响分析

etcd相关配置参数对系统运行有重要影响，主要参数包括：

### 连接参数
- `ETCD_HOST`: etcd服务器地址，默认`172.22.239.202`
- `ETCD_PORT`: etcd服务器端口，默认`2379`
- 影响：错误的地址或端口配置将导致连接失败

### 状态上报参数
- `STATUS_REPORTING_INTERVAL`: 状态上报间隔（秒），默认`10`
- 影响：过长的间隔可能导致状态信息延迟，过短可能增加etcd负载

### 路径前缀参数
在`config.py`中定义的路径前缀：
- `ETCD_PREFIX`: 根路径`/keepalived`
- `CLUSTERS_PREFIX`: 集群路径`/keepalived/clusters`
- `CLUSTER_NODES`: 节点路径模板`/keepalived/clusters/{cluster_name}/nodes`
- 影响：路径配置错误将导致无法正确读写etcd数据

```mermaid
classDiagram
class ConfigWatcher {
+etcd_client : Etcd3Client
+node_name : str
+cluster_name : str
+watch_key : str
+status_key : str
+is_watching : bool
+connect_etcd() bool
+report_status() void
+watch_config_changes() void
}
class Settings {
+ETCD_HOST : str
+ETCD_PORT : int
+STATUS_REPORTING_INTERVAL : int
}
ConfigWatcher --> Settings : "使用"
```

**图示来源**
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py#L1-L31)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L41-L79)

## 网络与认证检查

网络连通性和认证配置是etcd正常工作的基础：

### 网络连通性测试
1. 使用`telnet`或`nc`测试etcd端口连通性：
```bash
telnet 172.22.239.202 2379
```

2. 检查防火墙规则是否允许etcd端口通信

3. 验证DNS解析（如果使用主机名）

### 认证配置检查
虽然当前代码未显示启用认证，但etcd支持以下认证方式：
- 基本身份验证（Basic Auth）
- TLS客户端证书认证
- JWT令牌认证

检查要点：
1. 确认etcd服务器的认证配置
2. 如果启用认证，需在`etcd3.client()`中提供相应凭证
3. 检查证书文件路径和权限（如使用TLS）

```mermaid
flowchart LR
A[网络检查] --> B["telnet ETCD_HOST ETCD_PORT"]
B --> C{连通?}
C --> |是| D[继续]
C --> |否| E[检查防火墙/DNS]
E --> F[修复网络问题]
F --> B
D --> G[认证检查]
G --> H{启用认证?}
H --> |是| I[提供凭证]
H --> |否| J[直接连接]
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L76-L109)

## watch机制调试方法

watch机制是系统实时性的关键，调试方法包括：

### 调试步骤
1. **验证监听键**：确认`watch_key`格式正确，应为`{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/keepalived/{node_name}`

2. **检查事件处理**：在`config_change_handler`中添加日志，确认事件是否被正确处理

3. **测试键值变更**：手动在etcd中修改监听键的值，观察agent日志

4. **检查连接状态**：确保`etcd_client`在事件处理时仍然有效

### 常见问题
- **监听中断**：网络问题或etcd服务器重启可能导致监听中断
- **事件丢失**：高频率变更可能导致事件丢失
- **键不存在**：初始监听时键可能不存在，需正确处理

```mermaid
sequenceDiagram
participant Client as etcd客户端
participant Server as etcd服务器
participant Handler as 事件处理器
Client->>Server : watch(watch_key)
Server-->>Client : 建立监听
loop 监听周期
Server->>Client : 发送事件
Client->>Handler : 调用事件处理器
Handler->>Server : get(watch_key)获取最新值
Handler->>Handler : 处理配置变更
end
alt 连接中断
Server->>Client : 连接断开
Client->>Client : 触发重连
end
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L499-L529)

## 异常场景与处理策略

系统可能遇到的异常场景及处理策略：

### 连接失败场景
- **网络中断**：实现重试机制，等待后重新连接
- **服务器不可达**：检查etcd集群状态，确认主节点
- **认证失败**：验证凭证正确性，更新认证信息

### 监听异常场景
- **监听中断**：捕获异常并重新建立监听
- **节点移除**：当`is_watching=False`时，抛出`RuntimeError`通知主循环
- **配置缺失**：处理`get()`返回`None`的情况，避免空指针异常

### 状态不一致场景
- **状态上报失败**：记录错误日志，不影响其他功能
- **数据解析错误**：使用`try-catch`处理JSON解析异常
- **版本冲突**：通过版本控制机制避免写冲突

```mermaid
stateDiagram-v2
[*] --> Disconnected
Disconnected --> Connecting : "尝试连接"
Connecting --> Connected : "连接成功"
Connecting --> Disconnected : "连接失败"
Connected --> Watching : "开始监听"
Watching --> Processing : "处理事件"
Processing --> Reporting : "上报状态"
Reporting --> Watching : "继续监听"
Watching --> Disconnected : "监听中断"
Processing --> Error : "发生异常"
Error --> Reporting : "上报错误状态"
Error --> Disconnected : "严重错误"
```

**图示来源**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L663-L679)
- [slb-agent/app/main.py](file://slb-agent/app/main.py#L162-L196)