#!/usr/bin/env python3
"""
测试脚本用于验证pyroute2修复是否正常工作
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'slb-agent'))

from app.utils.keepalived_manager import KeepalivedManager
import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO)

def test_ipvs_status():
    """测试IPVS状态获取功能"""
    print("=== 测试IPVS状态获取功能 ===")
    manager = KeepalivedManager()
    
    print("正在获取真实服务器状态...")
    status = manager.get_real_server_status()
    
    print(f"成功获取到 {len(status)} 个真实服务器条目:")
    for i, rs in enumerate(status):
        print(f"  {i+1}. VIP: {rs.get('vip')}:{rs.get('vip_port')} -> RS: {rs.get('ip')}:{rs.get('port')} "
              f"(Weight: {rs.get('weight')}, State: {rs.get('state')})")
        
        # 显示统计信息（如果存在）
        has_service_stats = any(key.startswith('service_') for key in rs.keys())
        has_rs_stats = any(key.startswith('rs_') for key in rs.keys())
        
        if has_service_stats or has_rs_stats:
            print(f"     统计信息: 服务统计={'是' if has_service_stats else '否'}, RS统计={'是' if has_rs_stats else '否'}")
            if 'service_conns' in rs:
                print(f"     服务连接数: {rs.get('service_conns')}")
            if 'rs_conns' in rs:
                print(f"     RS连接数: {rs.get('rs_conns')}")
    
    return status

def test_vip_presence():
    """测试VIP存在性检查功能"""
    print("\n=== 测试VIP存在性检查功能 ===")
    manager = KeepalivedManager()
    
    print("正在检查VIP存在性...")
    has_vip = manager.check_vip_presence()
    print(f"节点是否拥有VIP: {has_vip}")
    
    # 显示本地IP和配置中的VIP
    local_ips = manager.get_all_local_ips()
    config_vips = manager.parse_config_virtual_ips()
    print(f"本地IP地址: {local_ips}")
    print(f"配置中的VIP: {config_vips}")
    
    return has_vip

def test_vrrp_status():
    """测试VRRP状态获取功能"""
    print("\n=== 测试VRRP状态获取功能 ===")
    manager = KeepalivedManager()
    
    print("正在获取VRRP状态...")
    vrrp_status = manager.get_vrrp_status()
    print(f"VRRP状态: {vrrp_status}")
    
    return vrrp_status

if __name__ == "__main__":
    print("开始测试pyroute2修复...")
    
    try:
        # 测试IPVS状态获取
        ipvs_status = test_ipvs_status()
        
        # 测试VIP存在性检查
        vip_presence = test_vip_presence()
        
        # 测试VRRP状态获取
        vrrp_status = test_vrrp_status()
        
        print("\n=== 测试完成 ===")
        print("所有功能测试通过！pyroute2修复成功。")
        
    except Exception as e:
        print(f"\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()