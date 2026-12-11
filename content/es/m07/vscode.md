---
id: m07/vscode
titulo: Editar con VS Code
orden: 1
duracion: 4
video: m07-vscode
quiz:
  # ─── Pregunta 1: para qué sí y para qué no sirve VS Code en el login ───────

  - clave: m07-vscode-login
    enunciado: >-
      Tienes VS Code conectado a tu clúster con Remote - SSH. ¿Qué haces desde
      ahí? Marca todas las correctas.

    opciones:
      # Incorrecta
      - texto: >-
          Correr tu análisis con el botón de ejecutar (▶) de VS Code, para ver
          si funciona con todos los datos.

      # Correcta
      - texto: Editar tu script y guardarlo con `Ctrl+S`.
        correcta: true

      # Correcta
      - texto: Enviar tu trabajo con `sbatch` desde la terminal de VS Code.
        correcta: true

      # Incorrecta
      - texto: Abrir un notebook de Jupyter y correr ahí el análisis completo.

    explicacion: >-
      Con Remote - SSH, todo lo que corre en VS Code corre en el nodo de login,
      que comparten todos: su terminal, el botón de ejecutar y los notebooks.
      Ahí editas y guardas, y desde la terminal envías el trabajo con `sbatch`:
      el cálculo corre en un nodo de cómputo, con lo que pediste en el script.

  # ─── Pregunta 2: qué hacer con la conexión al terminar ─────────────────────

  - clave: m07-vscode-cerrar
    enunciado: >-
      Terminaste de editar en VS Code, conectado a tu clúster. ¿Qué haces con
      la conexión?

    opciones:
      # Incorrecta
      - texto: La dejo abierta, para que la próxima vez conecte más rápido.

      # Incorrecta
      - texto: >-
          Minimizo VS Code: mientras no lo use, no gasta nada en el clúster.

      # Correcta
      - texto: >-
          La cierro con **Cerrar conexión remota**, desde el indicador de abajo
          a la izquierda.
        correcta: true

    explicacion: >-
      Mientras la conexión está abierta, VS Code sigue corriendo en el nodo de
      login con sus extensiones, aunque la ventana esté minimizada y no la
      estés usando. Ciérrala al terminar: tus archivos ya quedaron guardados en
      el clúster.
---

## Objetivos

Al terminar podrás:

- Conectar VS Code a tu clúster con la extensión Remote - SSH para editar tus
  archivos.
- Saber qué corre en el nodo de login cuando usas VS Code, y enviar el cálculo
  con `sbatch`.
- Cerrar la conexión al terminar y cuidar lo que VS Code ocupa en tu cuota.

## Resumen

Con la extensión **Remote - SSH**, VS Code abre tus carpetas del clúster como
si estuvieran en tu computador: editas con tu editor de siempre y guardas
directo en el clúster. Es opcional: `nano` sigue sirviendo para lo mismo.

### 1. Lo que necesitas

