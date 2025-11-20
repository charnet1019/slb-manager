import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// 请求拦截器 - 添加token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器 - 处理1未授权
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // token过期或无效，清空用户信息并跳转到登录页
      localStorage.removeItem('access_token');
      localStorage.removeItem('username');
      localStorage.removeItem('is_admin');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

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
  
  // 回滚 SLB配置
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

// 用户认证与管理相关API
export const authAPI = {
  // 检查系统是否已初始化
  checkInitStatus: () => apiClient.get('/auth/init-status'),
  
  // 初始化管理员账户
  initAdmin: (username: string, password: string) => apiClient.post('/auth/init', { username, password }),
  
  // 用户登录
  login: (username: string, password: string) => apiClient.post('/auth/login', { username, password }),
  
  // 修改密码
  changePassword: (oldPassword: string, newPassword: string) => apiClient.post('/auth/change-password', { old_password: oldPassword, new_password: newPassword }),
  
  // 获取当前用户信息
  getCurrentUser: () => apiClient.get('/auth/me'),
  
  // 列出所有用户（管理员）
  listUsers: () => apiClient.get('/users'),
  
  // 创建用户（管理员）
  createUser: (username: string, password: string, isAdmin: boolean = false) => apiClient.post('/users', { username, password, is_admin: isAdmin }),
  
  // 删除用户（管理员）
  deleteUser: (username: string) => apiClient.delete(`/users/${username}`),
  
  // 重置用户密码（管理员）
  resetUserPassword: (username: string, newPassword: string) => apiClient.post(`/users/${username}/reset-password`, { new_password: newPassword }),
  
  // 更新用户角色（管理员）
  updateUserRole: (username: string, isAdmin: boolean) => apiClient.put(`/users/${username}/role`, { is_admin: isAdmin }),
};

export default apiClient;