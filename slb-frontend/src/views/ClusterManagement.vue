<template>
  <div class="cluster-management">
    <!-- 创建集群按钮 -->
    <div class="create-cluster-section" v-if="isAdmin">
      <el-button type="primary" @click="showCreateClusterDialog">创建集群</el-button>
    </div>
    
    <!-- 集群表容器 -->
    <div class="cluster-table-container">
      <!-- 集群表头 -->
      <div class="cluster-header-row">
        <div class="header-item header-name">集群名</div>
        <div class="header-item header-env">环境</div>
        <div class="header-item header-desc">描述</div>
        <div class="header-item header-action">操作</div>
      </div>
      
      <!-- 集群列表 -->
      <div class="cluster-list">
        <div 
          v-for="cluster in clusters" 
          :key="cluster.name" 
          class="cluster-item"
        >
          <div 
            class="cluster-header"
            @click="toggleCluster(cluster.name)"
          >
            <div class="cluster-cell cell-name">
              <span class="cluster-name">{{ cluster.name }}</span>
            </div>
            <div class="cluster-cell cell-env">
              <span v-if="cluster.environment" class="cluster-environment">{{ cluster.environment }}</span>
            </div>
            <div class="cluster-cell cell-desc">
              <span v-if="cluster.description" class="cluster-description">{{ cluster.description }}</span>
            </div>
            <div class="cluster-cell cell-action">
              <el-button 
                v-if="isAdmin"
                size="small" 
                type="primary" 
                @click.stop="showAddNodeDialog(cluster.name)"
              >
                添加节点
              </el-button>
              <el-button 
                v-if="isAdmin"
                size="small" 
                type="primary" 
                @click.stop="editCluster(cluster.name)"
              >
                编辑
              </el-button>
              <el-button 
                v-if="isAdmin"
                size="small" 
                type="danger" 
                @click.stop="deleteCluster(cluster.name)"
              >
                删除
              </el-button>
              <span v-if="!isAdmin" style="color: #909399; font-size: 12px;">仅查看</span>
            </div>
          </div>
          
          <!-- 集群详情 -->
          <div 
            v-show="activeCluster === cluster.name"
            class="cluster-details"
          >
            <!-- 移除了原来的添加节点按钮 -->
            
            <!-- 节点列表 -->
            <div v-if="cluster.nodes && cluster.nodes.length > 0">
              <!--<h5>节点列表</h5>-->
              <div v-for="(node, nodeIndex) in cluster.nodes" :key="node.name" class="node-section">
                <!-- 节点信息 -->
                <div class="node-info">
                  <el-row class="node-info-row">
                    <el-col :span="4" class="node-info-col">
                      <strong>主机名:</strong> {{ node.hostname }}
                    </el-col>
                    <el-col :span="4" class="node-info-col">
                      <strong>IP:</strong> {{ node.address }}
                    </el-col>
                    <el-col :span="3" class="node-info-col">
                      <strong>角色:</strong> {{ node.role }}
                    </el-col>
                    <el-col :span="3" class="node-info-col">
                      <strong>VIP:</strong> {{ node.vip || '' }}
                    </el-col>
                    <el-col :span="4" class="node-info-col">
                      <strong>VIP状态:</strong> 
                      <el-tag :type="getLeaderStatusType(node.isLeader)" size="small">
                        {{ getLeaderStatusDisplay(node.isLeader) }}
                      </el-tag>
                    </el-col>
                    <el-col :span="6" class="node-info-col node-actions">
                      <el-button v-if="isAdmin" size="small" @click="editKeepalivedConfig(cluster.name, node.name)">编辑</el-button>
                      <el-button v-if="isAdmin" size="small" type="success" @click="applyConfigToNode(cluster.name, node.name)">应用</el-button>
                      <el-button v-if="isAdmin" size="small" type="danger" @click="deleteNode(cluster.name, node.name)">删除</el-button>
                      <span v-if="!isAdmin" style="color: #909399; font-size: 12px;">无权限</span>
                    </el-col>
                  </el-row>
                </div>
                
                <!-- 节点的RS信息 -->
                <div v-if="nodeRsStatus[`${cluster.name}-${node.name}`] && nodeRsStatus[`${cluster.name}-${node.name}`].length > 0" class="rs-section">
                  <div class="rs-table-container">
                    <el-table 
                      :data="nodeRsStatus[`${cluster.name}-${node.name}`]" 
                      style="width: 100%" 
                      size="small"
                    >
                      <el-table-column prop="vip" label="VIP" width="150" />
                      <el-table-column prop="vip_port" label="VIP端口" width="100" />
                      <el-table-column prop="scheduler" label="调度算法" width="100" />
                      <el-table-column prop="lb_kind" label="负载均衡类型" width="120" />
                      <el-table-column prop="protocol" label="协议" width="80" />
                      <el-table-column prop="ip" label="RS IP" width="150" />
                      <el-table-column prop="port" label="RS端口" width="100" />
                      <el-table-column prop="weight" label="权重" width="80" />
                      <el-table-column prop="state" label="状态" width="100">
                        <template #default="scope">
                          <el-tag :type="getRsStatusType(scope.row.state)" size="small">
                            {{ getRsStatusDisplay(scope.row.state) }}
                          </el-tag>
                        </template>
                      </el-table-column>
                    </el-table>
                  </div>
                </div>
                
                <!-- 如果没有RS信息，显示提示 -->
                <div v-else class="rs-section empty">
                  <p class="no-rs">该节点暂无Real Server配置</p>
                </div>
              </div>
            </div>
            <div v-else>
              <p>该集群暂无节点</p>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 创建集群对话框 -->
    <el-dialog v-model="createClusterDialogVisible" title="创建集群" width="30%">
      <el-form :model="newCluster" label-width="80px">
        <el-form-item label="集群名称">
          <el-input v-model="newCluster.name" placeholder="请输入集群名称" />
        </el-form-item>
        <el-form-item label="环境">
          <el-input v-model="newCluster.environment" placeholder="请输入环境信息" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="newCluster.description" placeholder="请输入集群描述" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="createClusterDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveCluster">{{ currentCluster ? '更新' : '创建' }}</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- 添加节点对话框 -->
    <el-dialog v-model="addNodeDialogVisible" title="添加节点" width="30%">
      <el-form :model="newNode" label-width="80px">
        <el-form-item label="选择节点">
          <el-select 
            v-model="newNode.name" 
            placeholder="请选择节点" 
            style="width: 100%"
            filterable
          >
            <el-option
              v-for="node in unassignedNodes"
              :key="node.ip"
              :label="`${node.hostname} (${node.ip})`"
              :value="node.ip"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="addNodeDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="addNode">添加</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- Keepalived配置对话框 -->
    <el-dialog v-model="keepalivedConfigDialogVisible" title="Keepalived配置" width="60%">
      <SLBConfigEditor v-model="slbConfig" />
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="keepalivedConfigDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="saveKeepalivedConfig">保存</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { 
  ElButton, 
  ElDialog, 
  ElForm, 
  ElFormItem, 
  ElInput, 
  ElSelect, 
  ElOption, 
  ElTable, 
  ElTableColumn,
  ElTag,
  ElMessageBox,
  ElMessage,
  ElRow,
  ElCol
} from 'element-plus'
import { clusterAPI, nodeAPI, slbAPI } from '../services/api'
import SLBConfigEditor from '../components/SLBConfigEditor.vue'

