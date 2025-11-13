# TCP检查配置

<cite>
**本文档引用的文件**   
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py)
</cite>

## 目录
1. [TCP健康检查配置概述](#tcp健康检查配置概述)
2. [核心参数解析](#核心参数解析)
3. [配置生成逻辑分析](#配置生成逻辑分析)
4. [实际配置示例](#实际配置示例)
5. [服务端口可达性验证](#服务端口可达性验证)
6. [健康检查类型优先级](#健康检查类型优先级)
7. [高并发场景性能调优](#高并发场景性能调优)

## TCP健康检查配置概述

TCP健康检查是SLB系统中用于验证后端服务可用性的关键机制。通过在keepalived配置中定义TCP_CHECK块，系统能够定期检测真实服务器（Real Server）的端口可达性，确保流量只被转发到健康的服务实例。该机制在负载均衡器中扮演着服务质量保障的重要角色，能够及时发现并隔离故障节点。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L11-L184)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L1-L148)

## 核心参数解析

TCP健康检查配置包含多个关键参数，这些参数共同决定了健康检查的行为模式和性能特征。

### connect_timeout
连接超时参数定义了健康检查器等待TCP连接建立的最大时间（以秒为单位）。当此时间内未能建立连接，检查将被视为失败。该参数直接影响故障检测的灵敏度，较短的超时值能更快地发现故障，但也可能增加误判的风险。

### delay_before_retry
延迟重试参数指定了在健康检查失败后，下一次重试之前等待的时间间隔。这个参数对于防止因短暂网络波动导致的服务误判至关重要，通过适当的延迟可以避免对瞬时故障做出过度反应。

### warmup
预热机制允许新加入或从故障中恢复的服务实例在完全参与负载均衡前，先经过一段观察期。在此期间，系统会逐步增加发送到该服务的流量，确保其稳定运行。

### retry
重试机制定义了在将服务实例标记为不可用之前，允许连续失败的检查次数。结合delay_before_retry参数，可以构建出稳健的故障检测策略，平衡故障响应速度和系统稳定性。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L153-L155)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L33-L34)

## 配置生成逻辑分析

TCP_CHECK块的生成逻辑主要在keepalived_generator.py文件中实现，通过程序化方式将高级配置转换为keepalived可识别的配置格式。

```mermaid
flowchart TD
Start["开始生成TCP_CHECK块"] --> CheckEnabled["检查健康检查是否启用"]
CheckEnabled --> |是| CreateBlock["创建健康检查块"]
CreateBlock --> SetType["设置检查类型为TCP_CHECK"]
SetType --> SetConnectTimeout["设置connect_timeout参数"]
SetConnectTimeout --> SetDelayBeforeRetry["设置delay_before_retry参数"]
SetDelayBeforeRetry --> AddToRS["将健康检查块添加到真实服务器"]
AddToRS --> End["完成TCP_CHECK块生成"]
CheckEnabled --> |否| End
```

**Diagram sources **
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L156)

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L156)

## 实际配置示例

通过health_check_examples.py中的代码示例，可以清晰地看到TCP健康检查的实际配置模式。

```mermaid
flowchart LR
Config["SLB配置对象"] --> Generator["配置生成器"]
Generator --> Output["生成的keepalived配置"]
Output --> TCP_CHECK["TCP_CHECK块"]
TCP_CHECK --> Timeout["connect_timeout: 3"]
TCP_CHECK --> Delay["delay_before_retry: 3"]
```

**Diagram sources **
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L20-L45)

**Section sources**
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L15-L53)

## 服务端口可达性验证

TCP检查在服务端口可达性验证中发挥着核心作用。通过三次握手过程，系统能够准确判断目标端口是否处于监听状态并能够正常响应连接请求。

```mermaid
sequenceDiagram
participant Keepalived as "Keepalived"
participant Server as "后端服务器"
Keepalived->>Server : SYN (连接请求)
Server-->>Keepalived : SYN-ACK (确认响应)
Keepalived->>Server : ACK (连接确认)
Keepalived->>Keepalived : 连接成功，服务健康
```

**Diagram sources **
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L153-L155)

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L156)

## 健康检查类型优先级

在系统中存在多种健康检查类型时，需要明确它们之间的优先级关系。TCP检查通常作为基础检查，而HTTP检查等应用层检查则作为更高级的验证手段。

| 检查类型 | 优先级 | 用途说明 |
|---------|-------|---------|
| TCP_CHECK | 高 | 验证端口可达性 |
| HTTP_GET | 中 | 验证应用层响应 |
| UDP_CHECK | 低 | 验证UDP服务可用性 |

**Section sources**
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L15-L135)

## 高并发场景性能调优

在高并发场景下，合理的TCP检查配置对于系统性能至关重要。

### 超时时间设置
建议根据服务的实际响应特性设置connect_timeout参数。对于响应迅速的服务，可将超时值设为1-2秒；对于较慢的服务，可适当延长至5秒，避免因正常延迟导致的误判。

### 连接风暴防护
通过合理配置delay_before_retry和retry参数，可以有效防止连接风暴。建议采用指数退避策略，随着连续失败次数的增加，逐步延长重试间隔，减轻对后端服务的压力。

```mermaid
flowchart TD
HighConcurrency["高并发场景"] --> TimeoutOpt["超时优化"]
TimeoutOpt --> ShortTimeout["短连接超时"]
TimeoutOpt --> Adaptive["自适应超时"]
HighConcurrency --> StormProtection["连接风暴防护"]
StormProtection --> ExponentialBackoff["指数退避重试"]
StormProtection --> CircuitBreaker["熔断机制"]
```

**Diagram sources **
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L153-L155)

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L156)