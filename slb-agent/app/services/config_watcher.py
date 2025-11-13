import json
import etcd3
import logging
import time
from typing import Optional, Callable
from app.core.config import settings, CLUSTER_CONFIG, CLUSTER_NODES, NODES_PREFIX
from app.core.exceptions import EtcdConnectionError
from app.utils.keepalived_manager import KeepalivedManager
import socket
import threading
import os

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

logger = logging.getLogger(__name__)

class ConfigWatcher:
    """配置观察器，用于监听etcd中的配置变化"""
    
    def __init__(self):
        self.etcd_client: Optional[etcd3.Etcd3Client] = None
        self.keepalived_manager = KeepalivedManager()
        
        # 使用本机IP地址作为节点名
        self.node_name = get_local_ip()
        if not self.node_name:
            self.node_name = socket.gethostbyname(socket.gethostname())
            
        # 初始化集群名称为空
        self.cluster_name = None
            
        # 构造watch_key和status_key（即使集群名称不存在也构造，以便后续更新）
        self.watch_key = ""
        self.status_key = ""
            
        self.is_watching = False
        self.status_reporting_interval = settings.STATUS_REPORTING_INTERVAL  # 使用配置中的间隔
        self.last_status_report = 0
        self.status_thread = None
        self.status_thread_running = False
    
    def connect_etcd(self) -> bool:
        """
        连接到etcd服务器
        
        Returns:
            bool: 是否连接成功
        """
        try:
            self.etcd_client = etcd3.client(
                host=settings.ETCD_HOST,
                port=settings.ETCD_PORT
            )
            # 测试连接
            self.etcd_client.status()
            logger.info(f"Connected to etcd at {settings.ETCD_HOST}:{settings.ETCD_PORT}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to etcd: {str(e)}")
            raise EtcdConnectionError(f"Failed to connect to etcd: {str(e)}")
    
    def report_status(self):
        """上报节点状态到etcd"""
        current_time = time.time()
        if current_time - self.last_status_report < self.status_reporting_interval:
            return
        
        # 如果没有集群名称，则不上报状态
        if not self.cluster_name:
            logger.debug("No cluster name provided, not reporting status")
            return
            
        # 检查etcd客户端是否存在
        if not self.etcd_client:
            logger.warning("Etcd client not available, not reporting status")
            return
            
        try:
            # 检查节点是否仍然属于当前集群且需要监听
            if self.cluster_name:
                node_key = f"{NODES_PREFIX}/{self.node_name}"
                node_result = self.etcd_client.get(node_key)
                if node_result and node_result[0]:
                    node_data = node_result[0]
                    node_info = json.loads(node_data.decode('utf-8'))
                    # 如果节点不再属于当前集群或不需要监听，则停止报告状态
                    if node_info.get("cluster") != self.cluster_name or not node_info.get("is_watch", False):
                        logger.info(f"Node no longer belongs to cluster {self.cluster_name} or is_watch is False, stopping status reporting")
                        self.stop_watching()
                        return
                else:
                    # 节点信息不存在，停止报告状态
                    logger.info("Node data not found, stopping status reporting")
                    self.stop_watching()
                    return
            else:
                # 如果集群名称为空，停止报告状态
                logger.debug("No cluster name provided, not reporting status")
                return
            
            # 检查etcd中是否有配置，如果有则应用配置
            config_result = self.etcd_client.get(self.watch_key) if self.etcd_client else None
            if config_result and config_result[0]:
                config_data = config_result[0]
                config_content = config_data.decode('utf-8')
                
                # 如果配置不为空，则写入配置文件并重启服务
                if config_content.strip():
                    # 写入配置文件
                    if self.keepalived_manager.write_config(config_content):
                        logger.debug("Configuration written to keepalived config file for status reporting")
                        # 重启服务以应用配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.debug("Keepalived service restarted with configuration for status reporting")
                            else:
                                logger.error("Failed to restart keepalived service with configuration for status reporting")
                        else:
                            logger.debug("Keepalived service is not running, no need to restart for status reporting")
                    else:
                        logger.error("Failed to write configuration to keepalived config file for status reporting")
                else:
                    # 配置为空，清空本地配置
                    if self.keepalived_manager.write_config(""):
                        logger.debug("Empty configuration written to keepalived config file for status reporting")
                        # 重启服务以应用空配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.debug("Keepalived service restarted with empty configuration for status reporting")
                            else:
                                logger.error("Failed to restart keepalived service with empty configuration for status reporting")
                        else:
                            logger.debug("Keepalived service is not running, no need to restart for status reporting")
                    else:
                        logger.error("Failed to write empty configuration to keepalived config file for status reporting")
            else:
                # etcd中没有配置，清空本地配置
                if self.keepalived_manager.write_config(""):
                    logger.debug("Empty configuration written to keepalived config file due to missing etcd key for status reporting")
                    # 重启服务以应用空配置
                    if self.keepalived_manager.is_running():
                        if self.keepalived_manager.restart_service():
                            logger.debug("Keepalived service restarted with empty configuration due to missing etcd key for status reporting")
                        else:
                            logger.error("Failed to restart keepalived service with empty configuration due to missing etcd key for status reporting")
                    else:
                        logger.debug("Keepalived service is not running, no need to restart for status reporting")
                else:
                    logger.error("Failed to write empty configuration to keepalived config file due to missing etcd key for status reporting")
            
            # 检查节点是否有VIP地址
            has_vip = self.keepalived_manager.check_vip_presence()
            
            # 增加状态稳定性检查：如果当前状态与上次状态不同，缩短下次报告间隔
            if hasattr(self, '_last_has_vip') and self._last_has_vip != has_vip:
                # 状态发生变化，下次报告应该更快
                self.last_status_report = current_time - (self.status_reporting_interval * 0.7)
                logger.info(f"VIP status changed from {self._last_has_vip} to {has_vip}, accelerating next report")
            
            # 记录当前状态用于下次比较
            self._last_has_vip = has_vip
            
            # 收集状态信息
            real_server_status = self.keepalived_manager.get_real_server_status()
            
            # 记录详细的统计信息获取情况
            if real_server_status:
                logger.info(f"Successfully retrieved {len(real_server_status)} real server status entries")
                for i, rs in enumerate(real_server_status):
                    has_stats = any(key.startswith(('service_', 'rs_')) for key in rs.keys())
                    logger.info(f"RS {i+1}: IP={rs.get('ip')}, Port={rs.get('port')}, HasStats={has_stats}")
            else:
                logger.warning("No real server status entries retrieved")
            
            status_info = {
                "timestamp": current_time,
                "node_name": self.node_name,
                "cluster_name": self.cluster_name,
                "keepalived_running": self.keepalived_manager.is_running(),
                "has_vip": has_vip,  # 添加VIP状态
                "vrrp_status": self.keepalived_manager.get_vrrp_status(),
                "real_server_status": real_server_status,
                "config_vrrp_instances": self.keepalived_manager.parse_config_vrrp_instances(),
                "config_real_servers": self.keepalived_manager.parse_config_real_servers()
            }
            
            # 上报到etcd
            if self.etcd_client and self.status_key:
                self.etcd_client.put(self.status_key, json.dumps(status_info))
                logger.debug(f"Status reported to {self.status_key}")
            self.last_status_report = current_time
            
        except Exception as e:
            logger.error(f"Failed to report status: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
    
    def _status_reporting_worker(self):
        """状态报告工作线程"""
        while self.status_thread_running:
            try:
                self.report_status()
                # 检查在report_status中是否停止了线程
                if not self.status_thread_running:
                    return
            except Exception as e:
                logger.error(f"Error in status reporting worker: {str(e)}")
            
            # 等待下一次报告，即使report_status因为节流机制没有实际执行
            # 在等待期间也要检查线程是否应该继续运行
            wait_time = self.status_reporting_interval / 3
            steps = int(wait_time / 0.5)  # 每0.5秒检查一次
            for _ in range(steps):
                if not self.status_thread_running:
                    return
                time.sleep(0.5)

    def start_status_reporting(self):
        """启动状态报告线程"""
        # 如果线程已在运行，先停止它
        if self.status_thread and self.status_thread.is_alive():
            self.stop_status_reporting()
        
        # 创建并启动新线程
        self.status_thread_running = True
        self.status_thread = threading.Thread(target=self._status_reporting_worker, daemon=True)
        self.status_thread.start()
        logger.info("Status reporting thread started")

    def stop_status_reporting(self):
        """停止状态报告线程"""
        self.status_thread_running = False
        # 不要在线程内部等待自身结束，避免"cannot join current thread"错误
        # 线程会在_worker函数中检查status_thread_running标志并自行退出
        if self.status_thread and self.status_thread.is_alive() and self.status_thread.ident != threading.current_thread().ident:
            self.status_thread.join(timeout=1.0)  # 等待最多1秒
        logger.info("Status reporting thread stopped")

    def stop_watching(self):
        """停止监听配置变化"""
        self.is_watching = False
        self.stop_status_reporting()
        
        # 删除状态信息
        try:
            if self.etcd_client and self.status_key:
                self.etcd_client.delete(self.status_key)
                logger.info(f"Deleted status key: {self.status_key}")
        except Exception as e:
            logger.warning(f"Failed to delete status key {self.status_key}: {str(e)}")
        
        # 清空keepalived配置
        try:
            if self.keepalived_manager:
                # 写入空配置以清空keepalived
                if self.keepalived_manager.write_config(""):
                    logger.info("Cleared keepalived configuration")
                    # 重启服务以应用空配置
                    if self.keepalived_manager.is_running():
                        if self.keepalived_manager.restart_service():
                            logger.info("Keepalived service restarted with empty configuration")
                        else:
                            logger.error("Failed to restart keepalived service with empty configuration")
                    else:
                        logger.info("Keepalived service is not running, no need to restart")
                else:
                    logger.error("Failed to clear keepalived configuration")
        except Exception as e:
            logger.error(f"Failed to clear keepalived configuration: {str(e)}")
        
        # 重置状态
        self.last_status_report = 0
        self.cluster_name = None
        self.watch_key = ""
        self.status_key = ""
        
        logger.info("Stopped watching configuration changes")

    def force_report_status(self):
        """强制上报节点状态到etcd，不考虑时间间隔限制"""
        logger.info("Forcing status report")
        
        # 如果没有集群名称，则不上报状态
        if not self.cluster_name:
            logger.debug("No cluster name provided, not reporting status")
            return
            
        # 检查etcd客户端是否存在
        if not self.etcd_client:
            logger.warning("Etcd client not available, not reporting status")
            return
            
        try:
            # 检查节点是否仍然属于当前集群且需要监听
            if self.cluster_name:
                node_key = f"{NODES_PREFIX}/{self.node_name}"
                node_result = self.etcd_client.get(node_key)
                if node_result and node_result[0]:
                    node_data = node_result[0]
                    node_info = json.loads(node_data.decode('utf-8'))
                    # 如果节点不再属于当前集群或不需要监听，则停止报告状态
                    if node_info.get("cluster") != self.cluster_name or not node_info.get("is_watch", False):
                        logger.info(f"Node no longer belongs to cluster {self.cluster_name} or is_watch is False, stopping status reporting")
                        self.stop_watching()
                        return
                else:
                    # 节点信息不存在，停止报告状态
                    logger.info("Node data not found, stopping status reporting")
                    self.stop_watching()
                    return
            else:
                # 如果集群名称为空，停止报告状态
                logger.debug("No cluster name provided, not reporting status")
                return
            
            # 检查etcd中是否有配置，如果有则应用配置
            config_result = self.etcd_client.get(self.watch_key) if self.etcd_client else None
            if config_result and config_result[0]:
                config_data = config_result[0]
                config_content = config_data.decode('utf-8')
                
                # 如果配置不为空，则写入配置文件并重启服务
                if config_content.strip():
                    # 写入配置文件
                    if self.keepalived_manager.write_config(config_content):
                        logger.info("Configuration written to keepalived config file for status reporting")
                        # 重启服务以应用配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.info("Keepalived service restarted with configuration for status reporting")
                            else:
                                logger.error("Failed to restart keepalived service with configuration for status reporting")
                        else:
                            logger.info("Keepalived service is not running, no need to restart for status reporting")
                    else:
                        logger.error("Failed to write configuration to keepalived config file for status reporting")
                else:
                    # 配置为空，清空本地配置
                    if self.keepalived_manager.write_config(""):
                        logger.info("Empty configuration written to keepalived config file for status reporting")
                        # 重启服务以应用空配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.info("Keepalived service restarted with empty configuration for status reporting")
                            else:
                                logger.error("Failed to restart keepalived service with empty configuration for status reporting")
                        else:
                            logger.info("Keepalived service is not running, no need to restart for status reporting")
                    else:
                        logger.error("Failed to write empty configuration to keepalived config file for status reporting")
            else:
                # etcd中没有配置，清空本地配置
                if self.keepalived_manager.write_config(""):
                    logger.info("Empty configuration written to keepalived config file due to missing etcd key for status reporting")
                    # 重启服务以应用空配置
                    if self.keepalived_manager.is_running():
                        if self.keepalived_manager.restart_service():
                            logger.info("Keepalived service restarted with empty configuration due to missing etcd key for status reporting")
                        else:
                            logger.error("Failed to restart keepalived service with empty configuration due to missing etcd key for status reporting")
                    else:
                        logger.info("Keepalived service is not running, no need to restart for status reporting")
                else:
                    logger.error("Failed to write empty configuration to keepalived config file due to missing etcd key for status reporting")
            
            # 检查节点是否有VIP地址
            has_vip = self.keepalived_manager.check_vip_presence()
            
            # 记录当前状态用于下次比较
            self._last_has_vip = has_vip
            
            # 收集状态信息
            real_server_status = self.keepalived_manager.get_real_server_status()
            
            # 记录详细的统计信息获取情况
            if real_server_status:
                logger.info(f"Successfully retrieved {len(real_server_status)} real server status entries")
                for i, rs in enumerate(real_server_status):
                    has_stats = any(key.startswith(('service_', 'rs_')) for key in rs.keys())
                    logger.info(f"RS {i+1}: IP={rs.get('ip')}, Port={rs.get('port')}, HasStats={has_stats}")
            else:
                logger.warning("No real server status entries retrieved")
            
            current_time = time.time()
            status_info = {
                "timestamp": current_time,
                "node_name": self.node_name,
                "cluster_name": self.cluster_name,
                "keepalived_running": self.keepalived_manager.is_running(),
                "has_vip": has_vip,  # 添加VIP状态
                "vrrp_status": self.keepalived_manager.get_vrrp_status(),
                "real_server_status": real_server_status,
                "config_vrrp_instances": self.keepalived_manager.parse_config_vrrp_instances(),
                "config_real_servers": self.keepalived_manager.parse_config_real_servers()
            }
            
            # 上报到etcd
            if self.etcd_client and self.status_key:
                self.etcd_client.put(self.status_key, json.dumps(status_info))
                logger.info(f"Status reported to {self.status_key}: has_vip={has_vip}, keepalived_running={self.keepalived_manager.is_running()}")
                # 添加详细的VIP状态信息到日志
                local_ips = self.keepalived_manager.get_all_local_ips()
                config_vips = self.keepalived_manager.parse_config_virtual_ips()
                logger.info(f"VIP check details - Local IPs: {local_ips}, Config VIPs: {config_vips}")
                # 确保状态报告成功后更新最后报告时间
                self.last_status_report = current_time
            else:
                logger.warning("Etcd client or status key not available for status reporting")
            
        except Exception as e:
            logger.error(f"Failed to force report status: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")

    def initialize_watching(self):
        """
        初始化监听配置
        
        Returns:
            bool: 是否成功初始化监听
        """
        if not self.etcd_client:
            raise EtcdConnectionError("Etcd client not connected")
        
        # 检查节点是否已经被分配到集群
        node_key = f"{NODES_PREFIX}/{self.node_name}"
        node_result = self.etcd_client.get(node_key)
        if node_result and node_result[0]:
            node_data = node_result[0]
            node_info = json.loads(node_data.decode('utf-8'))
            cluster_name = node_info.get("cluster", "")
            is_watch = node_info.get("is_watch", False)
            
            if cluster_name and is_watch:
                self.cluster_name = cluster_name
                logger.info(f"Node is assigned to cluster: {self.cluster_name}")
                # 更新watch_key和status_key
                self.watch_key = f"{CLUSTER_CONFIG.format(cluster_name=self.cluster_name)}/keepalived/{self.node_name}"
                self.status_key = f"{CLUSTER_NODES.format(cluster_name=self.cluster_name)}/{self.node_name}/status"
                
                # 不再自动创建缺失的键，让config_change_handler处理缺失键的情况
                # if not self.etcd_client.get(self.watch_key)[0]:
                #     self.etcd_client.put(self.watch_key, "")  # 创建空的配置键
                #     logger.info(f"Created missing config watch key: {self.watch_key}")
                
                return True
            else:
                logger.info("Node is not assigned to any cluster or is_watch is False")
                return False
        else:
            logger.info("Node data not found")
            return False

    def handle_node_rejoin(self):
        """
        处理节点重新加入集群的情况
        确保状态能正确上报
        """
        logger.info("Handling node rejoin scenario")
        
        # 重新初始化监听配置
        if not self.initialize_watching():
            logger.warning("Failed to initialize watching for node rejoin")
            return False
        
        # 强制上报状态
        self.force_report_status()
        
        # 重新启动状态报告线程
        self.start_status_reporting()
        
        logger.info("Node rejoin handling completed successfully")
        return True

    def watch_config_changes(self, callback: Optional[Callable] = None):
        """
        监听配置变化
        
        Args:
            callback: 配置变化时的回调函数
        """
        # 初始化监听配置
        if not self.initialize_watching():
            # 抛出特殊异常通知主循环重新等待节点分配
            raise RuntimeError("Node removed from cluster, need to wait for new assignment")
        
        # 重置时间戳，确保立即上报状态
        self.last_status_report = 0
            
        def config_change_handler(event):
            """处理配置变化事件"""
            try:
                logger.info(f"Configuration change detected for key: {self.watch_key}")
                
                # 检查etcd客户端是否存在
                if not self.etcd_client:
                    logger.error("Etcd client not available")
                    # 发生异常时也上报状态
                    self.report_status()
                    return
                
                # 获取新的配置内容
                config_result = self.etcd_client.get(self.watch_key) if self.etcd_client else None
                if not config_result or not config_result[0]:
                    logger.warning(f"No configuration data found for key: {self.watch_key}")
                    # 当配置键不存在时，清空本地keepalived配置并重启服务
                    if self.keepalived_manager.write_config(""):
                        logger.info("Empty configuration written to keepalived config file due to missing etcd key")
                        # 重启服务以应用空配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.info("Keepalived service restarted with empty configuration due to missing etcd key")
                            else:
                                logger.error("Failed to restart keepalived service with empty configuration due to missing etcd key")
                        else:
                            logger.info("Keepalived service is not running, no need to restart due to missing etcd key")
                    else:
                        logger.error("Failed to write empty configuration to keepalived config file due to missing etcd key")
                    # 上报状态，即使没有配置
                    self.report_status()
                    return
                
                config_data = config_result[0]
                config_content = config_data.decode('utf-8')
                
                # 检查配置是否为空
                if not config_content.strip():
                    logger.warning(f"Empty configuration found for key: {self.watch_key}")
                    # 写入空配置文件并重启服务以清除IPVS规则
                    if self.keepalived_manager.write_config(""):
                        logger.info("Empty configuration written to keepalived config file")
                        # 重启服务以应用空配置
                        if self.keepalived_manager.is_running():
                            if self.keepalived_manager.restart_service():
                                logger.info("Keepalived service restarted with empty configuration")
                            else:
                                logger.error("Failed to restart keepalived service with empty configuration")
                        else:
                            logger.info("Keepalived service is not running, no need to restart")
                    else:
                        logger.error("Failed to write empty configuration to keepalived config file")
                    # 上报状态，即使配置为空
                    self.report_status()
                    return
                
                # 写入配置文件
                if not self.keepalived_manager.write_config(config_content):
                    logger.error("Failed to write keepalived configuration")
                    # 即使写入失败也上报状态
                    self.report_status()
                    return
                
                # 验证配置
                if not self.keepalived_manager.validate_config():
                    logger.error("Invalid keepalived configuration")
                    # 即使配置无效也上报状态
                    self.report_status()
                    return
                
                # 重载服务
                service_reloaded = False
                if self.keepalived_manager.is_running():
                    if self.keepalived_manager.reload_service():
                        logger.info("Keepalived service reloaded successfully")
                        service_reloaded = True
                    else:
                        logger.warning("Failed to reload keepalived service, trying restart")
                        if self.keepalived_manager.restart_service():
                            logger.info("Keepalived service restarted successfully")
                            service_reloaded = True
                        else:
                            logger.error("Failed to restart keepalived service")
                else:
                    # 如果服务未运行，则尝试启动
                    if self.keepalived_manager.start_service():
                        logger.info("Keepalived service started successfully")
                        service_reloaded = True
                    else:
                        logger.error("Failed to start keepalived service")
                
                # 上报状态
                self.report_status()
                
                # 调用回调函数（如果提供）
                if callback:
                    callback(config_content)

            except Exception as e:
                logger.error(f"Error handling configuration change: {str(e)}", exc_info=True)
                # 发生异常时也上报状态
                self.report_status()
        
        # 开始监听
        logger.info(f"Starting to watch configuration changes for key: {self.watch_key}")
        self.is_watching = True
        
        # 启动状态报告线程
        self.start_status_reporting()
        
        # 立即强制上报一次初始状态，确保节点重新加入后能立即上报状态
        logger.info("Forcing initial status report after node rejoin")
        self.force_report_status()
        
        # 先获取一次当前配置
        try:
            if self.etcd_client is not None:
                current_config_result = self.etcd_client.get(self.watch_key)
                if current_config_result is not None and current_config_result[0] is not None:
                    logger.info("Processing initial configuration")
                    # 创建一个模拟事件对象
                    event = type('Event', (), {'key': self.watch_key.encode()})()
                    config_change_handler(event)
                else:
                    logger.info("No initial configuration found, reporting status only")
                    self.report_status()
            else:
                logger.warning("Etcd client not available for initial configuration check")
                self.report_status()
        except Exception as e:
            logger.warning(f"Failed to get initial configuration: {str(e)}")
            # 即使获取初始配置失败也上报状态
            self.report_status()
        
        # 开始监听变化
        try:
            # 使用watch_key监听特定键的变化
            if self.etcd_client is not None:
                # 不再自动创建缺失的键，而是让config_change_handler处理缺失键的情况
                watch_result = self.etcd_client.watch(self.watch_key)
                if watch_result is not None:
                    events_iterator, cancel = watch_result
                    
                    for event in events_iterator:
                        # 检查是否应该继续监听
                        if not self.is_watching:
                            logger.info("Config watching stopped, exiting event loop")
                            break
                        config_change_handler(event)
                        
                        # 再次检查是否应该继续监听
                        if not self.is_watching:
                            logger.info("Config watching stopped after handling event, exiting event loop")
                            break
            else:
                logger.error("Etcd client not available for watching configuration changes")
                raise EtcdConnectionError("Etcd client not available")
        except Exception as e:
            logger.error(f"Error watching configuration changes: {str(e)}", exc_info=True)
            raise
        finally:
            # 检查是否因为节点被移除集群而停止监听
            if not self.is_watching:
                logger.info("Node removed from cluster, need to wait for new assignment")
                # 抛出特殊异常通知主循环
                raise RuntimeError("Node removed from cluster, need to wait for new assignment")