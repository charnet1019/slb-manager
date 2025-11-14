import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// 集群管理相关API
export const clusterAPI = {
  // 获取所有集群
  getClusters: () => apiClient.get('/clusters'),
  
  // 创建集群
  createCluster: (clusterName: string, clusterData?: any) => {
    if (clusterData) {
      // 如果提供了集群数据，则使用POST请求发送数据
      return apiClient.post(`/clusters/${clusterName}`, clusterData);
    } else {
      // 兼容旧的API调用方式
      return apiClient.post(`/clusters/${clusterName}`);
    }
  },
  
  // 获取集群详情
  getCluster: (clusterName: string) => apiClient.get(`/clusters/${clusterName}`),
  
  // 更新集群
  updateCluster: (clusterName: string, clusterData: any) => apiClient.put(`/clusters/${clusterName}`, clusterData),
  
  // 删除集群
  deleteCluster: (clusterName: string) => apiClient.delete(`/clusters/${clusterName}`),
};

// 节点管理相关API
export const nodeAPI = {
  // 获取所有节点
  getAllNodes: () => apiClient.get('/nodes'),
  
  // 将节点分配到集群
  assignNodeToCluster: (clusterName: string, nodeName: string, role?: string) => {
    const params = role ? { role } : {};
    return apiClient.post(`/clusters/${clusterName}/assign/${nodeName}`, null, { params });
  },
  
  // 获取集群中的所有节点
  getClusterNodes: (clusterName: string) => apiClient.get(`/clusters/${clusterName}/nodes`),
  
  // 添加节点到集群
  addNode: (clusterName: string, nodeData: any) => apiClient.post(`/clusters/${clusterName}/nodes`, nodeData),
  
  // 获取节点详情
  getNode: (clusterName: string, nodeName: string) => apiClient.get(`/clusters/${clusterName}/nodes/${nodeName}`),
  
  // 更新节点信息
  updateNode: (clusterName: string, nodeName: string, nodeData: any) => apiClient.put(`/clusters/${clusterName}/nodes/${nodeName}`, nodeData),
  
  // 删除节点（从集群中删除）
  deleteNode: (clusterName: string, nodeName: string) => apiClient.delete(`/clusters/${clusterName}/nodes/${nodeName}`),
  
  // 删除未分配节点
  deleteUnassignedNode: (nodeName: string) => apiClient.delete(`/nodes/${nodeName}`),
  
  // 获取节点状态
  getNodeStatus: (clusterName: string, nodeName: string) => apiClient.get(`/clusters/${clusterName}/nodes/${nodeName}/status`),
  
  // 获取节点的Real Server状态
  getNodeRealServerStatus: (clusterName: string, nodeName: string) => apiClient.get(`/clusters/${clusterName}/nodes/${nodeName}/rs-status`),
};

// 真实服务器管理相关API
export const realServerAPI = {
  // 获取集群中的所有真实服务器
  getRealServers: (clusterName: string) => apiClient.get(`/clusters/${clusterName}/rs`),
  
  // 添加真实服务器
  addRealServer: (clusterName: string, rsData: any) => apiClient.post(`/clusters/${clusterName}/rs`, rsData),
  
  // 获取真实服务器详情
  getRealServer: (clusterName: string, rsIp: string, rsPort: number) => apiClient.get(`/clusters/${clusterName}/rs/${rsIp}/${rsPort}`),
  
  // 更新真实服务器
  updateRealServer: (clusterName: string, rsIp: string, rsPort: number, rsData: any) => apiClient.put(`/clusters/${clusterName}/rs/${rsIp}/${rsPort}`, rsData),
  
  // 删除真实服务器
  deleteRealServer: (clusterName: string, rsIp: string, rsPort: number) => apiClient.delete(`/clusters/${clusterName}/rs/${rsIp}/${rsPort}`),
};

// SLB配置管理相关API
export const slbAPI = {
  // 创建SLB配置
  createSLBConfig: (clusterName: string, configData: any) => apiClient.post(`/clusters/${clusterName}/slb`, configData),
  
  // 获取当前SLB配置
  getSLBConfig: (clusterName: string) => apiClient.get(`/clusters/${clusterName}/slb`),
  
  // 获取节点的Keepalived配置
  getKeepalivedConfig: (clusterName: string, nodeName: string) => apiClient.get(`/clusters/${clusterName}/slb/keepalived/${nodeName}`),
  
  // 回滚SLB配置
  rollbackSLBConfig: (clusterName: string, versionId: string) => apiClient.post(`/clusters/${clusterName}/rollback/${versionId}`),
  
  // 获取配置版本列表
  getVersions: (clusterName: string) => apiClient.get(`/clusters/${clusterName}/versions`),
  
  // 删除配置版本
  deleteVersion: (clusterName: string, versionId: string) => apiClient.delete(`/clusters/${clusterName}/versions/${versionId}`),
  
  // 应用SLB配置到所有节点
  applySLBConfig: (clusterName: string) => apiClient.post(`/clusters/${clusterName}/apply`),
  
  // 应用SLB配置到指定节点
  applySLBConfigToNode: (clusterName: string, nodeName: string) => apiClient.post(`/clusters/${clusterName}/apply/${nodeName}`),
};

export default apiClient;