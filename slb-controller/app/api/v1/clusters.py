import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional, Union
import etcd3

from app.schemas.slb import ClusterInfo, NodeInfo, RealServer
from app.services.cluster_service import ClusterService
from app.core.config import CLUSTERS_PREFIX, NODES_PREFIX, CLUSTER_NODES, CLUSTER_RS, CLUSTER_CONFIG, settings
from app.core.etcd_client import get_etcd_client
from app.utils.auth import require_admin

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()

def get_cluster_service(etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """获取集群服务实例"""
    return ClusterService(etcd_client)

@router.get("/clusters", response_model=List[str])
def list_clusters(service: ClusterService = Depends(get_cluster_service)):
    """
    列出所有集群
    """
    try:
        return service.list_clusters()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}")
def create_cluster(
    cluster_name: str, 
    cluster_info: Union[ClusterInfo, None] = None, 
    current_user: dict = Depends(require_admin),
    service: ClusterService = Depends(get_cluster_service)
):
    """
    创建新集群（需要管理员权限）
    """
    try:
        # 如果没有提供集群信息，则创建一个默认的
        if cluster_info is None:
            cluster_info = ClusterInfo(name=cluster_name)
        else:
            cluster_info.name = cluster_name
            
        return service.create_cluster(cluster_info)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}")
