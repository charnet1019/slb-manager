import os
from typing import Optional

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
    
    # API配置
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "SLB Manager"
    
    # 其他配置
    KEEPALIVED_CONFIG_PATH: str = os.getenv("KEEPALIVED_CONFIG_PATH", "/etc/keepalived/keepalived.conf")
    
    # SLB配置版本保留数量，默认为10
    SLB_CONFIG_VERSIONS_LIMIT: int = int(os.getenv("SLB_CONFIG_VERSIONS_LIMIT", 10))

settings = Settings()