# 健康检查API

<cite>
**Referenced Files in This Document**   
- [health.py](file://slb-controller/app/api/v1/health.py)
- [main.py](file://slb-controller/app/main.py)
- [test_api.py](file://slb-controller/tests/test_api.py)
</cite>

## 目录
1. [简介](#简介)
2. [端点实现](#端点实现)
3. [系统集成与用途](#系统集成与用途)
4. [使用示例](#使用示例)
5. [设计考量](#设计考量)
6. [测试验证](#测试验证)

## 简介
`/health`端点是slb-controller服务提供的一个简单健康检查接口，用于供负载均衡器、监控系统或运维人员检查服务的运行状态。该端点返回服务进程级别的健康状态，是系统可观测性的重要组成部分。

## 端点实现

`/health`端点在slb-controller服务中实现，提供了一个轻量级的健康检查机制。该端点不执行任何复杂的依赖检查，仅表示服务进程本身是活跃的。

```mermaid
flowchart TD
A["GET /api/v1/health"] --> B["健康检查处理器"]
B --> C["返回状态"]
C --> D["HTTP 200\n{status: 'healthy'}"]
```

**Diagram sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L5-L10)

**Section sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L1-L10)

## 系统集成与用途

`/health`端点在系统中扮演着关键角色，主要用于以下场景：

- **Kubernetes存活/就绪探针**：作为liveness和readiness探针的目标，Kubernetes可以定期检查该端点来确定容器是否正常运行以及是否可以接收流量。
- **外部监控工具**：Prometheus、Zabbix等监控系统可以配置为定期轮询此端点，以监控服务的可用性。
- **负载均衡器健康检查**：外部负载均衡器可以使用此端点来确定后端服务实例的健康状态。
- **运维人员手动检查**：运维人员可以通过简单的HTTP请求快速验证服务状态。

该端点的设计原则是快速响应，不进行任何可能阻塞的数据库连接、外部API调用或其他依赖检查，确保即使在系统压力下也能快速返回响应。

## 使用示例

### curl命令示例
```bash
curl -X GET http://localhost:8000/api/v1/health
```

预期响应：
```json
{
  "status": "healthy"
}
```

### Python请求示例
```python
import requests

response = requests.get("http://localhost:8000/api/v1/health")
if response.status_code == 200:
    print("服务健康状态:", response.json())
else:
    print("服务不可用")
```

**Section sources**
- [main.py](file://slb-controller/app/main.py#L18-L20)

## 设计考量

`/health`端点被设计为一个进程级别的健康检查，具有以下特点：

- **简单性**：仅返回固定的JSON响应，不涉及任何业务逻辑或数据处理。
- **高性能**：由于不进行任何依赖检查，响应时间极短，通常在毫秒级别。
- **可靠性**：即使数据库或其他依赖服务出现故障，只要slb-controller进程正常运行，该端点仍能返回健康状态。
- **无副作用**：该端点是幂等的，多次调用不会改变系统状态。

建议在生产环境中结合其他更深入的健康检查（如数据库连接检查、外部服务依赖检查等）来全面评估系统状态。对于需要检查etcd等关键依赖的场景，应实现专门的深度健康检查端点。

## 测试验证

`/health`端点的功能已通过单元测试和集成测试验证，确保其行为符合预期。

```mermaid
flowchart TD
A["测试客户端"] --> B["发送GET请求\n/api/v1/health"]
B --> C["验证HTTP状态码\n200 OK"]
C --> D["验证响应体\n{status: 'healthy'}"]
D --> E["测试通过"]
```

**Diagram sources**
- [test_api.py](file://slb-controller/tests/test_api.py#L8-L11)

**Section sources**
- [test_api.py](file://slb-controller/tests/test_api.py#L7-L11)