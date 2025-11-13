# SSL/HTTPS检查配置

<cite>
**本文档引用的文件**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py)
</cite>

## 目录
1. [简介](#简介)
2. [SSL_GET健康检查核心参数](#ssl_get健康检查核心参数)
3. [SSL_GET与HTTP_GET的区别](#ssl_get与http_get的区别)
4. [高级模板中的SSL检查配置](#高级模板中的ssl检查配置)
5. [SSL健康检查最佳实践](#ssl健康检查最佳实践)
6. [常见问题诊断](#常见问题诊断)

## 简介

SSL_GET健康检查是HTTP_GET检查的安全扩展，专为HTTPS端点设计。它允许负载均衡器通过SSL/TLS加密通道对后端服务器执行健康检查，确保服务在加密环境下正常运行。本文档深入分析`keepalived_generator.py`中对SSL_GET配置的支持，并结合`extended_template_usage.py`中的高级模板示例，全面展示如何配置HTTPS端点的健康检查。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L11-L184)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L1-L261)

## SSL_GET健康检查核心参数

SSL_GET健康检查支持多个关键参数，这些参数在`keepalived_generator.py`中通过`HealthCheck`对象传递，并在生成配置时动态构建。以下是核心参数的详细说明：

- **url路径**: 指定健康检查请求的URL路径，如`/health`或`/status`。默认值为`/`。
- **status_code状态码**: 期望的HTTP响应状态码，用于判断服务是否健康。通常设置为`200`。
- **digest摘要认证**: 用于验证响应内容的摘要值，确保响应的真实性和完整性。
- **connect_port连接端口**: 指定健康检查连接的端口，默认为443，适用于HTTPS服务。
- **bindto源地址绑定**: 指定健康检查请求的源IP地址，用于多网卡环境下的精确控制。

这些参数在代码中通过`slb_config.health_check`对象传递，并在`generate_keepalived_config`函数中处理，确保生成的配置文件包含正确的SSL_GET检查指令。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L150-L155)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L208-L215)

## SSL_GET与HTTP_GET的区别

SSL_GET与HTTP_GET的核心区别在于通信协议和安全性。HTTP_GET通过明文HTTP协议进行健康检查，而SSL_GET通过加密的HTTPS协议进行检查，确保在传输过程中数据的安全性。以下是两者的主要区别：

- **协议**: HTTP_GET使用HTTP协议，而SSL_GET使用HTTPS协议。
- **端口**: HTTP_GET通常使用80端口，而SSL_GET使用443端口。
- **加密**: SSL_GET在SSL/TLS层进行加密，防止中间人攻击和数据泄露。
- **性能**: SSL_GET由于加密开销，可能比HTTP_GET稍慢，但提供了更高的安全性。

在加密流量环境下进行健康检查的重要性不言而喻，它确保了负载均衡器能够准确判断后端服务的健康状态，同时保护了敏感数据。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L152)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L207-L208)

## 高级模板中的SSL检查配置

`extended_template_usage.py`中的高级模板示例展示了如何使用模板系统配置SSL健康检查。以下是一个完整的配置示例：

```mermaid
flowchart TD
Start["开始: 使用高级模板"] --> DefineTemplate["定义高级模板"]
DefineTemplate --> RegisterTemplate["注册模板 'advanced_virtual_server'"]
RegisterTemplate --> UseTemplate["使用模板创建SSL健康检查配置"]
UseTemplate --> SetParams["设置参数: ssl_url, ssl_status_code, ssl_connect_port"]
SetParams --> GenerateConfig["生成keepalived配置"]
GenerateConfig --> Output["输出配置文件"]
```

**Diagram sources**
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L181-L223)

该模板不仅支持SSL_GET检查，还集成了`warmup`和`retry`重试机制，确保在服务启动初期或网络波动时能够正确判断服务状态。

**Section sources**
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L224-L243)

## SSL健康检查最佳实践

配置HTTPS健康检查时，应遵循以下最佳实践：

- **证书信任**: 确保负载均衡器信任后端服务器的SSL证书，避免因证书验证失败导致健康检查失败。
- **端口配置**: 明确指定`connect_port`为443，确保健康检查请求发送到正确的HTTPS端口。
- **性能考量**: 考虑SSL握手的开销，合理设置`delay_before_retry`和`connect_timeout`，避免频繁的健康检查影响性能。
- **日志监控**: 启用详细的日志记录，便于诊断SSL握手失败等常见问题。

通过遵循这些最佳实践，可以确保SSL健康检查的稳定性和可靠性。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L153-L154)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L238-L242)

## 常见问题诊断

在配置SSL健康检查时，可能会遇到SSL握手失败等问题。以下是一些常见的诊断步骤：

- **检查证书**: 确认后端服务器的SSL证书有效且被负载均衡器信任。
- **验证端口**: 确保`connect_port`配置正确，且后端服务器在该端口上监听HTTPS请求。
- **查看日志**: 检查keepalived日志，查找SSL握手失败的具体原因，如证书错误、协议不匹配等。
- **网络连通性**: 确认负载均衡器与后端服务器之间的网络连通性，排除网络问题。

通过这些步骤，可以快速定位并解决SSL健康检查中的问题。

**Section sources**
- [keepalived_generator.py](file://slb-controller/app/utils/keepalived_generator.py#L165-L172)
- [extended_template_usage.py](file://example/keepalived/extended_template_usage.py#L245-L246)