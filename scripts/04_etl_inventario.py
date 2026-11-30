"""Convierte el inventario XML validado a JSON."""
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "datos" / "inventario_regional.xml"
DESTINATION = ROOT / "datos" / "inventario_regional.json"


def main():
    try:
        tree = ET.parse(SOURCE)
    except (ET.ParseError, OSError) as exc:
        sys.exit(f"No se pudo leer el inventario XML: {exc}")
    routers = []
    for node in tree.getroot().findall("router"):
        fields = {tag: (node.findtext(tag) or "").strip() for tag in
                  ("hostname", "ip_gestion", "sede", "modelo", "total_loopbacks")}
        if any(not value for value in fields.values()):
            sys.exit(f"Ficha incompleta para el router {fields.get('hostname') or '(sin hostname)'}")
        try:
            total = int(fields["total_loopbacks"])
        except ValueError:
            sys.exit(f"total_loopbacks debe ser numérico en {fields['hostname']}")
        if total != 3:
            sys.exit(f"{fields['hostname']} tiene {total} loopbacks registradas; se requieren 3")
        fields["total_loopbacks"] = total
        routers.append(fields)
    if len(routers) != 5:
        sys.exit(f"Se esperaban 5 routers; se encontraron {len(routers)}")
    payload = {"red": "Red-Andina Telecom", "region": "Áncash", "routers": routers}
    DESTINATION.write_text(json.dumps(payload, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"JSON generado: {DESTINATION}")


if __name__ == "__main__":
    main()
