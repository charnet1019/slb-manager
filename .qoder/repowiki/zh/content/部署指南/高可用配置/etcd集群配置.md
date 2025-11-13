# etcd集群配置

<cite>
**本文档引用的文件**   
- [check_etcd_status.py](file://check_etcd_status.py)
- [debug_etcd_status.py](file://debug_etcd_status.py)
- [slb-controller/.env](file://slb-controller/.env)
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py)
- [slb-controller/app/main.py](file://slb-controller/app/main.py)
- [slb-controller/app/services/cluster_service.py](file://slb-controller/app/services/cluster_service.py)
- [slb-controller/app/services/slb_service.py](file://slb-controller/app/services/slb_service.py)
- [slb-controller/app/api/v1/clusters.py](file://slb-controller/app/api/v1/clusters.py)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py)
- [slb-agent/app/main.py](file://slb-agent/app/main.py)
</cite>

## 目录
1. [简介](#简介)
2. [etcd集群部署与高可用配置](#etcd集群部署与高可用配置)
3. [安全通信配置](#安全通信配置)
4. [数据目录规划与键值结构](#数据目录规划与键值结构)
5. [slb-controller中的多节点连接配置](#slb-controller中的多节点连接配置)
6. [集群健康检查与监控](#集群健康检查与监控)
7. [脑裂恢复流程](#脑裂恢复流程)
8. [性能调优建议](#性能调优建议)

## 简介
本指南详细说明了如何部署和配置etcd集群，以确保slb-manager系统的配置数据具备高可用性。文档涵盖了etcd节点间的通信安全配置、集群成员管理、数据目录规划和性能调优建议。同时，描述了在slb-controller中如何通过环境变量配置多节点连接以实现故障自动切换，并结合代码中的键值前缀设计说明数据组织结构如何支持分布式协调。

**Section sources**
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L1-L32)

## etcd集群部署与高可用配置
为确保slb-manager系统的高可用性，etcd集群应至少部署三个节点。每个节点需要配置唯一的名称和监听地址，并通过`--initial-cluster`参数指定集群成员。在启动时，使用`--initial-cluster-state new`初始化新集群，或使用`--initial-cluster-state existing`加入现有集群。通过合理配置`--election-timeout`和`--heartbeat-interval`参数，可以优化集群的故障检测和恢复速度。

**Section sources**
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L17-L32)

## 安全通信配置
etcd集群节点间的通信应启用TLS加密。通过`--cert-file`、`--key-file`配置服务器证书和私钥，使用`--peer-cert-file`、`--peer-key-file`配置节点间通信的证书。客户端连接需提供`--trusted-ca-file`以验证服务器身份。在slb-manager系统中，所有与etcd的交互都应使用安全连接，确保配置数据的机密性和完整性。

```mermaid
graph TB
subgraph "etcd集群"
Node1[etcd节点1]
Node2[etcd节点2]
Node3[etcd节点3]
end
subgraph "客户端"
Controller[slb-controller]
Agent[slb-agent]
end
Node1 --> |TLS加密通信| Node2
Node1 --> |TLS加密通信| Node3
Node2 --> |TLS加密通信| Node3
Controller --> |TLS连接| Node1
Agent --> |TLS连接| Node2
```

**Diagram sources **
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L17-L32)
- [slb-agent/app/services/config_watcher.py](file://slb-agent/app/services/config_watcher.py#L66-L84)

## 数据目录规划与键值结构
etcd的数据目录应规划在高性能存储设备上，并定期备份。在slb-manager系统中，数据组织采用分层结构，以`/keepalived`为根前缀。关键的键值前缀包括`NODES_PREFIX`用于节点管理，`CLUSTERS_PREFIX`用于集群管理。具体路径如`CLUSTER_CONFIG`存储SLB配置，`CLUSTER_NODES`管理集群节点，`CLUSTER_RS`跟踪真实服务器。这种结构化的数据组织支持高效的分布式协调和快速的数据检索。

```mermaid
erDiagram
KEEPALIVED {
string prefix PK
}
CLUSTERS {
string name PK
string environment
string description
}
NODES {
string ip PK
string hostname
string status
string cluster FK
boolean is_watch
}
CONFIG {
string version_id PK
json config_data
string cluster_id FK
}
REAL_SERVERS {
string ip PK
int port PK
int weight
boolean health_check_enabled
string cluster_id FK
}
KEEPALIVED ||--o{ CLUSTERS : "包含"
CLUSTERS ||--o{ NODES : "管理"
CLUSTERS ||--o{ CONFIG : "拥有"
CLUSTERS ||--o{ REAL_SERVERS : "包含"
```

**Diagram sources **
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L5-L15)
- [slb-controller/app/services/cluster_service.py](file://slb-controller/app/services/cluster_service.py#L5-L6)
- [slb-controller/app/services/slb_service.py](file://slb-controller/app/services/slb_service.py#L7-L8)

## slb-controller中的多节点连接配置
在slb-controller中，通过`ETCD_HOST`和`ETCD_PORT`环境变量配置etcd连接。系统使用`etcd3.client()`方法创建客户端实例，支持自动故障切换。当主节点不可用时，客户端会自动连接到其他可用节点，确保服务连续性。在`slb-controller/.env`文件中配置这些环境变量，使系统能够灵活适应不同的部署环境。

```mermaid
sequenceDiagram
participant Controller as "slb-controller"
participant Etcd1 as "etcd节点1"
participant Etcd2 as "etcd节点2"
participant Etcd3 as "etcd节点3"
Controller->>Etcd1 : 连接请求
alt 主节点正常
Etcd1-->>Controller : 成功响应
else 主节点故障
Etcd1->>Etcd2 : 转发请求
Etcd2-->>Etcd1 : 响应数据
Etcd1-->>Controller : 转发响应
end
Note over Controller,Etcd3 : 自动故障切换机制确保高可用性
```

**Diagram sources **
- [slb-controller/.env](file://slb-controller/.env#L1-L9)
- [slb-controller/app/main.py](file://slb-controller/app/main.py#L1-L31)
- [slb-controller/app/api/v1/clusters.py](file://slb-controller/app/api/v1/clusters.py#L19-L21)

## 集群健康检查与监控
定期执行`etcdctl endpoint health`命令检查集群健康状态。在slb-manager系统中，提供了`check_etcd_status.py`脚本用于检查节点状态。监控指标应包括`etcd_server_has_leader`（是否有leader）、`etcd_server_is_leader`（是否为leader）、`etcd_server_leader_changes_seen_total`（leader变更次数）等。通过Prometheus等监控系统采集这些指标，可以及时发现并处理潜在问题。

**Section sources**
- [check_etcd_status.py](file://check_etcd_status.py#L1-L57)
- [debug_etcd_status.py](file://debug_etcd_status.py#L1-L48)

## 脑裂恢复流程
当发生脑裂情况时，首先应隔离网络异常的节点。然后检查各分区的leader状态，保留拥有大多数节点的分区。对于少数派分区，应停止etcd服务并清空数据目录。使用`etcdctl member remove`命令从集群中移除故障节点，然后通过`etcdctl member add`重新加入。最后，验证集群状态，确保所有节点同步并恢复正常服务。

**Section sources**
- [slb-controller/app/services/cluster_service.py](file://slb-controller/app/services/cluster_service.py#L123-L137)
- [slb-controller/app/api/v1/clusters.py](file://slb-controller/app/api/v1/clusters.py#L79-L96)

## 性能调优建议
为优化etcd集群性能，建议将数据目录放在SSD存储上。调整`--max-request-bytes`参数以适应大配置文件，通常设置为10MB。合理设置`--quota-backend-bytes`（推荐8GB）防止数据库过大影响性能。通过`--snapshot-count`参数控制快照频率，平衡性能和恢复速度。监控`etcd_debugging_mvcc_db_compaction_pause_duration_milliseconds`等指标，及时发现性能瓶颈。

**Section sources**
- [slb-controller/app/core/config.py](file://slb-controller/app/core/config.py#L29-L31)
- [slb-controller/app/services/slb_service.py](file://slb-controller/app/services/slb_service.py#L9-L10)