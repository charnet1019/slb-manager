# Keepalived管理

<cite>
**本文档引用的文件**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py)
- [config.py](file://slb-agent/app/core/config.py)
- [test_keepalived_manager.py](file://slb-agent/tests/test_keepalived_manager.py)
</cite>

## 目录
1. [简介](#简介)
2. [核心组件](#核心组件)
3. [服务生命周期管理](#服务生命周期管理)
4. [配置管理](#配置管理)
5. [状态查询机制](#状态查询机制)
6. [异常处理与系统集成](#异常处理与系统集成)

## 简介
Keepalived管理模块是SLB系统中的关键组件，负责对keepalived服务进行全生命周期的管理。该模块通过封装底层操作，提供了一套简洁而强大的API，用于控制keepalived服务的启动、停止、重启和重载操作。同时，它还实现了配置文件的写入与验证、状态信息的采集与上报等功能，确保了负载均衡系统的高可用性和稳定性。

## 核心组件

**Section sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config.py](file://slb-agent/app/core/config.py#L1-L32)

## 服务生命周期管理
KeepalivedManager类提供了对keepalived服务的完整生命周期管理功能，包括start_service、stop_service、restart_service和reload_service等方法。这些方法通过调用systemctl命令与systemd服务管理系统进行交互，实现了对keepalived服务的精确控制。

```mermaid
flowchart TD
Start([服务操作开始]) --> CheckRunning["检查服务运行状态"]
CheckRunning --> IsRunning{"服务正在运行?"}
IsRunning --> |是| PerformAction["执行指定操作"]
IsRunning --> |否| StartService["启动服务"]
PerformAction --> Stop["停止服务"]
PerformAction --> Restart["重启服务"]
PerformAction --> Reload["重载服务"]
Stop --> End([操作完成])
Restart --> End
Reload --> End
StartService --> End
```

**Diagram sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

**Section sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

## 配置管理
配置管理功能是KeepalivedManager的核心部分，主要包括write_config和validate_config两个关键方法。write_config方法负责将etcd下发的配置写入/etc/keepalived/keepalived.conf文件，而validate_config方法则通过调用keepalived -t命令对配置文件进行语法检查。

```mermaid
sequenceDiagram
participant ConfigWatcher as 配置监听器
participant KeepalivedManager as Keepalived管理器
participant FileSystem as 文件系统
ConfigWatcher->>KeepalivedManager : write_config(配置内容)
KeepalivedManager->>KeepalivedManager : 检查配置目录存在性
KeepalivedManager->>FileSystem : 创建目录(如不存在)
KeepalivedManager->>FileSystem : 写入配置文件
KeepalivedManager->>KeepalivedManager : validate_config()
KeepalivedManager->>FileSystem : 执行 keepalived -t -f /etc/keepalived/keepalived.conf
FileSystem-->>KeepalivedManager : 返回验证结果
KeepalivedManager-->>ConfigWatcher : 返回操作结果
```

**Diagram sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L595)

**Section sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L595)

## 状态查询机制
状态查询机制提供了get_real_server_status、get_vrrp_status等方法，用于获取系统的实时状态信息。这些方法依赖于parse_config_virtual_ips、parse_config_vrrp_instances等配置解析功能，能够准确地从配置文件中提取相关信息并支持状态上报。

```mermaid
classDiagram
class KeepalivedManager {
+str config_path
+str service_name
+KeepAlivedConfigManager config_manager
+write_config(config_content) bool
+validate_config() bool
+start_service() bool
+stop_service() bool
+restart_service() bool
+reload_service() bool
+is_running() bool
+get_real_server_status() list
+get_vrrp_status() dict
+parse_config_vrrp_instances() list
+parse_config_real_servers() list
}
class KeepAlivedConfigManager {
+list virtual_servers
+list vrrp_instances
+load_config(path) Result
+virtual_server VirtualServerManager
+vrrp VRRPManager
}
class VirtualServerManager {
+get_virtual_server(ip, port) VirtualServer
}
class VRRPManager {
+get_vrrp_instance(name) VRRPInstance
}
KeepalivedManager --> KeepAlivedConfigManager : "使用"
KeepAlivedConfigManager --> VirtualServerManager : "包含"
KeepAlivedConfigManager --> VRRPManager : "包含"
```

**Diagram sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [test_keepalived_manager.py](file://slb-agent/tests/test_keepalived_manager.py#L10-L252)

**Section sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [test_keepalived_manager.py](file://slb-agent/tests/test_keepalived_manager.py#L10-L252)

## 异常处理与系统集成
异常处理机制确保了在各种异常情况下系统的稳定运行。与systemd服务的交互通过subprocess模块实现，所有操作都进行了适当的错误处理和日志记录。当配置更新时，系统会按照写入配置→验证配置→重载/重启服务的流程进行处理，确保配置变更的安全性。

```mermaid
flowchart TD
Start([配置更新]) --> WriteConfig["写入配置文件"]
WriteConfig --> ConfigWritten{"写入成功?"}
ConfigWritten --> |否| ReportStatus["上报状态"]
ConfigWritten --> |是| ValidateConfig["验证配置"]
ValidateConfig --> ConfigValid{"配置有效?"}
ConfigValid --> |否| ReportStatus
ConfigValid --> |是| IsRunning["检查服务状态"]
IsRunning --> ServiceRunning{"服务正在运行?"}
ServiceRunning --> |是| ReloadService["重载服务"]
ServiceRunning --> |否| StartService["启动服务"]
ReloadService --> ReloadSuccess{"重载成功?"}
ReloadSuccess --> |否| RestartService["重启服务"]
ReloadSuccess --> |是| ReportStatus
RestartService --> RestartSuccess{"重启成功?"}
RestartSuccess --> |否| ReportStatus
RestartSuccess --> |是| ReportStatus
StartService --> StartSuccess{"启动成功?"}
StartSuccess --> |否| ReportStatus
StartSuccess --> |是| ReportStatus
ReportStatus --> End([流程结束])
```

**Diagram sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L610)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

**Section sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L610)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)