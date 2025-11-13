#!/usr/bin/env python3
"""
调试脚本用于查看etcd中存储的节点状态信息
"""

import sys
import os
import json

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def debug_etcd_status():
    """调试etcd中的状态信息"""
    try:
        import etcd3
        
        # 连接到etcd
        etcd = etcd3.client(host='192.168.0.10', port=2379)
        print("成功连接到etcd")
        
        # 查看test集群中192.168.16.2节点的状态
        status_key = "/keepalived/clusters/test/nodes/192.168.16.2/status"
        status_data = etcd.get(status_key)[0]
        
        if status_data:
            status_info = json.loads(status_data.decode('utf-8'))
            print(f"状态键: {status_key}")
            print("状态信息:")
            print(json.dumps(status_info, indent=2, ensure_ascii=False))
            
            # 特别检查real_server_status字段
            if "real_server_status" in status_info:
                print("\n真实服务器状态详情:")
                for i, rs in enumerate(status_info["real_server_status"]):
                    print(f"  RS {i+1}: {rs}")
            else:
                print("\n没有找到real_server_status字段")
        else:
            print(f"在etcd中没有找到状态键: {status_key}")
            
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_etcd_status()