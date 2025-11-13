from keepalived_config import (
    KeepAlivedConfig,
    KeepAlivedConfigParam,
    KeepAlivedConfigBlock
)
from keepalived_config.keepalived_config_comment import (
    KeepAlivedConfigComment,
    KeepAlivedConfigCommentTypes,
)
from app.schemas.slb import SLBConfig

def generate_keepalived_config(slb_config: SLBConfig, node_role: str = "BACKUP", interface: str = "enp1s0") -> str:
    """
    Generate keepalived configuration based on SLB configuration
    
    Args:
        slb_config: SLB configuration object
        node_role: Node role ("MASTER" or "BACKUP")
        interface: Network interface name
        
    Returns:
        str: Generated keepalived configuration content
    """
    # Create configuration object
    config = KeepAlivedConfig()
    
    # Handle global configuration
    global_block = KeepAlivedConfigBlock("global_defs")
    router_id_param = KeepAlivedConfigParam("router_id", slb_config.global_.router_id)
    global_block.add_param(router_id_param)
    
    # Handle lvs_sync_daemon if enabled
    if getattr(slb_config.global_, 'lvs_sync_daemon_enabled', False):
        # 自动获取参数
        interface = slb_config.vrrp.interface or interface  # 使用VRRP配置的接口或默认接口
        
        # 获取VRRP实例名
        instance_name_ip = "VI_DEFAULT"
        if slb_config.vrrp.virtual_ipaddress:
            first_vip = slb_config.vrrp.virtual_ipaddress[0]
            if '/' in first_vip:
                instance_name_ip = first_vip.split('/')[0].replace('.', '_')
            else:
                instance_name_ip = first_vip.replace('.', '_')
        instance_name = f"VI_{instance_name_ip}"
        
        # 获取virtual router id
        virtual_router_id = slb_config.vrrp.virtual_router_id
        
        lvs_sync_param = KeepAlivedConfigParam(
            "lvs_sync_daemon", 
            f"{interface} inst {instance_name} id {virtual_router_id}"
        )
        global_block.add_param(param=lvs_sync_param)
    
    config.set_params([global_block])
    
    # Create VRRP instance
    # Get the first IP from virtual_ipaddress as part of the instance name
    instance_name_ip = "VI_DEFAULT"
    virtual_ipaddresses = []
    
    if slb_config.vrrp.virtual_ipaddress:
        # Ensure we properly handle the IP address format
        first_vip = slb_config.vrrp.virtual_ipaddress[0]
        if '/' in first_vip:
            instance_name_ip = first_vip.split('/')[0].replace('.', '_')
        else:
            instance_name_ip = first_vip.replace('.', '_')
        virtual_ipaddresses = slb_config.vrrp.virtual_ipaddress
    else:
        # If no virtual IP address, add a default one
        virtual_ipaddresses = ["192.168.1.100/24"]
    
    instance_name = f"VI_{instance_name_ip}"
    vrrp_block = KeepAlivedConfigBlock("vrrp_instance", instance_name)
    
    # Add VRRP parameters
    vrrp_block.add_param(KeepAlivedConfigParam("state", node_role))
    vrrp_block.add_param(KeepAlivedConfigParam("interface", slb_config.vrrp.interface or interface))  # Use default interface
    vrrp_block.add_param(KeepAlivedConfigParam("virtual_router_id", str(slb_config.vrrp.virtual_router_id)))
    vrrp_block.add_param(KeepAlivedConfigParam("priority", str(slb_config.vrrp.priority)))
    vrrp_block.add_param(KeepAlivedConfigParam("advert_int", str(slb_config.vrrp.advert_int)))
    
    # Handle unicast configuration
    if slb_config.vrrp.unicast_src_ip:
        vrrp_block.add_param(KeepAlivedConfigParam("unicast_src_ip", slb_config.vrrp.unicast_src_ip))
    
    if slb_config.vrrp.unicast_peer:
        unicast_peer_block = KeepAlivedConfigBlock("unicast_peer")
        for peer_ip in slb_config.vrrp.unicast_peer:
            unicast_peer_block.add_param(KeepAlivedConfigParam("", peer_ip))
        vrrp_block.add_param(unicast_peer_block)
    
    # Handle authentication
    if slb_config.vrrp.authentication == "PASS" and slb_config.vrrp.password:
        auth_block = KeepAlivedConfigBlock("authentication")
        auth_block.add_param(KeepAlivedConfigParam("auth_type", "PASS"))
        auth_block.add_param(KeepAlivedConfigParam("auth_pass", slb_config.vrrp.password))
        vrrp_block.add_param(auth_block)
    
    # Handle nopreempt
    if node_role == "BACKUP" and slb_config.vrrp.nopreempt:
        vrrp_block.add_param(KeepAlivedConfigParam("nopreempt", ""))
    
    # Add virtual IP addresses within braces
    if virtual_ipaddresses:
        # Create a block for virtual_ipaddress
        vip_block = KeepAlivedConfigBlock("virtual_ipaddress")
        for vip in virtual_ipaddresses:
            vip_block.add_param(KeepAlivedConfigParam("", vip))
        vrrp_block.add_param(vip_block)
    
    # Add VRRP block to configuration
    config.params.append(vrrp_block)
    
    # Create virtual server (if port and VIP are configured)
    if slb_config.virtual_server.port and virtual_ipaddresses:
        # Get the first IP from virtual_ipaddress as virtual server IP
        virtual_server_ip = virtual_ipaddresses[0]
        if '/' in virtual_server_ip:
            virtual_server_ip = virtual_server_ip.split('/')[0]
        
        # 只有当有RS配置时才创建virtual server块
        if slb_config.rs and len(slb_config.rs) > 0:
            vs_block = KeepAlivedConfigBlock("virtual_server", f"{virtual_server_ip} {slb_config.virtual_server.port}")
            
            # Add virtual server parameters
            vs_block.add_param(KeepAlivedConfigParam("delay_loop", str(slb_config.virtual_server.delay_loop)))
            vs_block.add_param(KeepAlivedConfigParam("lb_algo", slb_config.virtual_server.lb_algo))
            vs_block.add_param(KeepAlivedConfigParam("lb_kind", slb_config.virtual_server.lb_kind))
            vs_block.add_param(KeepAlivedConfigParam("protocol", slb_config.virtual_server.protocol))
            
            # Add new parameters
            # For alpha, only add the parameter name when enabled (no value needed)
            if slb_config.virtual_server.alpha:
                vs_block.add_param(KeepAlivedConfigParam("alpha", ""))
            vs_block.add_param(KeepAlivedConfigParam("quorum", str(slb_config.virtual_server.quorum)))
            vs_block.add_param(KeepAlivedConfigParam("hysteresis", str(slb_config.virtual_server.hysteresis)))
            
            # Add persistence timeout if configured
            if hasattr(slb_config.virtual_server, 'persistence_timeout') and slb_config.virtual_server.persistence_timeout > 0:
                vs_block.add_param(KeepAlivedConfigParam("persistence_timeout", str(slb_config.virtual_server.persistence_timeout)))
            
            # Add real servers
            for rs in slb_config.rs:
                rs_block = KeepAlivedConfigBlock("real_server", f"{rs.ip} {rs.port}")
                rs_block.add_param(KeepAlivedConfigParam("weight", str(rs.weight)))
                
                # Add health check
                if rs.health_check_enabled:
                    health_check_block = KeepAlivedConfigBlock(slb_config.health_check.type.upper() + "_CHECK")
                    health_check_block.add_param(KeepAlivedConfigParam("connect_timeout", str(slb_config.health_check.connect_timeout)))
                    health_check_block.add_param(KeepAlivedConfigParam("delay_before_retry", str(slb_config.health_check.delay_before_retry)))
                    rs_block.add_param(health_check_block)
                
                vs_block.add_param(rs_block)
            
            # Add virtual server block to configuration
            config.params.append(vs_block)
    
    # Return configuration content
    config_str = ""
    
    # Add header comments
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    config_str += "# Generated from SLB cluster configuration\n"
    config_str += f"# Generated at {timestamp}\n"
    config_str += f"# Node role: {node_role}\n"
    config_str += f"# Interface: {slb_config.vrrp.interface or interface}\n"
    config_str += "# Cluster configuration version: 1.0\n\n"
    
    # Add all blocks with appropriate comments
    for i, param in enumerate(config.params):
        if isinstance(param, KeepAlivedConfigBlock):
            if param.name == "global_defs":
                pass  # No additional comment needed for global_defs
            elif param.name == "vrrp_instance":
                pass  # No additional comment needed for vrrp_instance
            elif param.name == "virtual_server":
                config_str += "# Virtual server configuration\n"
        config_str += param.to_str() + "\n\n"
    
    return config_str