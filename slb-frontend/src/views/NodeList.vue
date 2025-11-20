<template>
  <div class="node-list">
    <!-- 未分配节点列表 -->
    <div class="unassigned-nodes">
      <h4>未分配节点</h4>
      <el-table :data="unassignedNodes" style="width: 100%">
        <el-table-column prop="hostname" label="主机名" width="180" />
        <el-table-column prop="ip" label="IP" width="180" />
        <el-table-column prop="status" label="状态" width="180">
          <template #default="scope">
            <el-tag :type="getNodeStatusType(scope.row)" size="small">
              {{ getNodeStatusDisplay(scope.row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="scope">
            <el-button v-if="isAdmin" size="small" type="danger" @click="deleteNode(scope.row)">删除</el-button>
            <span v-else style="color: #909399; font-size: 12px;">无权限</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 已分配节点列表 -->
    <div class="assigned-nodes">
      <h4>已分配节点</h4>
      <el-table :data="assignedNodes" style="width: 100%">
        <el-table-column prop="hostname" label="主机名" width="180" />
        <el-table-column prop="ip" label="IP" width="180" />
        <el-table-column prop="cluster" label="所属集群" width="180" />
        <el-table-column prop="role" label="角色" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.role === 'MASTER' ? 'success' : 'info'">
              {{ scope.row.role === 'MASTER' ? 'MASTER' : 'BACKUP' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="isLeader" label="VIP状态" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.isLeader === 'leader' ? 'success' : 'info'">
              {{ scope.row.isLeader === 'leader' ? 'Leader' : 'Standby' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="180">
          <template #default="scope">
            <el-tag :type="getNodeStatusType(scope.row)" size="small">
              {{ getNodeStatusDisplay(scope.row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="viewNodeDetails(scope.row)">查看详情</el-button>
            <el-button size="small" @click="monitorNode(scope.row)" type="primary">监控</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 节点详情对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="60%" :fullscreen="isFullscreen">
      <div v-if="selectedNode">
        <el-tabs v-model="activeTab">
          <!-- 基本信息 -->
          <el-tab-pane label="基本信息" name="basic">
            <el-form :model="selectedNode" label-width="120px">
              <el-form-item label="主机名:">
                <span>{{ selectedNode.hostname }}</span>
              </el-form-item>
              <el-form-item label="IP:">
                <span>{{ selectedNode.ip }}</span>
              </el-form-item>
              <el-form-item label="状态:">
                <span>{{ selectedNode.status }}</span>
              </el-form-item>
              <el-form-item label="所属集群:">
                <span>{{ selectedNode.cluster }}</span>
              </el-form-item>
              <el-form-item label="角色:">
                <el-tag :type="selectedNode.role === 'MASTER' ? 'success' : 'info'">
                  {{ selectedNode.role === 'MASTER' ? 'MASTER' : 'BACKUP' }}
                </el-tag>
              </el-form-item>
              <el-form-item label="VIP状态:">
                <el-tag :type="selectedNode.isLeader === 'leader' ? 'success' : 'info'">
                  {{ selectedNode.isLeader === 'leader' ? 'Leader' : 'Standby' }}
                </el-tag>
              </el-form-item>
            </el-form>
          </el-tab-pane>
          
          <!-- 实时连接数和流量统计 -->
          <el-tab-pane label="连接与流量统计" name="connections">
            <div class="tab-header">
              <el-button @click="refreshNodeStatus" :loading="statusLoading" size="small">刷新数据</el-button>
            </div>
            <div v-if="nodeStatus && nodeStatus.real_server_status && nodeStatus.real_server_status.length > 0">
              <el-table :data="nodeStatus.real_server_status" style="width: 100%" max-height="400">
                <el-table-column prop="vip" label="VIP" width="150" />
                <el-table-column prop="vip_port" label="VIP端口" width="100" />
                <el-table-column prop="ip" label="RS IP" width="150" />
                <el-table-column prop="port" label="RS 端口" width="120" />
                <el-table-column prop="weight" label="权重" width="80" />
                <el-table-column prop="state" label="状态" width="100">
                  <template #default="scope">
                    <el-tag :type="getRsStatusType(scope.row.state)" size="small">
                      {{ getRsStatusDisplay(scope.row.state) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="service_conns" label="连接数" width="100" />
                <el-table-column prop="service_inbytes" label="输入字节" width="120">
                  <template #default="scope">
                    {{ formatBytes(scope.row.service_inbytes) }}
                  </template>
                </el-table-column>
                <el-table-column prop="service_outbytes" label="输出字节" width="120">
                  <template #default="scope">
                    {{ formatBytes(scope.row.service_outbytes) }}
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <div v-else>
              <el-alert title="暂无连接和流量统计信息" type="info" show-icon />
            </div>
          </el-tab-pane>
          
          <!-- 网络吞吐量监控 -->
          <el-tab-pane label="网络吞吐量" name="throughput">
            <div class="tab-header">
              <el-button @click="refreshNodeStatus" :loading="statusLoading" size="small">刷新数据</el-button>
            </div>
            <div v-if="nodeStatus && nodeStatus.real_server_status && nodeStatus.real_server_status.length > 0">
              <el-table :data="nodeStatus.real_server_status" style="width: 100%" max-height="400">
                <el-table-column prop="vip" label="VIP" width="150" />
                <el-table-column prop="vip_port" label="VIP端口" width="100" />
                <el-table-column prop="ip" label="RS IP" width="150" />
                <el-table-column prop="port" label="RS 端口" width="120" />
                <el-table-column prop="service_inpkts" label="输入包数" width="120" />
                <el-table-column prop="service_outpkts" label="输出包数" width="120" />
                <el-table-column prop="service_inpps" label="输入包速率(pps)" width="150" />
                <el-table-column prop="service_outpps" label="输出包速率(pps)" width="150" />
                <el-table-column prop="service_inbps" label="输入带宽(bps)" width="150" />
                <el-table-column prop="service_outbps" label="输出带宽(bps)" width="150" />
              </el-table>
            </div>
            <div v-else>
              <el-alert title="暂无网络吞吐量信息" type="info" show-icon />
            </div>
          </el-tab-pane>
          
          <!-- Keepalived状态 -->
          <el-tab-pane label="Keepalived状态" name="keepalived">
            <div class="tab-header">
              <el-button @click="refreshNodeStatus" :loading="statusLoading" size="small">刷新数据</el-button>
            </div>
            <el-form :model="nodeStatus" label-width="150px" v-if="nodeStatus">
              <el-form-item label="Keepalived运行状态:">
                <el-tag :type="nodeStatus.keepalived_running ? 'success' : 'danger'">
                  {{ nodeStatus.keepalived_running ? '运行中' : '已停止' }}
                </el-tag>
              </el-form-item>
              <el-form-item label="拥有VIP:">
                <el-tag :type="nodeStatus.has_vip ? 'success' : 'info'">
                  {{ nodeStatus.has_vip ? '是' : '否' }}
                </el-tag>
              </el-form-item>
              <el-form-item label="VRRP实例状态:" v-if="nodeStatus.vrrp_status">
                <div v-for="(status, instance) in nodeStatus.vrrp_status" :key="instance">
                  {{ instance }}: {{ status }}
                </div>
              </el-form-item>
            </el-form>
            <div v-else>
              <el-alert title="暂无Keepalived状态信息" type="info" show-icon />
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="toggleFullscreen">
            {{ isFullscreen ? '退出全屏' : '全屏' }}
          </el-button>
          <el-button @click="dialogVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElTable, ElTableColumn, ElButton, ElDialog, ElForm, ElFormItem, ElTabs, ElTabPane, ElTag, ElAlert, ElMessageBox, ElMessage } from 'element-plus'
import { nodeAPI } from '../services/api'

const router = useRouter()
const isAdmin = ref(localStorage.getItem('is_admin') === 'true')

// 节点数据
const unassignedNodes = ref([])
const assignedNodes = ref([])
const dialogVisible = ref(false)
const selectedNode = ref(null)
const nodeStatus = ref(null)
const activeTab = ref('basic')
const isFullscreen = ref(false)
const statusLoading = ref(false)

// 计算属性
const dialogTitle = computed(() => {
  return selectedNode.value ? `节点详情 - ${selectedNode.value.hostname}` : '节点详情'
})

// 获取所有节点
const fetchNodes = async () => {
  try {
    const response = await nodeAPI.getAllNodes()
    const allNodes = response.data
    
    // 分离已分配和未分配的节点
    unassignedNodes.value = allNodes.filter((node: any) => !node.cluster)
    const assigned = allNodes.filter((node: any) => node.cluster)
    
    // 为已分配节点获取agent_running状态
    const assignedWithStatus = await Promise.all(
      assigned.map(async (node: any) => {
        try {
          const statusResponse = await nodeAPI.getNodeStatus(node.cluster, node.name || node.ip)
          const statusData = statusResponse.data
          return {
            ...node,
            agent_running: statusData?.agent_running || false,
            last_update: statusData?.timestamp
          }
        } catch (error) {
          console.warn(`无法获取节点 ${node.name || node.ip} 的状态:`, error)
          return {
            ...node,
            agent_running: false,
            last_update: null
          }
        }
      })
    )
    
    assignedNodes.value = assignedWithStatus
  } catch (error) {
    console.error('获取节点列表失败:', error)
  }
}

// 查看节点详情
const viewNodeDetails = async (node: any) => {
  selectedNode.value = node
  nodeStatus.value = null
  activeTab.value = 'basic'
  isFullscreen.value = false
  
  // 如果节点已分配到集群，则获取节点状态
  if (node.cluster && node.name) {
    await fetchNodeStatus(node.cluster, node.name)
  }
  
  dialogVisible.value = true
}

// 获取节点状态
const fetchNodeStatus = async (clusterName: string, nodeName: string) => {
  statusLoading.value = true
  try {
    const response = await nodeAPI.getNodeStatus(clusterName, nodeName)
    nodeStatus.value = response.data
  } catch (error) {
    console.error('获取节点状态失败:', error)
  } finally {
    statusLoading.value = false
  }
}

// 刷新节点状态
const refreshNodeStatus = async () => {
  if (selectedNode.value && selectedNode.value.cluster && selectedNode.value.name) {
    await fetchNodeStatus(selectedNode.value.cluster, selectedNode.value.name)
  }
}

// 监控节点
const monitorNode = (node: any) => {
  // 跳转到监控页面
  router.push({
    path: '/monitor',
    query: { 
      node: node.ip,
      cluster: node.cluster
    }
  })
}

// 切换全屏
const toggleFullscreen = () => {
  isFullscreen.value = !isFullscreen.value
}

// 格式化字节数
const formatBytes = (bytes: string) => {
  const bytesNum = parseInt(bytes) || 0
  if (bytesNum === 0) return '0 B'
  
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytesNum) / Math.log(k))
  
  return parseFloat((bytesNum / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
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

// 获取节点状态标签类型（基于agent运行状态）
const getNodeStatusType = (node: any) => {
  // 根据 agent_running 状态决定颜色
  if (node.agent_running) {
    return 'success'  // 在线：绿色
  } else if (!node.cluster) {
    return 'warning'  // 未分配且离线：黄色
  } else {
    return 'danger'   // 已分配但离线：红色
  }
}

// 获取节点状态显示文本
const getNodeStatusDisplay = (node: any) => {
  // 根据 agent_running 显示在线/离线状态
  return node.agent_running ? '在线' : '离线'
}

// 删除节点
const deleteNode = async (node: any) => {
  try {
    // 确认删除
    await ElMessageBox.confirm(
      `确定要删除节点 "${node.hostname} (${node.ip})" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    // 执行删除
    await nodeAPI.deleteUnassignedNode(node.ip)
    
    // 提示成功
    ElMessage.success('节点删除成功')
    
    // 刷新节点列表
    fetchNodes()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除节点失败:', error)
      ElMessage.error(`删除节点失败: ${error.response?.data?.detail || error.message}`)
    }
  }
}

// 组件挂载时获取节点数据
fetchNodes()
</script>

<style scoped>
.node-list {
  padding: 20px;
}

.unassigned-nodes,
.assigned-nodes {
  margin-bottom: 30px;
}

.dialog-footer {
  text-align: right;
}

.tab-header {
  margin-bottom: 15px;
  text-align: right;
}

/* 确保表格在对话框中有良好的滚动体验 */
:deep(.el-dialog__body) {
  max-height: 60vh;
  overflow-y: auto;
}

/* 全屏样式 */
:deep(.el-dialog.is-fullscreen) {
  max-height: 100vh;
}

:deep(.el-dialog.is-fullscreen .el-dialog__body) {
  max-height: calc(100vh - 120px);
}
</style>