# Guion: Terminal y Linux

| Dato              | Valor                                                               |
| ----------------- | ------------------------------------------------------------------- |
| Lección           | [`m02/terminal`](../es/m02/terminal.md)                             |
| Archivo del video | `m02-terminal-es.mp4`                                               |
| Graba             | Juan                                                                |
| Escena de OBS     | `Terminal`                                                          |
| Duración estimada | **4 min 20 s** (≈ 346 palabras a 130 por minuto + 98 s de comandos) |

Dónde estás y qué hay (`pwd`, `ls`, `ls -l` y cómo leer los permisos),
moverse entre carpetas, crear, copiar, mover y borrar, leer y buscar con `cat`
y `grep`, editar con `nano` y guardar una salida con `>`. Los comandos y el
orden son los de las seis partes del resumen de la lección.

## Antes de grabar

- Sesión en la VM de práctica con una cuenta de demostración del curso, por SSH
  desde la terminal del computador (como en el módulo 1).
- **No se usa el material del curso** (`~/apolo-training`), para no darle la
  clave de la práctica al usuario: el ejemplo es una carpeta `demo` con notas y
  un registro. Se crea antes de grabar, fuera de la toma:

  ```bash
  mkdir -p ~/demo/notas ~/demo/datos
  printf 'Revisar el script\nPedir más memoria\n' > ~/demo/notas/lunes.txt
  printf 'Enviar el trabajo\n' > ~/demo/notas/martes.txt
  printf 'inicio del cálculo\nERROR: falta el archivo de entrada\nfin\n' > ~/demo/datos/registro.log
  cd ~ && clear
  ```

- **En la edición:** nada especial; no sale nada sensible.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                                                                     | Qué se muestra                             |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| «Hola. En este video vas a moverte entre carpetas, crear, copiar, mover y borrar archivos, buscar texto con grep y editar un archivo con nano.» | La terminal en la VM, con el prompt corto. |

### 0:10 · Dónde estás y qué hay

| Qué se dice                                                                                                                                                     | Qué se muestra                                                 |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| «Al entrar, siempre estás en tu carpeta personal. pwd te dice en qué carpeta estás.»                                                                            | Se escribe `pwd`; sale `/home/<usuario-demo>`.                 |
| «ls muestra lo que hay en ella. Con ls guion l, cada línea trae los detalles.»                                                                                  | Se escribe `ls` y luego `ls -l`.                               |
| «La primera letra dice qué es: d, una carpeta; guion, un archivo. Las otras nueve son los permisos tuyos, de tu grupo y de los demás. Basta con saber leerlos.» | Se señalan la `d` de `demo` y los nueve caracteres que siguen. |

### 0:55 · Moverte entre carpetas

| Qué se dice                                                                                                                                          | Qué se muestra                                                                                                    |
| ---------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| «Para entrar a una carpeta, cd y el nombre. Escribe las primeras letras y pulsa Tab: la terminal completa el resto.»                                 | Se escribe `cd de`, se pulsa Tab (queda `cd demo/`) y Enter; luego `ls`.                                          |
| «cd punto punto sube a la carpeta de arriba, y cd con la virgulilla, la rayita ondulada, vuelve a tu carpeta personal. Ojo: las mayúsculas cuentan.» | Se escribe `cd notas`, `cd ..` y `pwd`; luego `cd ~` y `pwd`. Texto sobre la terminal (Canva): «`Demo` ≠ `demo`». |

### 1:35 · Crear, copiar, mover y borrar

| Qué se dice                                                                                                                     | Qué se muestra                                                                                 |
| ------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| «mkdir crea una carpeta. cp copia un archivo, y cp guion r, una carpeta con todo lo que tiene.»                                 | Se escribe, en `~/demo`, `mkdir pruebas`, `cp notas/lunes.txt pruebas/` y `cp -r notas copia`. |
| «mv mueve un archivo a otra carpeta, o le cambia el nombre.»                                                                    | Se escribe `mv pruebas/lunes.txt pruebas/viernes.txt` y `ls pruebas`.                          |
| «rm borra un archivo, y rm guion r, una carpeta. Cuidado: rm no tiene papelera. Antes de borrar, mira con ls qué vas a borrar.» | Se escribe `rm -r copia` y `ls`. Texto sobre la terminal (Canva): «`rm` no tiene papelera».    |

### 2:25 · Leer y buscar

| Qué se dice                                                                                                                                         | Qué se muestra                                                                |
| --------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| «cat muestra un archivo completo.»                                                                                                                  | Se escribe `cat notas/lunes.txt`.                                             |
| «grep muestra solo las líneas que tienen un texto. Aquí, las que dicen ERROR.»                                                                      | Se escribe `grep ERROR datos/registro.log`.                                   |
| «Y con grep guion r lo buscas en todos los archivos de una carpeta, sin abrirlos uno por uno. Antes de los dos puntos te dice en qué archivo está.» | Se escribe `grep -r ERROR .`; se señala `./datos/registro.log:` en la salida. |

### 3:05 · Editar con nano

| Qué se dice                                                                                                                                          | Qué se muestra                                                                                   |
| ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| «Para editar, nano y el nombre del archivo; si no existe, lo crea al guardar. Escribes con normalidad.»                                              | Se escribe `nano tareas.txt` y, dentro, «Revisar la salida del trabajo».                         |
| «Abajo están los atajos; el gorrito es Ctrl. Control X sale y pregunta si guardas: Y, o S si tu nano está en español, y Enter para dejar el nombre.» | Se señala la barra de abajo; Ctrl+X, se señala la pregunta, `Y` y Enter. Luego `cat tareas.txt`. |

### 3:45 · Guardar lo que imprime un comando

| Qué se dice                                                                                | Qué se muestra                                          |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------- |
| «Con el signo mayor que, lo que un comando iba a mostrar en pantalla queda en un archivo.» | Se escribe `ls -l > lista.txt` y luego `cat lista.txt`. |
| «Si el archivo ya existe, lo reemplaza completo.»                                          | La salida de `cat lista.txt`, quieta.                   |

### 4:00 · Salida

| Qué se dice                                                                                                                                                                                                    | Qué se muestra                                        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «Ahora practica en la VM: corre apolo-training preparar, busca con grep la clave que empieza por TRN guion en la carpeta terminal, guárdala en respuesta punto txt y corre apolo-training verificar terminal.» | La sección «Práctica» de la lección en la plataforma. |

## Después de grabar

Borrar la carpeta de ejemplo de la cuenta de demostración: `rm -r ~/demo`.

## Revisión

- [ ] Comandos probados en la VM con la cuenta de demostración.
- [ ] Revisado por Byron antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
