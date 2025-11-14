"""网络工具模块 - 提供共享的网络相关功能"""
import socket
import subprocess
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# 尝试导入 psutil
PSUTIL_AVAILABLE = False
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    pass


def get_local_ip() -> Optional[str]:
    """
    获取本地IP地址（统一实现）
    
    优先使用 psutil 库，失败则使用 ip 命令，最后使用 socket
    
    Returns:
        本地IP地址，如果无法获取则返回 None
    """
    # 方法1: 使用 psutil（最可靠）
    if PSUTIL_AVAILABLE:
        try:
            for interface, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        ip = addr.address
                        if not (ip.startswith("127.") or ip.startswith("169.254.")):
                            logger.debug(f"Got local IP via psutil: {ip}")
                            return ip
        except Exception as e:
            logger.warning(f"Failed to get IP via psutil: {e}")
    
    # 方法2: 使用 ip 命令
    try:
        result = subprocess.run(
            ["ip", "-4", "addr", "show"], 
            capture_output=True, 
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                line = line.strip()
                if line.startswith("inet "):
                    ip = line.split()[1].split("/")[0]
                    if not (ip.startswith("127.") or ip.startswith("169.254.")):
                        logger.debug(f"Got local IP via ip command: {ip}")
                        return ip
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception) as e:
        logger.warning(f"Failed to get IP via ip command: {e}")
    
    # 方法3: 使用 socket（最后的备用方案）
    try:
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        if not (ip.startswith("127.") or ip.startswith("169.254.")):
            logger.debug(f"Got local IP via socket: {ip}")
            return ip
    except Exception as e:
        logger.warning(f"Failed to get IP via socket: {e}")
    
    logger.error("Unable to determine local IP address")
    return None
