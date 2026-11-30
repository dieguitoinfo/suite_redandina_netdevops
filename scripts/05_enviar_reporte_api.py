"""Envía el inventario JSON a la API usando un token Bearer."""
from pathlib import Path
import json
import os
import sys

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def main():
    api_url = os.getenv("API_URL")
    raw_token = os.getenv("API_TOKEN")
    inventory_path = ROOT / "datos" / "inventario_regional.json"

    if not api_url or not raw_token:
        sys.exit("Faltan API_URL o API_TOKEN en .env")

    if not inventory_path.exists():
        sys.exit("No existe datos/inventario_regional.json; ejecuta primero el ETL")

    raw_token = raw_token.strip()
    if raw_token.lower().startswith("bearer "):
        token = raw_token
    elif raw_token.startswith("Bearer_"):
        token = "Bearer " + raw_token[len("Bearer_"):]
    else:
        token = "Bearer " + raw_token

    try:
        with inventory_path.open(encoding="utf-8") as file:
            payload = json.load(file)

        response = requests.post(
            api_url,
            json=payload,
            headers={"Authorization": token},
            timeout=20,
        )
        print("HTTP {}".format(response.status_code))
        print(response.text)
        response.raise_for_status()
    except (requests.RequestException, ValueError, OSError) as exc:
        sys.exit("Error al enviar el inventario: {}".format(exc))


if __name__ == "__main__":
    main()