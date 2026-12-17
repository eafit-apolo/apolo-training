# Revisión de seguridad (Q-01)

**Objetivo:** llegar al piloto sin huecos de seguridad conocidos en un servicio
que da una terminal a usuarios externos.

**Estado (17-dic-2026):** revisados la 116 y la 117 (v0.5.0), el repo y sus
dependencias. Quedan abiertos los puntos marcados con ⏳ y ❌; la sección 2
dice quién los cierra y cuándo. `prueba01` se dio de baja el 17-dic.

**Cómo se revisó:** gitleaks 8.30.0, pip-audit 2.10.1 y `npm audit` sobre el
repo; nmap 7.99, curl y openssl desde el equipo de un administrador, con y sin
la VPN, solo contra las dos VMs; lectura en las VMs con la cuenta `admin`, sin
`sudo`. Nada se cambió en las VMs. La sección 3 tiene los comandos.

## 1. Lista

| Punto                         | Estado | Evidencia                                                                                                                                                                                                                                                                                                                                                                          |
| ----------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TLS                           | ✅     | TLS 1.2 y 1.3 aceptados; 1.0 y 1.1 rechazados. Certificado de Let's Encrypt hasta el 8-feb-2027; `certbot-renew.timer` activo en la 117                                                                                                                                                                                                                                            |
| Cabeceras                     | ✅     | En `/`, `/cursos`, `/api/health` e `/i18n/es.json` (17-dic): HSTS de un año, CSP, `X-Frame-Options: DENY`, `nosniff` y `Referrer-Policy`; `server: nginx` sin versión                                                                                                                                                                                                              |
| Autenticación y roles         | ✅     | argon2, cookies `Secure`/`HttpOnly`, CSRF y renovación con detección de reuso (B-03). La matriz de `docs/diseno/roles.md` se genera del OpenAPI y una prueba falla si cambia (B-09); falta la casilla de Byron                                                                                                                                                                     |
| Límites de peticiones         | ⏳     | Login: 10 por minuto por IP y bloqueo de la cuenta tras 5 fallos (15 min). La IP sale de nginx (`$remote_addr`): un `X-Forwarded-For` inventado ya no cambia la IP guardada (comprobado el 15-dic). Claves erradas en la terminal: corregido en `main` (T-07, #82), sin desplegar                                                                                                  |
| Gateway de terminal           | ✅     | Solo abre SSH al host de la VM (variable fija); los mensajes para elegir host o usuario, un `Origin` ajeno y una sesión inválida se rechazan; una sesión por usuario (sondas de la T-07, `docs/pruebas/terminal.md`, 5.4)                                                                                                                                                          |
| Rutas internas                | ✅     | Desde el equipo de un administrador con la VPN (17-dic): `POST /api/internal/labs` da 403 (solo admite la IP de la 116, W-05, #73); `/api/docs`, `/api/openapi.json` y `/media-interno/` dan 404                                                                                                                                                                                   |
| Secretos fuera del repo       | ✅     | gitleaks sin hallazgos en los 209 commits de todas las refs, incluidas las ramas de los 82 PR, con `.gitleaks.toml` (reglas por defecto más IPs y hosts internos) y con las reglas por defecto solas. En la 117 los secretos van en `secrets/` (Compose), que `admin` no puede leer; `.env` solo trae `TAG`                                                                        |
| Dependencias                  | ✅     | pip-audit sin hallazgos en `api/` y `terminal/`. `npm audit --omit=dev` sin hallazgos desde que `zod` va en 4.6.6 (`overrides`; no entraba al paquete: cero coincidencias en `dist/`). Las alertas de desarrollo no llegan a la imagen (sección 2)                                                                                                                                 |
| Respaldos probados            | ⏳     | El despliegue guarda un `pg_dump` en `backups/` (root, 700) antes de migrar. La restauración no se ha probado: W-07                                                                                                                                                                                                                                                                |
| Mínimos privilegios           | ⏳     | API y terminal con usuario propio (`USER api`, `USER terminal`), web con nginx sin privilegios; contenedores con `read_only`, `cap_drop: [ALL]` y `no-new-privileges`; base, API y terminal sin puertos publicados. `sudo` pide clave en las dos VMs. `admin` está en el grupo `docker` de la 117 (equivale a root; lo necesita el despliegue). `sshd` no se puede leer sin `sudo` |
| Puertos                       | ✅     | Desde la VPN (todos los TCP): la 116 solo 22; la 117, 22, 80 y 443. Slurm (6817–6819) y MariaDB (solo local) escuchan en la 116, pero el firewall no los deja ver. La 116 no sale a internet                                                                                                                                                                                       |
| Nada expuesto fuera de la VPN | ✅     | Sin la VPN, la 116 no responde en ningún puerto y la 117 solo en el 80, que da 404 a todo menos al reto de Let's Encrypt (lo necesita la renovación). Excepción aceptada                                                                                                                                                                                                           |
| Cuentas de prueba             | ❌     | `prueba01` (la única con clave conocida) se dio de baja el 17-dic. Siguen activas en la plataforma `carga01`–`carga15`, que hacen falta para repetir las sondas de la T-07; en la 116 existen además `prueba1`, `prueba2` y `prueba-v03`                                                                                                                                           |
| Auditoría anterior al arreglo | ✅     | Antes del 16-dic todas las IPs de la auditoría son del rango de la VPN, de la 116 (altas) o vacías (consola); ninguna parece inventada. Los 15 `login_fallido` del 16-dic son de la T-07 (5.6)                                                                                                                                                                                     |
| SSH post-cuántico             | ⏳     | Las dos VMs tienen OpenSSH 9.9, pero la política criptográfica del sistema no ofrece `mlkem768x25519-sha256` ni `sntrup761x25519-sha512`: de ahí el aviso de OpenSSH 10 al entrar                                                                                                                                                                                                  |

## 2. Hallazgos

| Hallazgo                                                                                    | Gravedad | Qué se hace                                                                                                                                                                | Quién y cuándo                          |
| ------------------------------------------------------------------------------------------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Cuentas de prueba activas en producción (plataforma y 116), una con clave conocida          | Alta     | `apolo-training-admin baja` de cada una (`prueba01`, hecha el 17-dic); `prueba-v03`, borrarla (se creó sin la API). Las `carga*`, después de repetir las sondas de la T-07 | Juan y Byron, antes del piloto (4-ene)  |
| Claves erradas sin tope en la terminal                                                      | Media    | Corregido en `main` (#82). Desplegar la v0.5.1 y repetir las sondas de `docs/pruebas/terminal.md`, 5.4                                                                     | Juan despliega; Byron repite las sondas |
| `zod` < 4.6.6 en las dependencias de producción de la web                                   | Alta     | Subido a 4.6.6 con `overrides` (no entraba al paquete)                                                                                                                     | Corregido en este PR                    |
| vite (crítico): el servidor de desarrollo, si se publica en la red, permite ejecutar código | Baja     | Solo en desarrollo: el compose de desarrollo publica `ng serve` en 127.0.0.1. Se corrige con `@angular/build` 22.3.2: subir Angular a 22.3                                 | Tarea aparte                            |
| cross-spawn (crítico) y undici (alto) en herramientas de desarrollo                         | Baja     | cross-spawn solo afecta a Windows; undici llega con jsdom (pruebas). No van en la imagen                                                                                   | Con la subida de Angular                |
| Puerto 80 de la 117 abierto a internet                                                      | Baja     | Aceptado: solo responde el reto de Let's Encrypt. La otra opción sería el reto por DNS                                                                                     | —                                       |
| Sin intercambio de claves post-cuántico en SSH                                              | Baja     | El tráfico ya va dentro de la VPN. Activarlo es cambiar la política criptográfica de las VMs                                                                               | Byron decide; aceptado para el piloto   |
| Respaldo de la base sin restauración probada                                                | Media    | W-07                                                                                                                                                                       | Byron                                   |
| Configuración de `sshd` sin revisar (no se lee sin `sudo`)                                  | —        | `sudo sshd -T` en las dos VMs: `passwordauthentication`, `permitrootlogin`, `maxauthtries`, `allowtcpforwarding`, `x11forwarding`                                          | Byron                                   |

## 3. Cómo repetirla

Desde la raíz del repo:

```bash
gitleaks git . -c .gitleaks.toml --log-opts="--all" --redact
git fetch origin '+refs/pull/*/head:refs/remotes/pr/*'   # antes, para incluir las ramas de los PR
pip-audit -r api/requirements.txt
pip-audit -r terminal/requirements.txt
cd web && npm ci && npm audit --omit=dev && npx ng build && grep -rli zod dist/ | wc -l
```

Con la VPN, desde el equipo de un administrador y solo contra las dos VMs
(`VM116` y `VM117` con sus IPs, que no van en el repo):

```bash
nmap -Pn -p- --min-rate 1000 -T4 --open "$VM116" "$VM117"
nmap -Pn -sV -p 22 --script ssh2-enum-algos "$VM116" "$VM117"
H=training.apolo.eafit.edu.co
for v in tls1 tls1_1 tls1_2 tls1_3; do
  echo | openssl s_client -connect "$H:443" -servername "$H" "-$v" -cipher 'DEFAULT:@SECLEVEL=0' >/dev/null 2>&1 && echo "$v sí" || echo "$v no"
done
curl -sSI "https://$H/api/health"
```

Sin la VPN, los mismos puertos deben salir `filtered`, menos el 80 de la 117.
