<script setup lang="ts">
import { RouterLink, RouterView, useRouter, useRoute } from 'vue-router'
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElDialog, ElForm, ElFormItem, ElInput, ElButton } from 'element-plus'
import { SwitchButton } from '@element-plus/icons-vue'
import 'element-plus/dist/index.css'

const router = useRouter()
const route = useRoute()
const isAdmin = ref(false)
const isSuperAdmin = ref(false)
const username = ref('')
const isLoggedIn = ref(false)
const showUserMenu = ref(false)
const changePasswordDialogVisible = ref(false)
const passwordFormRef = ref()
let hideMenuTimer: number | null = null

const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const checkAuth = () => {
  const token = localStorage.getItem('access_token')
  isLoggedIn.value = !!token
  isAdmin.value = localStorage.getItem('is_admin') === 'true'
  isSuperAdmin.value = localStorage.getItem('is_super_admin') === 'true'
  username.value = localStorage.getItem('username') || ''
}

const handleMouseEnter = () => {
  // 清除之前的定时器
  if (hideMenuTimer) {
    clearTimeout(hideMenuTimer)
    hideMenuTimer = null
  }
  showUserMenu.value = true
}

const handleMouseLeave = () => {
  // 延迟 200ms 隐藏菜单，给用户足够的时间移动鼠标
  hideMenuTimer = window.setTimeout(() => {
    showUserMenu.value = false
  }, 200)
}

const handleLogout = () => {
  localStorage.removeItem('access_token')
  localStorage.removeItem('username')
  localStorage.removeItem('is_admin')
  localStorage.removeItem('is_super_admin')
  isLoggedIn.value = false
  showUserMenu.value = false
  ElMessage.success('已退出登录')
  router.push('/login')
}

const showChangePasswordDialog = () => {
  passwordForm.oldPassword = ''
  passwordForm.newPassword = ''
  passwordForm.confirmPassword = ''
  showUserMenu.value = false
  changePasswordDialogVisible.value = true
}

const validateNewPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请输入新密码'))
  } else if (value.length < 6) {
    callback(new Error('密码长度不能少于 6 个字符'))
  } else {
    if (passwordForm.confirmPassword !== '') {
      passwordFormRef.value?.validateField('confirmPassword')
    }
    callback()
  }
}

const validateConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入新密码'))
  } else if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  oldPassword: [
    { required: true, message: '请输入原密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, validator: validateNewPassword, trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const changePassword = async () => {
  if (!passwordFormRef.value) return
  
  await passwordFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    
    try {
      const { authAPI } = await import('./services/api')
      await authAPI.changePassword(passwordForm.oldPassword, passwordForm.newPassword)
      ElMessage.success('密码修改成功')
      changePasswordDialogVisible.value = false
    } catch (error: any) {
      console.error('Change password failed:', error)
      ElMessage.error(error.response?.data?.detail || '修改密码失败')
    }
  })
}

// 监听路由变化，更新认证状态
watch(() => route.path, () => {
  checkAuth()
})

onMounted(() => {
  checkAuth()
})
</script>

<template>
  <div id="app">
    <div v-if="isLoggedIn" class="top-navbar">
      <el-menu mode="horizontal" :default-active="$route.path" :router="true" class="main-menu">
        <el-menu-item index="/">节点管理</el-menu-item>
        <el-menu-item index="/clusters">集群管理</el-menu-item>
        <el-menu-item index="/monitor">实时监控</el-menu-item>
        <el-menu-item v-if="isSuperAdmin" index="/users">用户管理</el-menu-item>
      </el-menu>
      <div class="user-section">
        <div class="user-area" @mouseenter="handleMouseEnter" @mouseleave="handleMouseLeave">
          <div class="user-info">
            <span class="username">{{ username }}</span>
            <el-tag v-if="isAdmin" size="small" type="danger">管理员</el-tag>
            <el-tag v-else size="small" type="info">普通用户</el-tag>
          </div>
          <div v-if="showUserMenu" class="user-dropdown">
            <div class="dropdown-item" @click="showChangePasswordDialog">
              <el-icon><svg viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M224 480h640a32 32 0 1 1 0 64H224a32 32 0 0 1 0-64z"/><path fill="currentColor" d="m237.248 512 265.408 265.344a32 32 0 0 1-45.312 45.312l-288-288a32 32 0 0 1 0-45.312l288-288a32 32 0 1 1 45.312 45.312L237.248 512z"/></svg></el-icon>
              <span>修改密码</span>
            </div>
            <div class="dropdown-item" @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
              <span>退出登录</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <div class="main-content">
      <RouterView />
    </div>
    
    <!-- 修改密码对话框 -->
    <el-dialog v-model="changePasswordDialogVisible" title="修改密码" width="500px">
      <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef" label-width="100px">
        <el-form-item label="原密码" prop="oldPassword">
          <el-input
            v-model="passwordForm.oldPassword"
            type="password"
            placeholder="请输入原密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="新密码" prop="newPassword">
          <el-input
            v-model="passwordForm.newPassword"
            type="password"
            placeholder="请输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input
            v-model="passwordForm.confirmPassword"
            type="password"
            placeholder="请再次输入新密码"
            show-password
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="changePasswordDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="changePassword">确认</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
#app {
  font-family: Avenir, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #2c3e50;
}

/* 顶部导航栏 */
.top-navbar {
  display: flex;
  align-items: center;
  height: 60px;
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
}

.main-menu {
  flex: 1;
  border-bottom: none;
}

/* 用户区域 */
.user-section {
  padding: 0 20px;
  height: 60px;
  display: flex;
  align-items: center;
}

.user-area {
  position: relative;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.user-area:hover .user-info {
  background-color: rgba(64, 158, 255, 0.1);
}

.username {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
}

.user-area:hover .username {
  color: #409eff;
}

/* 下拉菜单 */
.user-dropdown {
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 4px;
  min-width: 150px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  z-index: 2000;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  cursor: pointer;
  transition: background-color 0.3s;
  color: #606266;
}

.dropdown-item:hover {
  background-color: #f5f7fa;
  color: #409eff;
}

.main-content {
  padding: 20px;
  height: calc(100vh - 60px);
  overflow-y: auto;
}

/* 未登录时，main-content占满整个屏幕且不可滚动 */
#app:not(:has(.top-navbar)) .main-content {
  padding: 0;
  height: 100vh;
  overflow: hidden;
}
</style>

<style>
/* 全局样式 - 移除body默认边距 */
body, html {
  margin: 0;
  padding: 0;
  height: 100%;
}

#app {
  height: 100vh;
  display: flex;
  flex-direction: column;
}
</style>