import { createRouter, createWebHistory } from 'vue-router'
import NodeList from '../views/NodeList.vue'
import ClusterManagement from '../views/ClusterManagement.vue'
import NodeMonitorView from '../views/NodeMonitorView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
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
    }
  ]
})

export default router