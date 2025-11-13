# VRRP配置管理

<cite>
**本文档引用的文件**   
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py)
- [slb.py](file://slb-controller/app/schemas/slb.py)
</cite>

## 目录
1. [VRRP配置块生成](#vrrp配置块生成)
2. [状态管理与优先级设置](#状态管理与优先级设置)
3. [虚拟路由器ID与接口绑定](#虚拟路由器id与接口绑定)
4. [抢占模式配置](#抢占模式配置)
5. [VRRP通告与认证机制](#vrrp通告与认证机制)
6. [单播与多播场景配置](#单播与多播场景配置)
7. [高可用切换与故障恢复](#高可用切换与故障恢复)
8. [常见配置错误诊断](#常见配置错误诊断)

## VRRP配置块生成

`keepalived_generator.py` 文件中的 `generate_keepalived_config` 函数负责生成VRRP实例配置块。该函数接收SLB配置对象、节点角色和网络接口作为参数，通过 `KeepAlivedConfigBlock` 和 `KeepAlivedConfigParam` 类构建配置结构。配置块以 `vrrp_instance` 为名称，其值由虚拟IP地址的第一个IP生成，格式为 `VI_IP地址`。当未配置虚拟IP时，使用默认值 `192.168.1.100/24`。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L58-L75)

## 状态管理与优先级设置

VRRP实例的状态（MASTER/BACKUP）由 `node_role` 参数决定，并通过 `state` 参数写入配置。优先级设置通过 `priority` 参数实现，其值来自 `slb_config.vrrp.priority`。在高可用集群中，MASTER节点通常配置较高的优先级，以确保其在选举中胜出。节点角色和优先级共同决定了VRRP主备状态。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L79-L82)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L28-L40)

## 虚拟路由器ID与接口绑定

虚拟路由器ID（virtual_router_id）是VRRP实例的唯一标识，通过 `virtual_router_id` 参数配置，其值来自 `slb_config.vrrp.virtual_router_id`。接口绑定通过 `interface` 参数实现，优先使用 `slb_config.vrrp.interface` 的值，若未配置则使用默认接口。接口绑定确保VRRP通告在正确的网络接口上发送和接收。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L81-L82)
- [slb.py](file://slb-controller/app/schemas/slb.py#L17-L18)

## 抢占模式配置

抢占模式通过 `nopreempt` 参数控制。当节点角色为BACKUP且 `slb_config.vrrp.nopreempt` 为True时，该参数被添加到配置中。非抢占模式下，BACKUP节点即使优先级高于MASTER也不会主动抢占，直到MASTER故障。这有助于减少网络抖动，适用于对稳定性要求高的场景。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L102-L105)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L48-L56)

## VRRP通告与认证机制

VRRP通告间隔通过 `advert_int` 参数配置，单位为秒，其值来自 `slb_config.vrrp.advert_int`。认证机制通过 `authentication` 和 `password` 参数实现。当 `authentication` 为 "PASS" 且密码存在时，生成包含 `auth_type PASS` 和 `auth_pass` 的认证块。认证确保只有授权节点能参与VRRP选举，防止未经授权的设备接管虚拟IP。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L83-L101)
- [slb.py](file://slb-controller/app/schemas/slb.py#L20-L21)

## 单播与多播场景配置

单播配置通过 `unicast_src_ip` 和 `unicast_peer` 参数实现。`unicast_src_ip` 指定单播源IP，`unicast_peer` 指定对端IP列表。当配置了 `unicast_peer` 时，生成 `unicast_peer` 块并添加所有对端IP。多播是VRRP的默认模式，无需特殊配置。单播适用于跨三层网络或需要精确控制通信路径的场景，而多播适用于同一二层网络内的简单部署。

```mermaid
flowchart TD
A["配置slb_config"] --> B{"是否配置unicast_peer?"}
B --> |是| C["生成unicast_peer块"]
B --> |否| D["使用多播模式"]
C --> E["添加所有对端IP"]
E --> F["生成单播配置"]
D --> G["生成多播配置"]
```

**Diagram sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L85-L93)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L86-L92)

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L85-L93)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L86-L92)

## 高可用切换与故障恢复

高可用切换的触发条件包括：MASTER节点故障、网络中断或优先级变化。当BACKUP节点在 `advert_int` 的3倍时间内未收到MASTER的VRRP通告时，触发切换。故障恢复流程中，原MASTER节点恢复后，根据 `nopreempt` 配置决定是否重新抢占。若为抢占模式，原MASTER会重新成为主节点；若为非抢占模式，则保持BACKUP状态。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L83-L84)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L120-L134)

## 常见配置错误诊断

常见VRRP配置错误包括优先级冲突和网络不通。优先级冲突表现为多个节点配置相同优先级，导致选举混乱，可通过检查 `priority` 参数解决。网络不通表现为节点间无法收到VRRP通告，可通过检查 `interface` 绑定、防火墙规则和网络连通性来诊断。使用 `vrrp_usage.py` 中的示例可验证配置正确性，确保虚拟IP正确绑定。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L80-L82)
- [vrrp_usage.py](file://example/keepalived/vrrp_usage.py#L20-L108)