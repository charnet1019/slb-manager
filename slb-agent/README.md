# SLB Agent

SLB Agent是SLB Manager系统的数据平面组件，负责监听etcd中的配置变更，并将配置同步到宿主机的keepalived配置文件中，然后重新加载keepalived服务。

## 功能特性

- 监听etcd中的keepalived配置变更
- 将配置写入本地keepalived配置文件
- 验证配置有效性
- 重新加载或重启keepalived服务
- 上报keepalived状态信息到etcd
- 异常处理和日志记录

## 系统架构

```
etcd <- (Watch) -> SLB Agent -> keepalived.conf -> keepalived service
                   |
                   -> (Status Reporting) -> etcd
```

## 配置

Agent通过环境变量进行配置：

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| ETCD_HOST | localhost | etcd服务器地址 |
| ETCD_PORT | 2379 | etcd服务器端口 |
| AGENT_CLUSTER_NAME | default | 集群名称 |
| AGENT_NODE_NAME | node1 | 节点名称 |
| KEEPALIVED_CONFIG_PATH | /etc/keepalived/keepalived.conf | keepalived配置文件路径 |
| KEEPALIVED_SERVICE_NAME | keepalived | keepalived服务名称 |
| STATUS_REPORTING_INTERVAL | 10 | 状态上报间隔（秒） |

## 运行方式

```bash
# 设置环境变量
export ETCD_HOST=localhost
export ETCD_PORT=2379
export AGENT_CLUSTER_NAME=mycluster
export AGENT_NODE_NAME=node1

# 运行Agent
python3 app/main.py
```

## 工作原理

1. Agent启动后连接到etcd服务器
2. 监听特定路径的配置变更：`/cluster/{cluster_name}/config/keepalived/{node_name}`
3. 当配置发生变化时：
   - 将新配置写入本地keepalived配置文件
   - 验证配置语法有效性
   - 如果服务正在运行则重载服务，否则启动服务
4. 定期收集并上报状态信息到：`/cluster/{cluster_name}/nodes/{node_name}/status`
5. 持续监听配置变更

## 状态上报

Agent会定期将以下信息上报到etcd：

1. keepalived服务运行状态
2. VRRP实例状态（MASTER/BACKUP等）
3. 真实服务器健康状态
4. 配置中的VRRP实例信息
5. 配置中的真实服务器信息

状态信息存储在：`/cluster/{cluster_name}/nodes/{node_name}/status`

## 依赖

- Python 3.7+
- etcd3 Python库
- keepalived服务

## 测试

运行单元测试：

```bash
python3 -m unittest tests/test_config_watcher.py
python3 -m unittest tests/test_keepalived_manager.py
```