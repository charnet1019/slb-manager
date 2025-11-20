import { createRouter, createWebHistory } from 'vue-router'
import NodeList from '../views/NodeList.vue'
import ClusterManagement from '../views/ClusterManagement.vue'
import NodeMonitorView from '../views/NodeMonitorView.vue'
import LoginView from '../views/LoginView.vue'
import InitSetupView from '../views/InitSetupView.vue'
import UserManagement from '../views/UserManagement.vue'
import { authAPI } from '../services/api'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: LoginView,
      meta: { public: true }
    },
    {
      path: '/init-setup',
      name: 'InitSetup',
      component: InitSetupView,
      meta: { public: true }
    },
    {
      path: '/',
      name: 'NodeList',
      component: NodeList
    },
    {
      path: '/clusters',
      name: 'ClusterManagement',
      component: ClusterManagement
    },
    {
      path: '/monitor',
      name: 'NodeMonitor',
      component: NodeMonitorView
    },
    {
      path: '/users',
      name: 'UserManagement',
      component: UserManagement,
      meta: { requiresAdmin: true }
    }
  ]
})

// 导航守卫
router.beforeEach(async (to, from, next) => {
  const token = localStorage.getItem('access_token')
  const isAdmin = localStorage.getItem('is_admin') === 'true'
  
  // 检查系统是否已初始化
  if (to.path !== '/init-setup' && to.path !== '/login') {
    try {
      const response = await authAPI.checkInitStatus()
      if (!response.data.initialized) {
        next('/init-setup')
        return
      }
    } catch (error) {
      console.error('Failed to check init status:', error)
    }
  }
  
  // 公开页面，无需认证
  if (to.meta.public) {
    next()
    return
  }
  
  // 需要认证的页面
  if (!token) {
    next('/login')
    return
  }
  
  // 需要管理员权限的页面
  if (to.meta.requiresAdmin && !isAdmin) {
    alert('需要管理员权限')
    next('/')
    return
  }
  
  next()
})

export default router