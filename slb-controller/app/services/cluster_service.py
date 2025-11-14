import json
import logging
from typing import List, Dict, Optional
import etcd3
from app.core.config import ETCD_PREFIX, NODES_PREFIX, CLUSTERS_PREFIX, CLUSTER_NODES, CLUSTER_RS, CLUSTER_CONFIG, CLUSTER_VERSIONS
from app.schemas.slb import GlobalConfig, VRRPConfig, RealServer, HealthCheck, SLBConfig, NodeInfo, ClusterInfo

# 配置日志
logger = logging.getLogger(__name__)

class ClusterService:
    def __init__(self, etcd_client: etcd3.Etcd3Client):
        self.etcd = etcd_client

    def list_clusters(self) -> List[str]:
        """
        列出所有集群
        """
        clusters = []
        logger.info(f"Listing clusters under prefix: {CLUSTERS_PREFIX}")
        for value, metadata in self.etcd.get_prefix(CLUSTERS_PREFIX):
            # 从key中提取集群名称
            key = metadata.key.decode()
            logger.info(f"Found key: {key}")
            # 键的格式为 /keepalived/clusters/{cluster_name}
            if key.startswith(CLUSTERS_PREFIX) and key.count('/') == 3:
                # 确保这是集群根节点，而不是集群内的子节点
                cluster_name = key.split('/')[3]
                logger.info(f"Extracted cluster name: {cluster_name}")
                if cluster_name and cluster_name not in clusters:
                    clusters.append(cluster_name)
        logger.info(f"Found clusters: {clusters}")
        return clusters

    def get_cluster(self, name: str) -> Dict:
        """
        获取集群详细信息
        """
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{name}"
        result = self.etcd.get(cluster_key)
        if not result or result[0] is None:
            raise ValueError("Cluster not found")
        
        # 解析集群信息
        try:
            cluster_data = json.loads(result[0].decode())
        except (json.JSONDecodeError, AttributeError):
            # 如果解析失败，返回默认数据
            cluster_data = {
                "name": name,
                "environment": "",
                "description": ""
            }
        
        # 获取集群相关信息
        cluster_info = {
            "name": cluster_data.get("name", name),
            "environment": cluster_data.get("environment", ""),
            "description": cluster_data.get("description", ""),
            "nodes": [],
            "real_servers": []
        }
        
        # 获取节点信息
        cluster_info["nodes"] = self.get_nodes(name)
        
        # 获取真实服务器信息
        cluster_info["real_servers"] = self.get_rs(name)
        
        return cluster_info

    def create_cluster(self, cluster_info: ClusterInfo) -> Dict:
        """
        创建新集群
        """
        name = cluster_info.name
        # 检查集群是否已存在
        cluster_key = f"{CLUSTERS_PREFIX}/{name}"
        result = self.etcd.get(cluster_key)
        if result is not None and result[0] is not None:
            raise ValueError("Cluster already exists")
        
        # 创建集群根节点
        cluster_data = {
            "name": name,
            "environment": cluster_info.environment or "",
            "description": cluster_info.description or ""
        }
        self.etcd.put(cluster_key, json.dumps(cluster_data))
        
        # 创建默认的SLB配置
        try:
            from app.services.slb_service import SLBService
            slb_service = SLBService(self.etcd)
            slb_service.create_default_slb_config(name)
            logger.info(f"Created default SLB config for cluster {name}")
        except Exception as e:
            logger.warning(f"Failed to create default SLB config for cluster {name}: {str(e)}")
        
        return {"name": name, "status": "created"}

    def update_cluster(self, name: str, cluster_info: ClusterInfo) -> Dict:
        """
        更新集群信息
        """
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{name}"
        result = self.etcd.get(cluster_key)
        if not result or result[0] is None:
            raise ValueError("Cluster not found")
        
        # 更新集群信息
        cluster_data = {
            "name": name,
            "environment": cluster_info.environment or "",
            "description": cluster_info.description or ""
        }
        self.etcd.put(cluster_key, json.dumps(cluster_data))
        
        return {"name": name, "status": "updated"}

    def delete_cluster(self, name: str) -> Dict:
        """
        删除集群及其所有相关数据
        """
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{name}"
        result = self.etcd.get(cluster_key)
        if not result or result[0] is None:
            raise ValueError("Cluster not found")
        
        # 删除集群相关的所有数据
        cluster_prefix = f"{CLUSTERS_PREFIX}/{name}"
        self.etcd.delete_prefix(cluster_prefix)
        
        return {"name": name, "status": "deleted"}

    def get_nodes(self, cluster_name: str) -> List[NodeInfo]:
        """
        获取集群下的所有节点
        """
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{cluster_name}"
        result = self.etcd.get(cluster_key)
        if not result or result[0] is None:
            # 集群不存在，返回空列表
            return []
        
        nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
        nodes = []
        
        for value, metadata in self.etcd.get_prefix(nodes_key):
            # 从key中提取节点名称
            key = metadata.key.decode()
            # 确保我们只处理节点本身，而不是节点下的子键（如status）
            if key.count('/') >= 5 and not key.endswith('/status'):  # /keepalived/clusters/{cluster_name}/nodes/{node_name}
                node_name = key.split('/')[5]
                
                # 解析节点信息
                node_data = json.loads(value.decode())
                
                # 获取节点的详细状态信息
                node_status = self.get_node_status(cluster_name, node_name)
                
                # 确定isLeader状态 - 基于节点是否拥有VIP
                is_leader = ""
                if node_status and isinstance(node_status, dict) and "has_vip" in node_status:
                    # 根据节点是否有VIP来判断是否为leader
                    if node_status["has_vip"]:
                        is_leader = "leader"
                    else:
                        is_leader = "standby"
                elif node_status and isinstance(node_status, dict) and "keepalived_running" in node_status:
                    # 如果没有has_vip字段但有keepalived_running字段，尝试根据VRRP状态判断
                    vrrp_status = node_status.get("vrrp_status", {})
                    if vrrp_status:
                        # 如果有VRRP实例且状态为MASTER，则认为是leader
                        for instance_status in vrrp_status.values():
                            if instance_status.upper() == "MASTER":
                                is_leader = "leader"
                                break
                        if not is_leader:
                            is_leader = "standby"
                
                # 正确处理address字段，确保它是IPv4Address类型
                address_str = node_data.get('address')
                try:
                    node_info = NodeInfo(
                        name=node_name,
                        address=address_str,  # Pydantic会自动将字符串转换为IPv4Address
                        role=node_data.get('role', 'backup'),
                        isLeader=is_leader  # 添加isLeader字段
                    )
                    nodes.append(node_info)
                except Exception as e:
                    logger.error(f"Failed to create NodeInfo for {node_name}: {str(e)}")
                    # 如果转换失败，跳过这个节点
                    continue
            
        return nodes

    def get_node(self, cluster_name: str, node_name: str) -> Optional[NodeInfo]:
        """
        获取集群下特定节点的详细信息
        """
        node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}"
        node_data = self.etcd.get(node_key)[0]
        
        if node_data:
            node_info = json.loads(node_data.decode())
            # 获取节点的详细状态信息
            node_status = self.get_node_status(cluster_name, node_name)
            
            # 确定isLeader状态 - 基于节点是否拥有VIP
            is_leader = ""
            if node_status and isinstance(node_status, dict) and "has_vip" in node_status:
                # 根据节点是否有VIP来判断是否为leader
                if node_status["has_vip"]:
                    is_leader = "leader"
                    logger.info(f"Node {node_name} is leader (has_vip=True)")
                else:
                    is_leader = "standby"
                    logger.info(f"Node {node_name} is standby (has_vip=False)")
                # 记录详细的VIP状态信息
                logger.info(f"Node {node_name} VIP status details: {node_status}")
            elif node_status and isinstance(node_status, dict) and "keepalived_running" in node_status:
                # 如果没有has_vip字段但有keepalived_running字段，尝试根据VRRP状态判断
                vrrp_status = node_status.get("vrrp_status", {})
                if vrrp_status:
                    # 如果有VRRP实例且状态为MASTER，则认为是leader
                    for instance_status in vrrp_status.values():
                        if instance_status.upper() == "MASTER":
                            is_leader = "leader"
                            break
                    if not is_leader:
                        is_leader = "standby"
            
            # 正确处理address字段，确保它是IPv4Address类型
            address_str = node_info.get('address')
            try:
                return NodeInfo(
                    name=node_name,
                    address=address_str,  # Pydantic会自动将字符串转换为IPv4Address
                    role=node_info.get('role', 'backup'),
                    isLeader=is_leader
                )
            except Exception as e:
                logger.error(f"Failed to create NodeInfo for {node_name}: {str(e)}")
                return None
        return None

    def get_node_status(self, cluster_name: str, node_name: str) -> Optional[Dict]:
        """
        获取集群下特定节点的状态信息
        
        Args:
            cluster_name: 集群名称
            node_name: 节点名称
            
        Returns:
            节点状态信息字典，如果不存在则返回None
        """
        status_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}/status"
        status_data = self.etcd.get(status_key)[0]
        
        if status_data:
            try:
                return json.loads(status_data.decode())
            except json.JSONDecodeError:
                # 如果解析失败，返回原始数据
                return {"raw_data": status_data.decode()}
        return None

    def get_rs(self, cluster_name: str) -> List[RealServer]:
        """
        获取集群下的所有真实服务器
        """
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{cluster_name}"
        result = self.etcd.get(cluster_key)
        if not result or result[0] is None:
            # 集群不存在，返回空列表
            return []
        
        rs_key = CLUSTER_RS.format(cluster_name=cluster_name)
        real_servers = []
        
        for value, metadata in self.etcd.get_prefix(rs_key):
            rs_data = json.loads(value.decode())
            real_server = RealServer(**rs_data)
            real_servers.append(real_server)
            
        return real_servers

    def get_real_server(self, cluster_name: str, rs_ip: str, rs_port: int) -> Optional[RealServer]:
        """
        获取集群下特定真实服务器的详细信息
        """
        rs_key = f"{CLUSTER_RS.format(cluster_name=cluster_name)}/{rs_ip}:{rs_port}"
        rs_data = self.etcd.get(rs_key)[0]
        
        if rs_data:
            rs_info = json.loads(rs_data.decode())
            return RealServer(**rs_info)
        return None

    def list_all_nodes(self) -> List[Dict]:
        """
        列出所有节点（无论是否分配到集群）
        """
        nodes = []
        nodes_prefix = NODES_PREFIX
        for value, metadata in self.etcd.get_prefix(nodes_prefix):
            # 从key中提取节点IP地址
            key = metadata.key.decode()
            # 确保我们只处理节点本身，而不是节点下的子键（如status）
            if key.count('/') >= 3 and not key.endswith('/status'):  # /keepalived/nodes/{node_ip}
                node_ip = key.split('/')[3]
                
                # 解析节点信息
                node_data = json.loads(value.decode())
                
                # 获取节点的角色信息 - 如果节点已分配到集群，从集群节点数据中获取角色
                role = node_data.get('role', '')  # 默认从全局节点数据获取
                cluster_name = node_data.get('cluster', '')
                if cluster_name:
                    # 从集群节点数据中获取角色信息
                    cluster_node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_ip}"
                    cluster_node_data = self.etcd.get(cluster_node_key)[0]
                    if cluster_node_data:
                        try:
                            cluster_node_info = json.loads(cluster_node_data.decode())
                            role = cluster_node_info.get('role', role)  # 如果集群节点数据中有角色信息，则使用它
                        except Exception as e:
                            logger.error(f"Failed to parse cluster node data for {node_ip}: {str(e)}")
                
                # 获取节点的详细状态信息
                # 注意：这里需要传入正确的集群名称来获取节点状态
                node_status = None
                if cluster_name:
                    node_status = self.get_node_status(cluster_name, node_ip)
                
                # 确定isLeader状态 - 基于节点是否拥有VIP
                is_leader = ""
                if node_status and isinstance(node_status, dict) and "has_vip" in node_status:
                    # 根据节点是否有VIP来判断是否为leader
                    if node_status["has_vip"]:
                        is_leader = "leader"
                    else:
                        is_leader = "standby"
                elif node_status and isinstance(node_status, dict) and "keepalived_running" in node_status:
                    # 如果没有has_vip字段但有keepalived_running字段，尝试根据VRRP状态判断
                    vrrp_status = node_status.get("vrrp_status", {})
                    if vrrp_status:
                        # 如果有VRRP实例且状态为MASTER，则认为是leader
                        for instance_status in vrrp_status.values():
                            if instance_status.upper() == "MASTER":
                                is_leader = "leader"
                                break
                        if not is_leader:
                            is_leader = "standby"
                
                node_info = {
                    "name": node_ip,  # 使用IP地址作为节点名
                    "hostname": node_data.get('hostname'),
                    "ip": node_data.get('ip'),
                    "status": node_data.get('status', 'unassigned'),
                    "cluster": cluster_name,
                    "role": role,  # 使用正确的角色信息
                    "isLeader": is_leader,  # 添加isLeader字段
                    "agent_running": node_data.get('agent_running', False),  # 添加agent_running字段
                    "last_heartbeat": node_data.get('last_heartbeat')  # 添加last_heartbeat字段
                }
                nodes.append(node_info)
                
        return nodes

    def assign_node_to_cluster(self, cluster_name: str, node_name: str, role: str = "backup") -> Dict:
        """
        将节点分配到指定集群
        
        Args:
            cluster_name: 集群名称
            node_name: 节点名称
            role: 节点角色 ("master" 或 "backup")
        """
        logger.info(f"Attempting to assign node {node_name} to cluster {cluster_name} with role {role}")
        
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{cluster_name}"
        logger.info(f"Checking if cluster exists at key: {cluster_key}")
        
        # 直接检查集群键是否存在（不需要有值）
        cluster_result = self.etcd.get(cluster_key)
        logger.info(f"Cluster result: {cluster_result}")
        # 我们只关心键是否存在，不关心值
        cluster_exists = cluster_result is not None and cluster_result[0] is not None
        logger.info(f"Cluster exists check for {cluster_key}: {cluster_exists}")
        if not cluster_exists:
            # 列出所有集群以进行调试
            all_clusters = self.list_clusters()
            logger.info(f"All clusters: {all_clusters}")
            error_msg = f"Cluster {cluster_name} not found"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        # 检查节点是否存在
        node_key = f"{NODES_PREFIX}/{node_name}"
        node_result = self.etcd.get(node_key)
        node_data = node_result[0] if node_result else None
        logger.info(f"Node exists check for {node_key}: {bool(node_data)}")
        if not node_data:
            error_msg = f"Node {node_name} not found"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        # 更新节点信息，标记归属集群
        try:
            node_info = json.loads(node_data.decode())
            logger.info(f"Node info: {node_info}")
        except json.JSONDecodeError as e:
            error_msg = f"Invalid node data for {node_name}: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)
            
        node_info["cluster"] = cluster_name
        node_info["status"] = "assigned"
        node_info["is_watch"] = True  # 开始监听
        self.etcd.put(node_key, json.dumps(node_info))
        logger.info(f"Updated node info in etcd: {node_key}")
        
        # 在集群中创建节点条目
        cluster_node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}"
        cluster_node_data = {
            "address": node_info.get("ip"),
            "role": role
        }
        self.etcd.put(cluster_node_key, json.dumps(cluster_node_data))
        logger.info(f"Created cluster node entry in etcd: {cluster_node_key}")
        
        message = f"Node {node_name} assigned to cluster {cluster_name}"
        logger.info(message)
        return {"message": message}
        
        message = f"Node {node_name} assigned to cluster {cluster_name}"
        logger.info(message)
        return {"message": message}
        
        message = f"Node {node_name} assigned to cluster {cluster_name}"
        logger.info(message)
        return {"message": message}
