# API集成

<cite>
**本文档引用的文件**
- [api.ts](file://slb-frontend/src/services/api.ts)
- [counter.ts](file://slb-frontend/src/stores/counter.ts)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)
- [main.ts](file://slb-frontend/src/main.ts)
- [index.ts](file://slb-frontend/src/router/index.ts)
</cite>

## 目录
1. [项目结构](#项目结构)
2. [API客户端封装](#api客户端封装)
3. [核心API接口说明](#核心api接口说明)
4. [视图组件中的API调用](#视图组件中的api调用)
5. [状态管理集成](#状态管理集成)
6. [错误处理与重试机制](#错误处理与重试机制)
7. [性能优化建议](#性能优化建议)

## 项目结构

本项目采用前后端分离架构，前端位于`slb-frontend`目录，后端API服务位于`slb-controller`目录。前端使用Vue 3 + TypeScript + Vite技术栈，通过axios与后端进行通信；后端使用FastAPI框架提供RESTful API接口。

```mermaid
graph TB
subgraph "前端 slb-frontend"
A[Vue 3]
B[TypeScript]
C[Vite]
D[Pinia]
E[Element Plus]
F[api.ts]
A --> F
B --> F
C --> A
D --> A
E --> A
end
subgraph "后端 slb-controller"
G[FastAPI]
H[Python]
I[etcd3]
J[clusters.py]
K[slb.py]
L[health.py]
G --> J
G --> K
G --> L
I --> G
end
F --> |HTTP请求| G
```

**图示来源**
- [api.ts](file://slb-frontend/src/services/api.ts)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)

**本节来源**
- [api.ts](file://slb-frontend/src/services/api.ts)
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)

## API客户端封装

前端通过`api.ts`文件封装了与后端`slb-controller`的通信逻辑，使用axios创建了一个配置好的HTTP客户端实例。

```mermaid
classDiagram
class APIClient {
+baseURL : string
+timeout : number
+headers : Object
}
class APIEndpoints {
+clusterAPI : Object
+nodeAPI : Object
+realServerAPI : Object
+slbAPI : Object
}
APIClient <|-- APIEndpoints : "组合"
```

**图示来源**
- [api.ts](file://slb-frontend/src/services/api.ts#L1-L114)

**本节来源**
- [api.ts](file://slb-frontend/src/services/api.ts#L1-L114)

## 核心API接口说明

系统提供了多个RESTful API端点，主要分为集群管理、节点管理、真实服务器管理和SLB配置管理四大类。

### 集群管理接口

| 接口 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 获取所有集群 | GET | /clusters | 获取系统中所有集群的列表 |
| 创建集群 | POST | /clusters/{cluster_name} | 创建一个新的集群 |
| 获取集群详情 | GET | /clusters/{cluster_name} | 获取指定集群的详细信息 |
| 更新集群 | PUT | /clusters/{cluster_name} | 更新指定集群的信息 |
| 删除集群 | DELETE | /clusters/{cluster_name} | 删除指定的集群 |

### SLB配置管理接口

| 接口 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 创建SLB配置 | POST | /clusters/{cluster_name}/slb | 为指定集群创建SLB配置 |
| 获取SLB配置 | GET | /clusters/{cluster_name}/slb | 获取指定集群的当前SLB配置 |
| 应用SLB配置 | POST | /clusters/{cluster_name}/apply | 将SLB配置应用到集群中的所有节点 |
| 应用到指定节点 | POST | /clusters/{cluster_name}/apply/{node_name} | 将SLB配置应用到指定节点 |
| 获取Keepalived配置 | GET | /clusters/{cluster_name}/slb/keepalived/{node_name} | 获取为指定节点生成的Keepalived配置 |

### 健康检查接口

| 接口 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 健康检查 | GET | /health | 检查API服务的健康状态 |

**本节来源**
- [clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb.py](file://slb-controller/app/api/v1/slb.py)
- [health.py](file://slb-controller/app/api/v1/health.py)

## 视图组件中的API调用

在视图组件中，API调用通常在生命周期钩子函数中触发，如`onMounted`，并结合路由参数进行数据获取。

```mermaid
sequenceDiagram
participant VM as Vue组件
participant API as api.ts
participant Backend as slb-controller
VM->>VM : onMounted()
VM->>API : nodeAPI.getAllNodes()
API->>Backend : GET /api/v1/nodes
Backend-->>API : 返回节点列表
API-->>VM : 解析响应
VM->>VM : 更新assignedNodes状态
VM->>VM : 根据路由参数选择节点
```

**图示来源**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue#L125-L137)
- [api.ts](file://slb-frontend/src/services/api.ts)

**本节来源**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue#L52-L137)
- [api.ts](file://slb-frontend/src/services/api.ts)

## 状态管理集成

系统使用Pinia进行状态管理，将远程获取的数据同步到本地状态，实现响应式更新。

```mermaid
flowchart TD
A[API调用] --> B{成功?}
B --> |是| C[更新Pinia状态]
B --> |否| D[处理错误]
C --> E[视图自动更新]
D --> F[显示错误信息]
subgraph "Pinia Store"
G[useCounterStore]
H[count]
I[doubleCount]
J[increment]
G --> H
G --> I
G --> J
end
```

**图示来源**
- [counter.ts](file://slb-frontend/src/stores/counter.ts)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)

**本节来源**
- [counter.ts](file://slb-frontend/src/stores/counter.ts#L1-L13)
- [main.ts](file://slb-frontend/src/main.ts)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)

## 错误处理与重试机制

系统实现了完善的错误处理机制，包括网络异常、404状态等常见错误的处理策略。

```mermaid
flowchart TD
A[发起API请求] --> B{响应成功?}
B --> |是| C[处理正常数据]
B --> |否| D{错误类型}
D --> |网络错误| E[显示网络连接问题]
D --> |404错误| F[显示资源不存在]
D --> |500错误| G[显示服务器内部错误]
D --> |其他错误| H[显示通用错误信息]
E --> I[提供重试按钮]
F --> I
G --> I
H --> I
I --> J[用户点击重试]
J --> A
```

**图示来源**
- [api.ts](file://slb-frontend/src/services/api.ts)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)

**本节来源**
- [api.ts](file://slb-frontend/src/services/api.ts)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue#L74-L82)

## 性能优化建议

为提高系统性能和用户体验，建议采用以下优化措施：

1. **缓存策略**：对不经常变化的数据（如集群列表）进行本地缓存，减少重复请求
2. **节流控制**：对频繁触发的操作（如监控刷新）使用节流技术，避免过度请求
3. **懒加载**：按需加载数据，避免一次性加载过多内容
4. **批量操作**：合并多个相关请求为批量操作，减少网络开销

```mermaid
flowchart LR
A[用户操作] --> B{需要立即响应?}
B --> |是| C[显示加载状态]
B --> |否| D[节流处理]
C --> E[发起API请求]
D --> E
E --> F{是否已缓存?}
F --> |是| G[使用缓存数据]
F --> |否| H[发起网络请求]
H --> I[更新缓存]
I --> J[更新UI]
G --> J
```

**图示来源**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)
- [api.ts](file://slb-frontend/src/services/api.ts)

**本节来源**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)
- [api.ts](file://slb-frontend/src/services/api.ts)