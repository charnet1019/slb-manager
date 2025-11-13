#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def test_vip_check():
    """测试VIP检查功能"""
    manager = KeepalivedManager()
    
    # 获取本机IP地址
    local_ips = manager.get_all_local_ips()
    print(f"本机IP地址: {local_ips}")
    
    # 获取配置中的VIP地址
    vips = manager.parse_config_virtual_ips()
    print(f"配置中的VIP地址: {vips}")
    
    # 检查VIP是否存在
    has_vip = manager.check_vip_presence()
    print(f"VIP是否存在: {has_vip}")
    
    # 详细检查匹配过程
    print("\n详细匹配过程:")
    for vip in vips:
        clean_vip = vip.split('/')[0] if '/' in vip else vip
        print(f"  配置VIP: {vip} -> 清理后: {clean_vip}")
        if clean_vip in local_ips:
            print(f"    ✓ 匹配成功: {clean_vip} 在本机IP列表中")
        else:
            print(f"    ✗ 匹配失败: {clean_vip} 不在本机IP列表中")

if __name__ == "__main__":
    test_vip_check()