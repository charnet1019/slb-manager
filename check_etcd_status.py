#!/usr/bin/env python3
import json
import etcd3
import sys

def check_node_status():
    try:
        # 连接到etcd
        etcd = etcd3.client(host='localhost', port=2379)
        
        # 获取指定节点的状态信息
        status_key = "/keepalived/clusters/test/nodes/192.168.16.2/status"
        status_data = etcd.get(status_key)[0]
        
        if status_data:
            status = json.loads(status_data.decode())
            print("Node status data:")
            print(json.dumps(status, indent=2, ensure_ascii=False))
            
            # 检查real_server_status字段
            if "real_server_status" in status:
                print("\nReal server status found:")
                print(json.dumps(status["real_server_status"], indent=2, ensure_ascii=False))
                
                # 检查是否有流量统计信息
                for i, rs in enumerate(status["real_server_status"]):
                    print(f"\nRS {i+1}:")
                    print(f"  VIP: {rs.get('vip', 'N/A')}")
                    print(f"  VIP Port: {rs.get('vip_port', 'N/A')}")
                    print(f"  RS IP: {rs.get('ip', 'N/A')}")
                    print(f"  RS Port: {rs.get('port', 'N/A')}")
                    print(f"  Weight: {rs.get('weight', 'N/A')}")
                    print(f"  State: {rs.get('state', 'N/A')}")
                    
                    # 检查流量统计信息
                    has_stats = False
                    for key in rs:
                        if key.startswith('service_') or key.startswith('rs_'):
                            if not has_stats:
                                print("  Traffic Statistics:")
                                has_stats = True
                            print(f"    {key}: {rs[key]}")
                    
                    if not has_stats:
                        print("  No traffic statistics found")
            else:
                print("No real_server_status field found")
        else:
            print("No status data found for the node")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_node_status()