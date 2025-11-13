<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import 'element-plus/dist/index.css'
</script>

<template>
  <div id="app">
    <el-menu mode="horizontal" :default-active="$route.path" :router="true">
      <el-menu-item index="/">节点管理</el-menu-item>
      <el-menu-item index="/clusters">集群管理</el-menu-item>
      <el-menu-item index="/monitor">实时监控</el-menu-item>
    </el-menu>
    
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

.main-content {
  padding: 20px;
}
</style>