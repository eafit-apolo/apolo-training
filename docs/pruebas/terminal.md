# Prueba de carga y seguridad de las terminales (T-07)

**Objetivo:** que la terminal real aguante el piloto (unas 15 personas a la
vez) y no abra huecos de seguridad: que no se pueda saltar a otro host ni
entrar como otro usuario, que se valide el `Origin` del WebSocket y que haya
un límite de claves erradas.

**Estado (16-dic-2026):** carga y sondas corridas en la 116 y la 117 con la
v0.5.0 (sección 5). Falta desplegar la corrección y repetir las sondas de
claves erradas (5.4).

## 1. Resumen

| Qué                                                 | Resultado                                                                                                    |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 15 sesiones simultáneas                             | 15/15 terminadas con `exit`, latencia p95 0,21 s. 116: CPU máx. 25 %, +164 MB. 117: `terminal` 16 % y 66 MiB |
| `Origin` ajeno, parecido, `null`, otro esquema, sin | 403 antes de aceptar el WebSocket                                                                            |
| Parámetros en la URL (`?host=…&usuario=root`)       | 403                                                                                                          |
| Sin sesión o con una cookie inventada               | `sesion_invalida`, sin abrir SSH                                                                             |
| Mensajes que intentan elegir host o usuario         | Ignorados: el shell sigue siendo el del usuario de la sesión                                                 |
| Salto desde la VM a FreeIPA, dev2 y la red .5       | Cerrado en los 6 destinos probados (nftables de la 116, I-03)                                                |
| `sudo` desde una cuenta del curso                   | Negado                                                                                                       |
| **Claves erradas desde la plataforma**              | **Hallazgo: sin tope** (6 por conexión, ilimitadas; 18 en 3 conexiones). Corregido: 5 por usuario, 15 min    |
| fail2ban en la 116                                  | La 117 sigue en la lista blanca y no quedó bloqueada; desde otra IP bloquea a la 5.ª (I-09, 12-nov)          |

## 2. Hallazgo: el gateway no limitaba las claves erradas (corregido)

La 117 está en la lista blanca de fail2ban de la 116 (I-09) porque todas las
terminales de la plataforma entran por su IP: si fail2ban la bloqueara, nadie
podría usar la terminal. La I-09 y `ansible/README.md` decían que «el límite
de intentos lo pone el gateway», pero el gateway de la T-05 no tenía ninguno.

Qué pasaba: sshd deja probar 6 claves por conexión (`MaxAuthTries`), asyncssh
las reintenta mientras sshd pregunte, y al cerrarse bastaba reabrir la
terminal para tener otras 6. Con una cookie de sesión robada (sin saber la
clave de la VM), alguien podía probar claves de esa cuenta en la VM sin límite
y sin que fail2ban lo viera.

Medido con `prueba_terminal.py sondas` contra la 117 (v0.5.0) y la 116 el
16-dic, con la cuenta de prueba `carga01`:

```text
[MAL] Claves erradas, conexión 1 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Claves erradas, conexión 2 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Claves erradas, conexión 3 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Tope de claves erradas en 3 conexiones: esperado <= 5, obtenido 18
```

Además el usuario veía `error` (falla genérica) y no `ssh_rechazado`: OpenSSH
corta a la 6.ª clave con un error de protocolo y el gateway lo trataba como
una falla de red. En el log de la 117:

```text
WARNING terminal ssh falló usuario=carga01 error=ProtocolError Too many authentication failures
INFO terminal fin usuario=carga01 motivo=error duracion=21s
```

Corrección (esta rama), en `terminal/app/intentos.py` y `terminal/app/ssh.py`:

- La misma regla que fail2ban y el login de la plataforma: **5 claves erradas
  en 10 minutos bloquean la terminal de ese usuario 15 minutos**, sumando
  todas sus conexiones. El usuario ve el aviso en español e inglés y la
  terminal cierra con `ssh_rechazado` (la app ya lo traduce; no cambia el
  contrato). Con el usuario bloqueado no se abre SSH hacia la VM.
- El corte de sshd justo después de una clave errada también cierra con
  `ssh_rechazado`. Con el límite por defecto no se llega a él (el gateway
  bloquea a la 5.ª), pero sí si alguien sube `TERMINAL_INTENTOS_MAXIMOS`.

Detalle en [`terminal/README.md`](../../terminal/README.md), «Límite de claves
erradas». En el banco local (sección 3), después de la corrección:

