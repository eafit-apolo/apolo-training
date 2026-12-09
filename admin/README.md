# admin

`apolo-training-admin`: altas y bajas de los usuarios del curso, en la VM de
práctica (116) y en la plataforma (117), con un solo comando, y el reporte de
prácticas que la 116 le envía a la plataforma cada 5 minutos (V-05). Corre
como root en la 116 con el Python 3.9 de Rocky 9 y solo usa la biblioteca
estándar (y el verificador instalado, para el reporte).

| Archivo                   | Qué es                                                               |
| ------------------------- | -------------------------------------------------------------------- |
| `apolo_training_admin.py` | El comando; se instala como `/usr/sbin/apolo-training-admin`         |
| `admin.conf.example`      | Plantilla de `/etc/apolo-training/admin.conf`                        |
| `systemd/`                | Timers: archivar homes (diario) y enviar el reporte (cada 5 minutos) |
| `tests/`                  | Pruebas con dobles de los comandos y una plataforma HTTP local       |

## Uso

```bash
apolo-training-admin alta ana --cluster apolo2 --nombre "Ana Pérez" --correo ana@eafit.edu.co
apolo-training-admin baja ana
apolo-training-admin archivar
apolo-training-admin reporte            # tabla: ✓ aprobado, ~ intentado, · nada
apolo-training-admin reporte --json     # el ReporteLabs que recibe la API
apolo-training-admin reporte --enviar   # POST /api/internal/labs (lo hace el timer)
```

`--idioma en` en la alta deja la plataforma en inglés.

## Qué hace

**alta** (todo o nada):

1. `useradd -m -G <cluster>`, clave temporal aleatoria con `chpasswd` (por
   stdin, nunca en la línea de comandos) y `chage -d 0`.
2. `sacctmgr add user` en `curso-<cluster>`; hereda la QOS `curso`.
3. Perfil en `/etc/apolo-training/usuarios/<usuario>` (lo lee
   `/etc/profile.d/apolo-training.sh`).
4. `apolo-training preparar` como el usuario: material del curso en
   `~/apolo-training`.
5. `POST /api/internal/usuarios` con el token de servicio y la **misma** clave
   temporal. La plataforma también la pide cambiar en el primer ingreso.

Antes de tocar nada revisa que el usuario no exista, que la URL sea https y
que el token y el verificador estén en su sitio. Si falla un paso (o Ctrl+C),
deshace los anteriores en orden inverso (`sacctmgr delete`, `userdel -r`,
borrar el perfil) y no queda ninguna cuenta a medias. La clave se imprime al
final para entregársela al usuario.

**baja** (se puede repetir; completa lo que falte):

1. `usermod -L -e 1`: la cuenta vence y PAM rechaza todo ingreso, también
   con llave SSH. `pkill -KILL -u` corta las sesiones abiertas.
2. `scancel -u` y `sacctmgr delete user` (reintenta mientras haya trabajos
   terminando).
3. Marca `/var/lib/apolo-training/bajas/<usuario>` con la fecha.
4. `PATCH /api/internal/usuarios/<usuario>` con `activo=false` (la API revoca
   sus sesiones).

Solo da de baja a quien esté en el grupo `apolo2` o `apolo3`. Si falla la
plataforma, la VM ya quedó bloqueada y basta repetir la baja.

**archivar** (timer diario, 03:30): para cada marca de 30 días o más, si la
cuenta sigue bloqueada, empaqueta el home en
`/var/lib/apolo-training/archivo/<usuario>-<fecha>.tar.gz` (600), lo borra y
quita el perfil y la marca. La cuenta Unix queda bloqueada, no se borra: así
su UID no se reutiliza y el historial de Slurm sigue siendo suyo.

**reporte** (timer cada 5 minutos, `reporte --enviar`):

