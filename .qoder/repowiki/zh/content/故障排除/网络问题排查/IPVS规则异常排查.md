# IPVS规则异常排查

<cite>
**本文档引用的文件**   
- [test_ipvs_with_sudo.py](file://test_ipvs_with_sudo.py)
- [ipvs-demo.py](file://example/pyroute2/ipvs-demo.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)
- [config.py](file://slb-agent/app/core/config.py)
</cite>

## 目录
1. [引言](#引言)
2. [IPVS在负载均衡中的角色与Keepalived集成](#ipvs在负载均衡中的角色与keepalived集成)
3. [权限与统计信息访问验证](#权限与统计信息访问验证)
4. [IPVS服务与节点操作模式](#ipvs服务与节点操作模式)
5. [常见IPVS规则异常排查](#常见ipvs规则异常排查)
6. [基于pyroute2的诊断命令示例](#基于pyroute2的诊断命令示例)
7. [权限配置要求](#权限配置要求)
8. [规则同步逻辑分析](#规则同步逻辑分析)
9. [结论](#结论)

## 引言
IPVS（IP Virtual Server）是Linux内核中实现负载均衡的核心组件，通过Netfilter框架在传输层（L4）对网络流量进行高效调度。在高可用架构中，IPVS通常与Keepalived协同工作，由Keepalived负责VRRP协议实现主备切换，同时动态生成和管理IPVS规则。本手册旨在指导开发和运维人员如何排查IPVS规则配置与状态异常，涵盖权限验证、操作模式、常见问题及诊断方法。

## IPVS在负载均衡中的角色与Keepalived集成
IPVS作为负载均衡的数据平面，负责接收客户端请求并根据预设的调度算法（如轮询rr、加权轮询wrr等）将流量分发到后端真实服务器（Real Server）。它通过`ipvsadm`命令或`pyroute2`库进行规则配置，支持NAT、DR、TUN等多种工作模式。

Keepalived则作为控制平面，其核心功能包括：
- **高可用性**：通过VRRP协议监控节点状态，实现VIP（Virtual IP）的自动故障转移。
- **配置管理**：根据用户定义的配置文件（如`keepalived.conf`），动态调用IPVS API来创建、修改或删除服务（Service）和真实服务器（Destination）。
- **健康检查**：周期性地对后端真实服务器进行健康探测，自动将故障节点从IPVS调度列表中移除。

二者集成关系如下：当Keepalived检测到主备状态变化或后端服务器健康状态变更时，会通过`libipvs`库或`ipvsadm`命令行工具，实时更新内核中的IPVS规则，确保流量始终被正确调度。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)

## 权限与统计信息访问验证
访问IPVS的配置和统计信息需要`root`权限，因为这些操作直接与内核交互。`test_ipvs_with_sudo.py`脚本是验证权限和访问能力的关键工具。

该脚本的主要功能是：
1.  导入`pyroute2`库中的`IPVS`、`IPVSService`和`IPVSDest`类。
2.  创建`IPVS()`实例以连接内核。
3.  调用`service('dump')`和`dest('dump')`方法遍历所有IPVS服务及后端真实服务器。
4.  打印服务和真实服务器的地址、端口以及`stats64`或`stats`中的流量统计信息（连接数、包数、字节数等）。

若未使用`sudo`运行，脚本会捕获`PermissionError`并提示“访问IPVS需要root权限，请使用sudo运行此脚本”。成功执行则表明当前环境具备通过`pyroute2`库操作IPVS的权限。

**Section sources**
- [test_ipvs_with_sudo.py](file://test_ipvs_with_sudo.py)

## IPVS服务与节点操作模式
`ipvs-demo.py`文件提供了一个完整的`IPVSManager`类，展示了正确的服务与节点操作模式，是理解IPVS编程接口的范例。

### 核心操作方法
- **服务管理**：
  - `create_service()`：创建一个VIP服务。首先检查服务是否已存在，避免重复创建。
  - `delete_service()`：删除指定的VIP服务。
- **真实服务器管理**：
  - `add_real_server()`：为指定服务添加一个真实服务器。该方法会先检查服务是否存在，若不存在则先创建服务。
  - `delete_real_server()`：从指定服务中删除一个真实服务器。
- **批量同步操作**：
  - `add_real_servers()`：这是最关键的同步方法。它接收一个期望的真实服务器列表，通过对比当前IPVS中的真实服务器列表，计算出需要**删除**的旧服务器和需要**添加**的新服务器，从而实现配置的精确同步，避免了全量删除再重建的粗暴方式。

### 操作流程示例
脚本末尾的示例代码演示了标准流程：
1.  创建`IPVSManager`实例。
2.  调用`create_service()`创建VIP。
3.  调用`add_real_servers()`批量添加真实服务器。
4.  使用`get_real_servers()`和`is_vip_exists()`等方法验证配置结果。
5.  最后清理资源，调用`delete_real_servers()`和`delete_service()`。

**Section sources**
- [ipvs-demo.py](file://example/pyroute2/ipvs-demo.py)

## 常见IPVS规则异常排查
以下是基于代码库分析的常见问题及其排查思路。

### IPVS服务未创建
**现象**：预期的VIP服务在IPVS规则中不存在。
**排查步骤**：
1.  检查`slb-controller`是否已生成正确的`keepalived.conf`配置。查看`keepalived_generator.py`中的`generate_keepalived_config`函数，确认`virtual_server`块是否被正确生成。
2.  检查`slb-agent`是否成功应用了配置。`KeepalivedManager`的`write_config()`和`reload_service()`方法负责将配置写入文件并重载服务。若`validate_config()`失败，则服务不会被重载。
3.  检查`keepalived`服务是否在运行。可通过`systemctl status keepalived`确认。

### 真实服务器未添加
**现象**：服务已创建，但后端真实服务器列表为空或不完整。
**排查步骤**：
1.  检查`slb-controller`生成的配置中，`real_server`块是否包含正确的IP和端口。
2.  检查`slb-agent`的`get_real_server_status()`方法。该方法通过`pyroute2`直接查询IPVS内核状态，是验证真实服务器是否存在的权威方式。若此方法返回的列表为空，说明IPVS规则中确实没有这些服务器。
3.  检查健康检查配置。如果健康检查（如`TCP_CHECK`）失败，Keepalived会自动将服务器标记为`Down`并从调度中移除。

### 调度策略错误
**现象**：流量未按预期的算法（如`wrr`）进行分配。
**排查步骤**：
1.  使用`get_services()`方法获取服务信息，检查返回的`sched_name`字段是否与配置一致。
2.  在`keepalived_generator.py`中，确认`lb_algo`参数是否被正确传递到`vs_block.add_param()`。
3.  检查`keepalived.conf`配置文件中的`lb_algo`指令。

**Section sources**
- [ipvs-demo.py](file://example/pyroute2/ipvs-demo.py)
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)

## 基于pyroute2的诊断命令示例
`pyroute2`库提供了比`ipvsadm`命令更灵活的Python API。以下是一些实用的诊断命令示例：

```mermaid
flowchart TD
A[开始诊断] --> B{是否有root权限?}
B --> |否| C[使用sudo运行脚本]
B --> |是| D[创建IPVS实例]
D --> E[调用service('dump')]
E --> F{服务列表为空?}
F --> |是| G[检查Keepalived配置和状态]
F --> |否| H[遍历每个服务]
H --> I[检查服务'sched_name'和'stats']
I --> J[调用dest('dump', service)]
J --> K{真实服务器列表为空?}
K --> |是| L[检查健康检查和配置同步]
K --> |否| M[遍历每个真实服务器]
M --> N[检查'weight'和'stats']
N --> O[输出诊断结果]
```

**Diagram sources**
- [test_ipvs_with_sudo.py](file://test_ipvs_with_sudo.py)
- [ipvs-demo.py](file://example/pyroute2/ipvs-demo.py)

## 权限配置要求
成功操作IPVS的权限要求如下：
- **运行权限**：任何直接读取或修改IPVS规则的脚本（如`test_ipvs_with_sudo.py`）都必须以`root`用户身份运行，通常使用`sudo`命令。
- **文件权限**：`slb-agent`需要写入`/etc/keepalived/keepalived.conf`文件的权限。这通常通过将运行`slb-agent`的用户加入`keepalived`组或直接以`root`身份运行`slb-agent`服务来实现。
- **系统服务权限**：`slb-agent`需要执行`systemctl reload keepalived`或`systemctl restart keepalived`的权限。这可以通过配置`sudoers`文件，允许特定用户无需密码执行这些命令来实现。

**Section sources**
- [test_ipvs_with_sudo.py](file://test_ipvs_with_sudo.py)
- [config.py](file://slb-agent/app/core/config.py)

## 规则同步逻辑分析
IPVS规则的同步是一个从配置中心到内核的多级同步过程：
1.  **配置生成**：`slb-controller`接收用户请求，生成`SLBConfig`对象，并通过`keepalived_generator.py`将其转换为`keepalived.conf`格式的字符串。
2.  **配置分发**：生成的配置通过`etcd`存储，并由`slb-agent`的`ConfigWatcher`监听到变化。
3.  **本地应用**：`slb-agent`的`KeepalivedManager`将配置写入本地文件，验证其语法正确性，然后通过`systemctl`命令重载`keepalived`服务。
4.  **内核更新**：`keepalived`进程读取新的配置文件，解析`virtual_server`和`real_server`块，并调用`libipvs`库的API，最终在内核中创建或更新IPVS规则。

`ipvs-demo.py`中的`add_real_servers()`方法展示了另一种同步模式：它绕过`keepalived`，直接通过`pyroute2`与内核IPVS模块交互，通过计算“期望状态”与“当前状态”的差异来精确地增删真实服务器，这种方式更高效且避免了服务重载的开销。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [keepalived_manager.py](file://slb-agent/app/utils/keepalived_manager.py)
- [ipvs-demo.py](file://example/pyroute2/ipvs-demo.py)

## 结论
排查IPVS规则异常需要理解其与Keepalived的集成架构和权限模型。应优先使用`test_ipvs_with_sudo.py`验证基础访问能力，并利用`ipvs-demo.py`中的模式进行直接诊断。核心在于区分问题发生在配置生成、分发、应用还是内核执行层面。通过结合`pyroute2`的直接查询和对`slb-controller`/`slb-agent`日志的分析，可以系统性地定位并解决IPVS规则配置与状态异常。