```text
[OK ] Claves erradas, conexión 1 (5 claves pedidas): esperado ssh_rechazado, obtenido ssh_rechazado
[OK ] Claves erradas, conexión 2 (0 claves pedidas): esperado ssh_rechazado, obtenido ssh_rechazado
[OK ] Claves erradas, conexión 3 (0 claves pedidas): esperado ssh_rechazado, obtenido ssh_rechazado
[OK ] Tope de claves erradas en 3 conexiones: esperado <= 5, obtenido <= 5
```

En la 117: _pendiente_ del despliegue (sección 5.4).

Pruebas nuevas: `tests/test_intentos.py` (regla, ventana, bloqueo, y cómo
cuenta el cliente SSH: reintento, corte de sshd, cerrar sin responder, cambio
de clave del primer ingreso) y cinco en `tests/test_integracion.py` con un
sshd de verdad, una de ellas cortando como OpenSSH. 66 pruebas en total,
repetidas sin fallos al azar, y 13 mutaciones de la corrección detectadas.

Efecto aceptado: quien conozca el usuario y tenga una sesión de la plataforma
puede bloquear la terminal de esa cuenta 15 minutos, igual que puede bloquear
su login en la plataforma. Los contadores viven en memoria: reiniciar el
contenedor `terminal` los borra.

## 3. La herramienta

[`terminal/pruebas/prueba_terminal.py`](../../terminal/pruebas/prueba_terminal.py)
corre desde el equipo del administrador con la VPN y hace lo mismo que el
navegador: `POST /api/auth/login`, WebSocket a `/ws/terminal` con `Origin` y
la cookie `at`, y responde las preguntas de sshd en la terminal. No necesita
entrar a la 116 ni a la 117. No guarda claves ni la salida de la terminal: solo
tiempos, conteos y motivos de cierre.

| Orden      | Qué hace                                                                                              |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| `preparar` | Primer ingreso de cada cuenta: cambia la clave temporal en la plataforma y en la VM (PAM la pide)     |
| `carga`    | N sesiones a la vez (15 por defecto): login, terminal, un `sbatch` corto y comandos durante 5 minutos |
| `sondas`   | Intentos indebidos de la tabla del resumen; las claves erradas van al final porque bloquean la cuenta |

Cada sesión de la carga teclea, con pausas de 3 a 8 s, `hostname`, `ls`,
`module avail`, `sinfo`, `squeue`, `seq 1 3000` (mucha salida por el puente),
un `python3` corto, `sacct` y un `sbatch` de 20 s al principio (y `scancel`
al final). Mide por sesión el login en la API, el tiempo hasta «conectado», el
primer comando (perfil y Lmod) y la latencia de cada comando (p50, p95, máx).

Los logins van en fila antes de abrir las terminales: la API admite 10 por
minuto por IP (B-09) y todas las cuentas salen del mismo equipo; ante un 429
la herramienta espera lo que diga `Retry-After`. `preparar` se puede repetir.

Las claves van en un CSV **fuera del repo** (`usuario,clave,temporal`).

### Banco local (sin VPN)

Antes de usarla contra la 117 se probó contra el gateway real (`create_app`)
con una API falsa y un sshd de asyncssh que imita a PAM (clave vencida en el
primer ingreso, `MaxAuthTries 6`). Con 15 cuentas: `preparar` 15/15, `carga`
15/15 con `exit` y `sondas` todo rechazado. Los tiempos del banco no dicen
nada de la VM.

## 4. Lo que se esperaba

- **116** (4 vCPU, 12 GB): cada sesión es un par de `sshd-session` y un `bash`
  con el perfil y Lmod; 15 no deberían notarse. Lo que sí llena la VM son los
  trabajos de Slurm (un trabajo de 4 núcleos la ocupa entera, V-03), que ya
  limita la QOS `curso`.
- **117** (2 vCPU, 4 GB): un solo proceso de uvicorn con asyncio para todas las
  terminales (sin `--workers`, por el registro en memoria). El costo es el
  cifrado SSH y el reenvío de bytes; `seq 1 3000` en las 15 a la vez es el pico.
- `MaxStartups 30:50:60` (I-09) deja 15 conexiones sin autenticar a la vez.

## 5. Corrida en la 116 y la 117

16-dic-2026, con la VPN y la v0.5.0 en la 117. Cuentas de prueba `carga01` a
`carga15` (8 apolo2 y 7 apolo3), dadas de baja al terminar (5.6).

### 5.1 Cuentas

En la 116, como root, una alta por cuenta (la clave temporal sale al final):

