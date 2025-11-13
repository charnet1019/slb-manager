#!/usr/bin/env python3
"""
测试脚本用于验证pyroute2是否可以获取IPVS流量统计信息
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

try:
    from pyroute2 import IPVS, IPVSService, IPVSDest
    print("成功导入pyroute2模块")
    
    # 创建IPVS实例
    ipvs = IPVS()
    print("成功创建IPVS实例")
    
    # 获取所有服务
    print("正在获取IPVS服务信息...")
    services = []
    for service_msg in ipvs.service('dump'):
        service = IPVSService.from_message(service_msg)
        services.append(service)
        print(f"服务: {service}")
        
        # 检查服务是否有统计信息
        if 'stats' in service:
            print(f"  服务统计信息 (32位): {service['stats']}")
        if 'stats64' in service:
            print(f"  服务统计信息 (64位): {service['stats64']}")
        
        # 获取该服务下的所有真实服务器
        print(f"  正在获取服务 {service.get('addr')}:{service.get('port')} 的真实服务器...")
        for dest_msg in ipvs.dest('dump', service=service):
            dest = IPVSDest.from_message(dest_msg)
            print(f"    真实服务器: {dest}")
            
            # 检查是否有统计信息
            if 'stats' in dest:
                print(f"      统计信息 (32位): {dest['stats']}")
            if 'stats64' in dest:
                print(f"      统计信息 (64位): {dest['stats64']}")
                
    if not services:
        print("没有找到IPVS服务")
        
except PermissionError as e:
    print(f"权限错误: {e}")
    print("访问IPVS需要root权限，请使用sudo运行此脚本")
except ImportError as e:
    print(f"导入模块失败: {e}")
except Exception as e:
    print(f"发生错误: {e}")
    import traceback
    traceback.print_exc()