const isAdmin = ref(localStorage.getItem('is_admin') === 'true')

// 集群数据
const clusters = ref([])
const activeCluster = ref('')

// 对话框控制
const createClusterDialogVisible = ref(false)
const addNodeDialogVisible = ref(false)
const keepalivedConfigDialogVisible = ref(false)

// Keepalived配置
const keepalivedConfig = ref('')
const slbConfig = ref({})

// 表单数据
const newCluster = ref({ name: '', environment: '', description: '' })
const newNode = ref({ name: '', role: 'master' })
const currentCluster = ref('')
const currentNode = ref('')

// 未分配节点列表
const unassignedNodes = ref([])

// 节点RS状态信息
const nodeRsStatus = ref({})

// 获取集群列表
const fetchClusters = async () => {
  try {
    const response = await clusterAPI.getClusters()
    const clusterNames = response.data
    
    // 获取所有节点信息
    const allNodesResponse = await nodeAPI.getAllNodes()
    const allNodes = allNodesResponse.data
    
    // 获取每个集群的详细信息
    const clusterDetails = await Promise.all(
      clusterNames.map(async (name: string) => {
        try {
          const clusterRes = await clusterAPI.getCluster(name)
          const nodesRes = await nodeAPI.getClusterNodes(name)
          
          // 为节点添加主机名信息和VIP地址
          const nodesWithHostname = await Promise.all(nodesRes.data.map(async (node: any) => {
            // 使用节点的name字段（IP地址）来匹配全局节点信息
            const globalNode = allNodes.find((n: any) => n.name === node.name)
            if (globalNode) {
              // 获取节点状态信息以提取VIP地址
              let vipAddress = '';
              try {
                const statusResponse = await nodeAPI.getNodeStatus(name, node.name);
                const statusData = statusResponse.data;
                
                // 优化VIP地址提取逻辑
                if (statusData) {
                  // 方法1: 从config_real_servers中提取
                  if (statusData.config_real_servers && statusData.config_real_servers.length > 0) {
                    const configRs = statusData.config_real_servers[0];
                    if (configRs && configRs.vip) {
                      vipAddress = configRs.vip;
                    }
                  }
                  
                  // 方法2: 从config_virtual_ips中提取（如果方法1没有获取到）
                  if (!vipAddress && statusData.config_virtual_ips && statusData.config_virtual_ips.length > 0) {
                    // 可能是CIDR格式，需要去除子网掩码
                    const vipWithCidr = statusData.config_virtual_ips[0];
                    if (vipWithCidr.includes("/")) {
                      vipAddress = vipWithCidr.split("/")[0];
                    } else {
                      vipAddress = vipWithCidr;
                    }
                  }
                  
                  // 方法3: 从vrrp_status关联的虚拟IP中提取（如果前两种方法都没有获取到）
                  if (!vipAddress && statusData.vrrp_status) {
                    // 这里可以进一步优化，通过解析VRRP实例名称来提取VIP
                    // 例如，实例名可能是VI_192_168_16_10，可以从中提取192.168.16.10
                    for (const instanceName in statusData.vrrp_status) {
                      // 尝试从实例名称中提取IP地址
                      const ipMatch = instanceName.match(/_(\d+_\d+_\d+_\d+)/);
                      if (ipMatch) {
                        vipAddress = ipMatch[1].replace(/_/g, '.');
                        break;
                      }
                    }
                  }
                }
              } catch (error) {
                console.error(`获取节点 ${node.name} 状态失败:`, error);
              }
              
              return {
                ...node,
                hostname: globalNode.hostname,
                ip: globalNode.ip,  // 确保IP地址也被正确设置
                vip: vipAddress  // 添加VIP地址
              }
            }
            // 如果找不到匹配的全局节点，仍然返回节点信息
            return {
              ...node,
              hostname: node.name,  // 使用节点名作为主机名的后备方案
              ip: node.name,  // 使用节点名作为IP的后备方案
              vip: ''  // 没有VIP地址
            }
          }))
          
          return {
            name,
            ...clusterRes.data,
            nodes: nodesWithHostname
          }
        } catch (error) {
          console.error(`获取集群 ${name} 详情失败:`, error)
          return { name, nodes: [] }
        }
      })
    )
    
    clusters.value = clusterDetails
    
    // 获取所有节点的RS状态信息
    await fetchAllNodesRsStatus()
  } catch (error) {
    console.error('获取集群列表失败:', error)
  }
}

