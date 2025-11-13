# 健康检查API

<cite>
**Referenced Files in This Document**   
- [health.py](file://slb-controller/app/api/v1/health.py)
- [main.py](file://slb-controller/app/main.py)
- [test_api.py](file://slb-controller/tests/test_api.py)
- [test_main.py](file://slb-controller/tests/test_main.py)
</cite>

## 目录
1. [简介](#简介)
2. [端点详情](#端点详情)
3. [使用场景](#使用场景)
4. [测试与验证](#测试与验证)

## 简介
健康检查API提供了一个简单的HTTP端点，用于探查系统运行状态。该端点作为系统健康状态的探针，返回基本的健康状态信息，主要用于基础设施的存活和就绪检查。

**Section sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L1-L10)

## 端点详情
### 基本信息
- **路径**: `/api/v1/health`
- **HTTP方法**: `GET`
- **响应格式**: JSON
- **预期响应**: `{"status": "healthy"}`
- **HTTP状态码**: `200 OK`

### 实现说明
`/health`端点是一个简单的GET请求处理器，当接收到请求时，立即返回一个包含`{"status": "healthy"}`的JSON响应。该实现不包含任何复杂的逻辑或外部依赖检查，确保响应快速且可靠。

```mermaid
flowchart TD
Client["客户端 (curl, Kubernetes等)"] --> Request["发送 GET /api/v1/health 请求"]
Request --> Server["健康检查服务"]
Server --> Response["返回 200 OK 和 {\"status\": \"healthy\"}"]
Response --> Client
```

**Diagram sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L5-L10)

**Section sources**
- [health.py](file://slb-controller/app/api/v1/health.py#L5-L10)

## 使用场景
### Kubernetes探针配置
在Kubernetes环境中，该健康检查端点可用于配置存活探针(liveness probe)和就绪探针(readiness probe)：

```yaml
livenessProbe:
  httpGet:
    path: /api/v1/health
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /api/v1/health
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 5
```

### 负载均衡器健康检查
云服务提供商的负载均衡器（如AWS ELB、GCP Load Balancer）可以配置使用此端点来检查后端服务实例的健康状态，确保流量只被路由到健康的实例。

### 监控系统集成
外部监控系统（如Prometheus、Zabbix）可以定期调用此端点来监控服务的可用性，并在服务不可用时触发告警。

**Section sources**
- [main.py](file://slb-controller/app/main.py#L3-L20)

## 测试与验证
### 使用curl测试
可以通过curl命令手动测试健康检查端点：

```bash
curl -X GET http://localhost:8000/api/v1/health
```

预期输出：
```json
{"status": "healthy"}
```

### HTTP响应代码说明
- **200 OK**: 服务正常运行，健康检查通过
- **4xx/5xx**: 服务异常或不可用
- **连接超时**: 服务未运行或网络不通

### 自动化测试
系统包含针对健康检查端点的自动化测试，验证其正确性和可靠性：

```mermaid
sequenceDiagram
participant Test as "测试框架"
participant Client as "TestClient"
participant API as "API服务"
Test->>Client : 发起测试请求
Client->>API : GET /api/v1/health
API-->>Client : 返回200 OK和{"status" : "healthy"}
Client-->>Test : 验证状态码和响应内容
Test->>Test : 断言测试结果
```

**Diagram sources**
- [test_api.py](file://slb-controller/tests/test_api.py#L7-L11)
- [test_main.py](file://slb-controller/tests/test_main.py#L12-L15)

**Section sources**
- [test_api.py](file://slb-controller/tests/test_api.py#L7-L11)
- [test_main.py](file://slb-controller/tests/test_main.py#L12-L15)