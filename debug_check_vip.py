#!/usr/bin/env python3

import sys
import os
import json
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def debug_check_vip():
    """调试VIP检查功能"""
    manager = KeepalivedManager()
    
    # 检查VIP是否存在
    has_vip = manager.check_vip_presence()
    
    print(f"has_vip: {has_vip}")
    
    # 获取详细信息
    local_ips = manager.get_all_local_ips()
    vips = manager.parse_config_virtual_ips()
    
    print(f"本地IP地址: {local_ips}")
    print(f"配置中的VIP地址: {vips}")
    
    # 详细匹配过程
    print("\n详细匹配过程:")
    for vip in vips:
        clean_vip = vip.split('/')[0] if '/' in vip else vip
        print(f"  配置VIP: {vip} -> 清理后: {clean_vip}")
        if clean_vip in local_ips:
            print(f"    ✓ 匹配成功: {clean_vip} 在本地IP列表中")
        else:
            print(f"    ✗ 匹配失败: {clean_vip} 不在本地IP列表中")
    
    # 生成完整的状态信息
    status_info = {
        "keepalived_running": manager.is_running(),
        "has_vip": has_vip,
    }
    
    print(f"\n完整状态信息: {json.dumps(status_info, indent=2)}")

if __name__ == "__main__":
    debug_check_vip()