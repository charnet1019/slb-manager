#!/usr/bin/env python3
"""测试RS状态显示的一致性"""

import sys
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def test_rs_status():
    """测试RS状态值"""
    manager = KeepalivedManager()
    
    # 获取真实服务器状态
    rs_status = manager.get_real_server_status()
    
    print("=" * 60)
    print("RS状态测试结果")
    print("=" * 60)
    
    if rs_status:
        for i, rs in enumerate(rs_status, 1):
            print(f"\nRS #{i}:")
            print(f"  VIP: {rs.get('vip')}:{rs.get('vip_port')}")
            print(f"  Real Server: {rs.get('ip')}:{rs.get('port')}")
            print(f"  权重: {rs.get('weight')}")
            print(f"  状态: {rs.get('state')}")  # 应该是 'UP' 或 'DOWN'
            print(f"  连接数: {rs.get('service_conns', 0)}")
            
            # 验证状态值
            state = rs.get('state')
            if state in ['UP', 'DOWN']:
                print(f"  ✓ 状态值符合规范: {state}")
            else:
                print(f"  ✗ 状态值不符合规范: {state} (应该是 'UP' 或 'DOWN')")
    else:
        print("\n没有RS状态信息")
    
    print("\n" + "=" * 60)
    print("前端状态映射规则:")
    print("  'UP'   → '正常' (绿色标签)")
    print("  'DOWN' → '异常' (红色标签)")
    print("  其他   → 原始值 (灰色标签)")
    print("=" * 60)

if __name__ == "__main__":
    test_rs_status()
