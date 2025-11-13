import json
from datetime import datetime
from typing import List, Dict, Optional
import etcd3
from ipaddress import IPv4Address
import logging
from app.core.config import ETCD_PREFIX, CLUSTERS_PREFIX, CLUSTER_NODES, CLUSTER_RS, CLUSTER_CONFIG, CLUSTER_VERSIONS, settings

# 获取SLB配置版本保留数量限制
SLB_CONFIG_VERSIONS_LIMIT = settings.SLB_CONFIG_VERSIONS_LIMIT
from app.schemas.slb import GlobalConfig, VRRPConfig, RealServer, HealthCheck, SLBConfig, NodeInfo, VirtualServer
from app.utils.keepalived_generator import generate_keepalived_config

# 配置日志
logger = logging.getLogger(__name__)

class SLBService:
    def __init__(self, etcd_client: etcd3.Etcd3Client):
        self.etcd = etcd_client

    def _save_version(self, cluster_name: str, config: SLBConfig):
        """
        保存配置版本，最多保留SLB_CONFIG_VERSIONS_LIMIT个版本
        """
        versions_key = CLUSTER_VERSIONS.format(cluster_name=cluster_name)
        
        # 获取现有版本列表
        version_list_data = self.etcd.get(versions_key)[0]
        version_list = []
        if version_list_data:
            version_list = json.loads(version_list_data.decode())
        
        # 如果版本数量已达上限，删除最旧的版本直到满足限制
        while len(version_list) >= SLB_CONFIG_VERSIONS_LIMIT:
            oldest_version = version_list.pop(0)
            oldest_version_key = f"{versions_key}/{oldest_version}"
            self.etcd.delete(oldest_version_key)
            logger.info(f"Deleted oldest version {oldest_version} for cluster {cluster_name}")
        
        # 生成新的版本ID
        version_id = str(datetime.now().timestamp())
        version_list.append(version_id)
        
        # 保存配置版本
        version_config_key = f"{versions_key}/{version_id}"
        # 使用model_dump()替代dict()，并处理IPv4Address序列化
        config_dict = config.model_dump()
        self._serialize_ip_addresses(config_dict)
        self.etcd.put(version_config_key, json.dumps(config_dict))
        
        # 更新版本列表
        self.etcd.put(versions_key, json.dumps(version_list))

    def _cleanup_excess_versions(self, cluster_name: str):
        """
        清理超出限制的历史版本
        """
        versions_key = CLUSTER_VERSIONS.format(cluster_name=cluster_name)
        
        # 获取现有版本列表
        version_list_data = self.etcd.get(versions_key)[0]
        if not version_list_data:
            return
            
        version_list = json.loads(version_list_data.decode())
        
        # 删除超出限制的最旧版本
        deleted_count = 0
        while len(version_list) > SLB_CONFIG_VERSIONS_LIMIT:
            oldest_version = version_list.pop(0)
            oldest_version_key = f"{versions_key}/{oldest_version}"
            self.etcd.delete(oldest_version_key)
            deleted_count += 1
            logger.info(f"Deleted excess version {oldest_version} for cluster {cluster_name}")
        
        # 如果有删除，更新版本列表
        if deleted_count > 0:
            self.etcd.put(versions_key, json.dumps(version_list))
            logger.info(f"Cleaned up {deleted_count} excess versions for cluster {cluster_name}")
    
    def delete_version(self, cluster_name: str, version_id: str):
        """
        删除指定的配置版本
        """
        versions_key = CLUSTER_VERSIONS.format(cluster_name=cluster_name)
        version_key = f"{versions_key}/{version_id}"
        
        # 检查版本是否存在
        if not self.etcd.get(version_key)[0]:
            raise ValueError("Version not found")
        
        # 删除版本配置
        self.etcd.delete(version_key)
        
        # 更新版本列表
        version_list_data = self.etcd.get(versions_key)[0]
        if version_list_data:
            version_list = json.loads(version_list_data.decode())
            if version_id in version_list:
                version_list.remove(version_id)
                self.etcd.put(versions_key, json.dumps(version_list))

    def create_default_slb_config(self, cluster_name: str):
        """
        为集群创建默认的SLB配置
        """
        # 创建默认的SLB配置
        default_config = SLBConfig(
            global_=GlobalConfig(router_id=f"LVS_{cluster_name}"),
            vrrp=VRRPConfig(
                state="MASTER",
                interface="enp1s0",
                virtual_router_id=51,
                priority=120,
                advert_int=1,
                authentication="PASS",
                password="888888",
                virtual_ipaddress=["192.168.1.100/24"],
                unicast_src_ip="",  # 默认为空，由controller自动填充
                unicast_peer=[]  # 默认为空列表
            ),
            virtual_server=VirtualServer(
                port=80,
                delay_loop=6,
                lb_algo="rr",
                lb_kind="DR",
                protocol="TCP",
                persistence_timeout=360,
                alpha=True,  # 默认启用alpha
                quorum=1,  # 默认值为1
                hysteresis=0  # 默认值为0
            ),
            rs=[],
            health_check=HealthCheck(
                type="TCP",
                connect_timeout=3,
                delay_before_retry=3
            )
        )
        
        # 保存默认配置
        return self.create_slb(cluster_name, default_config)

    def create_slb(self, cluster_name: str, config: SLBConfig):
        """
        为集群创建SLB配置
        """
        # 如果unicast_src_ip为空，尝试从节点信息中获取
        if not config.vrrp.unicast_src_ip:
            # 获取集群中的节点信息来填充unicast_src_ip
            nodes = self._get_cluster_nodes(cluster_name)
            if nodes:
                # 使用第一个节点的地址作为默认unicast_src_ip，确保转换为字符串
                config.vrrp.unicast_src_ip = str(nodes[0].address)
        
        # 保存当前配置（不包含keepalived配置）
        current_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/current"
        # 使用model_dump()替代dict()，并处理IPv4Address序列化
        config_dict = config.model_dump()
        self._serialize_ip_addresses(config_dict)
        self.etcd.put(current_key, json.dumps(config_dict))
        
        # 保存版本（最多SLB_CONFIG_VERSIONS_LIMIT个）
        self._save_version(cluster_name, config)
        
        # 清理超出限制的历史版本
        self._cleanup_excess_versions(cluster_name)
        
        return {"message": "SLB configuration created"}

    def _update_nodes_role(self, cluster_name: str, config: SLBConfig):
        """
        更新集群中所有节点的角色信息
        此方法现在只在显式应用配置时调用
        """
        try:
            # 获取集群的所有节点
            nodes = self._get_cluster_nodes(cluster_name)
            
            # 更新每个节点的角色信息
            for node in nodes:
                nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
                node_key = f"{nodes_key}/{node.name}"
                node_data = self.etcd.get(node_key)[0]
                
                if node_data:
                    node_info_dict = json.loads(node_data.decode())
                    # 总是更新节点角色为SLB配置中的默认角色
                    node_info_dict['role'] = config.vrrp.state
                    self.etcd.put(node_key, json.dumps(node_info_dict))
                    logger.info(f"Updated role for node {node.name} to {config.vrrp.state}")
        except Exception as e:
            logger.error(f"Failed to update nodes role for cluster {cluster_name}: {str(e)}")

    def apply_slb_config_to_nodes(self, cluster_name: str):
        """
        将SLB配置应用到集群中的所有节点
        """
        # 获取当前SLB配置
        slb_config = self.get_slb_config(cluster_name)
        if not slb_config:
            raise ValueError("SLB configuration not found")
        
        # 为集群中的每个节点生成和保存keepalived配置
        nodes = self._get_cluster_nodes(cluster_name)
        applied_nodes = []
        for node in nodes:
            try:
                # 使用SLB配置中的state作为节点角色，确保配置更新时角色也会同步更新
                node_role = slb_config.vrrp.state
                
                # 更新节点信息中的角色
                nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
                node_key = f"{nodes_key}/{node.name}"
                node_data = self.etcd.get(node_key)[0]
                
                if node_data:
                    node_info_dict = json.loads(node_data.decode())
                    node_info_dict['role'] = node_role
                    self.etcd.put(node_key, json.dumps(node_info_dict))
                
                # 生成并保存keepalived配置
                keepalived_config = generate_keepalived_config(slb_config, node_role.upper(), slb_config.vrrp.interface)
                keepalived_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/keepalived/{node.name}"
                self.etcd.put(keepalived_key, keepalived_config)
                logger.info(f"Applied keepalived config for node {node.name} with role {node_role}")
                applied_nodes.append(node.name)
            except Exception as e:
                logger.error(f"Failed to apply keepalived config for node {node.name}: {str(e)}")
                continue
        
        return {"message": f"SLB configuration applied to {len(applied_nodes)} nodes", "nodes": applied_nodes}

    def apply_slb_config_to_node(self, cluster_name: str, node_name: str):
        """
        将SLB配置应用到指定节点
        """
        # 获取当前SLB配置
        slb_config = self.get_slb_config(cluster_name)
        if not slb_config:
            raise ValueError("SLB configuration not found")
        
        # 获取节点信息
        nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
        node_key = f"{nodes_key}/{node_name}"
        node_data = self.etcd.get(node_key)[0]
        
        if not node_data:
            raise ValueError(f"Node {node_name} not found")
        
        try:
            node_info_dict = json.loads(node_data.decode())
            # 使用SLB配置中的state作为节点角色，确保配置更新时角色也会同步更新
            node_role = slb_config.vrrp.state
            
            # 更新节点信息中的角色
            node_info_dict['role'] = node_role
            self.etcd.put(node_key, json.dumps(node_info_dict))
            
            node_info = NodeInfo(
                name=node_name,
                address=node_info_dict.get('address'),
                role=node_role
            )
            
            # 生成并保存keepalived配置
            keepalived_config = generate_keepalived_config(slb_config, node_info.role.upper(), slb_config.vrrp.interface)
            keepalived_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/keepalived/{node_name}"
            self.etcd.put(keepalived_key, keepalived_config)
            logger.info(f"Applied keepalived config for node {node_name} with role {node_role}")
            
            return {"message": f"SLB configuration applied to node {node_name}"}
        except Exception as e:
            logger.error(f"Failed to apply keepalived config for node {node_name}: {str(e)}")
            raise

    def get_slb_config(self, cluster_name: str) -> Optional[SLBConfig]:
        """
        获取集群的当前SLB配置
        """
        current_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/current"
        config_data = self.etcd.get(current_key)[0]
        
        if config_data:
            config_dict = json.loads(config_data.decode())
            self._deserialize_ip_addresses(config_dict)
            
            # 如果unicast_src_ip为空，尝试从节点信息中获取
            if not config_dict.get('vrrp', {}).get('unicast_src_ip'):
                # 获取集群中的节点信息来填充unicast_src_ip
                nodes = self._get_cluster_nodes(cluster_name)
                if nodes:
                    # 使用第一个节点的地址作为默认unicast_src_ip，确保转换为字符串
                    config_dict['vrrp']['unicast_src_ip'] = str(nodes[0].address)
                    # 更新etcd中的配置
                    self.etcd.put(current_key, json.dumps(config_dict))
            
            return SLBConfig(**config_dict)
        return None

    def list_versions(self, cluster_name: str) -> List[str]:
        """
        列出集群的所有配置版本
        """
        versions_key = CLUSTER_VERSIONS.format(cluster_name=cluster_name)
        version_list_data = self.etcd.get(versions_key)[0]
        
        if version_list_data:
            return json.loads(version_list_data.decode())
        return []

    def get_version_config(self, cluster_name: str, version_id: str) -> Optional[SLBConfig]:
        """
        获取指定版本的配置
        """
        version_key = f"{CLUSTER_VERSIONS.format(cluster_name=cluster_name)}/{version_id}"
        config_data = self.etcd.get(version_key)[0]
        
        if config_data:
            config_dict = json.loads(config_data.decode())
            self._deserialize_ip_addresses(config_dict)
            return SLBConfig(**config_dict)
        return None

    def rollback_slb(self, cluster_name: str, version_id: str):
        """
        回滚到指定版本的配置
        """
        # 获取版本配置
        config = self.get_version_config(cluster_name, version_id)
        if not config:
            raise ValueError("Version not found")
        
        # 应用配置
        current_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/current"
        # 使用model_dump()替代dict()，并处理IPv4Address序列化
        config_dict = config.model_dump()
        self._serialize_ip_addresses(config_dict)
        self.etcd.put(current_key, json.dumps(config_dict))
        
        # 为集群中的每个节点生成并保存keepalived配置
        nodes = self._get_cluster_nodes(cluster_name)
        for node in nodes:
            # 如果节点角色为空，则使用SLB配置中的默认角色
            node_role = node.role if node.role else config.vrrp.state
            
            # 更新节点信息中的角色
            nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
            node_key = f"{nodes_key}/{node.name}"
            node_data = self.etcd.get(node_key)[0]
            
            if node_data:
                node_info_dict = json.loads(node_data.decode())
                node_info_dict['role'] = node_role
                self.etcd.put(node_key, json.dumps(node_info_dict))
            
            # 生成并保存keepalived配置
            keepalived_config = generate_keepalived_config(config, node_role.upper(), config.vrrp.interface)
            keepalived_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/keepalived/{node.name}"
            self.etcd.put(keepalived_key, keepalived_config)
            logger.info(f"Generated keepalived config for node {node.name} with role {node_role}")
        
        # 保存为新版本
        self._save_version(cluster_name, config)
        
        return {"message": f"SLB configuration rolled back to version {version_id}"}

    def get_keepalived_config(self, cluster_name: str, node_name: str) -> Optional[str]:
        """
        为特定节点获取生成的keepalived配置
        """
        # 获取SLB配置
        slb_config = self.get_slb_config(cluster_name)
        if not slb_config:
            # 如果SLB配置不存在，创建一个默认配置
            logger.info(f"SLB configuration not found for cluster {cluster_name}, creating default configuration")
            self.create_default_slb_config(cluster_name)
            slb_config = self.get_slb_config(cluster_name)
            if not slb_config:
                logger.error(f"Failed to create default SLB configuration for cluster {cluster_name}")
                return None
            
        # 获取节点信息以确定节点角色
        nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
        node_key = f"{nodes_key}/{node_name}"
        node_data = self.etcd.get(node_key)[0]
        
        node_role = "BACKUP"  # 默认角色
        interface = slb_config.vrrp.interface or "enp1s0"  # 使用配置中的接口或默认接口
        if node_data:
            node_info = json.loads(node_data.decode())
            node_role = node_info.get("role", "BACKUP")
            # 可以根据需要扩展节点信息，添加接口信息等
            
        # 生成keepalived配置
        return generate_keepalived_config(slb_config, node_role.upper(), interface)

    def _get_cluster_nodes(self, cluster_name: str) -> List[NodeInfo]:
        """
        获取集群的所有节点信息
        """
        nodes_key = CLUSTER_NODES.format(cluster_name=cluster_name)
        nodes = []
        
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{cluster_name}"
        cluster_result = self.etcd.get(cluster_key)
        if not cluster_result or cluster_result[0] is None:
            return nodes  # 集群不存在，返回空列表
        
        for value, metadata in self.etcd.get_prefix(nodes_key):
            # 从key中提取节点名称
            key = metadata.key.decode()
            node_name = key.split('/')[-1]
            
            # 解析节点信息
            try:
                node_data = json.loads(value.decode())
                # 正确处理address字段，确保它是IPv4Address类型
                address_str = node_data.get('address')
                node_info = NodeInfo(
                    name=node_name,
                    address=address_str,  # Pydantic会自动将字符串转换为IPv4Address
                    role=node_data.get('role', 'BACKUP')
                )
                nodes.append(node_info)
            except (json.JSONDecodeError, Exception) as e:
                logger.warning(f"Failed to parse node data for {node_name}: {str(e)}")
                continue
            
        return nodes

    def _serialize_ip_addresses(self, obj):
        """
        递归序列化IPv4Address对象为字符串
        """
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(value, dict):
                    self._serialize_ip_addresses(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            self._serialize_ip_addresses(item)
                elif isinstance(value, IPv4Address):
                    obj[key] = str(value)

    def _deserialize_ip_addresses(self, obj):
        """
        递归反序列化字符串为IPv4Address对象
        """
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(value, dict):
                    self._deserialize_ip_addresses(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            self._deserialize_ip_addresses(item)
                # 只对特定字段进行IPv4Address转换，排除unicast_src_ip因为它应该是字符串
                elif key in ['vip', 'ip', 'address'] and isinstance(value, str):
                    try:
                        obj[key] = IPv4Address(value)
                    except Exception:
                        pass  # 如果转换失败，保持原值