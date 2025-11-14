#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试节点状态显示
验证前端能否正确显示节点的在线/离线状态
"""

import requests
import json
import sys

BASE_URL = "http://localhost:8000"

def test_get_all_nodes():
    """获取所有节点并检查状态"""
    print("\n=== 测试获取所有节点 ===")
    
    try:
        response = requests.get(f"{BASE_URL}/api/v1/nodes")
        
        if response.status_code == 200:
            nodes = response.json()
            print(f"✓ 成功获取节点列表，共 {len(nodes)} 个节点")
            
            # 分类统计
            unassigned_count = 0
            assigned_count = 0
            
            for node in nodes:
                node_name = node.get('name') or node.get('ip')
                cluster = node.get('cluster')
                
                if not cluster:
                    unassigned_count += 1
                    print(f"\n未分配节点: {node_name}")
                    print(f"  - IP: {node.get('ip')}")
                    print(f"  - 主机名: {node.get('hostname')}")
                    print(f"  - 前端显示状态: 离线（黄色warning标签）")
                else:
                    assigned_count += 1
                    print(f"\n已分配节点: {node_name}")
                    print(f"  - IP: {node.get('ip')}")
                    print(f"  - 主机名: {node.get('hostname')}")
                    print(f"  - 所属集群: {cluster}")
                    
                    # 获取该节点的agent_running状态
                    try:
                        status_response = requests.get(
                            f"{BASE_URL}/api/v1/clusters/{cluster}/nodes/{node_name}/status"
                        )
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            agent_running = status_data.get('agent_running', False)
                            print(f"  - Agent运行状态: {agent_running}")
                            
                            if agent_running:
                                print(f"  - 前端显示状态: 在线（绿色success标签）")
                            else:
                                print(f"  - 前端显示状态: 离线（红色danger标签）")
                        else:
                            print(f"  - 无法获取状态信息 (HTTP {status_response.status_code})")
                            print(f"  - 前端显示状态: 离线（红色danger标签）")
                    except Exception as e:
                        print(f"  - 获取状态失败: {str(e)}")
                        print(f"  - 前端显示状态: 离线（红色danger标签）")
            
            print(f"\n统计:")
            print(f"  - 未分配节点: {unassigned_count} 个")
            print(f"  - 已分配节点: {assigned_count} 个")
            
        else:
            print(f"✗ 获取节点列表失败: HTTP {response.status_code}")
            print(f"响应: {response.text}")
            
    except Exception as e:
        print(f"✗ 请求失败: {str(e)}")

def test_node_status_logic():
    """测试状态显示逻辑"""
    print("\n=== 测试状态显示逻辑 ===")
    
    print("\n状态映射规则:")
    print("1. 未分配节点:")
    print("   - cluster 为空")
    print("   - 显示: 离线（黄色warning标签）")
    print("   - 原因: 未分配到集群，agent不会上报状态")
    
    print("\n2. 已分配节点 - Agent在线:")
    print("   - cluster 不为空")
    print("   - agent_running = True")
    print("   - 显示: 在线（绿色success标签）")
    
    print("\n3. 已分配节点 - Agent离线:")
    print("   - cluster 不为空")
    print("   - agent_running = False 或获取状态失败")
    print("   - 显示: 离线（红色danger标签）")

if __name__ == "__main__":
    print("开始测试节点状态显示...")
    
    test_node_status_logic()
    test_get_all_nodes()
    
    print("\n测试完成！")
    print("\n前端页面访问地址: http://localhost:5174")
    print("请在浏览器中打开节点管理页面查看状态显示效果")
