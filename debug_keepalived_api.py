#!/usr/bin/env python3
"""
调试脚本用于测试keepalived-api的行为
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def debug_keepalived_api():
    """调试keepalived-api"""
    try:
        from keepalived_config import KeepAlivedConfigManager
        print("成功导入KeepAlivedConfigManager")
        
        # 创建KeepAlivedConfigManager实例
        config_manager = KeepAlivedConfigManager()
        print("成功创建KeepAlivedConfigManager实例")
        
        # 加载配置文件
        config_path = "/etc/keepalived/keepalived.conf"
        if os.path.exists(config_path):
            print(f"配置文件存在: {config_path}")
            result = config_manager.load_config(config_path)
            print(f"加载配置结果: {result}")
            if result and result.ok:
                print("配置加载成功")
                
                # 检查virtual_servers属性
                print(f"virtual_servers属性: {config_manager.virtual_servers}")
                
                # 遍历所有虚拟服务器
                for vs_name in config_manager.virtual_servers:
                    print(f"虚拟服务器名称: {vs_name}")
                    # 尝试从名称中提取IP和端口
                    parts = vs_name.split('_')
                    print(f"名称分割结果: {parts}")
                    
                    # 尝试获取虚拟服务器详细信息
                    if len(parts) >= 4:
                        ip = parts[2]
                        try:
                            port = int(parts[3])
                            print(f"提取的IP: {ip}, 端口: {port}")
                            
                            # 尝试调用get_virtual_server方法
                            vs_result = config_manager.virtual_server.get_virtual_server(ip, port)
                            print(f"获取虚拟服务器结果: {vs_result}")
                            if vs_result and vs_result.ok and vs_result.data:
                                print(f"虚拟服务器数据: {vs_result.data}")
                        except ValueError as e:
                            print(f"端口转换错误: {e}")
                    else:
                        print("名称格式不符合预期")
            else:
                print(f"配置加载失败: {result.message if result else 'Unknown error'}")
        else:
            print(f"配置文件不存在: {config_path}")
            
    except ImportError as e:
        print(f"导入模块失败: {e}")
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_keepalived_api()