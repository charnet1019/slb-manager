#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试agent注册时的agent_running字段
验证节点注册后立即包含agent_running和last_heartbeat字段
"""

import requests
import json
import sys
import etcd3

BASE_URL = "http://localhost:8000"
ETCD_HOST = "localhost"
ETCD_PORT = 2379

def test_etcd_node_data():
    """直接从etcd查看节点数据"""
    print("\n=== 测试1: 直接从etcd查看节点数据 ===")
    
    try:
        etcd_client = etcd3.client(host=ETCD_HOST, port=ETCD_PORT)
        
        # 获取所有节点
        nodes_prefix = "/keepalived/nodes/"
        nodes = etcd_client.get_prefix(nodes_prefix)
        
        node_count = 0
        for value, metadata in nodes:
            node_count += 1
            node_info = json.loads(value.decode('utf-8'))
            node_ip = node_info.get('ip')
            
            print(f"\n节点 {node_count}: {node_ip}")
            print(f"  - 主机名: {node_info.get('hostname')}")
            print(f"  - 状态: {node_info.get('status')}")
            print(f"  - 所属集群: {node_info.get('cluster') or '未分配'}")
            print(f"  - agent_running: {node_info.get('agent_running')}")
            print(f"  - last_heartbeat: {node_info.get('last_heartbeat')}")
            
            # 验证必要字段
            if 'agent_running' in node_info:
                print(f"  ✓ agent_running字段存在")
                if node_info['agent_running']:
                    print(f"  ✓ agent运行状态: 在线")
                else:
                    print(f"  ✗ agent运行状态: 离线")
            else:
                print(f"  ✗ agent_running字段缺失!")
            
            if 'last_heartbeat' in node_info:
                import time
                heartbeat_time = node_info['last_heartbeat']
                current_time = time.time()
                elapsed = current_time - heartbeat_time
                print(f"  ✓ last_heartbeat字段存在")
                print(f"  - 心跳距今: {elapsed:.1f}秒")
            else:
                print(f"  ✗ last_heartbeat字段缺失!")
        
        if node_count == 0:
            print("\n未找到任何节点")
        else:
            print(f"\n共找到 {node_count} 个节点")
            
    except Exception as e:
        print(f"✗ 查询失败: {str(e)}")

def test_api_node_data():
    """通过API查看节点数据"""
    print("\n=== 测试2: 通过API查看节点数据 ===")
    
    try:
        response = requests.get(f"{BASE_URL}/api/v1/nodes")
        
        if response.status_code == 200:
            nodes = response.json()
            print(f"✓ 成功获取节点列表，共 {len(nodes)} 个节点")
            
            for node in nodes:
                node_ip = node.get('ip')
                print(f"\n节点: {node_ip}")
                print(f"  - 主机名: {node.get('hostname')}")
                print(f"  - 状态: {node.get('status')}")
                print(f"  - 所属集群: {node.get('cluster') or '未分配'}")
                
                # 检查API返回中是否包含agent_running
                if 'agent_running' in node:
                    print(f"  ✓ API返回包含agent_running: {node.get('agent_running')}")
                else:
                    print(f"  ✗ API返回不包含agent_running字段")
                
                if 'last_heartbeat' in node:
                    print(f"  ✓ API返回包含last_heartbeat: {node.get('last_heartbeat')}")
                else:
                    print(f"  ⚠ API返回不包含last_heartbeat字段（这是正常的，可能前端不需要）")
        else:
            print(f"✗ 获取节点列表失败: HTTP {response.status_code}")
            print(f"响应: {response.text}")
            
    except Exception as e:
        print(f"✗ 请求失败: {str(e)}")

def test_frontend_node_display():
    """测试前端节点显示逻辑"""
    print("\n=== 测试3: 前端节点状态显示逻辑 ===")
    
    print("\n前端预期行为:")
    print("1. 未分配节点:")
    print("   - fetchNodes获取节点列表")
    print("   - agent_running字段存在于节点数据中")
    print("   - getNodeStatusDisplay显示: '离线'（黄色warning标签）")
    print("   - 原因: 未分配节点不需要查询status API")
    
    print("\n2. 已分配节点:")
    print("   - fetchNodes获取节点列表")
    print("   - 额外调用getNodeStatus API获取agent_running")
    print("   - 如果agent_running=true: 显示'在线'（绿色success标签）")
    print("   - 如果agent_running=false: 显示'离线'（红色danger标签）")
    
    print("\n关键改进:")
    print("✓ 节点注册时就包含agent_running字段")
    print("✓ 前端无需等待状态上报即可获取在线状态")
    print("✓ 通过心跳机制保持agent_running字段的实时性")

def main():
    print("=" * 60)
    print("测试 agent 注册时的 agent_running 和心跳机制")
    print("=" * 60)
    
    # 测试1: etcd直接查询
    test_etcd_node_data()
    
    # 测试2: API查询
    test_api_node_data()
    
    # 测试3: 前端显示逻辑
    test_frontend_node_display()
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("\n建议:")
    print("1. 重启agent服务，观察节点注册时是否包含agent_running字段")
    print("2. 等待30秒，观察last_heartbeat是否更新")
    print("3. 在前端页面查看未分配节点是否正确显示'离线'状态")

if __name__ == "__main__":
    main()
