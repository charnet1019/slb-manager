#!/usr/bin/env python3
"""
测试脚本用于验证修复后的IPVS统计信息获取
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def test_fixed_ipvs():
    """测试修复后的IPVS统计信息获取"""
    try:
        from app.utils.keepalived_manager import KeepalivedManager
        print("成功导入KeepalivedManager")
        
        # 创建KeepalivedManager实例
        manager = KeepalivedManager()
        print("成功创建KeepalivedManager实例")
        
        # 获取真实服务器状态（包含统计信息）
        print("正在获取真实服务器状态（包含统计信息）...")
        status = manager.get_real_server_status()
        
        print(f"获取到 {len(status)} 个真实服务器状态记录")
        for i, rs_status in enumerate(status):
            print(f"  真实服务器 {i+1}:")
            print(f"    VIP: {rs_status.get('vip', 'N/A')}:{rs_status.get('vip_port', 'N/A')}")
            print(f"    RS IP: {rs_status.get('ip', 'N/A')}:{rs_status.get('port', 'N/A')}")
            print(f"    权重: {rs_status.get('weight', 'N/A')}")
            print(f"    状态: {rs_status.get('state', 'N/A')}")
            
            # 检查是否有服务统计信息
            if 'service_conns' in rs_status:
                print(f"    服务连接数: {rs_status.get('service_conns', 'N/A')}")
                print(f"    服务输入包数: {rs_status.get('service_inpkts', 'N/A')}")
                print(f"    服务输出包数: {rs_status.get('service_outpkts', 'N/A')}")
                print(f"    服务输入字节数: {rs_status.get('service_inbytes', 'N/A')}")
                print(f"    服务输出字节数: {rs_status.get('service_outbytes', 'N/A')}")
            else:
                print("    无服务统计信息")
            
            # 检查是否有真实服务器统计信息
            if 'rs_conns' in rs_status:
                print(f"    RS连接数: {rs_status.get('rs_conns', 'N/A')}")
                print(f"    RS输入包数: {rs_status.get('rs_inpkts', 'N/A')}")
                print(f"    RS输出包数: {rs_status.get('rs_outpkts', 'N/A')}")
                print(f"    RS输入字节数: {rs_status.get('rs_inbytes', 'N/A')}")
                print(f"    RS输出字节数: {rs_status.get('rs_outbytes', 'N/A')}")
                print(f"    RS连接速率: {rs_status.get('rs_cps', 'N/A')}")
                print(f"    RS输入包速率: {rs_status.get('rs_inpps', 'N/A')}")
                print(f"    RS输出包速率: {rs_status.get('rs_outpps', 'N/A')}")
                print(f"    RS输入字节速率: {rs_status.get('rs_inbps', 'N/A')}")
                print(f"    RS输出字节速率: {rs_status.get('rs_outbps', 'N/A')}")
            else:
                print("    无RS统计信息")
        
        if not status:
            print("没有获取到真实服务器状态信息")
            
        return status
            
    except ImportError as e:
        print(f"导入模块失败: {e}")
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
        
    return []

if __name__ == "__main__":
    test_fixed_ipvs()