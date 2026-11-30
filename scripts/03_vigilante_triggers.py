"""Repara interfaces caídas y audita los cuatro vecinos OSPF del core."""
from pathlib import Path
import argparse
import logging
import os
import re
import sys
import time

from dotenv import load_dotenv
from netmiko import ConnectHandler

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    filename=LOG_DIR / "auditoria_noc.log", level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
ROUTERS = [
    ("RTR-CORE-HUARAZ", "192.168.1.1"),
    ("RTR-SUC-CARAZ", "192.168.1.2"),
    ("RTR-SUC-CARHUAZ", "192.168.1.3"),
    ("RTR-SUC-YUNGAY", "192.168.1.4"),
    ("RTR-SUC-CHIMBOTE", "192.168.1.5"),
]
EXPECTED = {"FastEthernet0/0", "Loopback10", "Loopback20", "Loopback30"}


def parse_interfaces(output):
    found = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 5 and fields[0].lower() != "interface":
            name = fields[0]
            if re.match(r"^(FastEthernet0/0|Loopback(10|20|30))$", name, re.I):
                found[name] = (fields[-2].lower(), fields[-1].lower())
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rondas", type=int, default=1)
    parser.add_argument("--intervalo", type=int, default=15)
    args = parser.parse_args()
    user, password = os.getenv("SSH_USER"), os.getenv("SSH_PASS")
    if not user or not password:
        sys.exit("Faltan SSH_USER o SSH_PASS en .env")
    for ronda in range(1, max(1, args.rondas) + 1):
        print(f"Ronda {ronda}/{max(1, args.rondas)}")
        for hostname, ip in ROUTERS:
            device = {"device_type": "cisco_ios", "host": ip,
                      "username": user, "password": password,
                      "conn_timeout": 8, "auth_timeout": 8}
            try:
                with ConnectHandler(**device) as connection:
                    states = parse_interfaces(connection.send_command("show ip interface brief"))
                    for interface in sorted(EXPECTED):
                        state = states.get(interface)
                        if state is None or state != ("up", "up"):
                            repair = connection.send_config_set([f"interface {interface}", "no shutdown"])
                            message = f"REPARACION {hostname} {interface}: estado={state or 'ausente'}; no shutdown aplicado"
                            logging.info(message)
                            print(message)
                    if hostname == "RTR-CORE-HUARAZ":
                        neighbors = connection.send_command("show ip ospf neighbor")
                        neighbor_ids = set(re.findall(r"^\s*(\d+\.\d+\.\d+\.\d+)\s+", neighbors, re.M))
                        count = len(neighbor_ids)
                        if count != 4:
                            message = f"ALERTA CRITICA OSPF: core detecta {count} vecinos activos; se esperaban 4"
                            logging.warning(message)
                            print(message)
                        else:
                            print("OSPF OK: 4 vecinos en el core")
            except Exception as exc:
                message = f"ROUTER INALCANZABLE {hostname} ({ip}): {exc}"
                logging.error(message)
                print(message, file=sys.stderr)
        if ronda < max(1, args.rondas):
            time.sleep(max(0, args.intervalo))


if __name__ == "__main__":
    main()
