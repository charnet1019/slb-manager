# etcd连接问题

<cite>
**本文档引用的文件**
- [check_etcd_status.py](file://check_etcd_status.py)
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py)
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py)
- [slb-agent/README.md](file://slb-agent/README.md)
</cite>

## 目录
1. [简介](#简介)
2. [常见连接异常类型](#常见连接异常类型)
3. [连接验证工具](#连接验证工具)
4. [客户端初始化逻辑](#客户端初始化逻辑)
5. [配置参数设置](#配置参数设置)
6. [网络连通性测试](#网络连通性测试)
7. [连接重试机制](#连接重试机制)
8. [故障排查流程](#故障排查流程)

## 简介
etcd作为SLB系统的核心配置存储组件，其连接稳定性直接影响系统的正常运行。本文档详细说明了etcd连接问题的排查方法，涵盖连接超时、认证失败、网络不通等常见异常情况。通过分析slb-controller和slb-agent中etcd客户端的初始化逻辑，提供完整的连接问题解决方案。

## 常见连接异常类型
etcd连接问题主要分为以下几类：

- **连接超时**：客户端无法在指定时间内建立与etcd服务器的连接
- **认证失败**：客户端提供的认证信息不正确或缺失
- **网络不通**：网络层问题导致无法访问etcd服务器
- **SSL/TLS配置错误**：安全连接配置不匹配
- **服务不可达**：etcd服务未运行或端口未监听

这些异常会影响slb-agent和slb-controller的正常功能，导致配置同步失败或状态上报异常。

**Section sources**
- [slb-agent/README.md](file://slb-agent/README.md#L1-L58)

## 连接验证工具
`check_etcd_status.py`脚本是验证etcd服务可达性的主要工具，用于检查节点状态信息和真实服务器状态。

```mermaid
flowchart TD
Start([开始]) --> Connect["连接etcd服务器<br/>host='localhost'<br/>port=2379"]
Connect --> GetStatus["获取节点状态信息<br/>key='/keepalived/clusters/test/nodes/192.168.16.2/status'"]
GetStatus --> CheckData{"状态数据存在?"}
CheckData --> |是| ParseJSON["解析JSON数据"]
CheckData --> |否| PrintNoData["输出'No status data found for the node'"]
ParseJSON --> CheckField{"包含real_server_status字段?"}
CheckField --> |是| PrintRS["输出真实服务器状态信息"]
CheckField --> |否| PrintNoField["输出'No real_server_status field found'"]
PrintRS --> PrintStats["检查并输出流量统计信息"]
PrintStats --> End([结束])
PrintNoData --> End
PrintNoField --> End
```

**Diagram sources**
- [check_etcd_status.py](file://check_etcd_status.py#L1-L57)

**Section sources**
- [check_etcd_status.py](file://check_etcd_status.py#L1-L57)

## 客户端初始化逻辑
slb-controller和slb-agent中的etcd客户端初始化逻辑遵循相同的模式，通过配置文件读取连接参数并建立连接。

### slb-controller客户端初始化
slb-controller通过依赖注入方式获取etcd客户端实例，使用配置文件中的ETCD_HOST和ETCD_PORT参数。

### slb-agent客户端初始化
slb-agent在ConfigWatcher类中实现etcd客户端初始化，通过connect_etcd方法建立连接。

```mermaid
classDiagram
class ConfigWatcher {
+etcd_client : Etcd3Client
+node_name : str
+cluster_name : str
+watch_key : str
+status_key : str
+is_watching : bool
+status_reporting_interval : int
+last_status_report : float
+status_thread : Thread
+status_thread_running : bool
+connect_etcd() bool
+report_status() void
+_status_reporting_worker() void
+start_status_reporting() void
+stop_status_reporting() void
+stop_watching() void
+force_report_status() void
+initialize_watching() bool
+handle_node_rejoin() bool
+watch_config_changes(callback) void
}
class Settings {
+ETCD_HOST : str
+ETCD_PORT : int
+KEEPALIVED_CONFIG_PATH : str
+KEEPALIVED_SERVICE_NAME : str
+STATUS_REPORTING_INTERVAL : int
}
ConfigWatcher --> Settings : "使用"
ConfigWatcher --> etcd3.client : "创建"
```

**Diagram sources**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L40-L678)
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py#L1-L32)

**Section sources**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L65-L83)
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py#L1-L32)

## 配置参数设置
etcd连接相关的配置参数主要通过环境变量进行设置，确保参数正确配置是建立连接的前提。

### 核心配置参数
| 参数名称 | 默认值 | 说明 |
|--------|-------|------|
| ETCD_HOST | 172.22.239.202 | etcd服务器地址 |
| ETCD_PORT | 2379 | etcd服务器端口 |
| KEEPALIVED_CONFIG_PATH | /etc/keepalived/keepalived.conf | keepalived配置文件路径 |
| STATUS_REPORTING_INTERVAL | 10 | 状态上报间隔（秒） |

### 配置文件结构
```python
class Settings:
    # etcd配置
    ETCD_HOST: str = os.getenv("ETCD_HOST", "172.22.239.202")
    ETCD_PORT: int = int(os.getenv("ETCD_PORT", 2379))
    
    # Agent配置
    KEEPALIVED_CONFIG_PATH: str = os.getenv("KEEPALIVED_CONFIG_PATH", "/etc/keepalived/keepalived.conf")
    KEEPALIVED_SERVICE_NAME: str = os.getenv("KEEPALIVED_SERVICE_NAME", "keepalived")
    
    # 状态上报配置
    STATUS_REPORTING_INTERVAL: int = int(os.getenv("STATUS_REPORTING_INTERVAL", 10))
```

**Section sources**
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L1-L32)
- [slb-agent/app/core/config.py](file://slb-agent/app/core/config.py#L1-L32)

## 网络连通性测试
除了应用程序级别的连接测试，还需要进行底层网络连通性验证。

### Telnet测试
使用telnet命令测试etcd端口的可达性：
```bash
telnet <etcd_host> 2379
```

### 防火墙检查
检查防火墙规则是否允许etcd端口的通信：
```bash
# 检查iptables规则
iptables -L -n | grep 2379

# 检查firewalld规则
firewall-cmd --list-ports | grep 2379
```

### SSL/TLS配置验证
如果启用了SSL/TLS，需要验证证书配置的正确性，确保客户端和服务器的证书配置匹配。

**Section sources**
- [slb-agent/README.md](file://slb-agent/README.md#L1-L58)

## 连接重试机制
系统实现了完善的连接重试机制，确保在网络波动时能够自动恢复连接。

### 错误处理策略
当连接etcd失败时，系统会记录错误并抛出EtcdConnectionError异常，由上层逻辑处理重试。

```mermaid
sequenceDiagram
participant Agent as SLB Agent
participant ConfigWatcher as ConfigWatcher
participant Etcd as etcd服务器
Agent->>ConfigWatcher : 启动主循环
ConfigWatcher->>ConfigWatcher : connect_etcd()
ConfigWatcher->>Etcd : 连接请求
alt 连接成功
Etcd-->>ConfigWatcher : 连接建立
ConfigWatcher-->>Agent : 返回True
else 连接失败
Etcd-->>ConfigWatcher : 连接失败
ConfigWatcher->>ConfigWatcher : 记录错误日志
ConfigWatcher-->>Agent : 抛出EtcdConnectionError
Agent->>Agent : 增加重试计数
Agent->>Agent : 等待5秒
Agent->>ConfigWatcher : 重试连接
end
```

**Diagram sources**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L65-L83)
- [slb-agent/app/main.py](file://slb-agent/app/main.py#L249-L278)

**Section sources**
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L65-L83)
- [slb-agent/app/main.py](file://slb-agent/app/main.py#L249-L278)

## 故障排查流程
当遇到etcd连接问题时，应按照以下流程进行排查：

1. **检查配置参数**：验证ETCD_HOST和ETCD_PORT环境变量设置是否正确
2. **测试网络连通性**：使用telnet测试etcd端口是否可达
3. **检查防火墙设置**：确认防火墙未阻止etcd端口通信
4. **验证服务状态**：检查etcd服务是否正常运行
5. **查看日志信息**：分析应用程序日志中的错误详情
6. **使用验证工具**：运行check_etcd_status.py脚本测试连接

通过系统化的排查流程，可以快速定位并解决etcd连接问题。