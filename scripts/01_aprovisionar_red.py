"""Configura interfaces de gestión, loopbacks y OSPF en los cinco routers."""
from pathlib import Path
import os
import sys

from dotenv import load_dotenv
from netmiko import ConnectHandler

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

ROUTERS = [
    {"hostname": "RTR-CORE-HUARAZ", "ip": "192.168.1.1", "sede": "Huaraz", "octeto": 1},
    {"hostname": "RTR-SUC-CARAZ", "ip": "192.168.1.2", "sede": "Caraz", "octeto": 2},
    {"hostname": "RTR-SUC-CARHUAZ", "ip": "192.168.1.3", "sede": "Carhuaz", "octeto": 3},
    {"hostname": "RTR-SUC-YUNGAY", "ip": "192.168.1.4", "sede": "Yungay", "octeto": 4},
    {"hostname": "RTR-SUC-CHIMBOTE", "ip": "192.168.1.5", "sede": "Chimbote", "octeto": 5},
]


def get_credentials():
    user, password = os.getenv("SSH_USER"), os.getenv("SSH_PASS")
    if not user or not password:
        sys.exit("Faltan SSH_USER o SSH_PASS en el archivo .env")
    return user, password


def build_commands(router):
    octeto = router["octeto"]
    commands = [
        f"interface FastEthernet0/0",
        f"description Gestion {router['sede']}",
        f"ip address {router['ip']} 255.255.255.0",
        "no shutdown",
    ]
    for suffix, servicio in ((10, "Gestion"), (20, "Clientes"), (30, "Servicios")):
        commands.extend([
            f"interface Loopback{suffix}",
            f"description {router['sede']} - {servicio}",
            f"ip address 10.{octeto}.{suffix}.1 255.255.255.255",
        ])
    commands.extend([
        "router ospf 1",
        "network 192.168.1.0 0.0.0.255 area 0",
        f"network 10.{octeto}.10.1 0.0.0.0 area 0",
        f"network 10.{octeto}.20.1 0.0.0.0 area 0",
        f"network 10.{octeto}.30.1 0.0.0.0 area 0",
    ])
    return commands


def main():
    user, password = get_credentials()
    for router in ROUTERS:
        device = {
            "device_type": "cisco_ios", "host": router["ip"],
            "username": user, "password": password,
            "conn_timeout": 10, "auth_timeout": 10,
        }
        print(f"[{router['hostname']}] Conectando y aprovisionando...")
        try:
            with ConnectHandler(**device) as connection:
                output = connection.send_config_set(build_commands(router))
                print(output)
                print(f"[{router['hostname']}] Configuración aplicada.")
        except Exception as exc:
            print(f"[{router['hostname']}] ERROR: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
