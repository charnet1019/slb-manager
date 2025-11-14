<template>
  <div class="node-monitor">
    <el-card class="monitor-card">
      <template #header>
        <div class="card-header">
          <span>节点实时监控 - {{ nodeInfo.hostname }} ({{ nodeInfo.ip }})</span>
          <el-button 
            type="primary" 
            size="small" 
            @click="handleRefresh"
            :loading="loading"
          >
            刷新
          </el-button>
        </div>
      </template>
      
      <div v-if="nodeStatus" class="monitor-content">
        <!-- 实时连接数和流量统计 -->
        <el-row :gutter="20" class="stats-section">
          <el-col :span="24">
            <h3>实时连接数和流量统计</h3>
          </el-col>
          
          <el-col :span="24" v-if="nodeStatus.real_server_status && nodeStatus.real_server_status.length > 0">
            <el-table :data="nodeStatus.real_server_status" style="width: 100%" size="small">
              <el-table-column prop="vip" label="VIP地址" width="150" />
              <el-table-column prop="vip_port" label="VIP端口" width="100" />
              <el-table-column prop="ip" label="真实服务器IP" width="150" />
              <el-table-column prop="port" label="真实服务器端口" width="120" />
              <el-table-column prop="weight" label="权重" width="80" />
              <el-table-column prop="state" label="状态" width="100">
                <template #default="scope">
                  <el-tag :type="getRsStatusType(scope.row.state)" size="small">
                    {{ getRsStatusDisplay(scope.row.state) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="service_conns" label="当前连接数" width="120" />
              <el-table-column prop="service_inbytes" label="总输入字节" width="120">
                <template #default="scope">
                  {{ formatBytes(scope.row.service_inbytes) }}
                </template>
              </el-table-column>
              <el-table-column prop="service_outbytes" label="总输出字节" width="120">
                <template #default="scope">
                  {{ formatBytes(scope.row.service_outbytes) }}
                </template>
              </el-table-column>
            </el-table>
          </el-col>
          
          <el-col :span="24" v-else>
            <el-alert title="暂无连接和流量统计信息" type="info" show-icon />
          </el-col>
        </el-row>
        
        <!-- 网络吞吐量监控 -->
        <el-row :gutter="20" class="stats-section">
          <el-col :span="24">
            <h3>网络吞吐量监控</h3>
          </el-col>
          
          <el-col :span="24" v-if="nodeStatus.real_server_status && nodeStatus.real_server_status.length > 0">
            <el-table :data="nodeStatus.real_server_status" style="width: 100%" size="small">
              <el-table-column prop="vip" label="VIP地址" width="150" />
              <el-table-column prop="vip_port" label="VIP端口" width="100" />
              <el-table-column prop="ip" label="真实服务器IP" width="150" />
              <el-table-column prop="port" label="真实服务器端口" width="120" />
              <el-table-column prop="service_inpkts" label="输入包数" width="120" />
              <el-table-column prop="service_outpkts" label="输出包数" width="120" />
              <el-table-column prop="service_inpps" label="输入包速率(pps)" width="150" />
              <el-table-column prop="service_outpps" label="输出包速率(pps)" width="150" />
              <el-table-column prop="service_inbps" label="输入带宽(bps)" width="150" />
              <el-table-column prop="service_outbps" label="输出带宽(bps)" width="150" />
            </el-table>
          </el-col>
          
          <el-col :span="24" v-else>
            <el-alert title="暂无网络吞吐量信息" type="info" show-icon />
          </el-col>
        </el-row>
        
        <!-- Keepalived状态 -->
        <el-row :gutter="20" class="stats-section">
          <el-col :span="24">
            <h3>Keepalived状态</h3>
          </el-col>
          
          <el-col :span="24">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="Keepalived运行状态">
                <el-tag :type="nodeStatus.keepalived_running ? 'success' : 'danger'">
                  {{ nodeStatus.keepalived_running ? '运行中' : '已停止' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="拥有VIP">
                <el-tag :type="nodeStatus.has_vip ? 'success' : 'info'">
                  {{ nodeStatus.has_vip ? '是' : '否' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="最后更新时间">
                {{ formatTime(nodeStatus.timestamp) }}
              </el-descriptions-item>
              <el-descriptions-item label="节点角色">
                <el-tag :type="nodeStatus.has_vip ? 'success' : 'info'">
                  {{ nodeStatus.has_vip ? 'Leader' : 'Standby' }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-col>
          
          <el-col :span="24" v-if="nodeStatus.vrrp_status && Object.keys(nodeStatus.vrrp_status).length > 0">
            <h4>VRRP实例状态</h4>
            <el-table :data="formatVrrpStatus()" style="width: 100%" size="small">
              <el-table-column prop="instance" label="实例名称" />
              <el-table-column prop="status" label="状态">
                <template #default="scope">
                  <el-tag :type="scope.row.status === 'MASTER' ? 'success' : 'warning'">
                    {{ scope.row.status }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-col>
        </el-row>
      </div>
      
      <div v-else class="no-data">
        <el-alert title="暂无监控数据" type="info" show-icon />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { ElCard, ElButton, ElTable, ElTableColumn, ElTag, ElAlert, ElRow, ElCol, ElDescriptions, ElDescriptionsItem } from 'element-plus'
import { nodeAPI } from '../services/api'

// 定义props
const props = defineProps<{
  nodeInfo: {
    hostname: string
    ip: string
    cluster: string
  }
}>()

// 状态变量
const nodeStatus = ref<any>(null)
const loading = ref(false)
const refreshInterval = ref<any>(null)

// 刷新数据
const refreshData = async () => {
  if (!props.nodeInfo.cluster || !props.nodeInfo.ip) {
    return
  }
  
  try {
    const response = await nodeAPI.getNodeStatus(props.nodeInfo.cluster, props.nodeInfo.ip)
    nodeStatus.value = response.data
  } catch (error) {
    console.error('获取节点状态失败:', error)
  }
}

// 处理刷新按钮点击事件
const handleRefresh = async () => {
  if (loading.value) return // 防止重复点击
  
  loading.value = true
  try {
    await refreshData()
  } finally {
    loading.value = false
  }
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

// 格式化时间
const formatTime = (timestamp: number) => {
  if (!timestamp) return '-'
  return new Date(timestamp * 1000).toLocaleString('zh-CN')
}

// 格式VRRP状态
const formatVrrpStatus = () => {
  if (!nodeStatus.value || !nodeStatus.value.vrrp_status) return []
  
  return Object.entries(nodeStatus.value.vrrp_status).map(([instance, status]) => ({
    instance,
    status: status as string
  }))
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

// 组件挂载时开始定时刷新
onMounted(() => {
  handleRefresh() // 立即加载数据
  // 每5秒刷新一次数据
  refreshInterval.value = setInterval(handleRefresh, 5000)
})

// 组件卸载时清理定时器
onUnmounted(() => {
  if (refreshInterval.value) {
    clearInterval(refreshInterval.value)
  }
})
</script>

<style scoped>
.node-monitor {
  width: 100%;
}

.monitor-card {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-section {
  margin-bottom: 30px;
}

.stats-section h3 {
  margin-bottom: 15px;
  color: #303133;
}

.stats-section h4 {
  margin: 15px 0;
  color: #606266;
}

.no-data {
  text-align: center;
  padding: 40px 0;
}
</style>