El reporte es **completo**: el mejor estado de cada práctica de cada usuario
del curso (miembros de `apolo2` y `apolo3`, menos los que tienen marca de
baja). Solo van las prácticas intentadas o aprobadas; la plataforma muestra
las demás como sin intentar. Los criterios son los del verificador instalado
(se importa `bin/apolo-training`), así que el usuario ve en la plataforma lo
mismo que con `apolo-training verificar`.

| Práctica                                    | De dónde sale                                                                                      | `fecha`                      |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------- |
| `conexion`                                  | `/var/log/lastlog`: alguna entrada por SSH (también la terminal de la plataforma). Solo `aprobado` | Última entrada               |
| `terminal`, `archivos`                      | El verificador, en un proceso hijo con el UID del usuario. `intentado` si ya existe el archivo     | Modificación del archivo     |
| `modulos`, `memoria`, `nucleos`, `paralelo` | Una sola consulta `sacct -a -A curso-apolo2,curso-apolo3` de los últimos 30 días y un `squeue -r`  | Fin del trabajo (o su envío) |

- **Qué trabajo aprobó.** El verificador solo dice si aprueba; el reporte le
  muestra los trabajos `curso-<práctica>` de a uno, en orden de fin, y el
  primero con el que aprueba es su `jobid` (en `memoria`, el `COMPLETED` que
  sigue al `OUT_OF_MEMORY`). Sin aprobar, va el último intento.
- **Archivos como el usuario.** El reporte es root y los archivos del home los
  controla el usuario: el hijo baja a sus permisos (un enlace a `/etc/shadow`
  no le sirve) y se mata a los 20 s (un archivo enorme no cuelga el timer).
- **Envío.** Con el token de `/etc/apolo-training/token` (root, 600; si no,
  ni consulta). Sin respuesta, 429, 502, 503 o 504: hasta 4 intentos,
  esperando 15, 30 y 60 s. 401 o 422 fallan de una vez. Si se agotan, el
  servicio queda en error en el journal y el siguiente envío pone todo al día.
  Se envía aunque no haya registros: así la plataforma sabe que la 116 está
  viva («última sincronización» en Mi progreso). Más de 5000 registros van en
  varios envíos.
- `detalle` es el mensaje del verificador en español, hasta 200 caracteres.
- **lastlog solo registra sesiones con terminal** (probado en Rocky 9): una
  sesión SSH interactiva o la terminal de la plataforma (abre una PTY) cuentan;
  `ssh vm comando` sin `-t` y SFTP no. `su - usuario` también escribe lastlog,
  así que un administrador que lo use aprueba `conexion` por el usuario;
  `runuser`, el que usa `alta`, no.

Revisar en la 116:

```bash
systemctl list-timers apolo-training-admin-labs.timer
journalctl -u apolo-training-admin-labs --since -15min   # «reporte enviado: …»
```

## Instalación en la 116

La hace el rol `admin` de Ansible (`ansible-playbook site.yml`), que toma el
token de `vault_token_servicio`; ver [`ansible/README.md`](../ansible/README.md).
A mano sería:

```bash
install -m 700 admin/apolo_training_admin.py /usr/sbin/apolo-training-admin
install -m 600 admin/admin.conf.example /etc/apolo-training/admin.conf   # y editar url
install -m 600 /dev/null /etc/apolo-training/token                       # y pegar el token
install -m 644 admin/systemd/apolo-training-admin-*.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now apolo-training-admin-archivar.timer apolo-training-admin-labs.timer
```

El token es el mismo que tiene la API para las rutas `/internal/*`; nunca va
al repositorio.

## Pruebas

```bash
cd admin
python -m pip install -r requirements-dev.txt
python -m pytest
```

No necesitan root, Slurm ni la API: `tests/bin/falso` reemplaza a `useradd`,
`sacctmgr`, `sacct`, etc. y registra cada llamada, y `conftest.py` levanta una
plataforma HTTP en 127.0.0.1 que responde lo que pida cada prueba (201, 409,
503, sin conexión…). Las del reporte (`test_reporte.py`) usan el verificador
real del repo (`verifier/`) y el material de `labs/`.
