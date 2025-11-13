import os

# etcd存储结构
ETCD_PREFIX = "/keepalived"

# 节点相关路径
NODES_PREFIX = f"{ETCD_PREFIX}/nodes"

# 集群相关路径
CLUSTERS_PREFIX = f"{ETCD_PREFIX}/clusters"
CLUSTER_CONFIG = f"{CLUSTERS_PREFIX}/{{cluster_name}}/config"
CLUSTER_NODES = f"{CLUSTERS_PREFIX}/{{cluster_name}}/nodes"
CLUSTER_RS = f"{CLUSTERS_PREFIX}/{{cluster_name}}/rs"
CLUSTER_VERSIONS = f"{CLUSTERS_PREFIX}/{{cluster_name}}/versions"

class Settings:
    # etcd配置
    ETCD_HOST: str = os.getenv("ETCD_HOST", "172.22.239.202")
    ETCD_PORT: int = int(os.getenv("ETCD_PORT", 2379))
    
    # Agent配置
    # 删除 AGENT_NODE_NAME，因为我们现在使用IP地址作为节点标识
    
    # Keepalived配置
    KEEPALIVED_CONFIG_PATH: str = os.getenv("KEEPALIVED_CONFIG_PATH", "/etc/keepalived/keepalived.conf")
    KEEPALIVED_SERVICE_NAME: str = os.getenv("KEEPALIVED_SERVICE_NAME", "keepalived")
    
    # 状态上报配置
    STATUS_REPORTING_INTERVAL: int = int(os.getenv("STATUS_REPORTING_INTERVAL", 10))

settings = Settings()
