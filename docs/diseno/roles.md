# Matriz de roles de la API

Quién puede usar cada ruta de la API, una fila por operación (B-09). La tabla
de [README.md](README.md#roles) dice lo mismo por capacidades; esta va ruta
por ruta y es la que se revisa en la revisión de seguridad (Q-01).

La tabla no se escribe a mano: sale de los `x-roles` que declara cada ruta en
el código (`publica()`, `con_refresh()`, `con_roles()` y `con_servicio()` de
`api/app/core/auth.py`), que son los mismos de `api/openapi.yaml`. Dos pruebas
lo vigilan:

- `api/tests/test_roles.py`: los `x-roles` de la app son los del contrato; sin
  sesión, toda ruta protegida da 401; un estudiante recibe 403 donde no le
  toca, y quien tiene la clave temporal, 403 en todo menos lo marcado abajo.
- `api/tests/test_matriz_roles.py`: esta tabla es la de la app. Si agregas o
  cambias una ruta, rehazla desde `api/` con `python -m tests.matriz_roles` y
  pasa prettier.

Columnas:

- **Sin sesión:** la ruta es pública (`x-roles: [publico]`).
- **Estudiante, Instructor, Admin:** con la sesión de la plataforma (cookie
  `at`). `/api/auth/refresh` y `/api/auth/logout` usan la cookie `rt`.
- **VM:** solo con el token de servicio de la VM de práctica
  (`Authorization: Bearer`, `x-roles: [servicio]`); además, el nginx de la 117
  solo las deja pasar desde la IP de la 116. Una sesión no sirve para estas.
- **Clave temporal:** funciona también para quien todavía debe cambiar la
  clave (`debe_cambiar_clave`); el resto le responde 403.

<!-- matriz-inicio: la escribe python -m tests.matriz_roles -->

| Método | Ruta                                                      | Operación                   | Sin sesión | Estudiante | Instructor | Admin | VM  | Clave temporal |
| ------ | --------------------------------------------------------- | --------------------------- | :--------: | :--------: | :--------: | :---: | :-: | :------------: |
| GET    | `/api/admin/aprobados-pendientes`                         | `listarAprobadosPendientes` |            |            |            |  sí   |     |                |
| POST   | `/api/admin/aprobados-pendientes/{username}/qos-aplicada` | `marcarQosAplicada`         |            |            |            |  sí   |     |                |
| GET    | `/api/admin/usuarios`                                     | `listarUsuarios`            |            |            |            |  sí   |     |                |
| GET    | `/api/admin/usuarios/{username}`                          | `obtenerUsuario`            |            |            |            |  sí   |     |                |
| PATCH  | `/api/admin/usuarios/{username}`                          | `cambiarRol`                |            |            |            |  sí   |     |                |
| POST   | `/api/admin/usuarios/{username}/reiniciar-clave`          | `reiniciarClave`            |            |            |            |  sí   |     |                |
| POST   | `/api/auth/cambiar-clave`                                 | `cambiarClave`              |            |     sí     |     sí     |  sí   |     |       sí       |
| POST   | `/api/auth/login`                                         | `iniciarSesion`             |     sí     |            |            |       |     |                |
| POST   | `/api/auth/logout`                                        | `cerrarSesion`              |            |     sí     |     sí     |  sí   |     |       sí       |
| POST   | `/api/auth/refresh`                                       | `renovarSesion`             |            |     sí     |     sí     |  sí   |     |       sí       |
| GET    | `/api/cursos`                                             | `listarCursos`              |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/cursos/{curso}`                                     | `obtenerCurso`              |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/cursos/{curso}/lecciones/{modulo}/{leccion}`        | `obtenerLeccion`            |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/cursos/{curso}/modulos/{modulo}`                    | `obtenerModulo`             |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/health`                                             | `salud`                     |     sí     |            |            |       |     |                |
| POST   | `/api/internal/labs`                                      | `sincronizarLabs`           |            |            |            |       | sí  |                |
| POST   | `/api/internal/usuarios`                                  | `altaUsuario`               |            |            |            |       | sí  |                |
| PATCH  | `/api/internal/usuarios/{username}`                       | `cambiarEstadoUsuario`      |            |            |            |       | sí  |                |
| POST   | `/api/lecciones/{leccion_id}/completar`                   | `completarLeccion`          |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/me`                                                 | `obtenerPerfil`             |            |     sí     |     sí     |  sí   |     |       sí       |
| PATCH  | `/api/me`                                                 | `actualizarPerfil`          |            |     sí     |     sí     |  sí   |     |       sí       |
| POST   | `/api/me/graduacion`                                      | `enviarGraduacion`          |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/me/progreso`                                        | `obtenerMiProgreso`         |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/media/{video_id}`                                   | `obtenerVideo`              |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/media/{video_id}/subtitulos/{idioma}`               | `obtenerSubtitulos`         |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/panel/export/progreso.csv`                          | `exportarProgreso`          |            |            |     sí     |  sí   |     |                |
| GET    | `/api/panel/graduaciones`                                 | `listarGraduaciones`        |            |            |     sí     |  sí   |     |                |
| POST   | `/api/panel/graduaciones/{username}/revision`             | `revisarGraduacion`         |            |            |     sí     |  sí   |     |                |
| GET    | `/api/panel/resumen`                                      | `resumenPanel`              |            |            |     sí     |  sí   |     |                |
| GET    | `/api/panel/videos`                                       | `listarVideos`              |            |            |     sí     |  sí   |     |                |
| PUT    | `/api/panel/videos/{clave}`                               | `subirVideo`                |            |            |     sí     |  sí   |     |                |
| PUT    | `/api/panel/videos/{clave}/subtitulos/{idioma}`           | `subirSubtitulos`           |            |            |     sí     |  sí   |     |                |
| POST   | `/api/progreso/video`                                     | `reportarVideo`             |            |     sí     |     sí     |  sí   |     |                |
| GET    | `/api/quizzes/{quiz_id}`                                  | `obtenerQuiz`               |            |     sí     |     sí     |  sí   |     |                |
| POST   | `/api/quizzes/{quiz_id}/intentos`                         | `enviarIntento`             |            |     sí     |     sí     |  sí   |     |                |

<!-- matriz-fin -->

## Revisión

- [ ] Revisada por Byron (DoD 3 de la B-09).
