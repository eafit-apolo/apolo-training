# Piloto del curso de inducción (Q-04 y Q-05)

**Estado (17-dic-2026):** borrador para revisar con la coordinación. El piloto
se movió a después del 11-ene, cuando vuelve la coordinación, que elige a los
voluntarios y aprueba el correo de bienvenida. Las fechas de la sección 1 son
una propuesta.

Aquí no van nombres de personas: la lista de voluntarios vive fuera del repo y
aquí cada uno es un código (P01, P02…).

## 1. Fechas propuestas

| Qué                                                   | Cuándo          | Tarea      |
| ----------------------------------------------------- | --------------- | ---------- |
| Voluntarios, correo de bienvenida y horario aprobados | 12 al 14 de ene | Q-04       |
| Cuentas en Apolo II y Apolo III y altas en el curso   | 14 y 15 de ene  | Q-04, V-04 |
| Piloto                                                | 18 al 22 de ene | Q-05       |
| Medición y `docs/resultados.md`                       | 25 y 26 de ene  | Q-06       |
| Entrega a la coordinación                             | 29 de ene       | H-11       |

El 11-ene es festivo (Reyes Magos). La práctica de Juan termina el 2-feb: no
hay margen para moverlo otra vez.

## 2. Voluntarios

- **Cuántos:** de 5 a 8, más o menos la mitad de Apolo II y la mitad de Apolo
  III.
- **Quiénes:** personas que no hayan usado Apolo: monitores nuevos, estudiantes
  del semillero SCAR o de cursos.
- **Requisito:** una cuenta en su clúster real **con el mismo usuario** que
  tendrán en el curso. La graduación se hace en el clúster real y el panel la
  revisa con `sacct -u USUARIO`, así que sin esa cuenta no pueden terminar.
  Pedirla con tiempo.
- **Requisito:** acceso a la VPN de EAFIT: la plataforma solo carga con la VPN.

| Código | Clúster | Perfil | Cuenta en el clúster | Alta en el curso | VPN probada |
| ------ | ------- | ------ | -------------------- | ---------------- | ----------- |
| P01    |         |        |                      |                  |             |

## 3. Correo de bienvenida

Lo envía el correo del centro, uno por persona. La clave temporal **no va en el
correo**: la entrega por Teams, en un mensaje aparte, quien esté de turno en el
soporte.

> **Asunto:** Bienvenida al curso de inducción de Apolo (piloto)
>
> Hola, NOMBRE:
>
> Gracias por ayudarnos a probar el curso de inducción del Centro de
> Computación Científica Apolo. El curso enseña a usar Apolo II y Apolo III:
> conectarse, moverse en la terminal, transferir archivos, cargar software y
> enviar trabajos con Slurm. Son unos 90 minutos de lecciones, más el tiempo de
> las prácticas, y lo puedes hacer a tu ritmo entre el 18 y el 22 de enero.
>
> 1. **Conecta la VPN de EAFIT.** La plataforma solo abre con la VPN
>    encendida. Guía: ENLACE DE LA GUÍA DE LA VPN.
> 2. **Entra a** https://training.apolo.eafit.edu.co con tu usuario
>    **USUARIO**. Tu clave temporal te llega por Teams; la plataforma y la
>    terminal te piden cambiarla la primera vez.
> 3. **Tu clúster es CLÚSTER.** Las prácticas se hacen en una máquina de
>    práctica, y la última, la graduación, en tu clúster real.
> 4. **Al terminar**, el módulo 9 tiene una encuesta corta. Tus respuestas nos
>    dicen qué mejorar antes de abrir el curso a todos.
>
> Si algo falla, escríbenos en el chat de Teams «Piloto del curso de
> inducción», de lunes a viernes de 8:00 a 12:00 y de 14:00 a 17:00.
>
> Centro de Computación Científica Apolo, Universidad EAFIT

Por confirmar: el enlace exacto de la guía de la VPN (A-17; en apolo-docs la
página más cercana es «Connect to Apolo», `guides/connect-to-apolo.html`).

