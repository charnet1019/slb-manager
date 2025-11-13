# 代理服务（slb-agent）

<cite>
**本文档引用的文件**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)
- [main.py](file://slb-agent/app/main.py)
- [config.py](file://slb-agent/app/core/config.py)
- [exceptions.py](file://slb-agent/app/core/exceptions.py)
- [README.md](file://slb-agent/README.md)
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

代理服务（slb-agent）是SLB Manager系统的数据平面组件，负责监听etcd中的配置变更，并将配置同步到宿主机的keepalived配置文件中，然后重新加载keepalived服务。该代理作为数据平面的核心，确保本地配置与etcd中的一致性，并上报节点状态。

**Section sources**
- [README.md](file://slb-agent/README.md#L1-L58)

## 项目结构

slb-agent服务的项目结构清晰地划分了核心功能模块。主要目录包括：
- `app/`: 核心应用代码
  - `core/`: 配置和异常定义
  - `services/`: 服务逻辑，如配置监听
  - `utils/`: 工具类，如keepalived管理
  - `main.py`: 应用入口
- `tests/`: 单元测试
- `README.md`: 服务说明文档

```mermaid
graph TD
slb-agent --> app
slb-agent --> tests
slb-agent --> README.md
app --> core
app --> services
app --> utils
app --> main.py
core --> config.py
core --> exceptions.py
services --> config_watcher.py
utils --> keepalived_manager.py
```

**Diagram sources**
- [README.md](file://slb-agent/README.md#L1-L85)

**Section sources**
- [README.md](file://slb-agent/README.md#L1-L85)

## 核心组件

slb-agent的核心组件包括配置监听器（ConfigWatcher）和keepalived管理器（KeepalivedManager）。ConfigWatcher负责监听etcd中的配置变化，而KeepalivedManager则与本地keepalived守护进程交互，管理配置应用和状态查询。

**Section sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L40-L678)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

## 架构概述

slb-agent的架构遵循事件驱动的设计模式，通过etcd的watch API实现配置变更的实时同步。代理启动后，连接到etcd服务器，监听特定路径的配置变更，并在检测到变化时触发相应的处理流程。

```mermaid
graph TD
etcd --> |Watch| ConfigWatcher
ConfigWatcher --> KeepalivedManager
KeepalivedManager --> keepalived.conf
keepalived.conf --> keepalived.service
ConfigWatcher --> |Status Reporting| etcd
```

**Diagram sources**
- [README.md](file://slb-agent/README.md#L15-L20)

## 详细组件分析

### 配置监听器分析

ConfigWatcher类是slb-agent的核心，负责监听etcd中的配置变更。它通过etcd的watch API实现事件驱动的配置同步，确保本地配置与etcd中的一致性。

#### 对于API/服务组件：
```mermaid
sequenceDiagram
participant etcd
participant ConfigWatcher
participant KeepalivedManager
etcd->>ConfigWatcher : 配置变更事件
ConfigWatcher->>ConfigWatcher : 处理变更事件
ConfigWatcher->>KeepalivedManager : 写入配置文件
KeepalivedManager-->>ConfigWatcher : 写入成功
ConfigWatcher->>KeepalivedManager : 验证配置
KeepalivedManager-->>ConfigWatcher : 验证结果
ConfigWatcher->>KeepalivedManager : 重载或重启服务
KeepalivedManager-->>ConfigWatcher : 操作结果
ConfigWatcher->>etcd : 上报状态
```

**Diagram sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L498-L678)

**Section sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L40-L678)

### keepalived管理器分析

KeepalivedManager类负责与本地keepalived守护进程交互，包括配置应用、服务重启和状态查询。它提供了与keepalived服务交互的接口，确保配置的正确应用和状态的准确上报。

#### 对于API/服务组件：
```mermaid
sequenceDiagram
participant KeepalivedManager
participant keepalived.service
KeepalivedManager->>keepalived.service : 启动服务
keepalived.service-->>KeepalivedManager : 启动结果
KeepalivedManager->>keepalived.service : 重载服务
keepalived.service-->>KeepalivedManager : 重载结果
KeepalivedManager->>keepalived.service : 查询状态
keepalived.service-->>KeepalivedManager : 状态信息
```

**Diagram sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

**Section sources**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

## 依赖分析

slb-agent依赖于etcd3 Python库与etcd服务器通信，以及keepalived服务本身。此外，它还依赖于psutil库获取本地IP地址，或在不可用时使用subprocess调用系统命令。

```mermaid
graph TD
slb-agent --> etcd3
slb-agent --> keepalived
slb-agent --> psutil
slb-agent --> subprocess
```

**Diagram sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L1-L679)
- [main.py](file://slb-agent/app/main.py#L1-L278)

**Section sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L1-L679)
- [main.py](file://slb-agent/app/main.py#L1-L278)

## 性能考虑

slb-agent通过事件驱动的机制减少了轮询的开销，提高了配置同步的实时性。状态上报采用定期上报的方式，避免了频繁的网络通信。此外，配置验证和应用过程中的异常处理确保了服务的稳定性。

## 故障排除指南

当slb-agent出现异常时，首先检查etcd连接是否正常，然后确认keepalived服务的状态。日志中会记录详细的错误信息，帮助定位问题。如果配置同步失败，检查配置文件路径和权限。

**Section sources**
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L66-L84)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L38-L65)

## 结论

slb-agent作为SLB Manager系统的数据平面代理，通过监听etcd中的配置变更，实现了配置的实时同步和状态的准确上报。其事件驱动的设计模式和健壮的异常处理机制确保了服务的高可用性和稳定性。