// 获取所有节点的RS状态信息
const fetchAllNodesRsStatus = async () => {
  try {
    for (const cluster of clusters.value) {
      for (const node of cluster.nodes) {
        try {
          const response = await nodeAPI.getNodeRealServerStatus(cluster.name, node.name)
          nodeRsStatus.value[`${cluster.name}-${node.name}`] = response.data
        } catch (error) {
          console.error(`获取节点 ${node.name} 的RS状态失败:`, error)
          nodeRsStatus.value[`${cluster.name}-${node.name}`] = []
        }
      }
    }
  } catch (error) {
    console.error('获取所有节点RS状态失败:', error)
  }
}

// 获取未分配节点列表
const fetchUnassignedNodes = async () => {
  try {
    const response = await nodeAPI.getAllNodes()
    unassignedNodes.value = response.data.filter((node: any) => !node.cluster)
  } catch (error) {
    console.error('获取未分配节点列表失败:', error)
  }
}

// 显示创建集群对话框
const showCreateClusterDialog = () => {
  newCluster.value = { name: '', environment: '', description: '' }
  createClusterDialogVisible.value = true
}

// 创建/更新集群
const saveCluster = async () => {
  try {
    // 构造包含环境和描述信息的集群数据
    const clusterData = {
      name: newCluster.value.name,
      environment: newCluster.value.environment,
      description: newCluster.value.description
    };
    
    if (currentCluster.value) {
      // 更新现有集群
      await clusterAPI.updateCluster(currentCluster.value, clusterData)
      ElMessageBox.alert('集群更新成功', '成功', {
        type: 'success',
        confirmButtonText: '确定'
      })
    } else {
      // 创建新集群
      await clusterAPI.createCluster(newCluster.value.name, clusterData)
      ElMessageBox.alert('集群创建成功', '成功', {
        type: 'success',
        confirmButtonText: '确定'
      })
    }
    createClusterDialogVisible.value = false
    fetchClusters() // 刷新集群列表
  } catch (error: any) {
    console.error('保存集群失败:', error)
    if (error.response && error.response.status === 404) {
      ElMessageBox.alert('集群不存在', '保存失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else if (error.response && error.response.status === 400) {
      ElMessageBox.alert('集群已存在，请选择其他名称', '保存失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('保存集群失败，请重试', '保存失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 删除集群
const deleteCluster = async (clusterName: string) => {
  try {
    // 检查集群是否包含节点
    const cluster = clusters.value.find((c: any) => c.name === clusterName)
    if (cluster && cluster.nodes && cluster.nodes.length > 0) {
      ElMessageBox.alert('请先删除集群下的所有节点，然后再删除集群', '提示', {
        type: 'warning',
        confirmButtonText: '确定'
      })
      return
    }
    
    ElMessageBox.confirm(
      `确定要删除集群 "${clusterName}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    .then(async () => {
      await clusterAPI.deleteCluster(clusterName)
      fetchClusters() // 刷新集群列表
    })
    .catch(() => {
      // 用户取消删除
    })
  } catch (error: any) {
    console.error('删除集群失败:', error)
    if (error.response && error.response.status === 400) {
      ElMessageBox.alert(error.response.data.detail, '删除失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('删除集群失败，请重试', '删除失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 显示添加节点对话框
const showAddNodeDialog = async (clusterName: string) => {
  currentCluster.value = clusterName
  newNode.value = { name: '' }  // 移除角色参数
  
  // 获取未分配节点
  await fetchUnassignedNodes()
  addNodeDialogVisible.value = true
}

// 添加节点
const addNode = async () => {
  try {
    console.log('Adding node to cluster:', currentCluster.value)
    console.log('Node data:', newNode.value)
    
    // 查找选中节点的IP地址
    const selectedNode = unassignedNodes.value.find(
      (node: any) => node.ip === newNode.value.name
    )
    
    console.log('Selected node:', selectedNode)
    
    if (!selectedNode) {
      console.error('未找到选中的节点')
      ElMessageBox.alert('未找到选中的节点', '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
      return
    }
    
    // 构造节点数据（不设置默认角色）
    const nodeData = {
      name: newNode.value.name,  // 使用IP地址作为节点名
      address: selectedNode.ip,  // 确保这是一个有效的IP地址字符串
      role: ''  // 不设置默认角色，role字段为空
    }
    
    console.log('Sending node data:', nodeData)
    
    await nodeAPI.addNode(currentCluster.value, nodeData)
    addNodeDialogVisible.value = false
    fetchClusters() // 刷新集群列表
  } catch (error: any) {
    console.error('添加节点失败:', error)
    // 添加错误提示
    if (error.response) {
      ElMessageBox.alert(`添加节点失败: ${error.response.data.detail || error.message}`, '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('添加节点失败，请重试', '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 删除节点
const deleteNode = async (clusterName: string, nodeName: string) => {
  try {
    // 查找节点信息以显示更友好的提示
    const cluster = clusters.value.find((c: any) => c.name === clusterName)
    const node = cluster?.nodes.find((n: any) => n.name === nodeName)
    const nodeDisplay = node?.hostname ? `${node.hostname} (${nodeName})` : nodeName
    
    ElMessageBox.confirm(
      `确定要从集群 "${clusterName}" 中删除节点 "${nodeDisplay}" 吗？删除后该节点将变为未分配状态。`,
      '确认删除节点',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    .then(async () => {
      await nodeAPI.deleteNode(clusterName, nodeName)
      ElMessage({
        message: '节点删除成功',
        type: 'success',
        duration: 2000
      })
      fetchClusters() // 刷新集群列表
    })
    .catch(() => {
      // 用户取消删除
    })
  } catch (error: any) {
    console.error('删除节点失败:', error)
    if (error.response) {
      ElMessageBox.alert(`删除节点失败: ${error.response.data.detail || error.message}`, '删除失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('删除节点失败，请重试', '删除失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 管理集群
const manageCluster = (clusterName: string) => {
  // 可以跳转到集群管理页面或打开管理面板
  console.log('管理集群:', clusterName)
}

// 编辑集群
const editCluster = (clusterName: string) => {
  // 查找要编辑的集群
  const cluster = clusters.value.find((c: any) => c.name === clusterName)
  if (cluster) {
    newCluster.value = {
      name: cluster.name,
      environment: cluster.environment || '',
      description: cluster.description || ''
    }
    currentCluster.value = clusterName
    createClusterDialogVisible.value = true
  }
}

// 更新集群
const updateCluster = async () => {
  try {
    await clusterAPI.updateCluster(currentCluster.value, newCluster.value)
    createClusterDialogVisible.value = false
    fetchClusters() // 刷新集群列表
    ElMessageBox.alert('集群更新成功', '成功', {
      type: 'success',
      confirmButtonText: '确定'
    })
  } catch (error: any) {
    console.error('更新集群失败:', error)
    if (error.response && error.response.status === 404) {
      ElMessageBox.alert('集群不存在', '更新失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('集群更新失败，请重试', '更新失败', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 编辑Keepalived配置
const editKeepalivedConfig = async (clusterName: string, nodeName: string) => {
  try {
    // 获取SLB配置而不是生成的keepalived配置
    const response = await slbAPI.getSLBConfig(clusterName)
    slbConfig.value = response.data
    currentCluster.value = clusterName
    currentNode.value = nodeName
    keepalivedConfigDialogVisible.value = true
  } catch (error: any) {
    console.error('获取SLB配置失败:', error)
    // 添加错误提示
    if (error.response) {
      ElMessageBox.alert(`获取SLB配置失败: ${error.response.data.detail || error.message}`, '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('获取SLB配置失败，请重试', '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 保存Keepalived配置
const saveKeepalivedConfig = async () => {
  try {
    // 仅保存SLB配置（作为草稿），不自动应用
    await slbAPI.createSLBConfig(currentCluster.value, slbConfig.value)
    
    ElMessageBox.alert('SLB配置保存成功，请点击"应用"按钮使配置生效', '保存成功', {
      type: 'success',
      confirmButtonText: '确定'
    })
    keepalivedConfigDialogVisible.value = false
    
    // 刷新集群列表以显示更新后的配置信息
    fetchClusters()
  } catch (error: any) {
    console.error('保存SLB配置失败:', error)
    // 添加错误提示
    if (error.response) {
      ElMessageBox.alert(`保存SLB配置失败: ${error.response.data.detail || error.message}`, '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('保存SLB配置失败，请重试', '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 应用配置到节点
const applyConfigToNode = async (clusterName: string, nodeName: string) => {
  try {
    await slbAPI.applySLBConfigToNode(clusterName, nodeName)
    
    // 使用非阻塞式的消息提示
    ElMessage({
      message: '配置已成功应用到节点，正在刷新数据...',
      type: 'success',
      duration: 3000
    })
    
    // 使用轮询机制确保获取到最新数据
    let retryCount = 0
    const maxRetries = 5 // 最多重试5次
    const retryInterval = 3000 // 每3秒重试一次
    
    const pollForData = async () => {
      try {
        console.log(`第 ${retryCount + 1} 次尝试获取最新数据...`)
        
        // 刷新集群列表以更新节点角色信息和RS状态
        await fetchClusters()
        
        // 检查是否获取到RS数据
        const rsData = nodeRsStatus.value[`${clusterName}-${nodeName}`]
        
        if (rsData && rsData.length > 0) {
          console.log('成功获取到RS数据，刷新完成')
          ElMessage({
            message: '数据刷新成功！',
            type: 'success',
            duration: 2000
          })
          return true
        }
        
        retryCount++
        if (retryCount < maxRetries) {
          console.log(`暂无RS数据，${retryInterval/1000}秒后重试...`)
          setTimeout(pollForData, retryInterval)
        } else {
          console.log('已达到最大重试次数，刷新结束')
          ElMessage({
            message: '数据刷新完成，如未显示RS信息请稍后手动刷新',
            type: 'warning',
            duration: 3000
          })
        }
      } catch (error) {
        console.error('刷新数据失败:', error)
        retryCount++
        if (retryCount < maxRetries) {
          setTimeout(pollForData, retryInterval)
        }
      }
    }
    
    // 延迟3秒后开始第一次轮询
    setTimeout(pollForData, 3000)
    
  } catch (error: any) {
    console.error('应用配置失败:', error)
    if (error.response) {
      ElMessageBox.alert(`应用配置失败: ${error.response.data.detail || error.message}`, '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    } else {
      ElMessageBox.alert('应用配置失败，请重试', '错误', {
        type: 'error',
        confirmButtonText: '确定'
      })
    }
  }
}

// 切换集群展开/收起状态
const toggleCluster = (clusterName: string) => {
  activeCluster.value = activeCluster.value === clusterName ? '' : clusterName
}

// 处理集群展开/收起
const handleClusterChange = (activeNames: string | string[]) => {
  // 可以在这里加载集群的详细信息
  console.log('当前展开的集群:', activeNames)
}

// 获取分配状态标签类型
const getAssignmentStatusType = (status: string) => {
  switch (status) {
    case 'active':
      return 'success'
    case 'unassigned':
      return 'info'
    default:
      return 'info'
  }
}

// 获取分配状态显示文本
const getAssignmentStatusDisplay = (status: string) => {
  switch (status) {
    case 'active':
      return '已分配'
    case 'unassigned':
      return '未分配'
    default:
      return status
  }
}

// 获取Leader状态标签类型
const getLeaderStatusType = (isLeader: string) => {
  switch (isLeader) {
    case 'leader':
      return 'success'
    case 'standby':
      return 'warning'
    default:
      return 'info'
  }
}

// 获取Leader状态显示文本
const getLeaderStatusDisplay = (isLeader: string) => {
  switch (isLeader) {
    case 'leader':
      return 'Leader'
    case 'standby':
      return 'Standby'
    default:
      return '未知'
  }
}

// 获取RS状态标签类型
const getRsStatusType = (state: string) => {
  switch (state) {
    case 'UP':
      return 'success'
    case 'DOWN':
      return 'danger'
    default:
      return 'info'
  }
}

// 获取RS状态显示文本
const getRsStatusDisplay = (state: string) => {
  switch (state) {
    case 'UP':
      return '正常'
    case 'DOWN':
      return '异常'
    default:
      return state
  }
}

// 组件挂载时获取集群数据
onMounted(() => {
  fetchClusters()
})
</script>

<style scoped>
.cluster-management {
  padding: 20px;
}

.create-cluster-section {
  margin-bottom: 20px;
}

.cluster-table-container {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  overflow: hidden;
}

.cluster-header-row {
  display: flex;
  background-color: #f5f7fa;
  font-weight: bold;
  border-bottom: 1px solid #ebeef5;
}

.header-item {
  padding: 12px 10px;
}

.header-name {
  flex: 0.8;
  text-align: left;
}

.header-env {
  flex: 0.2;
  text-align: left;
}

.header-desc {
  flex: 1.9;
  text-align: left;
}

.header-action {
  flex: 0 0 200px;
  text-align: left;
  padding-left: 20px;
}

.cluster-list {
  /* 列表容器 */
}

.cluster-item {
  border-bottom: 1px solid #ebeef5;
}

.cluster-item:last-child {
  border-bottom: none;
}

.cluster-header {
  display: flex;
  cursor: pointer;
  align-items: center;
}

.cluster-cell {
  padding: 12px 10px;
}

.cell-name {
  flex: 0.8;
  text-align: left;
}

.cell-env {
  flex: 0.2;
  text-align: left;
}

.cell-desc {
  flex: 1.9;
  text-align: left;
}

.cluster-cell.cell-action {
  flex: 0 0 200px;
  text-align: left;
  padding-left: 20px;
}

.cluster-action-buttons {
  display: flex;
  gap: 10px;
  justify-content: flex-start;
}

.cluster-name {
  font-weight: bold;
  font-size: 16px;
}

.cluster-environment {
  color: #67c23a;
  font-size: 14px;
}

.cluster-description {
  color: #909399;
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cluster-details {
  padding: 20px;
  border-top: 1px solid #ebeef5;
}

.cluster-actions {
  margin-bottom: 20px;
}

.dialog-footer {
  text-align: right;
}

/* 节点和RS信息显示样式 */
.node-section {
  margin-bottom: 20px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  overflow: hidden;
}

.node-info {
  background-color: #f5f7fa;
  padding: 15px;
}

.node-info-row {
  display: flex;
  align-items: center;
}

.node-info-col {
  padding: 0 10px;
  font-size: 14px;
}

.node-info-col strong {
  margin-right: 5px;
}

.node-actions {
  text-align: right;
}

.rs-section {
  padding: 15px;
  background-color: #ffffff;
}

.rs-section.empty {
  padding: 15px;
  text-align: center;
  color: #909399;
}

.rs-table-container {
  margin-top: 10px;
}

.no-rs {
  margin: 0;
  color: #909399;
  font-style: italic;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .node-info-row {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .node-info-col {
    width: 100%;
    padding: 5px 0;
  }
  
  .node-actions {
    text-align: left;
    margin-top: 10px;
  }
}
</style>