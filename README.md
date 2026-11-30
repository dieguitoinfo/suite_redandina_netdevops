# Suite de automatización Red Andina

Proyecto práctico para administrar cinco routers Cisco IOS de la región Áncash desde un contenedor Linux con Python. Incluye aprovisionamiento de interfaces y OSPF, respaldos, vigilancia, conversión XML a JSON y envío de inventario por HTTP.

## 1. Topología y direccionamiento

En GNS3 conecta RTR-CORE-HUARAZ y los cuatro routers de sucursal a un switch Ethernet común. Conecta también el contenedor `Python-Go-Perl-PHP-1` y el nodo NAT. Configura el adaptador de cada router como FastEthernet0/1 y el contenedor como eth0.

| Router | Gestión Fa0/0 | Loopback10 | Loopback20 | Loopback30 | Sede |
|---|---|---|---|---|---|
| RTR-CORE-HUARAZ | 192.168.1.1/24 | 10.1.10.1/32 | 10.1.20.1/32 | 10.1.30.1/32 | Huaraz |
| RTR-SUC-CARAZ | 192.168.1.2/24 | 10.2.10.1/32 | 10.2.20.1/32 | 10.2.30.1/32 | Caraz |
| RTR-SUC-CARHUAZ | 192.168.1.3/24 | 10.3.10.1/32 | 10.3.20.1/32 | 10.3.30.1/32 | Carhuaz |
| RTR-SUC-YUNGAY | 192.168.1.4/24 | 10.4.10.1/32 | 10.4.20.1/32 | 10.4.30.1/32 | Yungay |
| RTR-SUC-CHIMBOTE | 192.168.1.5/24 | 10.5.10.1/32 | 10.5.20.1/32 | 10.5.30.1/32 | Chimbote |

El contenedor usa `192.168.1.100/24`. La puerta de enlace a Internet depende de la configuración de NAT de GNS3. Comprueba primero los pings de gestión y el acceso SSH desde el contenedor.

## 2. Preparar routers y entorno

En cada router, sustituye el hostname por el correspondiente de la tabla y configura SSH. Ejecuta `crypto key generate rsa modulus 1024` después del dominio.

```text
enable
configure terminal
hostname RTR-CORE-HUARAZ
ip domain-name redandina.local
username admin privilege 15 secret <contraseña-del-examen>
crypto key generate rsa modulus 1024
ip ssh version 2
line vty 0 4
 login local
 transport input ssh
end
write memory
```

En el contenedor:

```bash
cd suite_redandina_netdevops
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` localmente con los valores entregados para el examen. Nunca subas ese archivo. Desde el directorio del proyecto, valida conectividad con `ping -c 2 192.168.1.1` y `ssh admin@192.168.1.1` (repite para `.2` a `.5`).

## 3. Ejecutar los scripts

Ejecuta desde la raíz del proyecto, con el entorno virtual activo y los routers accesibles:

```bash
python scripts/01_aprovisionar_red.py
python scripts/02_backup_masivo.py
python scripts/03_vigilante_triggers.py --rondas 3 --intervalo 15
python scripts/04_etl_inventario.py
python scripts/05_enviar_reporte_api.py
```

El aprovisionamiento configura Fa0/1, crea las tres loopbacks y publica las redes conectadas en OSPF proceso 1 área 0. El respaldo crea dos archivos por router en `backups/` con el año actual en el nombre. El vigilante puede ejecutarse sin argumentos para una sola ronda. Repara interfaces que aparezcan en estado distinto de `up/up`, revisa los cuatro vecinos del core y registra eventos en `logs/auditoria_noc.log`.

El ETL valida que cada router tenga tres loopbacks según el inventario y genera `datos/inventario_regional.json`. El último script publica ese JSON en la URL configurada en `.env` con el token Bearer.

## 4. Pruebas en Postman

Crea la colección `RedAndina_NOC_Collection` y configura `Authorization: Bearer Token` usando el mismo token local:

1. GET `https://httpbin.org/get?sede=Huaraz&router=RTR-CORE-HUARAZ`
2. POST `https://httpbin.org/post`, Body → raw → JSON: pega el contenido completo de `datos/inventario_regional.json`.
3. PUT `https://httpbin.org/put`, Body → raw → JSON: `{"interfaz":"Loopback10","estado":"ACTIVO"}`.

En las tres solicitudes espera una respuesta HTTP 200. Guarda las solicitudes en la colección para mostrar la evidencia.

## 5. Flujo Git solicitado

Haz el primer commit con estructura, documentación y plantilla de entorno. Después crea las ramas, agrega solo los archivos de la fase correspondiente y fusiona cada rama en `main`:

```bash
git init -b main
git add .gitignore .env.example README.md requirements.txt
git commit -m "chore: crear estructura del proyecto"
git switch -c feature/aprovisionamiento-backups
# Ejecuta scripts 01 y 02; verifica los 10 respaldos generados antes de agregarlos.
git add scripts/01_aprovisionar_red.py scripts/02_backup_masivo.py backups
git commit -m "feat: aprovisionar routers y respaldar configuraciones"
git switch main
git merge --no-ff feature/aprovisionamiento-backups
git switch -c feature/triggers-monitoreo
git add scripts/03_vigilante_triggers.py logs/auditoria_noc.log
git commit -m "feat: vigilar interfaces y vecinos OSPF"
git switch main
git merge --no-ff feature/triggers-monitoreo
git switch -c feature/api-datos
# Ejecuta el ETL para generar el JSON a partir del XML.
git add scripts/04_etl_inventario.py scripts/05_enviar_reporte_api.py datos
git commit -m "feat: transformar inventario y publicar reporte"
git switch main
git merge --no-ff feature/api-datos
git log --oneline --graph --all
```

Crea un repositorio vacío en GitHub y enlázalo (reemplaza la URL por la de tu repositorio):

```bash
git remote add origin <URL-del-repositorio>
git push -u origin main
```

Antes de publicar, ejecuta `git status --short` y `git check-ignore .env`; `.env` debe aparecer ignorado. Los respaldos y el log válidos se producen durante la ejecución con equipos reales; no se incluyen datos inventados como evidencia.

## Evidencias para la entrega

- Topología GNS3 y `show ip ospf neighbor` en el core (cuatro vecinos).
- `show ip interface brief` en tres routers con las loopbacks arriba.
- Diez respaldos generados y una muestra de su contenido.
- Ejecución de vigilancia, reparación y registro de router inalcanzable en el log.
- Las tres peticiones Postman con estado 200 y el POST del script.
- Salida de `git log --oneline --graph --all` y repositorio GitHub.
