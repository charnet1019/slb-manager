import os
import subprocess
import logging
import socket
import time
from typing import List, Dict, Optional
from app.core.config import settings
from app.core.exceptions import KeepalivedError

# 导入keepalived-api
try:
    from keepalived_config import KeepAlivedConfigManager
    KEEPALIVED_CONFIG_AVAILABLE = True
except ImportError:
    KEEPALIVED_CONFIG_AVAILABLE = False
    
# 导入pyroute2用于获取真实服务器状态
try:
    from pyroute2 import IPVS, IPVSService, IPVSDest
    PYROUTE2_AVAILABLE = True
except ImportError:
    PYROUTE2_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("pyroute2 not available, real server status will not be available")

# 尝试导入psutil用于获取本地IP
PSUTIL_AVAILABLE = False
psutil = None
try:
    import psutil as _psutil
    psutil = _psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    pass

logger = logging.getLogger(__name__)


class KeepalivedManager:
    """Keepalived管理器，负责配置文件的读写和服务管理"""
    
    def __init__(self, config_path: str = None, service_name: str = None):
        """初始化Keepalived管理器
        
        Args:
            config_path: 配置文件路径
            service_name: 服务名称
        """
        self.config_path = config_path or settings.KEEPALIVED_CONFIG_PATH
        self.service_name = service_name or settings.KEEPALIVED_SERVICE_NAME
        
        # 初始化配置管理器
        if KEEPALIVED_CONFIG_AVAILABLE:
            self.config_manager = KeepAlivedConfigManager()
        else:
            self.config_manager = None
            logger.warning("keepalived-config library not available, some features will be limited")
    
    def write_config(self, config_content: str) -> bool:
        """写入配置文件
        
        Args:
            config_content: 配置内容
            
        Returns:
            bool: 是否成功
        """
        try:
            # 确保配置文件目录存在
            config_dir = os.path.dirname(self.config_path)
            if not os.path.exists(config_dir):
                os.makedirs(config_dir, exist_ok=True)
            
            # 写入配置文件
            with open(self.config_path, 'w') as f:
                f.write(config_content)
            
            logger.info(f"Configuration written to {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to write configuration: {str(e)}")
            return False
    
    def validate_config(self) -> bool:
        """验证配置文件
        
        Returns:
            bool: 配置是否有效
            
        Raises:
            KeepalivedError: 验证配置时出错
        """
        try:
            # 检查配置文件是否为空
            if os.path.exists(self.config_path):
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Configuration file is empty, considered valid")
                    return True
            
            result = subprocess.run(
                ["keepalived", "-t", "-f", self.config_path],
                capture_output=True,
                text=True,
                timeout=10  # 添加超时限制
            )
            
            if result.returncode != 0:
                logger.error(f"Keepalived config validation failed: {result.stderr}")
                return False
                
            logger.info("Keepalived configuration validated successfully")
            return True
        except subprocess.TimeoutExpired:
            logger.error("Keepalived config validation timed out")
            return False
        except FileNotFoundError:
            logger.error("keepalived command not found. Is keepalived installed?")
            return False
        except Exception as e:
            raise KeepalivedError(f"Failed to validate keepalived config: {str(e)}")
    
    def start_service(self) -> bool:
        """启动Keepalived服务
        
        Returns:
            bool: 是否成功
        """
        try:
            result = subprocess.run(
                ["systemctl", "start", self.service_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Keepalived service started successfully")
                return True
            else:
                logger.error(f"Failed to start Keepalived service: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Failed to start Keepalived service: {str(e)}")
            return False
    
    def reload_service(self) -> bool:
        """重载Keepalived服务
        
        Returns:
            bool: 是否成功
            
        Raises:
            KeepalivedError: 重载服务时出错
        """
        try:
            # 尝试使用systemctl重载
            result = subprocess.run(
                ["systemctl", "reload", self.service_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Keepalived service reloaded via systemctl")
                return True
            
            # 如果systemctl失败，尝试直接kill -HUP
            result = subprocess.run(
                ["pkill", "-HUP", "keepalived"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Keepalived service reloaded via pkill -HUP")
                return True
                
            logger.error(f"Failed to reload keepalived service: {result.stderr}")
            return False
        except Exception as e:
            raise KeepalivedError(f"Failed to reload keepalived service: {str(e)}")
    
    def restart_service(self) -> bool:
        """重启Keepalived服务
        
        Returns:
            bool: 是否成功
        """
        try:
            result = subprocess.run(
                ["systemctl", "restart", self.service_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Keepalived service restarted successfully")
                return True
            else:
                logger.error(f"Failed to restart Keepalived service: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Failed to restart Keepalived service: {str(e)}")
            return False
    
    def is_running(self) -> bool:
        """检查Keepalived服务是否正在运行
        
        Returns:
            bool: 是否正在运行
        """
        try:
            result = subprocess.run(
                ["systemctl", "is-active", "--quiet", self.service_name],
                capture_output=True
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to check Keepalived service status: {str(e)}")
            return False
    
    def get_vrrp_status(self) -> Dict[str, str]:
        """获取VRRP实例状态（通过keepalived-api解析配置文件）
        
        Returns:
            Dict[str, str]: VRRP实例名称到状态的映射
        """
        status = {}
        try:
            if not self.config_manager:
                logger.warning("Config manager not available, cannot get VRRP status")
                return status
            
            # 加载配置文件
            if os.path.exists(self.config_path):
                # 检查配置文件是否为空
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Keepalived config file is empty, returning empty VRRP status")
                    return status
                
                # 使用keepalived-api加载配置
                result = self.config_manager.load_config(self.config_path)
                if result:
                    # 获取所有VRRP实例
                    for instance_name in self.config_manager.vrrp_instances:
                        vrrp_instance = self.config_manager.vrrp.get_vrrp_instance(instance_name)
                        if vrrp_instance:
                            # 查找state参数
                            for param in vrrp_instance.params:
                                if hasattr(param, 'name') and param.name == 'state':
                                    status[instance_name] = param.value
                                    break
                else:
                    logger.error(f"Failed to load keepalived config: {result.message if hasattr(result, 'message') else 'Unknown error'}")
            else:
                logger.debug(f"Keepalived config file not found: {self.config_path}")
                
        except Exception as e:
            logger.error(f"Error getting VRRP status: {str(e)}")
        
        return status
    
    def check_vip_presence(self, stable_check: bool = False) -> bool:
        """检查当前节点是否有VIP地址
        
        Args:
            stable_check: 是否进行稳定检查（多次检测取多数结果）
        
        Returns:
            bool: 节点是否有VIP地址
        """
        try:
            if stable_check:
                # 进行稳定检查：多次检测取多数结果
                results = []
                for i in range(3):
                    result = self._single_vip_check()
                    results.append(result)
                    if i < 2:  # 不是最后一次检查时等待一小段时间
                        time.sleep(0.1)
                
                # 取多数结果
                true_count = sum(1 for r in results if r)
                false_count = len(results) - true_count
                return true_count > false_count
            else:
                # 单次检查
                return self._single_vip_check()
        except Exception as e:
            logger.error(f"Error checking VIP presence: {str(e)}")
            return False
    
    def _single_vip_check(self) -> bool:
        """单次VIP地址检查
        
        Returns:
            bool: 节点是否有VIP地址
        """
        # 获取本机所有IP地址
        local_ips = self.get_all_local_ips()
        
        # 获取配置中的VIP地址
        vips = self.parse_config_virtual_ips()
        
        # 检查VIP是否在本机IP列表中
        for vip in vips:
            # 处理带CIDR格式的VIP地址 (如 192.168.16.10/24)
            clean_vip = vip.split('/')[0] if '/' in vip else vip
            if clean_vip in local_ips:
                return True
                
        return False
    
    def parse_config_vips(self) -> List[str]:
        """从配置文件中解析VIP地址
        
        Returns:
            List[str]: VIP地址列表
        """
        vips = []
        try:
            if not os.path.exists(self.config_path):
                logger.debug(f"Keepalived config file not found: {self.config_path}")
                return vips
                
            # 检查配置文件是否为空
            if os.path.getsize(self.config_path) == 0:
                logger.debug("Keepalived config file is empty, returning empty VIP list")
                return vips
            
            # 优先使用keepalived-config库解析
            if self.config_manager:
                try:
                    result = self.config_manager.load_config(self.config_path)
                    if result and result.ok:
                        # 从VRRP实例中提取VIP
                        for instance_name in self.config_manager.vrrp_instances:
                            vrrp_instance = self.config_manager.vrrp.get_vrrp_instance(instance_name)
                            if vrrp_instance and hasattr(vrrp_instance, 'virtual_ipaddresses'):
                                for vip in vrrp_instance.virtual_ipaddresses:
                                    if hasattr(vip, 'ip'):
                                        vips.append(vip.ip)
                                    elif isinstance(vip, str):
                                        vips.append(vip)
                        if vips:
                            return vips
                except Exception as e:
                    logger.warning(f"Error parsing VIPs with config_manager: {str(e)}")
            
            # 备用方案：使用文本解析
            logger.debug("Using fallback text parsing for VIPs")
            vips = self._parse_vips_from_text()
            
        except Exception as e:
            logger.error(f"Error parsing VIPs from config: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        return vips
    
    def parse_config_vrrp_instances(self) -> List[str]:
        """从配置文件中解析VRRP实例列表
        
        Returns:
            List[str]: VRRP实例名称列表
        """
        instances = []
        try:
            if not self.config_manager:
                logger.warning("Config manager not available, cannot parse VRRP instances")
                return instances
                
            if os.path.exists(self.config_path):
                # 检查配置文件是否为空
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Keepalived config file is empty, returning empty VRRP instances list")
                    return instances
                    
                result = self.config_manager.load_config(self.config_path)
                if result:
                    instances = list(self.config_manager.vrrp_instances)
        except Exception as e:
            logger.error(f"Error parsing VRRP instances from config: {str(e)}")
        
        return instances
    
    def _parse_vips_from_text(self) -> List[str]:
        """从配置文件中使用文本解析提取VIP地址（备用方案）
        
        Returns:
            List[str]: VIP地址列表
        """
        vips = []
        try:
            with open(self.config_path, 'r') as f:
                in_virtual_ipaddress_block = False
                for line in f:
                    line = line.strip()
                    
                    # 检测进入 virtual_ipaddress 块
                    if 'virtual_ipaddress' in line and '{' in line:
                        in_virtual_ipaddress_block = True
                        continue
                    
                    # 检测离开 virtual_ipaddress 块
                    if in_virtual_ipaddress_block and '}' in line:
                        in_virtual_ipaddress_block = False
                        continue
                    
                    # 在 virtual_ipaddress 块内提取IP地址
                    if in_virtual_ipaddress_block:
                        # 移除注释和多余空格
                        if '#' in line:
                            line = line.split('#')[0].strip()
                        if line:
                            # 提取IP地址（可能带CIDR或dev等参数）
                            # 格式: 172.17.120.10 或 172.17.120.10/24 或 172.17.120.10 dev eth0
                            parts = line.split()
                            if parts:
                                ip_part = parts[0]
                                # 移除可能的CIDR后缀以进行验证
                                ip_clean = ip_part.split('/')[0]
                                # 简单的IP地址验证
                                if self._is_valid_ip(ip_clean):
                                    vips.append(ip_part)  # 保留完整格式（可能带/24）
                                    logger.debug(f"Found VIP from text parsing: {ip_part}")
        except Exception as e:
            logger.error(f"Error parsing VIPs from text: {str(e)}")
        
        return vips
    
    def _is_valid_ip(self, ip: str) -> bool:
        """简单的IP地址格式验证
        
        Args:
            ip: IP地址字符串
            
        Returns:
            bool: 是否是有效的IP地址格式
        """
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        try:
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            return True
        except ValueError:
            return False
    
    def parse_config_virtual_ips(self) -> List[str]:
        """从配置文件中解析虚拟IP地址（通过keepalived-api）
        
        Returns:
            List[str]: 虚拟IP地址列表
        """
        return self.parse_config_vips()
    
    def parse_config_real_servers(self) -> List[Dict[str, str]]:
        """
        从配置文件中解析真实服务器信息（通过keepalived-api）
        
        Returns:
            List[Dict[str, str]]: 真实服务器信息列表
        """
        servers = []
        try:
            if not self.config_manager:
                logger.warning("Config manager not available, cannot parse real servers")
                return servers
                
            if os.path.exists(self.config_path):
                # 检查配置文件是否为空
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Keepalived config file is empty, returning empty real servers list")
                    return servers
                    
                # 使用keepalived-api加载配置
                result = self.config_manager.load_config(self.config_path)
                if result and result.ok:
                    # 获取所有虚拟服务器
                    for vs_name in self.config_manager.virtual_servers:
                        # 处理不同的虚拟服务器名称格式
                        # 格式1: "virtual_server_172_22_239_10_80" (旧格式)
                        # 格式2: "172.22.239.10 80" (新格式)
                        ip = None
                        port = None
                        
                        # 尝试解析旧格式
                        parts = vs_name.split('_')
                        if len(parts) >= 4 and parts[0] == 'virtual' and parts[1] == 'server':
                            ip = parts[2]
                            try:
                                port = int(parts[3])
                            except ValueError:
                                logger.warning(f"Invalid port in virtual server name: {vs_name}")
                                continue
                        else:
                            # 尝试解析新格式 "IP PORT"
                            vs_parts = vs_name.split(' ')
                            if len(vs_parts) == 2:
                                ip = vs_parts[0]
                                try:
                                    port = int(vs_parts[1])
                                except ValueError:
                                    logger.warning(f"Invalid port in virtual server name: {vs_name}")
                                    continue
                            else:
                                logger.warning(f"Unknown virtual server name format: {vs_name}")
                                continue
                        
                        if ip and port:
                            # 使用正确的参数调用get_virtual_server方法
                            vs_result = self.config_manager.virtual_server.get_virtual_server(ip, port)
                            if vs_result and vs_result.ok and vs_result.data:
                                # 从虚拟服务器数据中提取真实服务器信息
                                vs_data = vs_result.data
                                if hasattr(vs_data, 'real_servers') and vs_data.real_servers:
                                    for rs in vs_data.real_servers:
                                        if hasattr(rs, 'ip') and hasattr(rs, 'port'):
                                            servers.append({
                                                "ip": rs.ip,
                                                "port": str(rs.port)
                                            })
                                else:
                                    # 如果无法从vs_data获取真实服务器，尝试其他方式
                                    logger.debug(f"No real servers found in virtual server data for {ip}:{port}")
                else:
                    logger.error(f"Failed to load keepalived config: {result.message if result else 'Unknown error'}")
        except Exception as e:
            logger.error(f"Error parsing real servers from config: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        return servers
    
    def get_real_server_status(self) -> List[Dict]:
        """获取真实服务器状态（包含IPVS统计信息）
        
        Returns:
            List[Dict]: 真实服务器状态列表
        """
        status_list = []
        
        # 优先尝试pyroute2，如果失败则使用ipvsadm命令
        if PYROUTE2_AVAILABLE:
            try:
                # 使用pyroute2获取IPVS信息
                with IPVS() as ipvs:
                    try:
                        # 使用service('dump')方法获取所有IPVS服务
                        from pyroute2 import IPVSService, IPVSDest
                        
                        for service_msg in ipvs.service('dump'):
                            try:
                                # 使用IPVSService.from_message()安全解析服务消息
                                service = IPVSService.from_message(service_msg)
                                
                                # 获取VIP和端口
                                vip = service.get('addr')
                                vip_port = service.get('port')
                                
                                if not vip or not vip_port:
                                    continue
                                
                                # 获取服务统计信息（优先使用64位统计）
                                service_stats_data = service.get('IPVS_SVC_ATTR_STATS64') or service.get('IPVS_SVC_ATTR_STATS', {})
                                if isinstance(service_stats_data, dict):
                                    service_stats = dict(service_stats_data.get('attrs', []))
                                else:
                                    service_stats = {}
                                
                                # 获取该服务的所有目标服务器
                                try:
                                    for dest_msg in ipvs.dest('dump', service=service):
                                        try:
                                            # 使用IPVSDest.from_message()安全解析目标消息
                                            dest = IPVSDest.from_message(dest_msg)
                                            
                                            rs_ip = dest.get('addr')
                                            rs_port = dest.get('port')
                                            
                                            if not rs_ip or not rs_port:
                                                continue
                                            
                                            # 判断RS状态：根据权重判断，权重>0为UP，权重=0为DOWN
                                            weight = dest.get('IPVS_DEST_ATTR_WEIGHT', 1)
                                            rs_state = 'UP' if weight > 0 else 'DOWN'
                                            
                                            # 基本信息
                                            rs_info = {
                                                'vip': vip,
                                                'vip_port': vip_port,
                                                'ip': rs_ip,
                                                'port': rs_port,
                                                'weight': weight,
                                                'state': rs_state,
                                                'active_conns': dest.get('IPVS_DEST_ATTR_ACTIVE_CONNS', 0),
                                                'inact_conns': dest.get('IPVS_DEST_ATTR_INACT_CONNS', 0),
                                                'persist_conns': dest.get('IPVS_DEST_ATTR_PERSIST_CONNS', 0),
                                            }
                                            
                                            # 添加服务级别的统计信息
                                            if service_stats:
                                                rs_info.update({
                                                    'service_conns': service_stats.get('IPVS_STATS_ATTR_CONNS', 0),
                                                    'service_inpkts': service_stats.get('IPVS_STATS_ATTR_INPKTS', 0),
                                                    'service_outpkts': service_stats.get('IPVS_STATS_ATTR_OUTPKTS', 0),
                                                    'service_inbytes': service_stats.get('IPVS_STATS_ATTR_INBYTES', 0),
                                                    'service_outbytes': service_stats.get('IPVS_STATS_ATTR_OUTBYTES', 0),
                                                    'service_cps': service_stats.get('IPVS_STATS_ATTR_CPS', 0),
                                                    'service_inpps': service_stats.get('IPVS_STATS_ATTR_INPPS', 0),
                                                    'service_outpps': service_stats.get('IPVS_STATS_ATTR_OUTPPS', 0),
                                                    'service_inbps': service_stats.get('IPVS_STATS_ATTR_INBPS', 0),
                                                    'service_outbps': service_stats.get('IPVS_STATS_ATTR_OUTBPS', 0),
                                                })
                                            
                                            # 添加真实服务器级别的统计信息（优先使用64位统计）
                                            dest_stats_data = dest.get('IPVS_DEST_ATTR_STATS64') or dest.get('IPVS_DEST_ATTR_STATS', {})
                                            if isinstance(dest_stats_data, dict):
                                                dest_stats = dict(dest_stats_data.get('attrs', []))
                                            else:
                                                dest_stats = {}
                                                
                                            if dest_stats:
                                                rs_info.update({
                                                    'rs_conns': dest_stats.get('IPVS_STATS_ATTR_CONNS', 0),
                                                    'rs_inpkts': dest_stats.get('IPVS_STATS_ATTR_INPKTS', 0),
                                                    'rs_outpkts': dest_stats.get('IPVS_STATS_ATTR_OUTPKTS', 0),
                                                    'rs_inbytes': dest_stats.get('IPVS_STATS_ATTR_INBYTES', 0),
                                                    'rs_outbytes': dest_stats.get('IPVS_STATS_ATTR_OUTBYTES', 0),
                                                    'rs_cps': dest_stats.get('IPVS_STATS_ATTR_CPS', 0),
                                                    'rs_inpps': dest_stats.get('IPVS_STATS_ATTR_INPPS', 0),
                                                    'rs_outpps': dest_stats.get('IPVS_STATS_ATTR_OUTPPS', 0),
                                                    'rs_inbps': dest_stats.get('IPVS_STATS_ATTR_INBPS', 0),
                                                    'rs_outbps': dest_stats.get('IPVS_STATS_ATTR_OUTBPS', 0),
                                                })
                                            
                                            status_list.append(rs_info)
                                        except Exception as dest_error:
                                            logger.debug(f"Error processing destination: {str(dest_error)}")
                                            continue
                                except Exception as dest_get_error:
                                    logger.debug(f"Failed to get destinations for {vip}:{vip_port}: {dest_get_error}")
                                    
                            except Exception as svc_error:
                                logger.debug(f"Error processing service: {str(svc_error)}")
                                continue
                        
                        # 如果成功获取到数据，直接返回
                        if status_list:
                            return status_list
                                
                    except Exception as api_error:
                        # pyroute2 API调用失败，降级到ipvsadm命令
                        if 'Invalid argument' in str(api_error) or 'No such file or directory' in str(api_error):
                            logger.debug(f"pyroute2 IPVS API not available: {api_error}, falling back to ipvsadm command")
                        else:
                            logger.debug(f"Error accessing IPVS via pyroute2: {api_error}, falling back to ipvsadm command")
                            
            except Exception as e:
                # pyroute2模块异常，降级到ipvsadm命令
                if 'Invalid argument' not in str(e) and 'No such file or directory' not in str(e):
                    logger.debug(f"Unexpected error with pyroute2: {str(e)}, falling back to ipvsadm command")
        
        # 使用ipvsadm命令作为备选方案
        try:
            result = subprocess.run(
                ['ipvsadm', '-Ln', '--stats'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                # 解析ipvsadm输出
                return self._parse_ipvsadm_output(result.stdout)
            else:
                logger.debug(f"ipvsadm command failed: {result.stderr}")
                return status_list
        except FileNotFoundError:
            logger.debug("ipvsadm command not found")
            return status_list
        except subprocess.TimeoutExpired:
            logger.debug("ipvsadm command timeout")
            return status_list
        except Exception as cmd_error:
            logger.debug(f"Error running ipvsadm command: {cmd_error}")
            return status_list
    
    def _parse_ipvsadm_output(self, output: str) -> List[Dict]:
        """解析ipvsadm命令输出
        
        Args:
            output: ipvsadm -Ln --stats命令输出
            
        Returns:
            List[Dict]: 真实服务器状态列表
        """
        status_list = []
        current_vip = None
        current_vip_port = None
        
        try:
            for line in output.splitlines():
                line = line.strip()
                if not line or line.startswith('IP'):
                    continue
                
                # 解析虚拟服务器行
                if line.startswith('TCP') or line.startswith('UDP'):
                    parts = line.split()
                    if len(parts) >= 2:
                        vip_info = parts[1].split(':')
                        if len(vip_info) == 2:
                            current_vip = vip_info[0]
                            current_vip_port = int(vip_info[1])
                # 解析真实服务器行
                elif line.startswith('->'):
                    if current_vip and current_vip_port:
                        parts = line.split()
                        if len(parts) >= 2:
                            rs_info_str = parts[1]
                            rs_parts = rs_info_str.split(':')
                            if len(rs_parts) == 2:
                                # 默认权重为1，状态为UP
                                weight = 1
                                state = 'UP'
                                
                                rs_info = {
                                    'vip': current_vip,
                                    'vip_port': current_vip_port,
                                    'ip': rs_parts[0],
                                    'port': int(rs_parts[1]),
                                    'weight': weight,
                                    'state': state,
                                }
                                # 如果有统计信息，添加它们
                                if len(parts) >= 6:
                                    try:
                                        rs_info['rs_conns'] = int(parts[2])
                                        rs_info['rs_inpkts'] = int(parts[3])
                                        rs_info['rs_outpkts'] = int(parts[4])
                                        rs_info['rs_inbytes'] = int(parts[5])
                                        rs_info['rs_outbytes'] = int(parts[6]) if len(parts) >= 7 else 0
                                    except (ValueError, IndexError):
                                        pass
                                status_list.append(rs_info)
        except Exception as e:
            logger.debug(f"Error parsing ipvsadm output: {str(e)}")
        
        return status_list
    
    def get_all_local_ips(self) -> List[str]:
        """获取本机所有网络接口的IPv4地址
        
        Returns:
            List[str]: 本机所有IPv4地址列表
        """
        local_ips = []
        
        if PSUTIL_AVAILABLE and psutil is not None:
            # 使用psutil获取所有网络接口的IP地址
            try:
                for interface, addrs in psutil.net_if_addrs().items():
                    for addr in addrs:
                        if addr.family == socket.AF_INET:
                            ip = addr.address
                            # 过滤掉回环地址和链路本地地址
                            if not (ip.startswith("127.") or ip.startswith("169.254.")):
                                local_ips.append(ip)
                return local_ips
            except Exception as e:
                logger.error(f"Error getting local IPs with psutil: {str(e)}")
        
        # 使用备用方法获取IP地址
        try:
            # 使用ip命令获取IP地址
            result = subprocess.run(["ip", "-4", "addr", "show"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("inet "):
                        # 提取IP地址部分，去除子网掩码
                        ip_with_cidr = line.split()[1]
                        ip = ip_with_cidr.split('/')[0]
                        if not (ip.startswith("127.") or ip.startswith("169.254.")):
                            local_ips.append(ip)
            if local_ips:
                logger.debug(f"Found local IPs using 'ip' command: {local_ips}")
                return local_ips
        except Exception as e:
            logger.warning(f"Failed to get IPs using 'ip' command: {e}")
        
        # 如果仍然没有IP，使用hostname方法
        if not local_ips:
            try:
                result = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    for ip in result.stdout.strip().split():
                        if ip and not (ip.startswith("127.") or ip.startswith("169.254.")):
                            local_ips.append(ip)
                if local_ips:
                    logger.debug(f"Found local IPs using 'hostname -I' command: {local_ips}")
                    return local_ips
            except Exception as e:
                logger.warning(f"Failed to get IPs using 'hostname -I' command: {e}")
        
        # 最后的备用方法
        if not local_ips:
            try:
                # 使用socket.gethostbyname获取主机名对应的IP
                hostname = socket.gethostname()
                host_ips = socket.gethostbyname_ex(hostname)[2]
                for ip in host_ips:
                    if not (ip.startswith("127.") or ip.startswith("169.254.")):
                        local_ips.append(ip)
            except Exception as e:
                logger.error(f"Error getting local IPs with socket: {str(e)}")
        
        return local_ips