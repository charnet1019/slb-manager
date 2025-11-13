#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from keepalived_config import KeepAlivedConfigManager

def debug_vip_parsing():
    """调试VIP解析功能"""
    config_path = "/etc/keepalived/keepalived.conf"
    
    if not os.path.exists(config_path):
        print(f"配置文件不存在: {config_path}")
        return
    
    # 使用keepalived-api加载配置
    config_manager = KeepAlivedConfigManager()
    result = config_manager.load_config(config_path)
    
    if not result:
        print(f"加载配置失败: {result.message}")
        return
    
    print(f"配置加载成功")
    print(f"VRRP实例列表: {list(config_manager.vrrp_instances)}")
    print(f"虚拟服务器列表: {list(config_manager.virtual_servers)}")
    
    # 获取所有VRRP实例中的虚拟IP地址
    virtual_ips = []
    for instance_name in config_manager.vrrp_instances:
        print(f"\n处理实例: {instance_name}")
        vrrp_instance = config_manager.vrrp.get_vrrp_instance(instance_name)
        if vrrp_instance:
            print(f"  实例参数数量: {len(vrrp_instance.params)}")
            for i, param in enumerate(vrrp_instance.params):
                print(f"    参数 {i}: name={getattr(param, 'name', 'N/A')}, value={getattr(param, 'value', 'N/A')}")
                if hasattr(param, 'name') and param.name == 'virtual_ipaddress':
                    # virtual_ipaddress可能是一个列表
                    if isinstance(param.value, list):
                        virtual_ips.extend(param.value)
                        print(f"      找到虚拟IP列表: {param.value}")
                    else:
                        virtual_ips.append(param.value)
                        print(f"      找到虚拟IP: {param.value}")
        else:
            print(f"  无法获取实例")
    
    print(f"\n最终虚拟IP列表: {virtual_ips}")

if __name__ == "__main__":
    debug_vip_parsing()