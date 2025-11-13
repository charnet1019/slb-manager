#!/usr/bin/env python3
import sys
import os
import logging

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

try:
    from app.utils.keepalived_manager import KeepalivedManager
    print("Successfully imported KeepalivedManager")
except ImportError as e:
    print(f"Failed to import KeepalivedManager: {e}")
    sys.exit(1)

def test_ipvs_with_sudo():
    """测试使用sudo权限的IPVS统计信息获取"""
    print("Testing IPVS statistics retrieval with sudo...")
    
    # 检查是否以root权限运行
    if os.geteuid() != 0:
        print("This script needs to be run as root to access IPVS statistics")
        print("Please run with: sudo python3 test_ipvs_root.py")
        return
    
    # 创建KeepalivedManager实例
    manager = KeepalivedManager()
    
    # 获取真实服务器状态
    print("Getting real server status...")
    rs_status = manager.get_real_server_status()
    
    print(f"Real server status entries: {len(rs_status)}")
    for i, status in enumerate(rs_status):
        print(f"\nRS {i+1}:")
        for key, value in status.items():
            print(f"  {key}: {value}")
            
        # 检查是否有流量统计信息
        has_stats = any(key.startswith(('service_', 'rs_')) for key in status.keys())
        if has_stats:
            print("  Traffic statistics: YES")
        else:
            print("  Traffic statistics: NO")

if __name__ == "__main__":
    test_ipvs_with_sudo()