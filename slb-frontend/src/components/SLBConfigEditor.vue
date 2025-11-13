<template>
  <div class="slb-config-editor">
    <el-form :model="configForm" label-width="120px" class="config-form">
      <!-- 全局配置部分 -->
      <el-card class="config-section">
        <template #header>
          <div class="card-header">
            <span>全局配置</span>
          </div>
        </template>
        <el-form-item label="Router ID">
          <el-input v-model="configForm.global.router_id" placeholder="默认: LVS_01" />
        </el-form-item>
        
        <!-- LVS Sync Daemon 配置 -->
        <el-form-item label="启用LVS同步">
          <el-switch 
            v-model="lvsSyncEnabled" 
            @change="toggleLvsSync"
          />
        </el-form-item>
      </el-card>

      <!-- VRRP配置部分 -->
      <el-card class="config-section">
        <template #header>
          <div class="card-header">
            <span>VRRP配置</span>
          </div>
        </template>
        <el-form-item label="State">
          <el-select v-model="configForm.vrrp.state" placeholder="请选择状态">
            <el-option label="MASTER" value="MASTER" />
            <el-option label="BACKUP" value="BACKUP" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Interface">
          <el-input v-model="configForm.vrrp.interface" placeholder="默认: enp1s0" />
        </el-form-item>
        
        <el-form-item label="Virtual Router ID">
          <el-input-number 
            v-model="configForm.vrrp.virtual_router_id" 
            :min="1" 
            :max="255" 
            placeholder="默认: 51" 
          />
        </el-form-item>
        
        <el-form-item label="Priority">
          <el-input-number 
            v-model="configForm.vrrp.priority" 
            :min="1" 
            :max="255" 
            placeholder="默认: 120" 
          />
        </el-form-item>
        
        <el-form-item label="Advert Int">
          <el-input-number 
            v-model="configForm.vrrp.advert_int" 
            :min="1" 
            :max="255" 
            placeholder="默认: 1" 
          />
        </el-form-item>
        
        <el-form-item label="Authentication">
          <el-select v-model="configForm.vrrp.authentication" placeholder="请选择认证方式">
            <el-option label="NONE" value="NONE" />
            <el-option label="PASS" value="PASS" />
          </el-select>
        </el-form-item>
        
        <el-form-item 
          v-if="configForm.vrrp.authentication === 'PASS'" 
          label="Password"
          prop="vrrp.password"
        >
          <el-input 
            v-model="configForm.vrrp.password" 
            :type="passwordVisible ? 'text' : 'password'" 
            placeholder="默认: 888888" 
          >
            <template #append>
              <el-button @click="togglePasswordVisibility">
                <el-icon>
                  <View v-if="passwordVisible" />
                  <Hide v-else />
                </el-icon>
              </el-button>
            </template>
          </el-input>
        </el-form-item>
        
        <el-form-item 
          v-if="configForm.vrrp.state === 'BACKUP'" 
          label="Nopreempt"
        >
          <el-switch v-model="configForm.vrrp.nopreempt" />
        </el-form-item>
        
        <el-form-item label="Unicast Source IP">
          <el-input 
            v-model="configForm.vrrp.unicast_src_ip" 
            placeholder="自动获取节点IP或手动输入"
          />
        </el-form-item>
        
        <el-form-item label="Unicast Peer">
          <div class="unicast-peer-input-container">
            <el-input 
              v-model="newUnicastPeer" 
              placeholder="输入对端节点IP地址" 
              @keyup.enter="addUnicastPeer"
            />
            <el-button @click="addUnicastPeer" style="margin-left: 10px;">添加</el-button>
          </div>
          <div class="unicast-peer-tags">
            <el-tag
              v-for="(peer, index) in configForm.vrrp.unicast_peer"
              :key="index"
              closable
              @close="removeUnicastPeer(index)"
              class="unicast-peer-tag"
            >
              {{ peer }}
            </el-tag>
          </div>
        </el-form-item>
        
        <el-form-item label="Virtual IP Address">
          <div class="vip-input-container">
            <el-input 
              v-model="newVip" 
              placeholder="输入VIP地址，如: 192.168.1.100/24" 
              @keyup.enter="addVip"
            />
            <el-button @click="addVip" style="margin-left: 10px;">添加</el-button>
          </div>
          <div class="vip-tags">
            <el-tag
              v-for="(vip, index) in configForm.vrrp.virtual_ipaddress"
              :key="index"
              closable
              @close="removeVip(index)"
              class="vip-tag"
            >
              {{ vip }}
            </el-tag>
          </div>
        </el-form-item>
      </el-card>

      <!-- Virtual Server和RS配置部分 -->
      <el-card class="config-section">
        <template #header>
          <div class="card-header">
            <span>Virtual Server配置</span>
          </div>
        </template>
        
        <el-form-item label="端口">
          <el-input-number 
            v-model="configForm.virtual_server.port" 
            :min="1" 
            :max="65535" 
            placeholder="请输入端口号" 
          />
        </el-form-item>
        
        <el-form-item label="Delay Loop">
          <el-input-number 
            v-model="configForm.virtual_server.delay_loop" 
            :min="1" 
            placeholder="默认: 6" 
          />
        </el-form-item>
        
        <el-form-item label="LB Algorithm">
          <el-select v-model="configForm.virtual_server.lb_algo" placeholder="请选择算法">
            <el-option label="rr" value="rr" />
            <el-option label="wrr" value="wrr" />
            <el-option label="lc" value="lc" />
            <el-option label="wlc" value="wlc" />
            <el-option label="lblc" value="lblc" />
            <el-option label="sh" value="sh" />
            <el-option label="mh" value="mh" />
            <el-option label="dh" value="dh" />
            <el-option label="fo" value="fo" />
            <el-option label="ovf" value="ovf" />
            <el-option label="lblcr" value="lblcr" />
            <el-option label="sed" value="sed" />
            <el-option label="nq" value="nq" />
            <el-option label="twos" value="twos" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Persistence Timeout">
          <el-input-number 
            v-model="configForm.virtual_server.persistence_timeout" 
            :min="0" 
            placeholder="默认: 360" 
          />
          <span class="unit">秒</span>
        </el-form-item>
        
        <el-form-item label="LB Kind">
          <el-select v-model="configForm.virtual_server.lb_kind" placeholder="请选择模式">
            <el-option label="NAT" value="NAT" />
            <el-option label="DR" value="DR" />
            <el-option label="TUN" value="TUN" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Protocol">
          <el-select v-model="configForm.virtual_server.protocol" placeholder="请选择协议">
            <el-option label="TCP" value="TCP" />
            <el-option label="UDP" value="UDP" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Alpha">
          <el-switch v-model="configForm.virtual_server.alpha" />
        </el-form-item>
        
        <el-form-item label="Quorum">
          <el-input-number 
            v-model="configForm.virtual_server.quorum" 
            :min="1" 
            placeholder="默认: 1" 
          />
        </el-form-item>
        
        <el-form-item label="Hysteresis">
          <el-input-number 
            v-model="configForm.virtual_server.hysteresis" 
            :min="0" 
            placeholder="默认: 0" 
          />
        </el-form-item>
        
        <!-- Real Server配置 -->
        <div class="rs-config-section">
          <div class="rs-header">
            <span class="rs-title">Real Server配置</span>
            <el-button type="primary" size="small" @click="showAddRsDialog">添加RS</el-button>
          </div>
          
          <!-- Real Server列表 -->
          <div class="rs-list">
            <el-table :data="configForm.rs" style="width: 100%">
              <el-table-column prop="ip" label="IP地址" width="150" />
              <el-table-column prop="port" label="端口" width="80" />
              <el-table-column prop="weight" label="权重" width="80" />
              <el-table-column prop="health_check_enabled" label="健康检查" width="100">
                <template #default="scope">
                  <el-switch v-model="scope.row.health_check_enabled" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="150">
                <template #default="scope">
                  <el-button size="small" @click="editRs(scope.$index)">编辑</el-button>
                  <el-button size="small" type="danger" @click="removeRs(scope.$index)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-card>

      <!-- 添加RS对话框 -->
      <el-dialog v-model="addRsDialogVisible" :title="editingRsIndex !== null ? '编辑Real Server' : '添加Real Server'" width="600px">
        <el-form :model="newRs" label-width="100px">
          <el-form-item label="IP地址">
            <el-input v-model="newRs.ip" placeholder="请输入IP地址" />
          </el-form-item>
          <el-form-item label="端口">
            <el-input-number 
              v-model="newRs.port" 
              :min="1" 
              :max="65535" 
              placeholder="请输入端口号" 
            />
          </el-form-item>
          <el-form-item label="权重">
            <el-input-number 
              v-model="newRs.weight" 
              :min="0" 
              placeholder="默认: 1" 
            />
          </el-form-item>
          <el-form-item label="健康检查">
            <el-switch v-model="newRs.health_check_enabled" />
          </el-form-item>
          
          <!-- 健康检查配置部分 -->
          <div v-if="newRs.health_check_enabled">
            <el-divider>健康检查配置</el-divider>
            <el-form-item label="检查类型">
              <el-select v-model="newRsHealthCheck.type" placeholder="请选择检查类型">
                <el-option label="TCP_CHECK" value="TCP" />
                <el-option label="UDP_CHECK" value="UDP" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="Connect Timeout">
              <el-input-number 
                v-model="newRsHealthCheck.connect_timeout" 
                :min="1" 
                placeholder="默认: 3" 
              />
            </el-form-item>
            
            <el-form-item label="Retry Delay">
              <el-input-number 
                v-model="newRsHealthCheck.delay_before_retry" 
                :min="1" 
                placeholder="默认: 3" 
              />
            </el-form-item>
          </div>
        </el-form>
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="addRsDialogVisible = false">取消</el-button>
            <el-button type="primary" @click="addRs">{{ editingRsIndex !== null ? '保存' : '添加' }}</el-button>
          </span>
        </template>
      </el-dialog>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, defineProps, defineEmits, watch } from 'vue'
