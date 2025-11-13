import os
import subprocess
import logging
from typing import List, Dict, Optional
from app.core.config import settings

try:
    from keepalived_config import KeepAlivedConfigManager
    KEEPALIVED_CONFIG_AVAILABLE = True
except ImportError:
    KEEPALIVED_CONFIG_AVAILABLE = False
    
try:
    from pyroute2 import IPVS, IPVSService, IPVSDest
    PYROUTE2_AVAILABLE = True
except ImportError:
    PYROUTE2_AVAILABLE = False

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
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Configuration validation passed")
                return True
            else:
                logger.error(f"Configuration validation failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Failed to validate configuration: {str(e)}")
            return False
    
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
        """
        try:
            result = subprocess.run(
                ["systemctl", "reload", self.service_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("Keepalived service reloaded successfully")
                return True
            else:
                logger.error(f"Failed to reload Keepalived service: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Failed to reload Keepalived service: {str(e)}")
            return False
    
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
        """获取VRRP状态
        
        Returns:
            Dict[str, str]: VRRP实例名称和状态的映射
        """
        status = {}
        try:
            if not self.config_manager:
                logger.warning("Config manager not available, cannot get VRRP status")
                return status
                
            if os.path.exists(self.config_path):
                # 检查配置文件是否为空
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Keepalived config file is empty, returning empty VRRP status")
                    return status
                    
                result = self.config_manager.load_config(self.config_path)
                if result and result.ok:
                    for instance_name in self.config_manager.vrrp_instances:
                        # get_vrrp_instance直接返回KeepAlivedConfigBlock对象，不是Result对象
                        vrrp_instance = self.config_manager.vrrp.get_vrrp_instance(instance_name)
                        if vrrp_instance:
                            # 尝试从实例中获取state属性
                            if hasattr(vrrp_instance, 'state'):
                                status[instance_name] = vrrp_instance.state
                            else:
                                # 如果没有state属性，默认为UNKNOWN
                                status[instance_name] = "UNKNOWN"
        except Exception as e:
            logger.error(f"Error getting VRRP status: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        return status
    
    def check_vip_presence(self) -> bool:
        """检查节点是否拥有VIP
        
        Returns:
            bool: 是否拥有VIP
        """
        try:
            # 获取配置中的所有VIP
            vips = self.parse_config_vips()
            if not vips:
                logger.debug("No VIPs configured")
                return False
            
            # 获取本机所有IP地址
            result = subprocess.run(
                ["ip", "-4", "addr", "show"],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"Failed to get IP addresses: {result.stderr}")
                return False
            
            local_ips = []
            for line in result.stdout.splitlines():
                line = line.strip()
                if line.startswith("inet "):
                    # 提取IP地址（不含子网掩码）
                    ip_with_mask = line.split()[1]
                    ip = ip_with_mask.split('/')[0]
                    local_ips.append(ip)
            
            logger.debug(f"Local IPs: {local_ips}")
            logger.debug(f"VIPs from config: {vips}")
            
            # 检查是否有任何VIP在本地IP列表中
            for vip in vips:
                # VIP可能包含子网掩码，需要提取纯IP地址
                vip_ip = vip.split('/')[0] if '/' in vip else vip
                if vip_ip in local_ips:
                    logger.info(f"Found VIP {vip_ip} on local machine")
                    return True
            
            logger.debug("No VIP found on local machine")
            return False
            
        except Exception as e:
            logger.error(f"Error checking VIP presence: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return False
    
    def parse_config_vips(self) -> List[str]:
        """从配置文件中解析VIP地址
        
        Returns:
            List[str]: VIP地址列表
        """
        vips = []
        try:
            if not self.config_manager:
                logger.warning("Config manager not available, cannot parse VIPs")
                return vips
                
            if os.path.exists(self.config_path):
                # 检查配置文件是否为空
                if os.path.getsize(self.config_path) == 0:
                    logger.debug("Keepalived config file is empty, returning empty VIP list")
                    return vips
                    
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
                result = self.config_manager.load_config(self.config_path)
                if result:
                    instances = list(self.config_manager.vrrp_instances)
        except Exception as e:
            logger.error(f"Error parsing VRRP instances from config: {str(e)}")
        
        return instances
    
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
        
        if not PYROUTE2_AVAILABLE:
            logger.debug("pyroute2 not available, returning empty status list")
            return status_list
        
        try:
            # 使用pyroute2获取IPVS信息
            with IPVS() as ipvs:
                # 获取所有服务
                try:
                    # 尝试新版本API：使用info()获取IPVS信息
                    ipvs.info()
                    # 如果info()成功，说明IPVS可用，尝试获取服务
                    services = []
                    try:
                        # 新API: 直接调用get_services
                        services = list(ipvs.get_services())
                    except (AttributeError, TypeError):
                        # 如果新API不存在，尝试旧API
                        try:
                            # 使用ipvsadm -Ln --stats命令作为备选方案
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
                        except (FileNotFoundError, subprocess.TimeoutExpired) as cmd_error:
                            logger.debug(f"ipvsadm command not available: {cmd_error}")
                            return status_list
                    
                    # 处理服务列表
                    for service_msg in services:
                        try:
                            # 从netlink消息中提取服务信息
                            attrs = dict(service_msg.get('attrs', []))
                            vip = attrs.get('IPVS_SVC_ATTR_ADDR')
                            vip_port = attrs.get('IPVS_SVC_ATTR_PORT')
                            
                            # 获取服务统计信息
                            service_stats_data = attrs.get('IPVS_SVC_ATTR_STATS', {})
                            if isinstance(service_stats_data, dict):
                                service_stats = dict(service_stats_data.get('attrs', []))
                            else:
                                service_stats = {}
                            
                            # 获取该服务的所有目标服务器
                            try:
                                dests = list(ipvs.get_dests(addr=vip, port=vip_port))
                            except (AttributeError, TypeError):
                                dests = []
                            
                            for dest_msg in dests:
                                try:
                                    # 从目标服务器消息中提取信息
                                    dest_attrs = dict(dest_msg.get('attrs', []))
                                    
                                    # 基本信息
                                    rs_info = {
                                        'vip': vip,
                                        'vip_port': vip_port,
                                        'ip': dest_attrs.get('IPVS_DEST_ATTR_ADDR'),
                                        'port': dest_attrs.get('IPVS_DEST_ATTR_PORT'),
                                        'weight': dest_attrs.get('IPVS_DEST_ATTR_WEIGHT', 1),
                                        'state': 'active',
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
                                    
                                    # 添加真实服务器级别的统计信息
                                    dest_stats_data = dest_attrs.get('IPVS_DEST_ATTR_STATS', {})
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
                                    
                        except Exception as svc_error:
                            logger.debug(f"Error processing service: {str(svc_error)}")
                            continue
                            
                except Exception as info_error:
                    # IPVS不可用或模块未加载
                    if 'Invalid argument' in str(info_error) or 'No such file or directory' in str(info_error):
                        logger.debug(f"IPVS not available or module not loaded: {info_error}")
                    else:
                        logger.debug(f"Error accessing IPVS: {info_error}")
                    return status_list
                        
        except Exception as e:
            # 只在非预期错误时记录错误
            if 'Invalid argument' not in str(e) and 'No such file or directory' not in str(e):
                logger.error(f"Unexpected error getting real server status: {str(e)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
            else:
                logger.debug(f"IPVS not available: {str(e)}")
        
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
                                rs_info = {
                                    'vip': current_vip,
                                    'vip_port': current_vip_port,
                                    'ip': rs_parts[0],
                                    'port': int(rs_parts[1]),
                                    'weight': 1,
                                    'state': 'active',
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
        """获取本地所有IP地址
        
        Returns:
            List[str]: IP地址列表
        """
        local_ips = []
        try:
            result = subprocess.run(
                ["ip", "-4", "addr", "show"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("inet "):
                        # 提取IP地址（不含子网掩码）
                        ip_with_mask = line.split()[1]
                        ip = ip_with_mask.split('/')[0]
                        local_ips.append(ip)
            else:
                logger.error(f"Failed to get local IPs: {result.stderr}")
        except Exception as e:
            logger.error(f"Error getting local IPs: {str(e)}")
        
        return local_ips
    
    def parse_config_virtual_ips(self) -> List[str]:
        """从kepalived配置中解析虚拟IP地址（parse_config_vips的别名）
        
        Returns:
            List[str]: VIP地址列表
        """
        return self.parse_config_vips()