import logging
import signal
import sys
import time
import json
import socket
import threading
import etcd3
from etcd3.exceptions import ConnectionFailedError
from app.core.config import settings, NODES_PREFIX, CLUSTERS_PREFIX
from app.services.config_watcher import ConfigWatcher
from app.core.exceptions import SLBAgentError, EtcdConnectionError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def signal_handler(sig, frame):
    """信号处理器，用于优雅关闭"""
    logger.info("Received signal %s, shutting down...", sig)
    sys.exit(0)

try:
    import psutil

    def get_local_ip():
        """获取本地IP地址"""
        for interface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    ip = addr.address
                    if not (ip.startswith("127.") or ip.startswith("169.254.")):
                        return ip
        return None
except ImportError:
    import subprocess

    def get_local_ip():
        """获取本地IP地址"""
        result = subprocess.run(["ip", "-4", "addr", "show"], capture_output=True, text=True)
        for line in result.stdout.splitlines():
            line = line.strip()
            if line.startswith("inet "):
                ip = line.split()[1].split("/")[0]
                if not (ip.startswith("127.") or ip.startswith("169.254.")):
                    return ip
        return None

def register_node(etcd_client):
    """
    注册节点到etcd
    """
    # 获取本机IP地址
    try:
        # 获取主机名
        hostname = socket.gethostname()
        # 获取IP地址
        ip = get_local_ip()
        if ip is None:
            ip = socket.gethostbyname(hostname)
    except Exception as e:
        logger.warning(f"Failed to get hostname or IP: {e}")
        hostname = socket.gethostname()
        ip = "127.0.0.1"
    
    # 使用IP地址作为节点键
    node_key = f"{NODES_PREFIX}/{ip}"
    
    # 检查节点是否已存在
    existing_node_data = etcd_client.get(node_key)[0]
    if existing_node_data:
        # 节点已存在，更新心跳时间和agent_running状态
        try:
            existing_node_info = json.loads(existing_node_data.decode('utf-8'))
            existing_node_info["agent_running"] = True
            existing_node_info["last_heartbeat"] = time.time()
            etcd_client.put(node_key, json.dumps(existing_node_info))
            
            status = existing_node_info.get("status", "unassigned")
            cluster = existing_node_info.get("cluster", "")
            is_watch = existing_node_info.get("is_watch", False)
            
            logger.info(f"Node {ip} heartbeat updated, status={status}, cluster={cluster}")
            
            # 如果节点已分配到集群且需要监听，则开始监听配置变化
            if status == "assigned" and cluster and is_watch:
                logger.info(f"Node {ip} already registered and assigned to cluster {cluster}, will start watching")
                return ip
            elif status == "assigned" and cluster and not is_watch:
                logger.info(f"Node {ip} assigned to cluster {cluster} but is_watch is False")
                return ip
            else:
                logger.info(f"Node {ip} exists with status {status}")
                return ip
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse existing node data for {node_key}, re-registering")
    
    # 节点信息
    node_info = {
        "hostname": hostname,
        "ip": ip,
        "status": "unassigned",
        "cluster": "",
        "is_watch": False,  # 添加is_watch字段，默认不监听
        "agent_running": True,  # agent运行状态
        "last_heartbeat": time.time()  # 心跳时间戳
    }
    
    # 注册到etcd
    etcd_client.put(node_key, json.dumps(node_info))
    logger.info(f"Node registered with IP: {ip}, hostname: {hostname}")
    return ip

def update_node_heartbeat(etcd_client, node_ip, interval=30):
    """
    定期更新节点心跳
    
    Args:
        etcd_client: etcd客户端
        node_ip: 节点IP
        interval: 心跳间隔（秒）
    """
    node_key = f"{NODES_PREFIX}/{node_ip}"
    
    while True:
        try:
            time.sleep(interval)
            
            # 获取当前节点信息
            node_data = etcd_client.get(node_key)[0]
            if node_data:
                node_info = json.loads(node_data.decode('utf-8'))
                # 更新心跳时间和agent_running状态
                node_info["agent_running"] = True
                node_info["last_heartbeat"] = time.time()
                etcd_client.put(node_key, json.dumps(node_info))
                logger.debug(f"Node {node_ip} heartbeat updated")
            else:
                logger.warning(f"Node {node_ip} not found in etcd, stopping heartbeat updates")
                break
        except Exception as e:
            logger.error(f"Error updating node heartbeat: {str(e)}")
            # 继续尝试，不中断心跳
            continue

def watch_node_assignment(etcd_client, node_ip):
    """
    监听节点分配到集群的事件
    """
    # 使用IP地址作为节点键
    node_key = f"{NODES_PREFIX}/{node_ip}"
    
    def node_assignment_handler(event):
        """处理节点分配事件"""
        logger.info(f"Node assignment change detected for key: {node_key}")
        try:
            # 获取节点信息
            node_data = etcd_client.get(node_key)[0] if etcd_client else None
            if not node_data:
                logger.warning(f"No node data found for key: {node_key}")
                return None
            
            node_info = json.loads(node_data.decode('utf-8'))
            cluster_name = node_info.get("cluster", "")
            is_watch = node_info.get("is_watch", False)
            
            if cluster_name and is_watch:
                logger.info(f"Node assigned to cluster: {cluster_name}")
                # 返回集群名称
                return cluster_name
            else:
                logger.info("Node not yet assigned to any cluster or is_watch is False")
                return None
        except Exception as e:
            logger.error(f"Error handling node assignment change: {str(e)}", exc_info=True)
            return None
    
    logger.info(f"Watching node assignment changes for key: {node_key}")
    
    # 先检查一次当前状态
    cluster_name = node_assignment_handler(None)
    if cluster_name:
        return cluster_name
    
    # 开始监听变化
    try:
        if etcd_client:
            events_iterator, cancel = etcd_client.watch(node_key)
            for event in events_iterator:
                cluster_name = node_assignment_handler(event)
                if cluster_name:
                    cancel()  # 取消监听
                    return cluster_name
        else:
            logger.error("Etcd client not available for watching node assignment")
            raise EtcdConnectionError("Etcd client not available")
    except Exception as e:
        logger.error(f"Error watching node assignment changes: {str(e)}", exc_info=True)
        raise

