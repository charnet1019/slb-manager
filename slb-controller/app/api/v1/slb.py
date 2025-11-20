from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
import etcd3

from app.services.slb_service import SLBService
from app.services.cluster_service import ClusterService
from app.schemas.slb import SLBConfig
from app.core.config import settings
from app.core.etcd_client import get_etcd_client
from app.utils.auth import require_admin

router = APIRouter()

def get_slb_service(etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """获取SLB服务实例"""
    return SLBService(etcd_client)

def get_cluster_service(etcd_client: etcd3.Etcd3Client = Depends(get_etcd_client)):
    """获取集群服务实例"""
    return ClusterService(etcd_client)

@router.post("/clusters/{cluster_name}/slb")
def create_slb(
    cluster_name: str, 
    slb_config: SLBConfig, 
    current_user: dict = Depends(require_admin),
    service: SLBService = Depends(get_slb_service)
):
    """
    为集群创建SLB配置（需要管理员权限）
    """
    try:
        return service.create_slb(cluster_name, slb_config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/slb")
def get_slb(cluster_name: str, service: SLBService = Depends(get_slb_service)):
    """
    获取集群的当前SLB配置
    """
    try:
        config = service.get_slb_config(cluster_name)
        if not config:
            raise HTTPException(status_code=404, detail="SLB configuration not found")
        return config
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/slb/keepalived/{node_name}")
def get_keepalived_config(cluster_name: str, node_name: str, service: SLBService = Depends(get_slb_service)):
    """
    为特定节点获取生成的keepalived配置
    """
    try:
        config = service.get_keepalived_config(cluster_name, node_name)
        if not config:
            raise HTTPException(status_code=404, detail="SLB configuration not found")
        return {"config": config}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/apply")
def apply_slb_config(
    cluster_name: str, 
    current_user: dict = Depends(require_admin),
    service: SLBService = Depends(get_slb_service)
):
    """
    将SLB配置应用到集群中的所有节点（需要管理员权限）
    """
    try:
        result = service.apply_slb_config_to_nodes(cluster_name)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/apply/{node_name}")
def apply_slb_config_to_node(
    cluster_name: str, 
    node_name: str, 
    current_user: dict = Depends(require_admin),
    service: SLBService = Depends(get_slb_service)
):
    """
    将SLB配置应用到指定节点（需要管理员权限）
    """
    try:
        result = service.apply_slb_config_to_node(cluster_name, node_name)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/rollback/{version_id}")
def rollback(cluster_name: str, version_id: str, service: SLBService = Depends(get_slb_service)):
    """
    回滚到指定版本的配置
    """
    try:
        return service.rollback_slb(cluster_name, version_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clusters/{cluster_name}/versions")
def list_versions(cluster_name: str, service: SLBService = Depends(get_slb_service)):
    """
    列出集群的所有配置版本
    """
    try:
        return service.list_versions(cluster_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/clusters/{cluster_name}/versions/{version_id}")
def delete_version(cluster_name: str, version_id: str, service: SLBService = Depends(get_slb_service)):
    """
    删除指定的配置版本
    """
    try:
        service.delete_version(cluster_name, version_id)
        return {"message": f"Version {version_id} deleted"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clusters/{cluster_name}/versions/cleanup")
def cleanup_versions(cluster_name: str, service: SLBService = Depends(get_slb_service)):
    """
    清理超出限制的历史版本
    """
    try:
        service._cleanup_excess_versions(cluster_name)
        return {"message": f"Excess versions cleaned up for cluster {cluster_name}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
