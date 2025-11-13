<template>
  <div class="node-monitor-view">
    <el-page-header @back="goBack" title="返回">
      <template #content>
        <span class="page-title">节点实时监控</span>
      </template>
    </el-page-header>
    
    <div class="monitor-container">
      <!-- 节点选择器 -->
      <div class="node-selector">
        <el-select 
          v-model="selectedNode" 
          placeholder="请选择要监控的节点" 
          size="large"
          filterable
          @change="onNodeChange"
        >
          <el-option
            v-for="node in assignedNodes"
            :key="node.ip"
            :label="`${node.hostname} (${node.ip})`"
            :value="node.ip"
            :disabled="!node.cluster"
          />
        </el-select>
        <el-button 
          type="primary" 
          size="large" 
          @click="refreshData"
          :loading="loading"
          :disabled="!selectedNode"
          style="margin-left: 20px;"
        >
          刷新数据
        </el-button>
      </div>
      
      <!-- 监控内容 -->
      <div v-if="selectedNode && currentNodeInfo" class="monitor-content">
        <NodeMonitor ref="nodeMonitorRef" :node-info="currentNodeInfo" />
      </div>
      
      <div v-else class="no-selection">
        <el-empty description="请选择一个节点开始监控" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElPageHeader, ElSelect, ElOption, ElButton, ElEmpty } from 'element-plus'
import { nodeAPI } from '../services/api'
import NodeMonitor from '../components/NodeMonitor.vue'

const route = useRoute()
const router = useRouter()

// 状态变量
const assignedNodes = ref<any[]>([])
const selectedNode = ref('')
const currentNodeInfo = ref<any>(null)
const loading = ref(false)
const nodeMonitorRef = ref<InstanceType<typeof NodeMonitor> | null>(null)

// 返回上一页
const goBack = () => {
  router.back()
}

// 获取所有已分配节点
const fetchAssignedNodes = async () => {
  try {
    const response = await nodeAPI.getAllNodes()
    const allNodes = response.data
    assignedNodes.value = allNodes.filter((node: any) => node.cluster)
  } catch (error) {
    console.error('获取节点列表失败:', error)
  }
}

// 节点选择变化
const onNodeChange = (nodeIp: string) => {
  const node = assignedNodes.value.find(n => n.ip === nodeIp)
  if (node) {
    currentNodeInfo.value = {
      hostname: node.hostname,
      ip: node.ip,
      cluster: node.cluster
    }
  } else {
    currentNodeInfo.value = null
  }
}

// 刷新数据
const refreshData = async () => {
  if (!selectedNode.value) return
  
  loading.value = true
  try {
    // 刷新节点列表
    await fetchAssignedNodes()
    onNodeChange(selectedNode.value)
  } finally {
    loading.value = false
  }
}

// 监听路由参数变化
watch(() => route.query, (newQuery) => {
  if (newQuery.node && assignedNodes.value.length > 0) {
    const nodeIp = newQuery.node as string
    const node = assignedNodes.value.find(n => n.ip === nodeIp)
    if (node) {
      selectedNode.value = nodeIp
      onNodeChange(nodeIp)
    }
  }
}, { deep: true })

// 组件挂载时获取节点数据
onMounted(async () => {
  await fetchAssignedNodes()
  
  // 检查路由参数
  if (route.query.node) {
    const nodeIp = route.query.node as string
    const node = assignedNodes.value.find(n => n.ip === nodeIp)
    if (node) {
      selectedNode.value = nodeIp
      onNodeChange(nodeIp)
    }
  }
})
</script>

<style scoped>
.node-monitor-view {
  padding: 20px;
  height: 100%;
  box-sizing: border-box;
}

.page-title {
  font-size: 18px;
  font-weight: 500;
}

.monitor-container {
  margin-top: 20px;
}

.node-selector {
  display: flex;
  align-items: center;
  margin-bottom: 30px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.monitor-content {
  width: 100%;
}

.no-selection {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 400px;
}
</style>