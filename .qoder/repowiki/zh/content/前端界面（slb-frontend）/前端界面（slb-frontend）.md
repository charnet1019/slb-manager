# 前端界面（slb-frontend）

<cite>
**本文档中引用的文件**  
- [router/index.ts](file://slb-frontend/src/router/index.ts)
- [App.vue](file://slb-frontend/src/App.vue)
- [HomeView.vue](file://slb-frontend/src/views/HomeView.vue)
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue)
- [NodeMonitor.vue](file://slb-frontend/src/components/NodeMonitor.vue)
- [counter.ts](file://slb-frontend/src/stores/counter.ts)
- [api.ts](file://slb-frontend/src/services/api.ts)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)

## 简介
`slb-frontend` 是一个基于 Vue 3、Vite 和 Element Plus 构建的现代化 Web 用户界面，用于可视化和管理 SLB（Server Load Balancer）系统。该前端通过 RESTful API 与 `slb-controller` 服务进行通信，实现集群、节点和真实服务器的配置、监控和状态展示。界面支持响应式设计，提供直观的导航结构和实时数据更新功能。

## 项目结构
`slb-frontend` 的项目结构遵循标准的 Vue 3 + Vite 架构，主要目录包括：
- `src/assets/`：静态资源文件，如 CSS 样式表
- `src/components/`：可复用的 UI 组件
- `src/views/`：页面级视图组件
- `src/router/`：路由配置
- `src/stores/`：Pinia 状态管理模块
- `src/services/`：API 客户端和服务封装
- `src/App.vue`：根组件
- `src/main.ts`：应用入口

```mermaid
graph TB
subgraph "源码目录"
A[src]
A --> B[assets]
A --> C[components]
A --> D[views]
A --> E[router]
A --> F[stores]
A --> G[services]
A --> H[App.vue]
A --> I[main.ts]
end
```

**Diagram sources**
- [main.ts](file://slb-frontend/src/main.ts)
- [App.vue](file://slb-frontend/src/App.vue)

**Section sources**
- [main.ts](file://slb-frontend/src/main.ts)
- [App.vue](file://slb-frontend/src/App.vue)

## 核心组件
本项目的核心组件包括路由管理、状态管理、API 服务封装以及关键视图和监控组件。这些组件共同构建了一个响应式、模块化且易于维护的前端系统。

**Section sources**
- [router/index.ts](file://slb-frontend/src/router/index.ts)
- [stores/counter.ts](file://slb-frontend/src/stores/counter.ts)
- [services/api.ts](file://slb-frontend/src/services/api.ts)

## 架构概览
整个前端应用采用模块化架构，基于 Vue 3 的组合式 API 和 Pinia 状态管理。应用通过 `main.ts` 初始化，挂载 `App.vue` 作为根组件，并通过 Vue Router 实现页面导航。所有 API 请求通过 `api.ts` 封装的客户端发送至 `slb-controller`。

```mermaid
graph TD
A[main.ts] --> B[App.vue]
B --> C[Vue Router]
C --> D[HomeView]
C --> E[ClusterManagement]
C --> F[NodeMonitorView]
B --> G[Element Plus UI]
D --> H[TheWelcome]
F --> I[NodeMonitor]
I --> J[nodeAPI.getNodeStatus]
J --> K[slb-controller API]
```

**Diagram sources**
- [main.ts](file://slb-frontend/src/main.ts)
- [App.vue](file://slb-frontend/src/App.vue)
- [router/index.ts](file://slb-frontend/src/router/index.ts)
- [services/api.ts](file://slb-frontend/src/services/api.ts)

## 详细组件分析

### 路由配置分析
路由配置文件 `router/index.ts` 定义了应用的导航结构，使用 Vue Router 的 `createWebHistory` 模式实现基于 HTML5 History API 的路由。

```mermaid
classDiagram
class Router {
+history : WebHistory
+routes : RouteRecord[]
}
class RouteRecord {
+path : string
+name : string
+component : Component
}
Router --> RouteRecord : "包含"
```

**Diagram sources**
- [router/index.ts](file://slb-frontend/src/router/index.ts#L6-L24)

**Section sources**
- [router/index.ts](file://slb-frontend/src/router/index.ts#L1-L27)

### App.vue 根组件分析
`App.vue` 是应用的根组件，负责渲染顶部导航菜单和动态视图区域。它使用 Element Plus 的 `el-menu` 组件实现水平导航栏，并通过 `RouterView` 显示当前路由对应的视图。

```mermaid
flowchart TD
Start([App.vue 渲染]) --> Menu["渲染 el-menu 导航"]
Menu --> MenuItem1["菜单项: 节点管理 (/)"]
Menu --> MenuItem2["菜单项: 集群管理 (/clusters)"]
Menu --> MenuItem3["菜单项: 实时监控 (/monitor)"]
Menu --> RouterView["渲染 RouterView"]
RouterView --> ActiveView["显示当前路由视图"]
```

**Diagram sources**
- [App.vue](file://slb-frontend/src/App.vue#L8-L11)

**Section sources**
- [App.vue](file://slb-frontend/src/App.vue#L1-L31)

### 视图组件分析
视图组件包括 `HomeView.vue`、`NodeMonitorView.vue` 等，分别对应不同的页面。

#### HomeView 分析
`HomeView.vue` 是首页视图，主要展示欢迎界面，通过导入 `TheWelcome` 组件实现内容展示。

**Section sources**
- [HomeView.vue](file://slb-frontend/src/views/HomeView.vue#L1-L10)

#### NodeMonitorView 分析
`NodeMonitorView.vue` 是节点监控视图，提供节点选择器和监控内容区域。用户可选择节点并实时查看其状态。

```mermaid
sequenceDiagram
participant User as "用户"
participant View as "NodeMonitorView"
participant API as "nodeAPI"
User->>View : 选择节点
View->>API : getAllNodes()
API-->>View : 返回节点列表
View->>View : 更新 currentNodeInfo
View->>View : 渲染 NodeMonitor 组件
User->>View : 点击刷新
View->>API : getNodeStatus()
API-->>View : 返回节点状态
View->>View : 更新监控数据
```

**Diagram sources**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue#L51-L137)

**Section sources**
- [NodeMonitorView.vue](file://slb-frontend/src/views/NodeMonitorView.vue#L1-L175)

### NodeMonitor 组件分析
`NodeMonitor.vue` 是核心监控组件，负责可视化展示节点的实时状态，包括连接数、流量、网络吞吐量和 Keepalived 状态。

```mermaid
flowchart TD
A[NodeMonitor.vue] --> B[props: nodeInfo]
A --> C[定时刷新: 每5秒]
A --> D[获取节点状态]
D --> E[实时连接数和流量]
D --> F[网络吞吐量]
D --> G[Keepalived状态]
E --> H[el-table 展示]
F --> H
G --> I[el-descriptions 展示]
H --> J[UI渲染]
I --> J
```

**Diagram sources**
- [NodeMonitor.vue](file://slb-frontend/src/components/NodeMonitor.vue#L136-L214)

**Section sources**
- [NodeMonitor.vue](file://slb-frontend/src/components/NodeMonitor.vue#L1-L257)

### Pinia 状态管理分析
`counter.ts` 文件展示了 Pinia 状态管理的基本用法，定义了一个名为 `useCounterStore` 的 store，包含计数、双倍计数和递增方法。

```mermaid
classDiagram
class useCounterStore {
+count : Ref<number>
+doubleCount : ComputedRef<number>
+increment() : void
}
```

**Diagram sources**
- [counter.ts](file://slb-frontend/src/stores/counter.ts#L4-L12)

**Section sources**
- [counter.ts](file://slb-frontend/src/stores/counter.ts#L1-L13)

### API 服务分析
`api.ts` 文件封装了与 `slb-controller` 通信的所有 API 客户端，使用 Axios 创建具有基础 URL 和超时设置的实例，并按功能模块导出多个 API 对象。

```mermaid
classDiagram
class apiClient {
+baseURL : string
+timeout : number
}
class clusterAPI {
+getClusters() : Promise
+createCluster() : Promise
+getCluster() : Promise
+updateCluster() : Promise
+deleteCluster() : Promise
}
class nodeAPI {
+getAllNodes() : Promise
+assignNodeToCluster() : Promise
+getNodeStatus() : Promise
}
class realServerAPI {
+getRealServers() : Promise
+addRealServer() : Promise
}
class slbAPI {
+createSLBConfig() : Promise
+getSLBConfig() : Promise
+applySLBConfig() : Promise
}
apiClient <|-- clusterAPI
apiClient <|-- nodeAPI
apiClient <|-- realServerAPI
apiClient <|-- slbAPI
```

**Diagram sources**
- [api.ts](file://slb-frontend/src/services/api.ts#L5-L113)

**Section sources**
- [api.ts](file://slb-frontend/src/services/api.ts#L1-L114)

## 依赖分析
前端项目依赖于多个核心库和后端服务，其依赖关系如下：

```mermaid
graph TD
A[slb-frontend] --> B[Vue 3]
A --> C[Vite]
A --> D[Element Plus]
A --> E[Pinia]
A --> F[Axios]
A --> G[slb-controller]
G --> H[RESTful API]
F --> G
```

**Diagram sources**
- [package.json](file://slb-frontend/package.json)
- [api.ts](file://slb-frontend/src/services/api.ts#L1-L114)

**Section sources**
- [package.json](file://slb-frontend/package.json)
- [api.ts](file://slb-frontend/src/services/api.ts#L1-L114)

## 性能考虑
- 使用定时器每 5 秒自动刷新节点状态，平衡实时性与服务器负载
- 所有 API 请求均设置 10 秒超时，防止请求挂起
- 采用懒加载方式按需加载视图组件，优化初始加载性能
- 使用 Element Plus 的按需导入，减少打包体积

## 故障排除指南
- **页面无法加载**：检查 `slb-controller` 是否运行，API 基础 URL 是否正确
- **数据不更新**：确认节点是否已分配到集群，检查网络连接
- **监控无数据**：确保 `slb-agent` 正在目标节点上运行并上报状态
- **API 超时**：检查防火墙设置，确认端口 8000 可访问

**Section sources**
- [api.ts](file://slb-frontend/src/services/api.ts#L5-L8)
- [NodeMonitor.vue](file://slb-frontend/src/components/NodeMonitor.vue#L210-L213)

## 结论
`slb-frontend` 是一个功能完整、架构清晰的现代化 Web 界面，通过 Vue 3 和相关生态技术实现了对 SLB 系统的全面可视化管理。其模块化设计、清晰的组件划分和规范的 API 封装使得系统易于维护和扩展。未来可进一步优化性能监控粒度和增加告警功能。