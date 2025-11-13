#!/usr/bin/env python3
"""
测试脚本用于验证是否可以通过root权限获取IPVS统计信息
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def test_ipvs_with_permissions():
    """测试在有权限的情况下获取IPVS统计信息"""
    try:
        # 导入pyroute2模块
        from pyroute2 import IPVS, IPVSService, IPVSDest
        print("成功导入pyroute2模块")
        
        # 创建IPVS实例
        ipvs = IPVS()
        print("成功创建IPVS实例")
        
        # 获取所有服务
        print("正在获取IPVS服务信息...")
        service_count = 0
        dest_count = 0
        
        for service_msg in ipvs.service('dump'):
            service = IPVSService.from_message(service_msg)
            service_count += 1
            print(f"服务 {service_count}: {service.get('addr')}:{service.get('port')}")
            
            # 检查服务是否有统计信息
            if 'stats64' in service:
                print(f"  服务统计信息 (64位): {service['stats64']}")
            elif 'stats' in service:
                print(f"  服务统计信息 (32位): {service['stats']}")
            else:
                print("  无服务统计信息")
            
            # 获取该服务下的所有真实服务器
            for dest_msg in ipvs.dest('dump', service=service):
                dest = IPVSDest.from_message(dest_msg)
                dest_count += 1
                print(f"  真实服务器 {dest_count}: {dest.get('addr')}:{dest.get('port')}")
                
                # 检查是否有统计信息
                if 'stats64' in dest:
                    print(f"    RS统计信息 (64位): {dest['stats64']}")
                elif 'stats' in dest:
                    print(f"    RS统计信息 (32位): {dest['stats']}")
                else:
                    print("    无RS统计信息")
                
        print(f"总共找到 {service_count} 个服务，{dest_count} 个真实服务器")
        
        if service_count == 0:
            print("没有找到IPVS服务，可能需要配置一些服务")
            
    except PermissionError as e:
        print(f"权限错误: {e}")
        print("访问IPVS需要root权限，请使用sudo运行此脚本")
    except ImportError as e:
        print(f"导入模块失败: {e}")
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ipvs_with_permissions()