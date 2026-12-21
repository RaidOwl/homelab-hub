# Despliegue en Proxmox (LXC)

El descubrimiento de la LAN necesita estar en la misma red que los equipos y poder
enviar paquetes ARP y NDP, así que el contenedor usa la red del host (`network_mode: host`).

## 1. Crear el LXC

En la shell del nodo de Proxmox (ajusta el ID `120`, el almacenamiento y el bridge):

```bash
pveam update
TEMPLATE=$(pveam available --section system | awk '/debian-13-standard/ {print $2}' | tail -1)
pveam download local "$TEMPLATE"

pct create 120 "local:vztmpl/$TEMPLATE" \
  --hostname homelab-hub \
  --cores 2 --memory 1024 --swap 512 \
  --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=dhcp,ip6=auto \
  --unprivileged 1 \
  --features nesting=1,keyctl=1 \
  --onboot 1
pct start 120
```

- `nesting=1,keyctl=1` son necesarios para ejecutar Docker dentro de un LXC.
- Conecta `net0` al mismo bridge que la LAN principal (sin VLAN tag, ya que la red es plana).
- Conviene reservar su IP en el DHCP de Technitium.

Si prefieres una VM, cualquier Debian/Ubuntu sirve igual; los pasos 2 y 3 son los mismos.

## 2. Instalar Docker

```bash
pct enter 120
apt update && apt install -y curl git
curl -fsSL https://get.docker.com | sh
```

## 3. Arrancar Homelab Hub

```bash
git clone https://github.com/satitsu/homelab-hub.git /opt/homelab-hub
cd /opt/homelab-hub
docker compose -f docker-compose.lan.yml up -d --build
```

La aplicación queda en `http://<IP-del-LXC>:8000`. Los datos se guardan en `/opt/homelab-hub/data`.

Para actualizar:

```bash
cd /opt/homelab-hub && git pull
docker compose -f docker-compose.lan.yml up -d --build
```
