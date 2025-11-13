#!/usr/bin/env python3

from socket import IPPROTO_TCP, IPPROTO_UDP
from pyroute2 import IPVS, IPVSService, IPVSDest
import time
import json

class IPVSTrafficMonitor:
    def __init__(self):
        self.ipvs = IPVS()

    def get_all_stats(self):
        result = []
        for s in self.ipvs.service('dump'):
            svc = IPVSService.from_message(s)
            svc_addr = svc.get('addr')
            svc_port = svc.get('port')
            svc_proto = 'TCP' if svc.get('protocol') == IPPROTO_TCP else 'UDP'
            svc_stats = svc.get('stats') or {}

            service_entry = {
                "vip": f"{svc_addr}:{svc_port}",
                "protocol": svc_proto,
                "service_stats": {
                    "conns": svc_stats.get('conns', 0),
                    "packets": svc_stats.get('packets', 0),
                    "bytes": svc_stats.get('bytes', 0),
                    "activeconns": svc_stats.get('activeconns', 0),
                    "inactconns": svc_stats.get('inactconns', 0)
                },
                "real_servers": []
            }

            # 获取该服务下的所有 Real Server
            for d in self.ipvs.dest('dump', service=svc):
                dest = IPVSDest.from_message(d)
                dest_addr = dest.get('addr')
                dest_port = dest.get('port')
                dest_stats = dest.get('stats') or {}

                rs_entry = {
                    "real_server": f"{dest_addr}:{dest_port}",
                    "conns": dest_stats.get('conns', 0),
                    "packets": dest_stats.get('packets', 0),
                    "bytes": dest_stats.get('bytes', 0),
                    "activeconns": dest_stats.get('activeconns', 0),
                    "inactconns": dest_stats.get('inactconns', 0)
                }
                service_entry["real_servers"].append(rs_entry)

            result.append(service_entry)
        return result

    def print_stats(self):
        all_stats = self.get_all_stats()
        if not all_stats:
            print("No IPVS services found.")
            return

        for svc in all_stats:
            print(f"\n=== VIP: {svc['vip']} ({svc['protocol']}) ===")
            ss = svc['service_stats']
            print(f"  Service Total: conns={ss['conns']}, packets={ss['packets']}, bytes={ss['bytes']}, "
                  f"active={ss['activeconns']}, inactive={ss['inactconns']}")

            for rs in svc['real_servers']:
                print(f"  -> RS {rs['real_server']}: "
                      f"conns={rs['conns']}, packets={rs['packets']}, bytes={rs['bytes']}, "
                      f"active={rs['activeconns']}, inactive={rs['inactconns']}")

    def monitor(self, interval=5):
        """持续监控，每 interval 秒打印一次"""
        try:
            while True:
                print(f"\n{'='*60}")
                print(f"IPVS Traffic Stats at {time.strftime('%Y-%m-%d %H:%M:%S')}")
                print('='*60)
                self.print_stats()
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nMonitoring stopped.")

if __name__ == '__main__':
    monitor = IPVSTrafficMonitor()

    # 示例：单次打印
    print("Single snapshot of IPVS traffic stats:")
    monitor.print_stats()

    # 取消注释以下行以启用持续监控
    # monitor.monitor(interval=3)
