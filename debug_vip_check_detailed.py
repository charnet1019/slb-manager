#!/usr/bin/env python3

import sys
import os
import json
import time
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def debug_vip_check_detailed():
    """详细调试VIP检查功能"""
    manager = KeepalivedManager()
    
    print("=== 详细调试VIP检查 ===")
    
    # 1. 获取本机IP地址
    print("1. 获取本机IP地址:")
    local_ips = manager.get_all_local_ips()
    print(f"   本机IP地址: {local_ips}")
    
    # 2. 检查配置文件是否存在
    print(f"2. 检查配置文件是否存在: {manager.config_path}")
    config_exists = os.path.exists(manager.config_path)
    print(f"   配置文件存在: {config_exists}")
    
    if not config_exists:
        print("   配置文件不存在，无法继续检查")
        return
    
    # 3. 读取配置文件内容
    print("3. 读取配置文件内容:")
    try:
        with open(manager.config_path, 'r') as f:
            config_content = f.read()
        print(f"   配置文件内容:\n{config_content}")
    except Exception as e:
        print(f"   读取配置文件失败: {e}")
        return
    
    # 4. 解析配置中的VIP地址
    print("4. 解析配置中的VIP地址:")
    vips = manager.parse_config_virtual_ips()
    print(f"   配置中的VIP地址: {vips}")
    
    # 5. 详细检查匹配过程
    print("5. 详细匹配过程:")
    for i, vip in enumerate(vips):
        clean_vip = vip.split('/')[0] if '/' in vip else vip
        print(f"   VIP {i+1}: {vip} -> 清理后: {clean_vip}")
        if clean_vip in local_ips:
            print(f"     ✓ 匹配成功: {clean_vip} 在本机IP列表中")
        else:
            print(f"     ✗ 匹配失败: {clean_vip} 不在本机IP列表中")
    
    # 6. 检查VIP是否存在（多次检查）
    print("6. 检查VIP是否存在（多次检查）:")
    for i in range(5):
        has_vip = manager._single_vip_check()
        print(f"   第{i+1}次检查结果: {has_vip}")
        time.sleep(0.05)
    
    # 7. 最终检查结果
    print("7. 最终检查结果:")
    has_vip = manager.check_vip_presence()
    print(f"   VIP是否存在: {has_vip}")
    
    # 8. 生成完整的状态信息
    print("8. 生成完整的状态信息:")
    status_info = {
        "timestamp": time.time(),
        "keepalived_running": manager.is_running(),
        "has_vip": has_vip,
        "local_ips": local_ips,
        "config_vips": vips
    }
    
    print(f"   完整状态信息: {json.dumps(status_info, indent=2, ensure_ascii=False)}")

if __name__ == "__main__":
    debug_vip_check_detailed()