- **VS Code de Microsoft** (<https://code.visualstudio.com>) con la extensión
  **Remote - SSH**, de Microsoft, instalada desde la vista de extensiones.
  Remote - SSH no funciona en las versiones libres de VS Code, como Code - OSS
  (el paquete `code` de algunas distribuciones de Linux) o VSCodium.
- La VPN encendida, como para `ssh`.

### 2. Conectarte

1. Con `Ctrl+Shift+P` abre la paleta de comandos, escribe `remote-ssh connect`
   y elige **Remote-SSH: Connect to Host…**.
2. Escribe tu usuario y tu servidor, como con `ssh`:

   ::: apolo2

   `<usuario>@apolo.eafit.edu.co`

   :::

   ::: apolo3

   `<usuario>@apolo-3.eafit.edu.co`

   :::

3. Se abre otra ventana. Cuando pregunte la plataforma del servidor, elige
   **Linux**; si es la primera vez desde ese computador, acepta la huella
   (módulo 1), y luego escribe tu contraseña.
4. La primera vez, VS Code instala su servidor en tu carpeta personal, en
   `~/.vscode-server`: tarda un poco y ocupa unos 700 MB de tu cuota
   (módulo 3).

Cuando termina, abajo a la izquierda dice `SSH:` y tu servidor: estás
conectado.

### 3. Editar y enviar

- **Archivo → Abrir carpeta** (_File → Open Folder_) y elige la carpeta de tu
  proyecto en el clúster. Editas como siempre, y `Ctrl+S` guarda en el
  clúster.
- **Terminal → Nuevo terminal** (_Terminal → New Terminal_) abre una terminal
  en el clúster. Desde ahí envías y sigues tus trabajos:

  ```bash
  sbatch <script>.sh
  squeue -u $USER
  ```

### 4. Para qué no

Todo lo que corre en VS Code corre en el **nodo de login**, que comparten
todos: su servidor, sus extensiones, la terminal, el botón de ejecutar (▶) y
los notebooks de Jupyter.

- **Editar sí; calcular, con `sbatch`.** No corras tu programa desde VS Code,
  ni en su terminal ni con ▶: el cálculo va en un trabajo, en un nodo de
  cómputo (módulo 5).
- **No abras carpetas con miles de archivos**, como tu carpeta personal entera
  o una de datos: VS Code las recorre todas para buscar y vigilar cambios, y
  eso también pesa en el login. Abre solo la carpeta de tu proyecto.

### 5. Cerrar al terminar

Clic en el indicador de abajo a la izquierda (`SSH:` y tu servidor) →
**Cerrar conexión remota** (_Close Remote Connection_). Si dejas la ventana
conectada, aunque no la uses, VS Code sigue corriendo en el nodo de login.

### 6. Cuidar tu cuota

VS Code no borra lo viejo: cada vez que se actualiza, varias veces al mes,
instala en el clúster una versión nueva de su servidor, de unos 600 MB, y deja
las anteriores. Con las extensiones pasa lo mismo. En pocos meses,
`~/.vscode-server` pasa de 5 GB. Revísalo de vez en cuando:

```bash
du -sh ~/.vscode-server
```

Si ocupa mucho, bórralo: la próxima vez que te conectes, VS Code lo instala de
nuevo, solo con la versión de hoy. Antes cierra VS Code y entra con `ssh`, no
desde la terminal de VS Code: VS Code puede dejar procesos corriendo en el
login aunque hayas cerrado la conexión, y el primer comando los detiene.

```bash
pkill -u $USER -f vscode-server
rm -rf ~/.vscode-server
```

`rm -rf` no pregunta y no hay papelera (módulo 2): cópialo tal cual.

### 7. OnDemand

::: apolo2

Apolo II no tiene OnDemand: para trabajar en tu clúster te basta con lo de
este curso.

:::

::: apolo3

Apolo III tiene además **OnDemand**, una página web para usar el clúster
(escritorios, Jupyter y otras aplicaciones) que este curso no cubre. Si la
usas, ten en cuenta que cada sesión interactiva es un trabajo de Slurm que
reserva los núcleos y el tiempo que pediste.

**Cerrar la pestaña del navegador no termina la sesión:** sigue reservando sus
recursos hasta que se acaba su tiempo. Termínala en _My Interactive Sessions_,
con **Delete**.

La guía, en inglés, con un video y un PDF: [How does Open OnDemand
work?](https://apolo-docs.readthedocs.io/en/latest/tutorials/index.html)

:::

## Práctica

Es opcional: no la revisa el verificador ni cuenta para aprobar. En la VM de
práctica (`apolo-training.apolo.eafit.edu.co`), con tu usuario y la contraseña
de la VM:

1. Instala VS Code y la extensión Remote - SSH (sección 1).
2. Conéctate a `<usuario>@apolo-training.apolo.eafit.edu.co` (sección 2). La
   primera vez tarda un poco más: la VM no tiene salida a internet, así que
   VS Code descarga su servidor en tu computador y lo copia a la VM.
3. Abre la carpeta `~/apolo-training` y, en ella, `curso.sh`: es el script de
   los módulos 5 y 6.
4. Abre una terminal (sección 3), mira tus prácticas y cuánto ocupó VS Code:

   ```bash
   apolo-training progreso
   du -sh ~/.vscode-server
   ```

5. Cierra la conexión (sección 5). El indicador de abajo a la izquierda ya no
   dice `SSH:`.
6. Si no vas a volver a usar VS Code con la VM, entra con `ssh` y borra su
   servidor (sección 6): libera espacio en la VM, que compartes con los demás.

## Si algo falla

- **No encuentras Remote - SSH entre las extensiones:** usas una versión libre
  de VS Code, como Code - OSS o VSCodium. Instala VS Code de Microsoft.
- **`Could not establish connection`:** revisa la VPN, el usuario y el
  servidor. Prueba lo mismo con `ssh` en una terminal: si `ssh` tampoco entra,
  el problema es la conexión (módulo 1), no VS Code.
- **Te pide la contraseña una y otra vez:** la contraseña no es la de ese
  lugar. En la VM es la de la VM, y en tu clúster, tu contraseña de Apolo
  (módulo 1). En la VM, varias claves erradas seguidas bloquean tu conexión
  unos minutos: espera antes de intentarlo otra vez.
- **Elegiste Windows o macOS como plataforma y no conecta:** en la
  configuración de VS Code (`Ctrl+,`), busca `remote.SSH.remotePlatform` y
  cambia la de tu servidor a `linux`.
- **La primera conexión falla al instalar el servidor, con
  `Disk quota exceeded`:** tu cuota está llena y el servidor de VS Code no
  cabe. Mira con `du -sh ~/.vscode-server` si son versiones viejas (sección 6),
  libera espacio (módulo 3) y conéctate otra vez.

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu clúster, tu
usuario, la versión de VS Code (_Help → About_) y el mensaje de error. El
detalle está en **Ver → Salida** (_View → Output_), eligiendo «Remote - SSH».
