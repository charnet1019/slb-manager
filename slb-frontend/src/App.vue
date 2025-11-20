<script setup lang="ts">
import { RouterLink, RouterView, useRouter, useRoute } from 'vue-router'
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { SwitchButton } from '@element-plus/icons-vue'
import 'element-plus/dist/index.css'

const router = useRouter()
const route = useRoute()
const isAdmin = ref(false)
const username = ref('')
const isLoggedIn = ref(false)
const showUserMenu = ref(false)
let hideMenuTimer: number | null = null

const checkAuth = () => {
  const token = localStorage.getItem('access_token')
  isLoggedIn.value = !!token
  isAdmin.value = localStorage.getItem('is_admin') === 'true'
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
  isLoggedIn.value = false
  showUserMenu.value = false
  ElMessage.success('已退出登录')
  router.push('/login')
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
        <el-menu-item v-if="isAdmin" index="/users">用户管理</el-menu-item>
      </el-menu>
      <div class="user-section">
        <div class="user-area" @mouseenter="handleMouseEnter" @mouseleave="handleMouseLeave">
          <div class="user-info">
            <span class="username">{{ username }}</span>
            <el-tag v-if="isAdmin" size="small" type="danger">管理员</el-tag>
            <el-tag v-else size="small" type="info">普通用户</el-tag>
          </div>
          <div v-if="showUserMenu" class="user-dropdown">
            <div class="dropdown-item" @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
              <span>退出</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <div class="main-content">
      <RouterView />
    </div>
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