def handle_node_rejoin(cluster_name):
    """
    处理节点重新加入集群的逻辑
    
    Args:
        cluster_name: 集群名称
    """
    logger.info(f"Handling node rejoin for cluster: {cluster_name}")
    
    # 创建配置观察器实例
    watcher = ConfigWatcher()
    
    # 连接到etcd
    if not watcher.connect_etcd():
        raise EtcdConnectionError("Failed to connect to etcd")
    
    # 处理节点重新加入的情况
    if not watcher.handle_node_rejoin():
        logger.warning("Failed to handle node rejoin")
        return False
    
    # 开始监听配置变化
    try:
        watcher.watch_config_changes()
        logger.info("Config watching completed normally")
        return True
    except RuntimeError as e:
        if "Node removed from cluster" in str(e):
            logger.info("Node was removed from cluster during rejoin handling")
            return False
        else:
            raise
    except Exception as e:
        logger.error(f"Unexpected error in config watching during rejoin: {str(e)}")
        raise

def main():
    """主函数"""
    logger.info("Starting SLB Agent")
    logger.info(f"ETCD: {settings.ETCD_HOST}:{settings.ETCD_PORT}")
    logger.info(f"Keepalived config path: {settings.KEEPALIVED_CONFIG_PATH}")
    logger.info(f"Keepalived service name: {settings.KEEPALIVED_SERVICE_NAME}")
    logger.info(f"Status reporting interval: {settings.STATUS_REPORTING_INTERVAL}s")
    
    # 设置信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    consecutive_errors = 0
    max_consecutive_errors = 5
    heartbeat_thread = None
    
    while True:
        try:
            # 创建etcd客户端
            etcd_client = etcd3.client(host=settings.ETCD_HOST, port=settings.ETCD_PORT)
            
            # 注册节点
            node_ip = register_node(etcd_client)
            
            # 启动心跳线程（如果还没有启动）
            if heartbeat_thread is None or not heartbeat_thread.is_alive():
                heartbeat_thread = threading.Thread(
                    target=update_node_heartbeat,
                    args=(etcd_client, node_ip, 30),  # 30秒间隔
                    daemon=True  # 设置为守护线程，主程序退出时自动退出
                )
                heartbeat_thread.start()
                logger.info(f"Started heartbeat thread for node {node_ip}")
            
            # 监听节点分配
            logger.info("Waiting for node assignment to cluster...")
            cluster_name = watch_node_assignment(etcd_client, node_ip)
            if cluster_name:
                logger.info(f"Node assigned to cluster {cluster_name}, starting config watcher")
                
                # 处理节点加入集群的逻辑
                while True:
                    try:
                        success = handle_node_rejoin(cluster_name)
                        if not success:
                            logger.info("Node rejoin handling completed or node removed from cluster, going back to waiting for assignment")
                            break
                        # 如果成功处理，等待一段时间再检查
                        time.sleep(5)
                    except Exception as e:
                        logger.error(f"Error in handle_node_rejoin: {str(e)}", exc_info=True)
                        # 出现异常时等待一段时间再重试
                        time.sleep(5)
                        # 重新检查节点是否仍在集群中
                        node_key = f"{NODES_PREFIX}/{node_ip}"
                        node_data = etcd_client.get(node_key)[0] if etcd_client else None
                        if node_data:
                            node_info = json.loads(node_data.decode('utf-8'))
                            if not node_info.get("cluster") or not node_info.get("is_watch", False):
                                logger.info("Node no longer assigned to cluster, going back to waiting for assignment")
                                break
                        else:
                            logger.info("Node data not found, going back to waiting for assignment")
                            break
            
            # 重置错误计数
            consecutive_errors = 0
            
        except SLBAgentError as e:
            consecutive_errors += 1
            logger.error(f"SLB Agent error ({consecutive_errors}/{max_consecutive_errors}): {str(e)}")
            if consecutive_errors >= max_consecutive_errors:
                logger.error("Too many consecutive errors, shutting down...")
                sys.exit(1)
            time.sleep(5)  # 等待5秒后重试
        except ConnectionFailedError as e:
            consecutive_errors += 1
            logger.error(f"ETCD connection failed ({consecutive_errors}/{max_consecutive_errors}): {str(e)}")
            if consecutive_errors >= max_consecutive_errors:
                logger.error("Too many consecutive errors, shutting down...")
                sys.exit(1)
            time.sleep(5)  # 等待5秒后重试
        except Exception as e:
            consecutive_errors += 1
            logger.error(f"Unexpected error ({consecutive_errors}/{max_consecutive_errors}): {str(e)}", exc_info=True)
            if consecutive_errors >= max_consecutive_errors:
                logger.error("Too many consecutive errors, shutting down...")
                sys.exit(1)
            time.sleep(5)  # 等待5秒后重试

if __name__ == "__main__":
    main()