"""Guarda running-config y tabla de rutas de cada router."""
from pathlib import Path
import os
import sys
from datetime import date

from dotenv import load_dotenv
from netmiko import ConnectHandler

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
ROUTERS = [
    ("RTR-CORE-HUARAZ", "192.168.1.1"),
    ("RTR-SUC-CARAZ", "192.168.1.2"),
    ("RTR-SUC-CARHUAZ", "192.168.1.3"),
    ("RTR-SUC-YUNGAY", "192.168.1.4"),
    ("RTR-SUC-CHIMBOTE", "192.168.1.5"),
]


def main():
    user, password = os.getenv("SSH_USER"), os.getenv("SSH_PASS")
    if not user or not password:
        sys.exit("Faltan SSH_USER o SSH_PASS en .env")
    backup_dir = ROOT / "backups"
    backup_dir.mkdir(exist_ok=True)
    year = date.today().year
    for hostname, ip in ROUTERS:
        device = {"device_type": "cisco_ios", "host": ip,
                  "username": user, "password": password,
                  "conn_timeout": 10, "auth_timeout": 10}
        try:
            with ConnectHandler(**device) as connection:
                running = connection.send_command("show running-config")
                routes = connection.send_command("show ip route")
            (backup_dir / f"running_{hostname}_{year}.txt").write_text(running + "\n", encoding="utf-8")
            (backup_dir / f"rutas_{hostname}_{year}.txt").write_text(routes + "\n", encoding="utf-8")
            print(f"OK {hostname}: running-config y rutas guardados")
        except Exception as exc:
            print(f"ERROR {hostname}: no se pudo respaldar: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