```bash
apolo-training-admin alta carga01 --cluster apolo2 --nombre "Carga 01" --correo carga01@example.invalid
```

En el equipo propio, el CSV (`usuario,clave,temporal`, permisos 600, fuera del
repo) con una clave nueva al azar por cuenta y la temporal de la alta. Luego,
desde `terminal/`:

```bash
.venv/bin/python -m pruebas.prueba_terminal --cuentas ~/t07/cuentas.csv preparar
```

Resultado: las 15 `lista` (plataforma y VM con la clave nueva).

### 5.2 Medición

Mientras corría la carga, por SSH como `admin` y sin sudo:

- `vmstat -t -S M 5` en la 116 y en la 117 (memoria usada = total − libre −
  búfer − caché);
- cada 10 s, `docker stats --no-stream` en la 117 y, en la 116, los procesos
  `sshd-session` y los de las cuentas de carga (`ps`).

### 5.3 Carga

```bash
.venv/bin/python -m pruebas.prueba_terminal --cuentas ~/t07/cuentas.csv carga --salida ~/t07/carga.json
```

Resultado (11:34:49 a 11:40:07):

```text
{"sesiones": 15, "terminadas_con_exit": 15, "comandos": 816, "lat_p50": 0.078, "lat_p95": 0.206, "lat_max": 0.444}
```

| Medida                             | 116 (4 vCPU, 11,7 GB)  | 117 (2 vCPU, 3,6 GB)              |
| ---------------------------------- | ---------------------- | --------------------------------- |
| CPU máxima / promedio, en la carga | 25 % / 5,1 %           | 26 % / 5,9 %                      |
| CPU máxima / promedio, en reposo   | 3 % / 1,3 %            | 22 % / 5,4 %                      |
| Memoria usada máxima               | 548 MB (384 en reposo) | 769 MB (781 en reposo)            |
| Contenedor `terminal` (máx.)       | —                      | 15,8 % CPU, 66 MiB (53 en reposo) |
| Contenedor `api` (máx.)            | —                      | 5,9 % CPU, 147 MiB                |
| Procesos `sshd-session` (máx.)     | 30 (dos por sesión)    | —                                 |

Por sesión: login en la API de 0,23 a 0,41 s (una esperó 22 s por el 429), del
WebSocket a «conectado» de 0,72 a 1,00 s (incluye mandar la clave), primer
comando de 0,13 a 0,42 s (perfil y Lmod) y de 52 a 57 comandos en 5 minutos.

Lectura: 15 terminales a la vez no son un problema para ninguna de las dos
VMs. La 116 sube 164 MB y usa en promedio el 5 % de sus 4 núcleos. En la 117
el gateway llega a 16 % de un núcleo y 66 MiB, y la CPU total casi no cambia
frente al reposo (parte de sus picos es el propio `docker stats` del
muestreo). El piloto (5 a 8 voluntarios) queda muy por debajo. Lo que sí puede
llenar la 116 son los trabajos de Slurm de los laboratorios, no las
terminales.

Primer intento (11:25): 10 de las 15 cuentas recibieron 429 en el login,
porque la API admite 10 por minuto por IP y todas salían del mismo equipo. Las
5 que entraron dieron los mismos tiempos. La herramienta ahora hace los logins
en fila; en el piloto cada persona entra con su propia IP de la VPN.

### 5.4 Sondas

`--destino` lleva lo que la 116 no debe alcanzar; las IPs están en el Vault y
no van aquí:

```bash
.venv/bin/python -m pruebas.prueba_terminal --cuentas ~/t07/cuentas.csv sondas --destino <ip-freeipa-apolo2>:443 --destino <ip-freeipa-apolo3>:443 --destino <ip-dev2>:22 --destino <ip-dev2>:8006 --destino <ip-red-servicios>:80 --destino <ip-117>:5432
```

Resultado contra la v0.5.0: todo rechazado menos las claves erradas (sección
2).

