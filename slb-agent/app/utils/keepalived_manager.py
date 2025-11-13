    def parse_config_real_servers(self) -> List[Dict[str, str]]:
        """
        从配置文件中解析真实服务器信息（通过keepalived-api）
        
        Returns:
            List[Dict[str, str]]: 真实服务器信息列表
        """
        servers = []
        try:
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