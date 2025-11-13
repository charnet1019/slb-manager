# keepalived问题排查

<cite>
**本文档引用的文件**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)
- [debug_keepalived_api.py](file://debug_keepalived_api.py)
- [debug_vip_parsing.py](file://debug_vip_parsing.py)
- [test_keepalived_config_generation.py](file://test_keepalived_config_generation.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py)
</cite>

## 目录
1. [简介](#简介)
2. [配置未生效问题排查](#配置未生效问题排查)
3. [VRRP状态异常排查](#vrrp状态异常排查)
4. [VIP漂移失败排查](#vip漂移失败排查)
5. [调试工具使用指南](#调试工具使用指南)
6. [操作流程与执行失败点分析](#操作流程与执行失败点分析)
7. [最佳实践](#最佳实践)

## 简介
本文档旨在解决keepalived配置与运行时常见问题，包括配置未生效、VRRP状态异常、VIP漂移失败等。通过分析相关代码和调试工具，提供详细的排查方法和解决方案。

## 配置未生效问题排查

配置未生效通常与配置生成、写入、验证和重载过程中的问题有关。以下是排查步骤：

1. **检查配置生成**：使用`test_keepalived_config_generation.py`验证配置生成的正确性。
2. **检查配置写入**：确保`keepalived_manager.py`中的`write_config`方法成功将配置写入文件。
3. **验证配置语法**：使用`validate_config`方法检查配置文件的语法正确性。
4. **服务重载**：确认`reload_service`或`restart_service`方法成功重载或重启服务。

```mermaid
flowchart TD
A[开始] --> B[生成配置]
B --> C[写入配置文件]
C --> D[验证配置]
D --> E{验证成功?}
E --> |是| F[重载服务]
E --> |否| G[检查错误日志]
F --> H[完成]
G --> H
```

**图示来源**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L595)

## VRRP状态异常排查

VRRP状态异常可能由配置错误、网络问题或服务状态异常引起。以下是排查步骤：

1. **检查VRRP配置**：确保`vrrp_instance`配置正确，包括`state`、`interface`、`virtual_router_id`等参数。
2. **验证服务状态**：使用`is_running`方法检查keepalived服务是否正常运行。
3. **获取VRRP状态**：通过`get_vrrp_status`方法获取当前VRRP状态。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Manager as "KeepalivedManager"
participant Service as "keepalived服务"
Client->>Manager : 获取VRRP状态
Manager->>Service : 检查服务是否运行
Service-->>Manager : 返回运行状态
Manager->>Service : 读取配置文件
Service-->>Manager : 返回配置内容
Manager->>Manager : 解析VRRP实例
Manager-->>Client : 返回VRRP状态
```

**图示来源**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L123-L158)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L410-L431)

## VIP漂移失败排查

VIP漂移失败通常与网络配置、权限问题或服务异常有关。以下是排查步骤：

1. **检查VIP配置**：使用`debug_vip_parsing.py`分析VIP解析逻辑。
2. **验证网络接口**：确保配置的网络接口存在且状态正常。
3. **检查权限**：确认服务有足够的权限在接口上添加VIP。

```mermaid
flowchart TD
A[开始] --> B[解析VIP配置]
B --> C[检查网络接口]
C --> D{接口存在?}
D --> |是| E[检查接口状态]
D --> |否| F[检查网络配置]
E --> G{接口正常?}
G --> |是| H[尝试添加VIP]
G --> |否| I[重启网络服务]
H --> J[完成]
I --> J
F --> J
```

**图示来源**
- [debug_vip_parsing.py](file://debug_vip_parsing.py#L1-L52)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)

## 调试工具使用指南

### 使用debug_keepalived_api.py验证API通信
该脚本用于测试keepalived-api的行为，确保能够正确加载配置文件并获取虚拟服务器信息。

**使用方法**：
1. 确保`keepalived_config`模块可导入。
2. 运行脚本，检查输出是否显示配置加载成功和虚拟服务器信息。

### 使用debug_vip_parsing.py分析VIP解析逻辑
该脚本详细调试VIP解析功能，包括获取本机IP、解析配置中的VIP地址和检查匹配过程。

**使用方法**：
1. 运行脚本，观察输出的详细匹配过程。
2. 检查最终的VIP存在性检查结果。

### 使用test_keepalived_config_generation.py验证配置生成
该脚本测试配置生成的正确性，包括有RS配置、无RS配置和无端口配置的情况。

**使用方法**：
1. 运行脚本，检查生成的配置内容。
2. 验证是否包含预期的`virtual_server`和`real_server`块。

## 操作流程与执行失败点分析

`keepalived_manager.py`中的操作流程包括配置写入、验证、重载和状态检查。可能的执行失败点包括：

1. **配置写入失败**：目录不存在或权限不足。
2. **配置验证失败**：配置文件语法错误。
3. **服务重载失败**：服务未运行或重载命令执行失败。
4. **状态获取失败**：配置文件不存在或解析错误。

```mermaid
classDiagram
class KeepalivedManager {
+str config_path
+str service_name
+write_config(config_content) bool
+validate_config() bool
+reload_service() bool
+restart_service() bool
+is_running() bool
+get_vrrp_status() dict
+get_real_server_status() list
}
KeepalivedManager --> ConfigWatcher : "被使用"
ConfigWatcher --> KeepalivedManager : "调用方法"
```

**图示来源**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L43-L63)

## 最佳实践

1. **配置语法检查**：在应用配置前，始终使用`validate_config`方法检查语法。
2. **服务状态验证**：定期检查服务状态，确保keepalived服务正常运行。
3. **日志分析**：监控日志文件，及时发现和解决潜在问题。
4. **定期测试**：使用调试工具定期测试配置生成和状态获取功能。

**本节来源**
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py#L1-L73)
- [config_watcher.py](file://slb-agent/app/services/config_watcher.py#L567-L595)
- [test_keepalived_config_generation.py](file://test_keepalived_config_generation.py#L1-L180)