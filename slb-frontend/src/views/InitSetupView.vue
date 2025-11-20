<template>
  <div class="init-container">
    <el-card class="init-card">
      <template #header>
        <div class="card-header">
          <h2>初始化 SLB Manager</h2>
          <p class="subtitle">首次使用，请设置管理员账户</p>
        </div>
      </template>
      
      <el-form :model="initForm" :rules="rules" ref="initFormRef" label-width="100px">
        <el-form-item label="管理员账户" prop="username">
          <el-input v-model="initForm.username" placeholder="请输入管理员用户名" />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="initForm.password"
            type="password"
            placeholder="请输入密码"
            show-password
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="initForm.confirmPassword"
            type="password"
            placeholder="请再次输入密码"
            show-password
          />
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="handleInit" :loading="loading" style="width: 100%">
            初始化并登录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElCard, ElForm, ElFormItem, ElInput, ElButton, ElMessage } from 'element-plus'
import { authAPI } from '../services/api'

const router = useRouter()
const initFormRef = ref()
const loading = ref(false)

const initForm = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const validatePassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请输入密码'))
  } else if (value.length < 6) {
    callback(new Error('密码长度不能少于 6 个字符'))
  } else {
    if (initForm.confirmPassword !== '') {
      initFormRef.value?.validateField('confirmPassword')
    }
    callback()
  }
}

const validateConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== initForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入管理员用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度在 3 到 50 个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, validator: validatePassword, trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const handleInit = async () => {
  if (!initFormRef.value) return
  
  await initFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    
    loading.value = true
    try {
      // 初始化管理员账户
      await authAPI.initAdmin(initForm.username, initForm.password)
      
      ElMessage.success('管理员账户创建成功，正在登录...')
      
      // 自动登录
      setTimeout(async () => {
        try {
          const response = await authAPI.login(initForm.username, initForm.password)
          
          // 保存token和用户信息
          localStorage.setItem('access_token', response.data.access_token)
          localStorage.setItem('username', response.data.username)
          localStorage.setItem('is_admin', String(response.data.is_admin))
          localStorage.setItem('is_super_admin', String(response.data.is_super_admin || false))
          
          ElMessage.success('登录成功')
          router.push('/')
        } catch (error: any) {
          console.error('Auto login failed:', error)
          ElMessage.warning('请手动登录')
          router.push('/login')
        }
      }, 1000)
      
    } catch (error: any) {
      console.error('Init failed:', error)
      ElMessage.error(error.response?.data?.detail || '初始化失败')
    } finally {
      loading.value = false
    }
  })
}
</script>

<style scoped>
.init-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  height: 100vh;
  width: 100vw;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  overflow-y: auto;
  margin: 0;
  padding: 0;
}

.init-card {
  width: 450px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  margin: 20px;
}

.card-header {
  text-align: center;
}

.card-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}
</style>