import { 
  ElForm, 
  ElFormItem, 
  ElInput, 
  ElInputNumber, 
  ElSelect, 
  ElOption, 
  ElSwitch, 
  ElCard, 
  ElTable, 
  ElTableColumn, 
  ElTag, 
  ElButton, 
  ElDialog,
  ElIcon,
  ElDivider
} from 'element-plus'
import { View, Hide } from '@element-plus/icons-vue'

// 定义props
const props = defineProps({
  modelValue: {
    type: Object,
    required: true
  }
})

// 定义emits
const emit = defineEmits(['update:modelValue'])

// 密码可见性控制
const passwordVisible = ref(false)

const togglePasswordVisibility = () => {
  passwordVisible.value = !passwordVisible.value
}

// 表单数据
const configForm = reactive({
  global: {
    router_id: 'LVS_01',
    lvs_sync_daemon_enabled: false
  },
  vrrp: {
    state: 'MASTER',
    interface: 'enp1s0',
    virtual_router_id: 51,
    priority: 120,
    advert_int: 1,
    authentication: 'PASS',
    password: '888888',
    virtual_ipaddress: [],
    nopreempt: false,
    unicast_src_ip: '',
    unicast_peer: []
  },
  virtual_server: {
    port: null,
    delay_loop: 6,
    lb_algo: 'rr',
    lb_kind: 'DR',
    protocol: 'TCP',
    persistence_timeout: 360,
    alpha: true,
    quorum: 1,
    hysteresis: 0
  },
  rs: [],
  health_check: {
    type: 'TCP',
    connect_timeout: 3,
    delay_before_retry: 3
  }
})

