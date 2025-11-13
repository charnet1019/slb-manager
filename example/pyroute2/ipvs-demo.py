#!/usr/bin/env python3

from socket import IPPROTO_TCP, IPPROTO_UDP
from pyroute2 import IPVS, IPVSService, IPVSDest

import json

class IPVSManager:
    def __init__(self):
        self.ipvs = IPVS()

    def is_vip_exists(self, vip_addr, vip_port, protocol=IPPROTO_TCP):
        for s in self.ipvs.service('dump'):
            service = IPVSService.from_message(s)
            if (service.get('addr') == vip_addr and
                service.get('port') == vip_port and
                service.get('protocol') == protocol):
                return True
        return False

    def get_services(self):
        """
        获取所有IPVS服务的信息，以JSON格式返回
        """
        services_list = []
        #print(self.ipvs.service('dump'))
        #print('* ' * 30)
        for s in self.ipvs.service('dump'):
            service = IPVSService.from_message(s)
            #print(service)
            # 将service对象转换为字典格式
            service_info = {
                "addr": service.get('addr'),
                "port": service.get('port'),
                "protocol": service.get('protocol'),
                "sched_name": service.get('sched_name'),
                "timeout": service.get('timeout'),
                "flags": service.get('flags'),
                "fwmark": service.get('fwmark'),
                "af": service.get('af')
            }
            services_list.append(service_info)
        return json.dumps(services_list, indent=2)

    def is_real_server_exists(self, vip_addr, vip_port, real_addr, real_port, protocol=IPPROTO_TCP):
        for s in self.ipvs.service('dump'):
            service = IPVSService.from_message(s)
            print(service.get('addr'), service.get('port'), service.get('protocol'))
            if (service.get('addr') == vip_addr and
                service.get('port') == vip_port and
                service.get('protocol') == protocol):
                for d in self.ipvs.dest('dump', service=service):
                    dest = IPVSDest.from_message(d)
                    print(dest)
                    print(dest.get('addr'), dest.get('port'))
                    if (dest.get('addr') == real_addr and
                        dest.get('port') == real_port):
                        return True
                return False
        return False

    def get_real_servers(self, vip_addr=None, vip_port=None, protocol=IPPROTO_TCP):
        real_server_list = []
        for s in self.ipvs.service("dump"):
            service = IPVSService.from_message(s)
            if vip_addr and vip_port:
                if (service.get('addr') != vip_addr or
                    service.get('port') != vip_port or
                    service.get('protocol') != protocol):
                    continue
            for d in self.ipvs.dest("dump", service=service):
                dest = IPVSDest.from_message(d)
                real_server_list.append({
                    "vip_addr": service.get("addr"),
                    "vip_port": service.get("port"),
                    "real_addr": dest.get("addr"),
                    "real_port": dest.get("port")
                })
        return real_server_list

    def create_service(self, vip_addr, vip_port, protocol=IPPROTO_TCP, sched_name='rr', timeout=0, flags=None):
        if self.is_vip_exists(vip_addr, vip_port, protocol):
            print(f"Service {vip_addr}:{vip_port} already exists.")
            return
        service_params = {
            'addr': vip_addr,
            'port': vip_port,
            'protocol': protocol,
            'sched_name': sched_name,
            'timeout': timeout,
        }
        if flags:
            service_params['flags'] = flags
        service = IPVSService(**service_params)
        self.ipvs.service("add", service=service)
        print(f"Service {vip_addr}:{vip_port} created.")

    def delete_service(self, vip_addr, vip_port, protocol=IPPROTO_TCP):
        if not self.is_vip_exists(vip_addr, vip_port, protocol):
            print(f"Service {vip_addr}:{vip_port} does not exist.")
            return
        service = IPVSService(
            addr=vip_addr,
            port=vip_port,
            protocol=protocol
        )
        self.ipvs.service("del", service=service)
        print(f"Service {vip_addr}:{vip_port} deleted.")

    def delete_real_server(self, vip_addr, vip_port, real_addr, real_port, protocol=IPPROTO_TCP):
        if not self.is_real_server_exists(vip_addr, vip_port, real_addr, real_port, protocol):
            print(f"Real server {real_addr}:{real_port} not exist under VIP {vip_addr}:{vip_port}.")
            return
        service = IPVSService(
            addr=vip_addr,
            port=vip_port,
            protocol=protocol
        )
        real_server = IPVSDest(
            addr=real_addr,
            port=real_port
        )
        self.ipvs.dest("del", service=service, dest=real_server)
        print(f"Real server {real_addr}:{real_port} deleted from VIP {vip_addr}:{vip_port}.")

    def add_real_server(self, vip_addr, vip_port, real_addr, real_port, protocol=IPPROTO_TCP):
        if not self.is_vip_exists(vip_addr, vip_port, protocol):
            print(f"VIP {vip_addr}:{vip_port} does not exist, creating service first.")
            self.create_service(vip_addr, vip_port, protocol)
        if self.is_real_server_exists(vip_addr, vip_port, real_addr, real_port, protocol):
            print(f"Real server {real_addr}:{real_port} already exists under VIP {vip_addr}:{vip_port}.")
            return
        service = IPVSService(
            addr=vip_addr,
            port=vip_port,
            protocol=protocol
        )
        real_server = IPVSDest(
            addr=real_addr,
            port=real_port
        )
        self.ipvs.dest("add", service=service, dest=real_server)
        print(f"Real server {real_addr}:{real_port} added to VIP {vip_addr}:{vip_port}.")

    #def add_real_servers(self, vip_addr, vip_port, real_list, protocol=IPPROTO_TCP):
    #    """
    #    批量添加 real server。real_list: [(ip, port), (ip, port), ...]
    #    """
    #    for addr, port in real_list:
    #        self.add_real_server(vip_addr, vip_port, addr, port, protocol)

    def add_real_servers(self, vip_addr, vip_port, real_list, protocol=IPPROTO_TCP):
        """
        同步 real servers：删除不在 real_list 中的旧 real server，添加 real_list 中不存在的 real server
        real_list: [(ip, port), (ip, port), ...]
        """
        # 确保VIP存在
        if not self.is_vip_exists(vip_addr, vip_port, protocol):
            print(f"VIP {vip_addr}:{vip_port} does not exist, creating service first.")
            self.create_service(vip_addr, vip_port, protocol)

        # 获取当前已存在的 real servers
        current = self.get_real_servers(vip_addr, vip_port, protocol)
        current_set = {(rs["real_addr"], rs["real_port"]) for rs in current}
        desired_set = set(real_list)

        # 找出需要删除的
        to_delete = current_set - desired_set
        # 找出需要新增的
        to_add = desired_set - current_set

        for addr, port in to_delete:
            self.delete_real_server(vip_addr, vip_port, addr, port, protocol)

        for addr, port in to_add:
            self.add_real_server(vip_addr, vip_port, addr, port, protocol)


    def delete_real_servers(self, vip_addr, vip_port, real_list, protocol=IPPROTO_TCP):
        """
        批量删除 real server。real_list: [(ip, port), (ip, port), ...]
        """
        for addr, port in real_list:
            self.delete_real_server(vip_addr, vip_port, addr, port, protocol)

if __name__ == '__main__':
    manager = IPVSManager()
    vip = "192.168.100.219"
    vip_port = 80
    real_servers = [
        ("192.168.100.217", 80),
        ("192.168.100.218", 80)
    ]

    # 创建VIP service（如果不存在）
    manager.create_service(vip, vip_port)

    # 批量添加 real server（自动判断是否已存在）
    manager.add_real_servers(vip, vip_port, real_servers)

    # 输出所有 real server 信息
    real_server_infos = manager.get_real_servers(vip, vip_port)
    for rs in real_server_infos:
       print(f"VIP {rs['vip_addr']}:{rs['vip_port']} -> Real Server {rs['real_addr']}:{rs['real_port']}")

    # 判断VIP和real server是否存在
    print("VIP exists:", manager.is_vip_exists(vip, vip_port))
    for addr, port in real_servers:
       print(f"Real server {addr}:{port} exists:", manager.is_real_server_exists(vip, vip_port, addr, port))

    # 测试get_services方法
    services_info = manager.get_services()
    print("All Services Info:")
    print(services_info)

    # 批量删除 real server
    manager.delete_real_servers(vip, vip_port, real_servers)

    # 删除整个 service
    manager.delete_service(vip, vip_port)