#!/usr/bin/env python3
"""
详细测试脚本用于调试IPVS统计信息获取
"""

import sys
import os
import logging

# 配置日志
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def test_detailed_ipvs():
    """详细测试IPVS统计信息获取"""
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
            service_count += 1
            service = IPVSService.from_message(service_msg)
            print(f"服务 {service_count}:")
            print(f"  VIP地址: {service.get('addr')}:{service.get('port')}")
            
            # 检查统计信息
            if 'stats' in service:
                stats = service['stats']
                if 'attrs' in stats:
                    attrs = dict(stats['attrs'])
                    print(f"  服务统计信息 (32位):")
                    print(f"    连接数: {attrs.get('IPVS_STATS_ATTR_CONNS', 0)}")
                    print(f"    输入包数: {attrs.get('IPVS_STATS_ATTR_INPKTS', 0)}")
                    print(f"    输出包数: {attrs.get('IPVS_STATS_ATTR_OUTPKTS', 0)}")
                    print(f"    输入字节数: {attrs.get('IPVS_STATS_ATTR_INBYTES', 0)}")
                    print(f"    输出字节数: {attrs.get('IPVS_STATS_ATTR_OUTBYTES', 0)}")
            if 'stats64' in service:
                stats64 = service['stats64']
                if 'attrs' in stats64:
                    attrs = dict(stats64['attrs'])
                    print(f"  服务统计信息 (64位):")
                    print(f"    连接数: {attrs.get('IPVS_STATS_ATTR_CONNS', 0)}")
                    print(f"    输入包数: {attrs.get('IPVS_STATS_ATTR_INPKTS', 0)}")
                    print(f"    输出包数: {attrs.get('IPVS_STATS_ATTR_OUTPKTS', 0)}")
                    print(f"    输入字节数: {attrs.get('IPVS_STATS_ATTR_INBYTES', 0)}")
                    print(f"    输出字节数: {attrs.get('IPVS_STATS_ATTR_OUTBYTES', 0)}")
            
            # 获取该服务下的所有真实服务器
            for dest_msg in ipvs.dest('dump', service=service):
                dest_count += 1
                dest = IPVSDest.from_message(dest_msg)
                print(f"  真实服务器 {dest_count}:")
                print(f"    RS地址: {dest.get('addr')}:{dest.get('port')}")
                print(f"    权重: {dest.get('weight', 0)}")
                
                # 检查统计信息
                if 'stats' in dest:
                    stats = dest['stats']
                    if 'attrs' in stats:
                        attrs = dict(stats['attrs'])
                        print(f"    RS统计信息 (32位):")
                        print(f"      连接数: {attrs.get('IPVS_STATS_ATTR_CONNS', 0)}")
                        print(f"      输入包数: {attrs.get('IPVS_STATS_ATTR_INPKTS', 0)}")
                        print(f"      输出包数: {attrs.get('IPVS_STATS_ATTR_OUTPKTS', 0)}")
                        print(f"      输入字节数: {attrs.get('IPVS_STATS_ATTR_INBYTES', 0)}")
                        print(f"      输出字节数: {attrs.get('IPVS_STATS_ATTR_OUTBYTES', 0)}")
                if 'stats64' in dest:
                    stats64 = dest['stats64']
                    if 'attrs' in stats64:
                        attrs = dict(stats64['attrs'])
                        print(f"    RS统计信息 (64位):")
                        print(f"      连接数: {attrs.get('IPVS_STATS_ATTR_CONNS', 0)}")
                        print(f"      输入包数: {attrs.get('IPVS_STATS_ATTR_INPKTS', 0)}")
                        print(f"      输出包数: {attrs.get('IPVS_STATS_ATTR_OUTPKTS', 0)}")
                        print(f"      输入字节数: {attrs.get('IPVS_STATS_ATTR_INBYTES', 0)}")
                        print(f"      输出字节数: {attrs.get('IPVS_STATS_ATTR_OUTBYTES', 0)}")
                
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
    test_detailed_ipvs()