// LVS同步功能控制
const lvsSyncEnabled = ref(false)

const toggleLvsSync = (enabled: boolean) => {
  configForm.global.lvs_sync_daemon_enabled = enabled
}

// 监听modelValue变化
watch(() => props.modelValue, (newVal) => {
  if (newVal) {
    Object.assign(configForm, newVal)
    // 检查是否启用了LVS同步功能
    if (newVal.global && newVal.global.lvs_sync_daemon_enabled) {
      lvsSyncEnabled.value = true
    }
  }
}, { immediate: true, deep: true })

// 监听configForm变化并emit更新
watch(configForm, (newVal) => {
  emit('update:modelValue', newVal)
}, { deep: true })

// VIP管理
const newVip = ref('')

const addVip = () => {
  if (newVip.value && !configForm.vrrp.virtual_ipaddress.includes(newVip.value)) {
    configForm.vrrp.virtual_ipaddress.push(newVip.value)
    newVip.value = ''
  }
}

const removeVip = (index: number) => {
  configForm.vrrp.virtual_ipaddress.splice(index, 1)
}

// Unicast Peer管理
const newUnicastPeer = ref('')

const addUnicastPeer = () => {
  if (newUnicastPeer.value && !configForm.vrrp.unicast_peer.includes(newUnicastPeer.value)) {
    configForm.vrrp.unicast_peer.push(newUnicastPeer.value)
    newUnicastPeer.value = ''
  }
}

