#!/bin/bash

# 启动SLB前端应用

echo "正在启动SLB前端应用..."

# 检查是否安装了依赖
if [ ! -d "node_modules" ]; then
  echo "正在安装依赖..."
  npm install
fi

# 启动开发服务器
echo "正在启动开发服务器..."
npm run dev