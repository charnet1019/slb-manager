# HTTP检查配置

<cite>
**本文档引用的文件**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py)
- [keepalived_config_constants.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_constants.py)
- [keepalived_config_virtual_server.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_virtual_server.py)
</cite>

## 目录
1. [HTTP健康检查机制概述](#http健康检查机制概述)
2. [HTTP_GET配置参数详解](#http_get配置参数详解)
3. [健康检查配置生成流程](#健康检查配置生成流程)
4. [真实服务器健康检查配置示例](#真实服务器健康检查配置示例)
5. [通用参数在HTTP检查中的作用](#通用参数在http检查中的作用)
6. [预热与重试机制](#预热与重试机制)
7. [基于模板的动态配置方案](#基于模板的动态配置方案)
8. [应用层故障检测优势](#应用层故障检测优势)
9. [配置错误与调试方法](#配置错误与调试方法)

## HTTP健康检查机制概述

HTTP健康检查是负载均衡系统中用于检测后端服务器应用层健康状态的重要机制。通过发送HTTP请求到指定的URL路径，系统可以验证服务器是否能够正确响应应用层请求，而不仅仅是网络层的连通性。这种检查方式能够更准确地反映服务器的实际服务能力，避免将流量转发到虽然网络可达但应用已崩溃的服务器。

HTTP_GET检查通过模拟客户端请求，对后端服务器的特定端点进行探测，根据响应的状态码、内容摘要等指标判断服务器的健康状态。相比TCP连接检查，HTTP_GET能够检测到更深层次的应用问题，如Web服务器进程存在但应用逻辑异常的情况。

**本节来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L155)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L56-L94)

## HTTP_GET配置参数详解

HTTP_GET健康检查支持多个核心参数的配置，这些参数共同决定了健康检查的行为和判断标准。

**url路径**：指定健康检查请求的目标路径。默认值为"/"，但可以根据应用需求配置为"/health"、"/status"等专门的健康检查端点。这个参数允许系统对特定的应用接口进行探测，确保关键业务功能正常。

**状态码验证**：通过status_code参数定义期望的HTTP响应状态码。通常配置为200，表示期望服务器返回成功响应。系统会验证实际响应的状态码是否与配置值匹配，只有匹配时才认为服务器健康。

**digest摘要认证**：用于验证响应内容的完整性。通过配置摘要值，系统可以确保服务器不仅返回了正确的状态码，而且响应体内容也符合预期。这对于防止服务器返回错误内容但状态码正确的情况特别有用。

这些参数的配置使得HTTP_GET检查具有高度的灵活性和精确性，能够根据不同的应用需求定制健康检查策略。

**本节来源**
- [keepalived_config_constants.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_constants.py#L27-L28)
- [keepalived_config_virtual_server.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_virtual_server.py#L716-L718)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L202-L204)

## 健康检查配置生成流程

HTTP健康检查配置的生成主要通过`keepalived_generator.py`中的`generate_keepalived_config`函数实现。该函数接收SLB配置对象作为输入，根据配置中的健康检查设置生成相应的keepalived配置。

配置生成流程从检查真实服务器（real server）的健康检查启用状态开始。如果`health_check_enabled`为真，则创建相应的健康检查块。对于HTTP_GET检查，系统会根据`slb_config.health_check.type`的值创建`HTTP_GET_CHECK`配置块，并添加`connect_timeout`和`delay_before_retry`等通用参数。

生成过程中，系统会将SLB配置中的健康检查参数映射到keepalived的配置语法。例如，`connect_timeout`参数被转换为`connect_timeout`配置指令，`delay_before_retry`被转换为相应的重试延迟设置。这种映射确保了高级配置能够正确转换为底层的keepalived配置。

```mermaid
flowchart TD
Start([开始生成配置]) --> CheckHealthCheck["检查健康检查是否启用"]
CheckHealthCheck --> |启用| CreateHealthCheckBlock["创建健康检查配置块"]
CreateHealthCheckBlock --> AddConnectTimeout["添加connect_timeout参数"]
AddConnectTimeout --> AddDelayBeforeRetry["添加delay_before_retry参数"]
AddDelayBeforeRetry --> AddSpecificParams["添加HTTP_GET特有参数"]
AddSpecificParams --> AddToRSBlock["将健康检查块添加到真实服务器配置"]
AddToRSBlock --> End([完成配置生成])
CheckHealthCheck --> |禁用| End
```

**本节来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L150-L155)
- [keepalived_config_virtual_server.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_virtual_server.py#L716-L718)

## 真实服务器健康检查配置示例

在`health_check_examples.py`中提供了HTTP健康检查的配置示例，展示了如何为真实服务器配置HTTP_GET检查。

示例中定义了一个虚拟服务器模板，其中包含了HTTP_GET健康检查的完整配置。真实服务器配置指定了IP地址、端口、权重等基本信息，并通过`health_check`参数指定使用"HTTP_GET"作为健康检查类型。在`HTTP_GET`配置块中，设置了`url`为"/"，`digest`为"NONE"，`status_code`为200。

这种配置方式允许系统定期向后端服务器的根路径发送HTTP GET请求，验证服务器是否能够返回200状态码的成功响应。如果服务器在指定的超时时间内没有返回正确的响应，系统会将该服务器标记为不健康，并停止向其转发流量。

```mermaid
classDiagram
class VirtualServer {
+delay_loop : int
+lb_algo : str
+lb_kind : str
+protocol : str
}
class RealServer {
+ip : str
+port : int
+weight : int
+health_check_enabled : bool
}
class HTTP_GET_CHECK {
+url : str
+digest : str
+status_code : int
+connect_timeout : int
+delay_before_retry : int
}
VirtualServer --> RealServer : "包含"
RealServer --> HTTP_GET_CHECK : "使用"
```

**本节来源**
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L56-L94)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L194-L207)

## 通用参数在HTTP检查中的作用

HTTP健康检查中包含多个通用参数，这些参数对检查的行为和性能有重要影响。

**connect_timeout**：连接超时时间，定义了健康检查请求建立连接的最大等待时间。如果在指定时间内无法建立TCP连接，检查将失败。这个参数需要根据网络状况和服务器响应时间合理设置，过短可能导致正常服务器被误判为不健康，过长则可能延迟故障检测。

**delay_before_retry**：重试延迟时间，指在检查失败后等待多久进行下一次重试。这个参数与重试机制配合使用，避免在网络瞬时抖动时立即判定服务器故障，提供了一定的容错能力。

这些通用参数在所有类型的健康检查中都存在，为系统提供了统一的超时和重试控制机制。通过合理配置这些参数，可以在故障检测的及时性和稳定性之间取得平衡。

**本节来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L153-L154)
- [keepalived_config_constants.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_constants.py#L24-L25)

## 预热与重试机制

预热（warmup）和重试（retry）机制是提升服务稳定性的关键策略。

**warmup预热机制**：当服务器刚加入负载均衡池时，系统不会立即将其标记为完全健康。预热机制允许服务器在一段时间内逐步接收流量，避免在启动初期因资源未完全初始化而无法处理大量请求。这特别适用于需要加载大量数据或建立数据库连接的应用。

**retry重试机制**：当健康检查首次失败时，系统不会立即判定服务器不健康，而是会在指定延迟后进行重试。只有当连续多次检查都失败时，才会将服务器标记为不健康。这种机制可以有效避免因网络瞬时抖动或服务器短暂高负载导致的误判。

这些机制共同作用，确保了服务的平滑过渡和稳定运行，减少了因服务器状态频繁切换导致的流量波动。

**本节来源**
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L198-L199)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L205-L206)

## 基于模板的动态配置方案

`extended_template_usage.py`展示了基于模板的动态配置方案，允许使用变量化的模板来生成健康检查配置。

通过定义包含占位符的模板，如`{http_url}`、`{http_status_code}`等，系统可以在运行时根据实际需求填充这些变量，生成具体的配置。这种方案提供了极大的灵活性，允许在不修改代码的情况下调整健康检查策略。

模板系统支持注册、更新和注销自定义模板，使得配置管理更加模块化和可维护。高级自定义模板可以包含复杂的结构，如同时支持TCP_CHECK、HTTP_GET和SSL_GET等多种健康检查类型的配置。

这种动态配置方案特别适用于需要根据不同应用场景定制健康检查策略的复杂系统，提高了配置的复用性和管理效率。

**本节来源**
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L177-L247)
- [keepalived_config_templates.py](file://slb-agent/venv/lib/python3.12/site-packages/keepalived_config/keepalived_config_templates.py#L241-L244)

## 应用层故障检测优势

HTTP检查在应用层故障检测方面具有显著优势。

相比网络层检查，HTTP检查能够检测到更深层次的应用问题。例如，一个Web服务器可能TCP端口是开放的，但应用框架已崩溃或数据库连接失败，此时HTTP检查会失败，而TCP检查会成功。这使得系统能够更准确地反映服务器的实际服务能力。

通过自定义URL实现精细化健康判断，系统可以检查特定的健康端点，如`/health`或`/status`，这些端点可以集成对数据库、缓存、外部服务等依赖的检查。这样，健康检查不仅验证了Web服务器的运行状态，还验证了整个应用栈的完整性。

这种精细化的健康判断机制确保了只有真正健康的服务器才会接收流量，提高了整体服务的可靠性和用户体验。

**本节来源**
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L77-L80)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L238-L239)

## 配置错误与调试方法

HTTP健康检查配置可能出现多种错误，了解这些错误的表现和调试方法对于维护系统稳定至关重要。

常见配置错误包括：URL路径错误导致404响应、状态码配置与实际响应不匹配、连接超时设置过短导致误判、摘要值计算错误等。这些错误通常表现为服务器被错误地标记为不健康，即使服务实际上运行正常。

调试方法包括：检查keepalived日志中的健康检查结果、使用curl手动测试健康检查端点、验证服务器响应内容和状态码是否符合预期、调整超时参数观察行为变化等。通过系统化的调试，可以快速定位和解决配置问题。

**本节来源**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L151-L155)
- [health_check_examples.py](file://example/keepalived/health_check_examples.py#L77-L80)