const removeUnicastPeer = (index: number) => {
  configForm.vrrp.unicast_peer.splice(index, 1)
}

// RS管理
const addRsDialogVisible = ref(false)
const newRs = reactive({
  ip: '',
  port: 80,
  weight: 1,
  health_check_enabled: true
})

// 用于跟踪正在编辑的RS索引
let editingRsIndex: number | null = null

// RS健康检查配置
const newRsHealthCheck = reactive({
  type: 'TCP',
  connect_timeout: 3,
  delay_before_retry: 3
})

const showAddRsDialog = () => {
  // 重置编辑状态
  editingRsIndex = null
  newRs.ip = ''
  newRs.port = 80
  newRs.weight = 1
  newRs.health_check_enabled = true
  newRsHealthCheck.type = 'TCP'
  newRsHealthCheck.connect_timeout = 3
  newRsHealthCheck.delay_before_retry = 3
  addRsDialogVisible.value = true
}

const addRs = () => {
  if (newRs.ip) {
    // 将健康检查配置添加到RS对象中
    const rsWithHealthCheck = {
      ...newRs,
      health_check: newRs.health_check_enabled ? { ...newRsHealthCheck } : null
    }
    
    if (editingRsIndex !== null) {
      // 更新现有RS
      configForm.rs[editingRsIndex] = rsWithHealthCheck
      editingRsIndex = null
    } else {
      // 添加新RS
      configForm.rs.push(rsWithHealthCheck)
    }
    addRsDialogVisible.value = false
  }
}

const removeRs = (index: number) => {
  configForm.rs.splice(index, 1)
}

// 编辑RS
const editRs = (index: number) => {
  const rs = configForm.rs[index]
  // 填充编辑表单数据
  newRs.ip = rs.ip
  newRs.port = rs.port
  newRs.weight = rs.weight
  newRs.health_check_enabled = rs.health_check_enabled
  
  // 填充健康检查配置
  if (rs.health_check) {
    newRsHealthCheck.type = rs.health_check.type
    newRsHealthCheck.connect_timeout = rs.health_check.connect_timeout
    newRsHealthCheck.delay_before_retry = rs.health_check.delay_before_retry
  } else {
    newRsHealthCheck.type = 'TCP'
    newRsHealthCheck.connect_timeout = 3
    newRsHealthCheck.delay_before_retry = 3
  }
  
  // 保存正在编辑的RS索引
  editingRsIndex = index
  addRsDialogVisible.value = true
}

// 保存编辑的RS
const saveEditedRs = () => {
  if (newRs.ip && editingRsIndex !== null) {
    // 将健康检查配置添加到RS对象中
    const rsWithHealthCheck = {
      ...newRs,
      health_check: newRs.health_check_enabled ? { ...newRsHealthCheck } : null
    }
    
    // 更新RS列表中的项
    configForm.rs[editingRsIndex] = rsWithHealthCheck
    addRsDialogVisible.value = false
    editingRsIndex = null
  }
}

</script>

<style scoped>
.slb-config-editor {
  max-height: 70vh;
  overflow-y: auto;
}

.config-section {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.vip-input-container {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.vip-tags {
  display: flex;
  flex-wrap: nowrap;
  gap: 10px;
  overflow-x: auto;
  padding: 5px 0;
}

.vip-tag {
  margin-bottom: 5px;
  flex-shrink: 0;
}

.unicast-peer-input-container {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.unicast-peer-tags {
  display: flex;
  flex-wrap: nowrap;
  gap: 10px;
  overflow-x: auto;
  padding: 5px 0;
}

.unicast-peer-tag {
  margin-bottom: 5px;
  flex-shrink: 0;
}

/* Real Server配置区域样式 */
.rs-config-section {
  margin-top: 20px;
  padding: 15px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}

.rs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.rs-title {
  font-weight: bold;
  font-size: 16px;
}

.rs-list {
  margin-top: 10px;
}

.config-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.unit {
  margin-left: 10px;
  color: #606266;
}

/* 确保表单标签不换行 */
.config-form :deep(.el-form-item__label) {
  white-space: nowrap;
}
</style>