## 4. Soporte en Teams

- Un chat de Teams, «Piloto del curso de inducción», con los voluntarios y los
  responsables.
- **Horario propuesto:** de lunes a viernes, de 8:00 a 12:00 y de 14:00 a
  17:00. Dentro del horario, respuesta en menos de una hora.
- Quien esté de turno entrega las claves temporales, contesta y anota cada
  atención en la hoja de horas (sección 5).

| Día        | Mañana (8 a 12) | Tarde (14 a 17) |
| ---------- | --------------- | --------------- |
| Lun 18-ene |                 |                 |
| Mar 19-ene |                 |                 |
| Mié 20-ene |                 |                 |
| Jue 21-ene |                 |                 |
| Vie 22-ene |                 |                 |

## 5. Hoja de horas del equipo

Una fila por atención, también las altas y la entrega de claves. Las
categorías son las de la línea base (A-10), para poder comparar en la Q-06.

| Columna  | Qué va                                                                        |
| -------- | ----------------------------------------------------------------------------- |
| Fecha    | Día de la atención                                                            |
| Código   | P01, P02… (sin nombres)                                                       |
| Quién    | Quien atendió                                                                 |
| Tema     | VPN, SSH, cuotas, módulos, trabajos, plataforma, terminal, alta y clave, otro |
| Minutos  | Tiempo del equipo, contando lo que hubo que revisar                           |
| Resuelto | Sí o no                                                                       |
| Nota     | Qué pasó, en una línea; si fue una falla del curso, el issue                  |

## 6. Encuesta (Microsoft Forms)

Va enlazada al final del módulo 9. Anónima; solo pide el clúster. La parte 2
compara antes y después en la misma encuesta, porque no hay una encuesta de
entrada.

**Parte 1 · Tú**

1. ¿En qué clúster hiciste el curso? (Apolo II / Apolo III)
2. ¿Habías usado antes una terminal de Linux? (Nunca / Algunas veces / Seguido)

**Parte 2 · Antes y después** (escala de 1 = no sabría hacerlo a 5 = lo hago
solo, cada una con «Antes del curso» y «Ahora»)

3. Conectarme a Apolo por SSH.
4. Moverme entre carpetas y editar un archivo en la terminal.
5. Copiar archivos entre mi computador y Apolo.
6. Buscar y cargar software con módulos.
7. Escribir un script de Slurm y enviarlo.
8. Pedir la memoria y los núcleos que mi trabajo necesita.
9. Saber qué hacer cuando un trabajo falla.

**Parte 3 · El curso**

10. ¿Cuánto tiempo te tomó, en total? (Menos de 2 h / 2 a 4 h / 4 a 6 h / Más
    de 6 h)
11. ¿Qué módulo te costó más? (lista de los módulos 1 a 8)
12. ¿Qué tan útiles fueron los videos, las lecturas, las prácticas y los
    quizzes? (1 a 5 cada uno)
13. ¿Necesitaste ayuda del equipo? ¿Para qué? (texto)
14. ¿Qué tan probable es que le recomiendes el curso a otra persona que
    empieza en Apolo? (0 a 10)
15. ¿Qué cambiarías? (texto)

**Para darla por probada:** Juan y Byron la llenan una vez, revisan que la
exportación a Excel traiga todas las columnas y borran esas dos respuestas.
Después, el enlace va al final de `content/es/m09/` (PR aparte, cuando exista
el enlace).

## 7. Antes del primer día

- [ ] v0.5.1 desplegada, sondas de la T-07 repetidas y cuentas de prueba dadas
      de baja (Q-01).
- [ ] Verificador de la 116 al día (V-06).
- [ ] Prueba cruzada y prueba interna hechas (P-06 y Q-03).
- [ ] Videos y subtítulos subidos (M-07).
- [ ] Un respaldo restaurado (W-07).
- [ ] Nombre de la QOS normal para los aprobados (V-08).
- [ ] Altas con `apolo-training-admin alta` y claves entregadas por Teams.
- [ ] Encuesta publicada y enlazada en el módulo 9.
