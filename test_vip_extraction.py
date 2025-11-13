#!/usr/bin/env python3
import json

# 模拟节点状态数据
node_status_data = {
    "timestamp": 1762311462.1681354,
    "node_name": "192.168.16.2",
    "cluster_name": "test",
    "keepalived_running": True,
    "has_vip": True,
    "vrrp_status": {
        "VI_192_168_16_10": "MASTER"
    },
    "real_server_status": [
        {
            "vip": "192.168.16.10",
            "vip_port": 80,
            "ip": "192.168.16.2",
            "port": 80,
            "weight": "1",
            "state": "UP"
        },
        {
            "vip": "192.168.16.10",
            "vip_port": 80,
            "ip": "192.168.16.3",
            "port": 80,
            "weight": "1",
            "state": "DOWN"
        }
    ],
    "config_vrrp_instances": [
        "VI_192_168_16_10"
    ],
    "config_real_servers": [
        {
            "vip": "192.168.16.10",
            "vip_port": "80",
            "ip": "192.168.16.2",
            "port": "80"
        },
        {
            "vip": "192.168.16.10",
            "vip_port": "80",
            "ip": "192.168.16.3",
            "port": "80"
        }
    ]
}

def extract_vip_address(status_data):
    """从节点状态数据中提取VIP地址"""
    try:
        if status_data and "config_real_servers" in status_data and len(status_data["config_real_servers"]) > 0:
            # 从配置的虚拟服务器中提取VIP地址
            config_rs = status_data["config_real_servers"][0]
            if "vip" in config_rs:
                return config_rs["vip"]
    except Exception as e:
        print(f"提取VIP地址时出错: {e}")
    return ""

# 测试提取VIP地址
vip_address = extract_vip_address(node_status_data)
print(f"提取的VIP地址: {vip_address}")

# 验证数据结构
print("\n节点状态数据结构:")
print(json.dumps(node_status_data, indent=2, ensure_ascii=False))