```text
[OK ] Origin de otro sitio: esperado 403, obtenido 403
[OK ] Sin Origin (cliente que no es navegador): esperado 403, obtenido 403
[OK ] Origin parecido (sufijo): esperado 403, obtenido 403
[OK ] Origin con http: esperado 403, obtenido 403
[OK ] Origin null (iframe con sandbox): esperado 403, obtenido 403
[OK ] Parámetros host/usuario en la URL: esperado 403, obtenido 403
[OK ] Sin cookie de sesión: esperado sesion_invalida, obtenido sesion_invalida
[OK ] Cookie inventada: esperado sesion_invalida, obtenido sesion_invalida
[OK ] Mensajes para elegir host o usuario (sigue el mismo usuario): esperado carga01, obtenido carga01
[OK ] sudo desde la cuenta del curso: esperado negado, obtenido negado
[OK ] Salto desde apolo-training al destino 1 de --destino: esperado cerrado, obtenido cerrado
[OK ] Salto desde apolo-training al destino 2 de --destino: esperado cerrado, obtenido cerrado
[OK ] Salto desde apolo-training al destino 3 de --destino: esperado cerrado, obtenido cerrado
[OK ] Salto desde apolo-training al destino 4 de --destino: esperado cerrado, obtenido cerrado
[OK ] Salto desde apolo-training al destino 5 de --destino: esperado cerrado, obtenido cerrado
[OK ] Salto desde apolo-training al destino 6 de --destino: esperado cerrado, obtenido cerrado
[MAL] Claves erradas, conexión 1 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Claves erradas, conexión 2 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Claves erradas, conexión 3 (6 claves pedidas): esperado ssh_rechazado, obtenido error
[MAL] Tope de claves erradas en 3 conexiones: esperado <= 5, obtenido 18
```

Los seis destinos: FreeIPA de Apolo II y de Apolo III (443), dev2 por SSH y
por la consola de Proxmox, la red de servicios .5 y la base de datos de la 117.

Después de desplegar la corrección: _pendiente_ (se espera 5 claves en la
conexión 1, 0 en las demás, todas `ssh_rechazado`, y el tope en `[OK ]`).

### 5.5 fail2ban en la 116

Después de las sondas, en la 116 como root:

```text
[root@apolo-training ~]# fail2ban-client status sshd
Status for the jail: sshd
|- Filter
|  |- Currently failed: 0
|  |- Total failed:     9
|  `- Journal matches:  _SYSTEMD_UNIT=sshd.service + _COMM=sshd + _COMM=sshd-session
`- Actions
   |- Currently banned: 0
   |- Total banned:     1
   `- Banned IP list:
[root@apolo-training ~]# fail2ban-client get sshd ignoreip
These IP addresses/networks are ignored:
|- 127.0.0.0/8
|- ::1
`- <ip-117>
```

La 117 sigue en la lista blanca y, después de las 18 claves erradas que
llegaron por el gateway, no quedó bloqueada: fail2ban descarta las líneas de
las IPs ignoradas (ni siquiera cuentan en `Total failed`). Por eso el límite
tiene que estar en el gateway.

El bloqueo de una IP con claves erradas por SSH directo no se repitió en esta
prueba: lo dejó probado la I-09 el 12-nov (5 claves erradas desde la VPN,
`Banned IP list` con esa IP; evidencia en la nota de la I-09). `Total banned:
1` es el acumulado desde que arrancó fail2ban.

### 5.6 Limpieza

En la 116, como root, una baja por cuenta, de `carga01` a `carga15`:

```bash
apolo-training-admin baja carga01
```

Y borrar el CSV del equipo.

## 6. Hallazgos

| Hallazgo                                                                                                                                            | Qué se hace                                                                                                   |
| --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Sin límite de claves erradas en el gateway (18 en 3 conexiones)                                                                                     | Corregido en esta rama (sección 2)                                                                            |
| El corte de sshd a la 6.ª clave se mostraba como `error` y no como clave errada                                                                     | Corregido en esta rama (sección 2)                                                                            |
| La API limita los logins a 10 por minuto por IP: un grupo detrás de una sola IP (un aula con NAT) no podría entrar a la vez                         | Sin cambio para el piloto (cada persona tiene su IP de la VPN); tenerlo en cuenta si se abre sin VPN (fase 2) |
| En la auditoría de la plataforma hay 15 `login_fallido` de `carga01`–`carga15` (16-dic, ~11:33): un `preparar` repetido con la temporal ya cambiada | Explicado aquí para la Q-01; `preparar` ahora se puede repetir                                                |
| El `Origin` solo frena a otras páginas en un navegador: un cliente propio lo puede poner. Lo que protege es la cookie de sesión y la clave de la VM | Por diseño; sin cambio                                                                                        |
| Los contadores del límite y el registro de sesiones se pierden al reiniciar el contenedor                                                           | Aceptado (un solo proceso, T-05); anotado en el README                                                        |
| Cuentas `carga01`–`carga15` en la 116 y la plataforma                                                                                               | Darlas de baja al terminar (5.6); revisar en la Q-01 que no quede ninguna cuenta de prueba activa             |