def get_cluster(cluster_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群详细信息
    """
    try:
        return service.get_cluster(cluster_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/clusters/{cluster_name}")
def update_cluster(
    cluster_name: str, 
    cluster_info: ClusterInfo, 
    current_user: dict = Depends(require_admin),
    service: ClusterService = Depends(get_cluster_service)
):
    """
    更新集群信息（需要管理员权限）
    """
    try:
        return service.update_cluster(cluster_name, cluster_info)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/clusters/{cluster_name}")
def delete_cluster(
    cluster_name: str, 
    current_user: dict = Depends(require_admin),
    service: ClusterService = Depends(get_cluster_service), 
    etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)
):
    """
    删除集群（需要管理员权限）
    """
    try:
        # 获取集群下的所有节点
        nodes = service.get_nodes(cluster_name)
        
        # 检查集群是否包含节点，如果有节点则不允许删除
        if nodes:
            # 如果集群包含节点，则不允许删除
            raise HTTPException(status_code=400, detail=f"Cluster {cluster_name} is not empty. It contains {len(nodes)} node(s). Please remove all nodes before deleting the cluster.")
        else:
            # 删除空集群
            result = service.delete_cluster(cluster_name)
            return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/nodes", response_model=List[NodeInfo])
def get_nodes(cluster_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下的所有节点信息
    """
    try:
        return service.get_nodes(cluster_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/nodes/{node_name}")
def get_node(cluster_name: str, node_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下特定节点的详细信息
    """
    try:
        node = service.get_node(cluster_name, node_name)
        if not node:
            raise HTTPException(status_code=404, detail=f"Node {node_name} not found")
        return node
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/nodes/{node_name}/status")
def get_node_status(cluster_name: str, node_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下特定节点的状态信息
    """
    try:
        status = service.get_node_status(cluster_name, node_name)
        if status is None:
            raise HTTPException(status_code=404, detail=f"Status for node {node_name} not found")
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/nodes/{node_name}/rs-status")
def get_node_rs_status(cluster_name: str, node_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下特定节点的Real Server状态信息
    """
    try:
        # 获取节点状态信息，其中包含Real Server状态
        status = service.get_node_status(cluster_name, node_name)
        if status is None:
            raise HTTPException(status_code=404, detail=f"Status for node {node_name} not found")
        
        # 提取Real Server状态信息
        rs_status = status.get("real_server_status", [])
        return rs_status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/nodes")
def add_node(
    cluster_name: str, 
    node_info: NodeInfo, 
    current_user: dict = Depends(require_admin),
    etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)
):
    """
    为集群添加节点（需要管理员权限）
    """
    try:
        # 检查集群是否存在
        cluster_key = f"{CLUSTERS_PREFIX}/{cluster_name}"
        if not etcd_client.get(cluster_key)[0]:
            # 创建集群根节点（如果不存在）
            etcd_client.put(cluster_key, "")
            
        # 更新全局节点信息，标记归属集群
        global_node_key = f"{NODES_PREFIX}/{node_info.name}"  # node_info.name现在是IP地址
        global_node_data = etcd_client.get(global_node_key)[0]
        if global_node_data:
            node_info_dict = json.loads(global_node_data.decode())
            node_info_dict["cluster"] = cluster_name
            node_info_dict["status"] = "assigned"  # 修改为assigned而不是active
            node_info_dict["is_watch"] = True  # 开始监听
            etcd_client.put(global_node_key, json.dumps(node_info_dict))
            
            # 添加日志，便于调试节点重新加入的情况
            logger.info(f"Node {node_info.name} added to cluster {cluster_name}, is_watch set to True")
        else:
            # 如果节点信息不存在，创建新的节点信息
            node_info_dict = {
                "hostname": node_info.name,
                "ip": node_info.name,
                "status": "assigned",
                "cluster": cluster_name,
                "is_watch": True
            }
            etcd_client.put(global_node_key, json.dumps(node_info_dict))
            logger.info(f"New node {node_info.name} created and added to cluster {cluster_name}")
            
        node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_info.name}"  # 使用IP地址作为节点名
        node_data = {
            "address": str(node_info.address),  # 确保地址是字符串格式
            "role": node_info.role  # 正确设置节点角色
        }
        etcd_client.put(node_key, json.dumps(node_data))
        logger.info(f"Node data stored for {node_info.name} in cluster {cluster_name}")
        
        # 检查是否存在SLB配置，如果不存在则创建默认配置
        from app.services.slb_service import SLBService
        slb_service = SLBService(etcd_client)
        current_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/current"
        if not etcd_client.get(current_key)[0]:
            logger.info(f"Creating default SLB config for cluster {cluster_name}")
            slb_service.create_default_slb_config(cluster_name)
        
        # 添加额外的日志，记录节点添加完成
        logger.info(f"Node {node_info.name} successfully added to cluster {cluster_name}")
        return {"message": f"Node {node_info.name} added to cluster {cluster_name}"}
    except Exception as e:
        logging.exception("Error adding node to cluster")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/clusters/{cluster_name}/nodes/{node_name}")
def update_node(
    cluster_name: str, 
    node_name: str, 
    node_info: NodeInfo, 
    current_user: dict = Depends(require_admin),
    etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)
):
    """
    更新集群中的节点信息（需要管理员权限）
    """
    try:
        node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}"
        # 检查节点是否存在
        if not etcd_client.get(node_key)[0]:
            raise HTTPException(status_code=404, detail=f"Node {node_name} not found")
        
        node_data = {
            "address": str(node_info.address),
            "role": node_info.role
        }
        etcd_client.put(node_key, json.dumps(node_data))
        return {"message": f"Node {node_name} updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/clusters/{cluster_name}/nodes/{node_name}")
def delete_node(
    cluster_name: str, 
    node_name: str, 
    current_user: dict = Depends(require_admin),
    etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)
):
    """
    从集群中删除节点（需要管理员权限）
    """
    try:
        node_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}"
        # 检查节点是否存在
        if not etcd_client.get(node_key)[0]:
            raise HTTPException(status_code=404, detail=f"Node {node_name} not found")
        
        # 更新全局节点信息，标记为未分配
        global_node_key = f"{NODES_PREFIX}/{node_name}"
        global_node_data = etcd_client.get(global_node_key)[0]
        if global_node_data:
            node_info_dict = json.loads(global_node_data.decode())
            node_info_dict["cluster"] = ""
            node_info_dict["status"] = "unassigned"
            node_info_dict["is_watch"] = False  # 停止监听
            etcd_client.put(global_node_key, json.dumps(node_info_dict))
            logger.info(f"Updated global node info for {node_name}: unassigned, is_watch=False")
        
        # 删除节点状态信息（如果存在）
        status_key = f"{CLUSTER_NODES.format(cluster_name=cluster_name)}/{node_name}/status"
        try:
            etcd_client.delete(status_key)
            logger.info(f"Deleted status key: {status_key}")
        except Exception as e:
            logger.warning(f"Failed to delete status key {status_key}: {str(e)}")
        
        # 清空节点的keepalived配置，避免流量进入
        config_watch_key = f"{CLUSTER_CONFIG.format(cluster_name=cluster_name)}/keepalived/{node_name}"
        try:
            # 删除配置键而不是写入空配置，确保完全清理
            etcd_client.delete(config_watch_key)
            logger.info(f"Deleted keepalived config key for node {node_name}")
        except Exception as e:
            logger.warning(f"Failed to delete keepalived config key for node {node_name}: {str(e)}")
        
        # 检查是否还有其他节点，如果没有则清理集群配置
        nodes_prefix = CLUSTER_NODES.format(cluster_name=cluster_name)
        remaining_nodes = list(etcd_client.get_prefix(nodes_prefix))
        # 过滤掉要删除的节点本身
        remaining_nodes = [node for node in remaining_nodes if not node[1].key.decode().endswith(f"/{node_name}")]
        
        # 如果没有其他节点，可以选择清理集群配置（可选）
        if len(remaining_nodes) == 0:
            logger.info(f"No remaining nodes in cluster {cluster_name}, keeping config for potential future use")
        
        # 删除节点本身
        etcd_client.delete(node_key)
        logger.info(f"Node {node_name} deleted from cluster {cluster_name}")
        return {"message": f"Node {node_name} deleted from cluster {cluster_name}"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting node from cluster: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/rs", response_model=List[RealServer])
def get_rs(cluster_name: str, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下的所有真实服务器
    """
    try:
        return service.get_rs(cluster_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}")
def get_real_server(cluster_name: str, rs_ip: str, rs_port: int, service: ClusterService = Depends(get_cluster_service)):
    """
    获取集群下特定真实服务器的详细信息
    """
    try:
        rs = service.get_real_server(cluster_name, rs_ip, rs_port)
        if not rs:
            raise HTTPException(status_code=404, detail=f"Real server {rs_ip}:{rs_port} not found")
        return rs
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/rs")
def add_rs(cluster_name: str, real_server: RealServer, etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """
    为集群添加真实服务器
    """
    try:
        rs_key = f"{CLUSTER_RS.format(cluster_name=cluster_name)}/{real_server.ip}:{real_server.port}"
        # 使用model_dump()替代dict()
        rs_data = real_server.model_dump()
        etcd_client.put(rs_key, json.dumps(rs_data))
        
        # 获取SLB服务并更新配置
        from app.services.slb_service import SLBService
        slb_service = SLBService(etcd_client)
        
        # 获取当前SLB配置
        slb_config = slb_service.get_slb_config(cluster_name)
        if slb_config:
            # 检查RS是否已存在
            existing_rs = [rs for rs in slb_config.rs if rs.ip == real_server.ip and rs.port == real_server.port]
            if not existing_rs:
                # 添加新的RS到配置中
                slb_config.rs.append(real_server)
                
                # 更新SLB配置
                slb_service.create_slb(cluster_name, slb_config)
                
                # 应用配置到所有节点
                try:
                    slb_service.apply_slb_config_to_nodes(cluster_name)
                except Exception as e:
                    logger.error(f"Failed to apply SLB config after adding RS {real_server.ip}:{real_server.port}: {str(e)}")
        
        return {"message": f"Real server {real_server.ip}:{real_server.port} added to cluster {cluster_name}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}")
def update_rs(cluster_name: str, rs_ip: str, rs_port: int, real_server: RealServer, etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """
    更新集群中的真实服务器
    """
    try:
        rs_key = f"{CLUSTER_RS.format(cluster_name=cluster_name)}/{rs_ip}:{rs_port}"
        # 检查真实服务器是否存在
        if not etcd_client.get(rs_key)[0]:
            raise HTTPException(status_code=404, detail=f"Real server {rs_ip}:{rs_port} not found")
        
        # 使用model_dump()替代dict()
        rs_data = real_server.model_dump()
        etcd_client.put(rs_key, json.dumps(rs_data))
        return {"message": f"Real server {rs_ip}:{rs_port} updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/clusters/{cluster_name}/rs/{rs_ip}/{rs_port}")
def delete_rs(cluster_name: str, rs_ip: str, rs_port: int, etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """
    从集群中删除真实服务器
    """
    try:
        rs_key = f"{CLUSTER_RS.format(cluster_name=cluster_name)}/{rs_ip}:{rs_port}"
        # 检查真实服务器是否存在
        if not etcd_client.get(rs_key)[0]:
            raise HTTPException(status_code=404, detail=f"Real server {rs_ip}:{rs_port} not found")
        
        # 删除真实服务器记录
        etcd_client.delete(rs_key)
        
        # 获取SLB服务并更新配置
        from app.services.slb_service import SLBService
        slb_service = SLBService(etcd_client)
        
        # 获取当前SLB配置
        slb_config = slb_service.get_slb_config(cluster_name)
        if slb_config:
            # 检查是否还有其他RS，如果没有则删除整个virtual server块
            rs_list = slb_service.get_rs(cluster_name)
            if not rs_list:
                # 没有其他RS，清空RS列表
                slb_config.rs = []
            else:
                # 过滤掉被删除的RS
                slb_config.rs = [rs for rs in slb_config.rs if not (rs.ip == rs_ip and rs.port == rs_port)]
            
            # 更新SLB配置
            slb_service.create_slb(cluster_name, slb_config)
            
            # 应用配置到所有节点
            try:
                slb_service.apply_slb_config_to_nodes(cluster_name)
            except Exception as e:
                logger.error(f"Failed to apply SLB config after deleting RS {rs_ip}:{rs_port}: {str(e)}")
        
        return {"message": f"Real server {rs_ip}:{rs_port} deleted from cluster {cluster_name}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 新增API端点

@router.get("/nodes")
def list_all_nodes(service: ClusterService = Depends(get_cluster_service)):
    """
    列出所有节点（无论是否分配到集群）
    """
    try:
        return service.list_all_nodes()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/assign/{node_name}")
def assign_node_to_cluster(
    cluster_name: str, 
    node_name: str, 
    role: str = "backup", 
    current_user: dict = Depends(require_admin),
    service: ClusterService = Depends(get_cluster_service)
):
    """
    将节点分配到指定集群（需要管理员权限）
    """
    try:
        return service.assign_node_to_cluster(cluster_name, node_name, role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/nodes/{node_name}")
def delete_unassigned_node(
    node_name: str, 
    current_user: dict = Depends(require_admin),
    etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)
):
    """
    删除未分配的节点（需要管理员权限）
    """
    try:
        # 检查节点是否存在
        node_key = f"{NODES_PREFIX}/{node_name}"
        node_data = etcd_client.get(node_key)[0]
        if not node_data:
            raise HTTPException(status_code=404, detail=f"Node {node_name} not found")
        
        # 解析节点信息
        node_info = json.loads(node_data.decode())
        
        # 检查节点是否已分配到集群
        if node_info.get("cluster"):
            raise HTTPException(status_code=400, detail=f"Node {node_name} is assigned to cluster {node_info.get('cluster')}. Please remove it from the cluster first.")
        
        # 删除节点
        etcd_client.delete(node_key)
        logger.info(f"Deleted unassigned node: {node_name}")
        
        return {"message": f"Node {node_name} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting node {node_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))