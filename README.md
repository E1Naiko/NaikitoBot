# NaikitoBot

Bot de Discord para uso personal.

## Requisitos

- Python 3.10 o superior.
- Un bot de Discord con los intents necesarios habilitados.
- Permisos para usar comandos y enviar mensajes en los canales configurados.

## Instalación

```text
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Crear un archivo `.env` en la raíz del proyecto a partir de `.env.example`.
No subas `.env` al repositorio: contiene el token del bot.

`requirements.txt` incluye `tzdata`. Es obligatorio en Windows: el sistema no
trae la base de datos de zonas horarias de IANA y `config/settings.py` construye
`ZoneInfo("America/Argentina/Buenos_Aires")` al importar el módulo, así que sin
ese paquete el bot falla al arrancar con
`ZoneInfoNotFoundError: 'No time zone found with key America/Argentina/Buenos_Aires'`.

En Linux, en cambio, hay que activar el venv con `source .venv/bin/activate`.

## Despliegue en un servidor Ubuntu

Para correrlo en un servidor propio hay una guía dedicada en
[`DESPLIEGUE.md`](DESPLIEGUE.md): usuario de sistema, servicio systemd con
reinicio automático, timer de respaldos y migración de la base.

```text
sudo apt install -y python3 python3-venv git
sudo mkdir -p /opt/naikitobot
sudo git clone <url-del-repositorio> /opt/naikitobot/app
cd /opt/naikitobot/app && sudo deploy/instalar.sh
```

El instalador deja el `.env` con permisos `600` y `DATABASE` en
`/var/lib/naikitobot/naikito-v2.db`, que es el único directorio escribible del
servicio.

## Base de datos

El bot usa un archivo **SQLite**. Por defecto es `naikito-v2.db`; podés
cambiar la ruta con `DATABASE` en el `.env`. La ruta debe apuntar a un
almacenamiento persistente y escribible. Si es relativa se resuelve contra la
raíz del proyecto y no contra el directorio de trabajo, así el bot usa el mismo
archivo aunque lo arranque systemd desde otra carpeta; en un servidor conviene
igual una ruta absoluta (`/var/lib/naikitobot/naikito-v2.db`). Se crea un esquema nuevo al iniciar;
no se importan automáticamente los datos anteriores. Si el archivo indicado
ya existe, se reutiliza: elegí un archivo nuevo para empezar de cero.
En una base nueva, la sincronización 420 empieza desde el primer chequeo y
no recupera automáticamente mensajes anteriores. Para recuperarlos a pedido,
usá `/admin 420 importar`; también podés configurar
`LAHORA_IMPORTAR_HISTORIAL_INICIAL=1` antes del primer chequeo.

Eliminá `DATABASE_URL` del panel y del `.env`: si tiene un valor, el bot se
detendrá con un mensaje claro para evitar conectarse silenciosamente a una
base distinta. Mantené respaldos del archivo SQLite y usá una sola instancia
del bot con ese archivo. Detené el bot antes de copiar o restaurar la base;
asegurate de que el hosting conserve el archivo entre reinicios y despliegues.
Para respaldar sin detenerlo, usá `python -m scripts.respaldar_db` (copia
consistente con la API de SQLite y rotación de copias).

La persistencia usa consultas SQLite directas sin SQLAlchemy. El esquema está
en `core/esquema.sql`; Madrugue, 420 y SeptSinFP usan `aiosqlite`, y las
operaciones SQLite de Box se ejecutan fuera del event loop.

### Temporada anual

La temporada comienza cada **3 de octubre a las 00:00** de `TIMEZONE` (por
defecto, Buenos Aires). Se eliminan los datos de temporadas anteriores de
Madrugue, 420, SeptSinFP y Box; se conserva la configuración de los servidores.
El corte se aplica con el bot encendido y también al arrancar después de haber
estado desconectado. Las importaciones, cargas manuales y recuperación 420
no aceptan fechas anteriores al corte. La herramienta de fusión rechaza copias
de otra temporada o con registros anteriores.

**Primera aplicación sobre una base existente:** se conservan los registros
fechados de Madrugue y 420 desde el último 3 de octubre y los desafíos SSF
iniciados desde esa fecha. El progreso de Box se elimina por completo porque no
se puede determinar de qué temporada proviene (incluso si se obtuvo después del
corte). No se crea un archivo histórico automático. Los respaldos ya existentes
fuera de la base no se eliminan; gestionarlos es responsabilidad del servidor.

## Pruebas

Las pruebas no necesitan token de Discord ni conexión: usan dobles de
`discord.Interaction` y una base de datos SQLite temporal.

```text
pip install -r requirements-dev.txt
pytest
```

```dotenv
DISCORD_TOKEN=<TOKEN_DEL_BOT>
ADMIN_USER_IDS=<ID_USUARIO_ADMIN>[,<ID_USUARIO_ADMIN_2>]
GUILD_ID=<ID_SERVIDOR>
GENERAL_CHANNEL_ID=<ID_CANAL_GENERAL>
MADRUGUE_CHANNEL_ID=<ID_CANAL_MADRUGUE>
BOX_CHANNEL_ID=<ID_CANAL_1>[,<ID_CANAL_2>]
SSF_CANALES_ID=<ID_CANAL>[,<ID_CANAL_2>]
LAHORA_CANALES_ID=<ID_CANAL_420>
TIMEZONE=America/Argentina/Buenos_Aires
SSF_FECHA_INICIO=YYYY-MM-DD
SSF_FECHA_FIN=YYYY-MM-DD
BOX_EXPERIENCIA_POR_MINUTO=10
BOX_DINERO_POR_MINUTO=100
BOX_PRECIO_MULTIPLICADOR=1.0
BOX_LESION_HORAS=3
BOX_DESCANSO_REDUCCION_POR_HORA=1.0
BOX_DESAFIO_DURACION_HORAS=1
BOX_COMBATE_ACTIVO=1
BOX_COMBATE_TICK_SEGUNDOS=15
MADRUGUE_INICIO_100=05:30
MADRUGUE_INICIO_25=07:00
MADRUGUE_INICIO_5=09:00
MADRUGUE_FIN=10:00
MADRUGUE_PUNTOS_100=100
MADRUGUE_PUNTOS_25=25
MADRUGUE_PUNTOS_5=5
MADRUGUE_BONUS_MAXIMO=0.100
MADRUGUE_BONUS_MINIMO=0.001
LAHORA_HORAS=04:20,16:20
LAHORA_DURACION_MINUTOS=1
LAHORA_PUNTOS_BASE=10
LAHORA_BONUS_VELOCIDAD=0.5
LAHORA_BONUS_PRIMERO=5
```

El archivo `.env.example` documenta todas las variables disponibles, incluidas
las de balance de Box (precios de la tienda, lesiones, desafíos y sponsors).

En el proveedor de despliegue, configura estas mismas variables como variables
de entorno. No es necesario subir el archivo `.env`; el bot también funciona
con variables definidas directamente por la plataforma.

## Presentación

Las respuestas del bot usan la capa común `core/mensajes.py`, que arma embeds
con un color por área (Box, Madrugue, 420, SeptSinFP, admin o general) y secciones
ordenadas (`crear_embed`, `responder`, `responder_error`, etc.). Usar esas
helpers mantiene el formato consistente entre comandos.

Iniciar el bot:

```text
python main.py
```

Al conectarse, la consola muestra la versión, los sistemas cargados, el
estado de sus tareas principales, la sincronización de comandos y los
servidores conectados. Si faltan canales configurados también lo indica.
La carga local no demuestra que cada comando o permiso funcione: para una
revisión operativa más completa, usá `/admin test`. Las pruebas automatizadas
se ejecutan aparte, no durante el arranque.

## Comandos generales

Los comandos están separados por canales: `/ayuda` está disponible en cualquier
canal; `GENERAL_CHANNEL_ID` permite los comandos generales; `BOX_CHANNEL_ID` permite los comandos de Box;
`MADRUGUE_CHANNEL_ID` permite solo Madrugue; `LAHORA_CANALES_ID` permite solo
los comandos del canal 420; y `SSF_CANALES_ID` permite solo SeptSinFP. Los IDs pueden separarse por comas. Los usuarios incluidos en
`ADMIN_USER_IDS` quedan exentos de la restricción de canal: pueden usar
cualquier comando desde cualquier canal.

| Comando | Descripción |
| --- | --- |
| `/ayuda` | Muestra una guía general de los comandos principales y dónde encontrar la ayuda específica de cada sistema. |
| `/ping` | Comprueba que el bot está funcionando y muestra su latencia. |

## Comandos de Madrugue

| Comando | Descripción |
| --- | --- |
| `/madrugue` | Registra la madrugada del usuario actual. |
| `/madrugue_stats` | Muestra los puntos acumulados y la mejor racha del usuario actual. |
| `/madrugue_top` | Muestra el ranking histórico de madrugadores del servidor. |
| `/madrugue_ayuda` | Muestra la ayuda y los horarios de Madrugue. |

Horarios de puntuación (valores por defecto; se configuran en `.env`):

- 05:30 a 06:59: 100 puntos.
- 07:00 a 08:59: 25 puntos.
- 09:00 a 09:59: 5 puntos.
- Desde las 10:00: fuera de horario.

El primer mensaje de cada persona dentro del horario válido en un canal
configurado en `MADRUGUE_CHANNEL_IDS` registra su madrugada automáticamente,
sin enviar avisos al canal. `/madrugue` sigue disponible; ambos métodos
comparten el mismo registro diario. No se repasa el historial al reconectar.

La puntuación de Madrugue se configura con variables de entorno: las ventanas
con `MADRUGUE_INICIO_100`, `MADRUGUE_INICIO_25`, `MADRUGUE_INICIO_5` y
`MADRUGUE_FIN` (horas en formato `HH:MM`); los puntos de cada ventana con
`MADRUGUE_PUNTOS_100`, `MADRUGUE_PUNTOS_25` y `MADRUGUE_PUNTOS_5`; y el bonus
horario con `MADRUGUE_BONUS_MAXIMO` y `MADRUGUE_BONUS_MINIMO`: el
multiplicador baja linealmente de `1 + MADRUGUE_BONUS_MAXIMO` al abrir la
madrugada a `1 + MADRUGUE_BONUS_MINIMO` al cerrarla. Los textos de los
comandos (`/madrugue`, `/madrugue_ayuda` y `/admin manualadd`) se arman con
estos valores. Un valor inválido (una hora fuera del formato `HH:MM`, ventanas
desordenadas, puntos negativos o el bonus invertido) impide que el bot arranque
con un error que indica la variable culpable.

## Canal 420 (laHora)

En el canal de `LAHORA_CANALES_ID` no hace falta ningún comando para sumar:
cuando alguien escribe **420** dentro de una ventana (por defecto el minuto
04:20 y el minuto 16:20, hora de `TIMEZONE`), el bot lo registra y reacciona
con 🌿, y además con 🥇 al primero de la ventana. Fuera de horario o repetido
no responde nada, para no llenar el canal.

- Cuentan `420`, `4:20`, `04:20`, `4.20`, `16:20`, `420!!`, `420 🌿`… (el
  mensaje tiene que ser solo el 420, con signos o emojis alrededor).
- Un 420 por persona en cada ventana: se puede sumar a las 04:20 y a las 16:20
  el mismo día.
- Se usa la hora de envío del mensaje, no la de procesamiento: un 420 de las
  16:20:59 cuenta aunque el bot lo procese un segundo después.
- El bot necesita en ese canal los permisos **Ver canal**, **Leer el historial
  de mensajes** y **Añadir reacciones**, y el intent **Message Content**
  activado en el Developer Portal. `/admin test` avisa si falta alguno.

Puntos: `LAHORA_PUNTOS_BASE` × multiplicador de velocidad (de
`1 + LAHORA_BONUS_VELOCIDAD` en el segundo 0 a `1` al cerrar la ventana) +
`LAHORA_BONUS_PRIMERO` para el primero. Con los valores por defecto el primero
en el segundo 0 suma 20 puntos y alguien a los 30 segundos suma 12,5.

| Comando | Descripción |
| --- | --- |
| `/420_stats [usuario]` | Puntos, cantidad de 420, veces primero, racha actual, mejor racha y mejor tiempo. |
| `/420_top` | Ranking histórico del servidor. |
| `/420_hoy` | Quiénes dijeron 420 hoy, por ventana y en orden de llegada. |
| `/420_ayuda` | Explica cómo funciona el canal, los horarios y los puntos. |

Las ventanas se configuran con `LAHORA_HORAS` (horas `HH:MM` separadas por
comas) y `LAHORA_DURACION_MINUTOS` (1 a 59). Ventanas repetidas, superpuestas
o que cruzan la medianoche impiden arrancar con un error que nombra la
variable culpable. La racha cuenta días consecutivos con al menos un 420.

### Qué imprime el bot en la terminal

Solo se registran las novedades del ranking: fuera de horario, repetidos y
mensajes que no son 420 no dejan línea. Con los valores por defecto se ve así:

```text
[420] ✅ Tester (42) 05/09 16:20:03 ventana=16:20 segundos=3 posicion=1 puntos=20 mensaje=1234
[420] 🥇 podio Tester (42) ventana=16:20 posicion=1 puntos=20
[420] ✅ Otro (43) 05/09 16:20:08 ventana=16:20 segundos=8 posicion=2 puntos=17.9 mensaje=1235
[420] 🥈 podio Otro (43) ventana=16:20 posicion=2 puntos=17.9
[420] 📊 cierre 05/09 ventana=16:20 participantes=2 → 1. Tester 20 pts | 2. Otro 17.9 pts servidor=…
[420] ⛔ sanción vigente Tramposo (44) mensaje=1236; 420 no registrado
```

- `✅` es un 420 que sumó; el podio (`🥇`, `🥈`, `🥉`) se imprime solo para los
  tres primeros puestos de la ventana.
- `📊 cierre` lo emite la tarea `resumir_ventanas` del cog, cada minuto: resume
  la ventana que acaba de terminar, una sola vez por ventana y servidor.
- `⛔ sanción vigente` avisa que el 420 se descartó por una sanción por trampa.
- El alta manual (`/admin 420 manualadd`) usa la misma línea con `manual=true`.
- Los puntos de la ventana ya están recalculados cuando se imprime la línea;
  las importaciones y sincronizaciones siguen con sus propios resúmenes
  (`[420] importación terminada …`, `[420] sincronización …`).

## Comandos de SeptSinFP

| Comando | Descripción |
| --- | --- |
| `/ssf registrar` | Registra al usuario actual como participante. |
| `/ssf sobrevivi` | Registra que el usuario actual sobrevivió el día. |
| `/ssf estado` | Muestra el estado y las rachas del usuario actual. |
| `/ssf participantes` | Muestra los participantes activos y eliminados. |
| `/ssf ayuda` | Muestra la ayuda del desafío. |

Estos comandos deben utilizarse en los canales incluidos en `SSF_CANALES_ID`,
salvo los que no requieren un canal específico según su implementación.

## Comandos administrativos

Todos los comandos bajo `/admin` requieren que el usuario esté incluido en
`ADMIN_USER_IDS` y están organizados en subgrupos por área (`/admin madrugue`,
`/admin ssf`, `/admin box`). Los administradores quedan exentos de la
restricción de canal: pueden usar cualquier comando desde cualquier canal.

### Sistema

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin info` | Ninguno | Muestra la configuración del bot: canales, tasas de Box, fechas de SeptSinFP y zona horaria. |
| `/admin test` | Ninguno | Ejecuta un diagnóstico seguro y de solo lectura del árbol de comandos, la base de datos, Box, Madrugue, SeptSinFP, los canales, permisos y tareas automáticas. |
| `/admin fileexecute` | `archivo` | Ejecuta comandos administrativos desde un archivo TXT. |

### Madrugue

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin madrugue stats` | Ninguno | Muestra las estadísticas generales de Madrugue. |
| `/admin madrugue top` | Ninguno | Muestra el ranking de Madrugue. |
| `/admin madrugue ver` | `usuario` | Muestra el resumen, rachas y últimos registros de un usuario. |
| `/admin madrugue resetdia` | `usuario`, `fecha` | Elimina el registro de un usuario para una fecha. |
| `/admin madrugue resetusuario` | `usuario` | Elimina todos los registros de un usuario. |
| `/admin madrugue resettotal` | `confirmar`: `SI` o `NO` | Elimina todos los registros del servidor cuando se confirma. |
| `/admin madrugue manualadd` | `usuario`, `fecha`, `hora` | Agrega manualmente una madrugada. |

### 420

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin 420 importar` | `canal` (opcional), `desde` (opcional, `YYYY-MM-DD`) | Recorre el historial del canal 420 (por defecto los de `LAHORA_CANALES_ID`, desde el inicio de la temporada) y registra los 420 que ya estaban, con las mismas reglas que en vivo. Se puede correr varias veces sin duplicar. |
| `/admin 420 sincronizar` | Ninguno | Repasa los canales 420 de **todos** los servidores donde está el bot y carga los 420 que se perdieron mientras estuvo offline. A diferencia de `importar`, no recorre todo el historial: solo lo nuevo desde el último chequeo. Se puede correr sin límite de veces. |
| `/admin 420 manualadd` | `usuario`, `fecha`, `hora` (`HH:MM:SS` o `HH:MM`) | Registra a mano un 420. La hora tiene que caer en una ventana. |
| `/admin 420 resetdia` | `usuario`, `fecha`, `ventana` (opcional) | Borra los 420 de un usuario en esa fecha (o solo en esa ventana). |
| `/admin 420 ver` | `usuario` | Muestra los últimos 20 registros del usuario (marca los manuales). |
| `/admin 420 resetusuario` | `usuario` | Borra todos los 420 de un usuario. |
| `/admin 420 resettotal` | `confirmar`: `SI` o `NO` | Borra todos los 420 del servidor. |
| `/admin 420 stats` | Ninguno | Usuarios, cantidad de 420 y puntos repartidos. |

Las posiciones (y el bonus del primero) siempre salen del orden real de los
mensajes: después de importar, agregar o borrar, el bot reordena la ventana
afectada. Si un 420 manual es anterior al que figuraba primero, pasa a ser el
primero y el otro baja al segundo puesto.

`importar` necesita que el bot pueda **leer el historial** del canal. Muestra
el progreso cada 1000 mensajes; si tarda más de 15 minutos (el límite de
Discord para responder), el resumen final llega por mensaje directo. En el
historial solo se ve el texto actual de cada mensaje, así que no se cuentan
los mensajes editados después de que cerró su ventana.

**Recuperación automática al reconectar:** mientras el bot está offline
(caída, reinicio, deploy) no recibe los "420" en vivo. Cada vez que se
conecta a Discord (`on_ready`), repasa solo-lectura el historial de cada
canal 420 configurado, en todos los servidores donde está, desde el último
momento que se chequeó (en vivo o por una sincronización anterior) y carga
lo que se haya perdido, con las mismas reglas que el registro en vivo.
`/admin 420 sincronizar` dispara manualmente esa misma recuperación sin
esperar a un reinicio. Es más liviana que `importar`: por defecto empieza desde el primer
chequeo y después revisa solo lo ocurrido desde el checkpoint. Si se configura
`LAHORA_IMPORTAR_HISTORIAL_INICIAL=1`, la primera revisión recorre el
historial desde el inicio de la temporada actual.

#### Límites de Discord y Cloudflare (HTTP 429)

Un `429` cuya respuesta contiene HTML y `Cloudflare Error 1015` indica un
bloqueo temporal al acceder a Discord, posiblemente relacionado con la IP de
salida compartida, distinto de un error de permisos o de la base de datos.
Si ocurre antes de iniciar la configuración del bot, se cierra el cliente y
se vuelve a intentar con uno nuevo: se espera al menos 5 minutos, duplicando
la espera en cada fallo hasta una hora y respetando esperas mayores indicadas
por el servidor. El bot permanece offline mientras espera. Reiniciarlo durante
la espera comienza otro intento inmediatamente y puede prolongar el bloqueo.
Los errores posteriores al inicio de la configuración no se reintentan de esta
forma para no repetir tareas que ya podrían estar activas.

En Wispbyte, detené el bot y evitá los reinicios automáticos mientras esperás
que termine el bloqueo. Luego iniciá una sola instancia. Si sigue ocurriendo,
pedile al hosting que revise la IP de salida compartida; podés proporcionarles
el Ray ID y la hora del error. El tiempo de espera no garantiza el desbloqueo.

El registro de un 420 se guarda **antes** de reaccionar:
si falta la reacción 🌿, sus puntos pueden estar guardados igualmente.
Consultalos con `/420_stats`; no hace falta borrar ni volver a agregar el
registro. Un `ya_registrado` con posición y puntos en cero informa que se
ignoró un duplicado, no que se hayan borrado los puntos originales.

Las reacciones, la recuperación/importación del historial y la narración
de Box comparten una pausa cooperativa dentro del proceso
(`core/discord_http.py`). Ante un 429 respetan `Retry-After` si viene en el
encabezado HTTP o en la respuesta de Discord. Si Cloudflare no informa una
duración, aplican una pausa de **300 segundos** como medida conservadora;
eso no garantiza que el bloqueo externo haya terminado. Los errores se
registran en una línea, sin volcar el HTML ni la IP de la respuesta.

Durante la pausa se omiten las reacciones y se detienen las lecturas y la
narración. El registro de nuevos 420 en vivo sigue funcionando, sin duplicar
registros ni cambiar las reglas de recompensa.
Los tramos de historial incompletos conservan su checkpoint y pueden
volver a leerse sin duplicar puntos. No se programan reintentos automáticos
de reacción: al terminar la pausa, una nueva reconexión o
`/admin 420 sincronizar` puede recuperar los mensajes; las reacciones
omitidas no se reenvían. Si un bloqueo corta una importación manual, el
resumen parcial queda en la consola y no se intenta enviarlo por MD durante
la pausa. La pausa no se comparte entre procesos independientes.

Si el bloqueo persiste, comprobá que haya **una sola instancia** del bot
usando el token y contactá al proveedor de hosting para revisar la IP de
salida. Cambiar el token no levanta un bloqueo de IP. `RESUMED session`
indica que el gateway recuperó la conexión; no significa que el bloqueo
HTTP haya desaparecido.

Los mensajes `[BOX] probabilidad reducida...` pertenecen a una tarea de
base de datos que corre al iniciar y luego cada hora: no hacen peticiones
HTTP por sí mismos. Repeticiones en la consola pueden deberse a reinicios,
varias instancias o mensajes agrupados por el panel; ese texto por sí solo no
identifica la causa. Esta protección no modifica la regla de decaimiento
de Box.

### SeptSinFP

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin ssf estado` | `usuario` | Muestra el estado, rachas y rango de cualquier participante. |
| `/admin ssf desafio` | Ninguno | Muestra el estado global del desafío activo. |
| `/admin ssf participantes` | Ninguno | Lista los participantes con racha actual y mejor racha. |
| `/admin ssf ranking` | Ninguno | Muestra el ranking del desafío activo (o del último cerrado). |
| `/admin ssf iniciar` | `canal`, `fecha_inicio`?, `fecha_fin`?, `nombre`? | Inicia un desafío SeptSinFP. Por defecto usa las fechas de `SSF_FECHA_INICIO` y `SSF_FECHA_FIN`. |
| `/admin ssf revivir` | `usuario`, `fecha` | Revive a un participante eliminado en una fecha. |
| `/admin ssf eliminar` | `usuario`, `fecha` | Marca eliminado a un participante que no registró un día. |
| `/admin ssf agregar` | `usuario`, `fecha` | Agrega manualmente un día a un participante activo. |
| `/admin ssf quitar` | `usuario`, `fecha` | Quita manualmente un día a un participante. |
| `/admin ssf recalcular` | `usuario` | Recalcula las rachas desde los registros guardados. |
| `/admin ssf cerrar` | `confirmar`: `SI` o `NO` | Cierra el desafío activo y lo deja listo para su ranking final. |

### Sanciones por trampa

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin sanciones aplicar` | `usuario`, `minijuego`, `motivo`, `duracion` (opcional) | Bloquea al usuario en ese minijuego y guarda la sanción con su temporizador. Por defecto es **permanente**. |
| `/admin sanciones levantar` | `usuario`, `minijuego` | Retira la sanción: el usuario vuelve a poder jugar en ese minijuego. |
| `/admin sanciones ver` | `usuario` (opcional), `historicas` (opcional) | Lista las sanciones vigentes (o todas, con `historicas`), con el tiempo restante de cada una. |
| `/admin sanciones limpiar` | Ninguno | Borra de la tabla las sanciones ya vencidas. Las permanentes no se tocan. |

Cada sanción vale para **un minijuego** (`madrugue`, `lahora`, `ssf` o `box`) y
tiene su propio temporizador: quien hizo trampa en Box puede seguir jugando
Madrugue. El parámetro `duracion` acepta `30m`, `12h`, `7d`, `2d12h` o
`permanente`; si se omite es permanente, así que solo un administrador la
levanta.

Qué se bloquea en cada minijuego:

| Minijuego | Bloqueado | Sigue disponible |
| --- | --- | --- |
| Madrugue | `/madrugue` | Consultar rankings (`/madrugue_top`, `/madrugue_stats`). |
| 420 | Escribir un 420 en el canal (no se registra ni se reacciona) y volver a importarlo con `/admin 420 importar`. | `/420_stats`, `/420_top`, `/420_hoy`. |
| SeptSinFP | `/ssf registrar` y `/ssf sobrevivi`. | Consultar rankings y participantes. |
| Box | Entrenar, trabajar, promoverse, descansar, desafiar, aceptar un desafío, comprar en la tienda y usar suministros. | `/box saldo` (muestra la sanción), `/box stats`, `/box equipo`, `/box topdesafios`. |

Detalles de implementación:

- Las sanciones viven en la tabla `sanciones`, una fila por usuario y
  minijuego; una sanción nueva reemplaza a la anterior aunque estuviera
  vencida o levantada.
- El vencimiento se guarda con zona horaria (`expira_en`), así que un cambio
  de reloj del servidor no estira ni acorta el ban. Las vencidas dejan de
  bloquear solas, sin necesidad de un proceso en segundo plano.
- El corte anual de temporada **no** borra las sanciones: quien hizo trampa
  sigue bloqueado aunque empiece el año siguiente.
- Al aplicar una sanción de Box se cancela la acción que el usuario tuviera en
  marcha; si no, cobraba la recompensa al terminar.
- Los usuarios de `ADMIN_USER_IDS` quedan exentos del bloqueo (son quienes
  levantan una sanción equivocada). Para sancionar a un administrador hay que
  sacarlo primero de esa lista.
- El mensaje de sanción es efímero e incluye la fecha de fin y el tiempo
  restante; en el canal 420, donde no hay interacción, el bot responde al
  mensaje avisando de la sanción.

### Box

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/admin box info` | `usuario` | Muestra toda la información Box de un usuario. |
| `/admin box top` | Ninguno | Muestra el ranking del servidor por EXP y dinero. |
| `/admin box stats` | Ninguno | Muestra estadísticas globales de Box del servidor. |
| `/admin box historial` | `usuario` | Muestra los últimos combates de un usuario. |
| `/admin box sponsors` | `usuario` | Muestra los sponsors activos de un usuario. |
| `/admin box lesionados` | Ninguno | Lista los usuarios con lesión activa o probabilidad acumulada. |
| `/admin box dar_dinero` | `usuario`, `cantidad` | Suma o resta dinero Box a un usuario. |
| `/admin box dar_exp` | `usuario`, `cantidad` | Suma o resta experiencia Box a un usuario. |
| `/admin box curar` | `usuario` | Cura la lesión activa de un usuario. |
| `/admin box probabilidad` | `usuario`, `probabilidad` | Establece la probabilidad de lesión de un usuario. |
| `/admin box cancelar` | `usuario` | Cancela la acción Box activa de un usuario sin recompensa. |
| `/admin box finalizar` | `usuario` | Liquida ya la acción vencida de un usuario y le entrega la recompensa. |
| `/admin box procesar` | Ninguno | Liquida todas las acciones vencidas del servidor. |
| `/admin box dar_sponsor` | `usuario`, `tipo` | Otorga manualmente un sponsor a un usuario. |
| `/admin box quitar_sponsor` | `usuario`, `sponsor_id` | Elimina un sponsor específico de un usuario. |
| `/admin box reset` | `usuario` | Resetea completamente el progreso Box de un usuario. |
| `/admin box canticos` | `estado` | Activa, desactiva o consulta el consentimiento del servidor para los cánticos que nombran miembros. |
| `/admin box cerrar_combate` | Ninguno | Cierra la pelea narrada que está ocupando el canal, sin tocar acciones ni recompensas. |

Ejemplo de formatos para los parámetros:

```text
usuario: <ID_USUARIO> o <@ID_USUARIO>
fecha: YYYY-MM-DD
hora: HH:MM
canal: <ID_CANAL> o <#ID_CANAL>
probabilidad: número entre 0 y 100
tipo: redes | radio | equipamiento | medico
```

### Reparación manual de SeptSinFP

Los registros diarios (`ssf_registros`) son la fuente de verdad y ningún flujo
del juego los borra; las rachas mostradas son un caché calculado desde ellos.
Si la racha mostrada queda incorrecta, se corrige sin tocar el estado de
eliminado:

- `/admin ssf recalcular <usuario>`: restaura ambas rachas desde los registros.
  Es la reparación para participantes eliminados con la racha en 0.
- `/admin ssf agregar <usuario> <fecha>`: suma un día a un participante activo
  (rechaza eliminados —para ellos existe `revivir`— y fechas futuras).
- `/admin ssf quitar <usuario> <fecha>`: saca un día, incluso a eliminados, sin
  cambiar su estado.
- `/admin ssf eliminar <usuario> <fecha>`: replica la eliminación automática
  para un día que no se procesó (por ejemplo, si el bot estuvo caído). Rechaza
  a participantes que sí registraron ese día.

Ejemplo: un participante revivido con la fecha de hoy (`2026-09-05`) en vez del
día perdido (`2026-09-04`) queda con racha 1. Se corrige con
`/admin ssf quitar <usuario> 2026-09-05` seguido de
`/admin ssf agregar <usuario> 2026-09-04`, y vuelve a 4 días.

## Comandos de Box

| Comando | Parámetros | Descripción |
| --- | --- | --- |
| `/box entrenar` | `minutos` o `hasta` | Entrena durante el tiempo indicado o hasta una hora `HH:MM`. |
| `/box trabajar` | `minutos` o `hasta` | Trabaja durante el tiempo indicado o hasta una hora `HH:MM`. |
| `/box sparring` | `contrincante` | Envía un desafío de sparring de una hora a otro usuario. |
| `/box desafio` | `contrincante` | Envía un desafío de pelea de una hora a otro usuario. |
| `/box cancelar` | `contrincante` (opcional) | Retira una solicitud de sparring o pelea pendiente: la que mandaste o la que te mandaron. |
| `/box tienda` | Ninguno | Muestra el catálogo con el nivel actual y un botón por artículo para comprarlo. |
| `/box comprar` | `tipo` y `articulo` | Compra una mejora, una pieza de equipamiento o un tratamiento usando dinero. |
| `/box saldo` | Ninguno | Muestra la experiencia y el dinero del usuario. |
| `/box stats` | Ninguno | Muestra tus estadísticas de Box; la respuesta es privada. |
| `/box topdesafios` | Ninguno | Muestra victorias, derrotas y ratio de cada participante. |
| `/box combate` | Ninguno | Muestra cómo va tu pelea o sparring narrado en vivo. |
| `/box descanso` | `minutos` o `hasta` | Inicia un descanso que reduce la probabilidad de lesión al finalizar. |
| `/box tratamiento` | `tipo` | Compra un tratamiento para quitar una lesión. |
| `/box suministro` | `tipo` | Usa suministros de recuperación (vida, cansancio, defensa o lesión). |
| `/box ayuda` | Ninguno | Envía por mensaje directo la lista de comandos de Box. |

Los comandos de Box solo pueden usarse en los canales incluidos en
`BOX_CHANNEL_ID`, salvo que el usuario esté en `ADMIN_USER_IDS`. Los botones
de la tienda y los de aceptar desafíos siguen la misma restricción.

La duración debe estar entre `BOX_MINUTOS_MINIMO` y `BOX_MINUTOS_MAXIMO`
minutos (1 y 1440 por defecto). Mientras una acción está activa, el usuario no
puede iniciar otra acción de Box. Las recompensas se calculan con
`BOX_EXPERIENCIA_POR_MINUTO` y `BOX_DINERO_POR_MINUTO`; ambas acciones se guardan
en la base de datos y continúan contando aunque el bot se reinicie.

El contrincante debe aceptar el desafío dentro de `BOX_DESAFIO_DURACION_HORAS`
(una hora por defecto). Al aceptarlo, ambos usuarios quedan en modo `SPARRING`
durante ese mismo tiempo y cada participante recibe como experiencia el 10%
de la experiencia de su contrincante, redondeado hacia abajo a una unidad
entera.

`/box desafio` funciona de forma similar, pero inicia el modo `FIGHTING` y
otorga experiencia equivalente a `BOX_DESAFIO_EXP_PELEA` veces (10 por defecto)
la recompensa de entrenamiento de una hora. El ganador se decide al aceptar mediante una probabilidad ponderada
por la experiencia acumulada de ambos usuarios; si uno tiene el doble de
experiencia, tiene el doble de probabilidad. El ganador recibe como dinero la
suma de la experiencia acumulada de ambos contrincantes.

**La tarjeta la ve el desafiado.** La solicitud se publica como un mensaje del
canal con el botón *Aceptar desafío*, y no como respuesta de la interacción:
el comando difiere efímero (para que la base no gaste la ventana de tres
segundos) y todo lo que salga por ahí viaja atado a quien ejecutó el comando,
o sea justo el que no tiene nada que aceptar. La mención al desafiado va en el
contenido del mensaje y no solo en el embed, porque dentro de un embed no
notifica a nadie. El que desafió recibe por separado un acuse privado con el
plazo, y la fila de `box_desafios` anota la modalidad (`tipo`), el canal y el
id de la tarjeta publicada.

**`/box cancelar`** retira una solicitud pendiente: la que mandaste (se anuncia
como *cancelada*) o la que te mandaron (*rechazada*). Borra la fila y reemplaza
la tarjeta del canal por un aviso sin botón, para que nadie acepte algo que ya
no existe; si la tarjeta ya no está (la borraron a mano, el bot se reinició y
perdió la caché del canal) alcanza con la fila, porque el botón huérfano
responde "desafío no disponible" y se retira solo. Con varias solicitudes
pendientes pide el parámetro `contrincante` para saber cuál. Las vencidas no
cuentan: ya no son una solicitud.

Cuando el botón no se puede aceptar **en ese momento** —el rival ya tiene una
acción activa, está lesionado o hay otra pelea narrándose— la solicitud sigue
pendiente y la tarjeta conserva su botón: el motivo se le responde en privado
al que intentó aceptar y vuelve a intentarlo cuando pueda. Solo los estados
definitivos (expirado, inexistente) retiran la tarjeta. El timeout de la view,
que vive en memoria hasta una hora después, consulta la base antes de escribir
"expirado" para no pisar una tarjeta que ya se canceló o ya se aceptó.

### Narración en vivo del combate

Al aceptar un desafío, el combate se resuelve completo y queda guardado como un
plan en `box_combates`; el bot no simula nada durante la pelea, solamente revela
ese plan. Cada **asalto es un mensaje del canal** y cada latido de
`BOX_COMBATE_TICK_SEGUNDOS` (15 segundos por defecto) agrega una línea a ese
mensaje, que al cerrar el asalto queda con su veredicto. Como todo se recalcula
desde la semilla del plan, un reinicio del bot no cambia lo ya publicado: el
asalto se vuelve a renderizar y la pelea sigue siendo la misma.

El primer mensaje lleva arriba la **cabecera de la velada** (`Pelea pactada a N
asaltos`, el motivo del favoritismo y `favorito al 62 %`) y la conserva durante
todo el asalto y también cuando cierra: editar un mensaje de Discord es
reemplazarlo entero, así que la cabecera se vuelve a armar en cada latido en vez
de concatenarse una sola vez al publicar. Los asaltos siguientes no la repiten
(el anuncio es uno solo), y si un asalto se estirara por encima del límite de la
descripción el recorte suelta líneas de relato, nunca la cabecera.

La cantidad de asaltos depende de la diferencia de experiencia comprimida
(`log1p` sobre `BOX_COMBATE_SUELO_EXP`, acotada entre `BOX_COMBATE_PROB_PISO` y
`BOX_COMBATE_PROB_TOPE`): una pelea pareja va a `BOX_COMBATE_ROUNDS_MAXIMO`
asaltos y una muy desigual se acorta hasta `BOX_COMBATE_ROUNDS_MINIMO`. La
probabilidad se sortea **una sola vez, a nivel combate**; los asaltos se reparten
de forma coherente con ese sorteo. Si el resultado emergiera de contar
intercambios, once asaltos con un 60 % por intercambio serían un 88 % de
victorias y acortar la pelea la convertiría en una moneda al aire.

El sorteo del **premio** sigue pesando la experiencia cruda de los dos
perfiles, como siempre: la probabilidad comprimida que muestra el relato
(`favorito al 62 %`) describe cómo se cuenta la pelea, no cuánto se paga. Así
una cuenta nueva con equipo Legendario puede darle pelea a un veterano en el
canal, pero no le copia el bote.

La narración se corta cuando el plan se agota (o antes, si el corner para la
pelea: `BOX_COMBATE_KO_BASE` y `BOX_COMBATE_KO_POR_BRECHA`), pero la acción
sigue bloqueada `BOX_DESAFIO_DURACION_HORAS`: la recompensa y el bloqueo no
dependen del relato, así una victoria rápida no se puede usar para entrenar de
más. El sparring usa el mismo motor con otras reglas: sin nocaut, sin ganador
declarado y sin escribir en el historial de desafíos.

Con los valores por defecto un asalto dura `(BOX_COMBATE_DIALOGOS_POR_ROUND + 1)
× BOX_COMBATE_TICK_SEGUNDOS` = 2 minutos y la velada completa va de 6 a 18
minutos (`BOX_COMBATE_ROUNDS_MINIMO` a `BOX_COMBATE_ROUNDS_MAXIMO` asaltos).

**Un solo combate a la vez.** Mientras hay una pelea narrándose, el siguiente
desafío se rechaza con un "hay una pelea en curso" y el desafío queda pendiente
para cuando la velada termine: el canal de Box es uno y dos relojes de relato
pisándose no son una velada, son ruido. `BOX_COMBATE_UNICO_GLOBAL=0` cambia el
candado de "por bot" a "por servidor". Si un canal se borra a mitad de una
pelea, el narrador cierra la fila pasada la ventana de narración
(`GRACIA_SIN_CANAL`, 5 minutos) y `/admin box cerrar_combate` hace lo mismo a
mano cuando haga falta.

**El equipamiento participa.** `box_equipo` guardaba los niveles de casco,
guantes, bucal, short y botas como una etiqueta de la tienda: ningún desafío los
leía. Ahora cada nivel suma `BOX_COMBATE_EQUIPO_POR_NIVEL` a la estadística que
le corresponde (guantes→daño, casco→defensa, bucal→vida, short→defensa,
botas→menos fatiga acumulada) y el conjunto pesa
`BOX_COMBATE_EQUIPO_FUERZA` por nivel en la probabilidad de victoria. El bono
está acotado a `NIVEL_MAXIMO_EQUIPAMIENTO` por pieza y se aplica antes de la
escala logarítmica de la experiencia: entre rivales parejos el equipo inclina
unos puntos y define si la pelea es un nocaut o una tarjeta, contra diez veces
de experiencia no la da vuelta. `BOX_COMBATE_EQUIPO_ACTIVO=0` vuelve al
comportamiento anterior.

El cántico del público nombra a un miembro real, así que no se decide con una
variable global: cada servidor lo consiente con `/admin box canticos activar` y
mientras nadie decida rige `BOX_COMBATE_CANTICOS` (apagado por defecto). Para
apagar toda la narración se usa `BOX_COMBATE_ACTIVO=0`; los desafíos y sus
recompensas siguen funcionando igual.

La tienda incluye estas mejoras, con un máximo de `BOX_MEJORA_NIVEL_MAXIMO`
nivel (10 por defecto). El primer nivel cuesta `BOX_PRECIO_MEJORA_ENTRENAMIENTO`
y `BOX_PRECIO_MEJORA_TRABAJO` (1000 por defecto) y cada compra posterior
aumenta el precio un `BOX_PRECIO_MEJORA_CRECIMIENTO` compuesto (+25% por
defecto), redondeando hacia arriba:

- `Creatina`: suma `BOX_MEJORA_ENTRENAMIENTO_EXP_POR_NIVEL` EXP por minuto de
  entrenamiento (5 por defecto).
- `Cafe`: suma `BOX_MEJORA_TRABAJO_DINERO_POR_NIVEL` de dinero por minuto de
  trabajo (50 por defecto).

Cada hora de una acción aumenta la probabilidad de lesión en
`BOX_LESION_PROBABILIDAD_POR_HORA` puntos (1% por defecto), con un techo de
`BOX_LESION_PROBABILIDAD_MAXIMA` (100% por defecto). Al finalizar, se realiza
un sorteo con esa probabilidad. Si el usuario se lesiona, queda en estado
`LESIONADO` durante `BOX_LESION_HORAS` horas (3 por defecto) y no puede iniciar
acciones ni desafíos. Mientras esté sin ninguna acción en curso (esté o no
lesionado), su probabilidad baja
`BOX_LESION_DECAIMIENTO_POR_HORA` puntos porcentuales por hora (0.01 por
defecto): el bot reduce ese monto una vez por hora para los usuarios inactivos,
sin pasar de 0%. `/box descanso` funciona como una acción temporizada: recibe
`minutos` o `hasta`, bloquea otras acciones mientras está activo y, al terminar,
reduce la probabilidad de lesión a razón de
`BOX_DESCANSO_REDUCCION_POR_HORA` puntos porcentuales por hora (1 por defecto),
prorrateados por minuto. Puede iniciarse estando lesionado, pero no cura la
lesión activa. El `Tratamiento Fisioterapeutico` cuesta
`BOX_PRECIO_TRATAMIENTO_FISIOTERAPEUTICO` (10000 por defecto), quita la lesión
y conserva la probabilidad acumulada. El `Tratamiento 5 estrellas` cuesta
`BOX_PRECIO_TRATAMIENTO_CINCO_ESTRELLAS` (50000 por defecto), quita la lesión
y reinicia también la probabilidad a 0%.

Además, `BOX_PRECIO_MULTIPLICADOR` multiplica el precio de todos los artículos
de la tienda (mejoras, tratamientos, suministros y equipamiento; 1.0 por
defecto), y el precio de cada pieza de equipamiento se multiplica por
`BOX_PRECIO_EQUIPAMIENTO_CRECIMIENTO` en cada calidad (se duplica por
defecto).

### Suministros de recuperación

La tienda tiene el artículo `🎒 Suministros de recuperación`. Su botón abre un
menú efímero para elegir el tipo; también puede usarse con
`/box suministro <tipo>`. Cada suministro restaura al máximo una estadística y
solo cobra si la estadística no estaba ya llena:

| Tipo | Suministro | Precio | Efecto |
| --- | --- | --- | --- |
| `vida` | 🥤 Bebida isotónica | 1500 | Restaura la vida al máximo (`vida_maxima`). |
| `cansancio` | ⚡ Bebida energética | 1500 | Restaura la energía al máximo (`cansancio_maximo`). |
| `defensa` | 🔧 Servicio de reparación | 3000 | Repara la defensa hasta el máximo (`defensa_maxima`). |
| `lesion` | 🩹 Botiquín completo | 60000 | Cura la lesión activa y deja la probabilidad en 0%. |

El botón de suministros es de un solo uso: tras elegir el tipo, el menú queda
deshabilitado.

Para comprar una mejora se utiliza la opción correspondiente:

```text
/box comprar mejora: Creatina
/box comprar mejora: Cafe
```

### Comprar con los botones de la tienda

`/box tienda` muestra el catálogo, el balance actual del jugador y, debajo, un
botón por artículo con el emoji que lo representa. Tocar el botón compra ese
artículo. Después de cada compra hecha desde esos botones, el bot vuelve a leer
la base y edita el mismo mensaje: actualiza al instante el dinero disponible,
la experiencia, los niveles, las calidades y los precios siguientes.

Cada botón guarda en su `custom_id` a qué usuario pertenece la tienda
(`box_comprar:<owner>:<categoría>:<artículo>`), así que solo funciona para quien
abrió esa tienda; si otro usuario lo toca, se le avisa que use `/box tienda`
para abrir la suya. Esto evita que compre a un precio distinto del que muestra
el mensaje, ya que los precios dependen del nivel de quien la abrió.

La confirmación de la compra es efímera: solo la ve quien compró y no ensucia
el canal.

Los botones se registran por patrón en `setup()`, de modo que siguen
funcionando en mensajes de tienda anteriores a un reinicio del bot.

`/box comprar`, `/box tratamiento` y `/box suministro` siguen disponibles para
quienes prefieran escribir el comando. `/box comprar tipo=suministro` orienta
al `/box suministro`, porque el artículo genérico necesita elegir el tipo.

El precio del siguiente nivel se calcula como
`ceil(precio_base x BOX_PRECIO_MEJORA_CRECIMIENTO^nivel_actual)`, con el
precio base ya multiplicado por `BOX_PRECIO_MULTIPLICADOR`. Con los valores
por defecto: nivel 0 cuesta 1000, nivel 1 cuesta 1250 y nivel 2 cuesta 1563.

`/box topdesafios` muestra cada participante como `ganadas/perdidas` y calcula
el ratio de victorias divididas por derrotas. Un usuario sin derrotas aparece
con ratio `∞`.



## Ejecución desde archivo

`/admin fileexecute` recibe un archivo `.txt` y ejecuta cada línea como un comando
administrativo independiente. El archivo puede contener hasta 50 comandos y medir
hasta 1 MiB.

Cada línea usa la misma estructura que los comandos: `grupo comando argumentos`.
Los grupos son `madrugue`, `420`, `ssf` y `box` (`420 importar` no se puede
usar desde un archivo):

```text
420 manualadd <ID_USUARIO> YYYY-MM-DD HH:MM:SS
420 resetdia <ID_USUARIO> YYYY-MM-DD [HH:MM de la ventana]
madrugue manualadd <ID_USUARIO> YYYY-MM-DD HH:MM
madrugue resetdia <@ID_USUARIO> YYYY-MM-DD
madrugue resetusuario <ID_USUARIO>
madrugue resettotal SI
madrugue ver <ID_USUARIO>
ssf estado <ID_USUARIO>
ssf revivir <ID_USUARIO> YYYY-MM-DD
ssf iniciar <ID_CANAL>
ssf agregar <ID_USUARIO> YYYY-MM-DD
ssf quitar <ID_USUARIO> YYYY-MM-DD
ssf eliminar <ID_USUARIO> YYYY-MM-DD
ssf recalcular <ID_USUARIO>
ssf cerrar SI
box top
box stats
box historial <ID_USUARIO>
box procesar
info
```

Por compatibilidad, los comandos de Madrugue también pueden escribirse sin el
subgrupo (la forma histórica):

```text
manualadd <ID_USUARIO> YYYY-MM-DD HH:MM
resetdia <@ID_USUARIO> YYYY-MM-DD
resetusuario <ID_USUARIO>
resettotal SI
stats
top
```

También se puede escribir `/admin` al comienzo de cada línea:

```text
/admin madrugue manualadd <ID_USUARIO> YYYY-MM-DD HH:MM
/admin ssf revivir <@ID_USUARIO> YYYY-MM-DD
```

Las líneas vacías y las que comienzan con `#` se ignoran. Solo se ejecutan comandos
del grupo `/admin`; no se permite ejecutar código Python ni comandos externos.

## Versión

Al terminar de conectarse a Discord, el bot imprime en consola su versión:

```
NaikitoBot<mayor>.<función>.<revisión>.<YYYYMMDD>
```

`<función>` y `<revisión>` se mantienen a mano en `core/version.py`
(`VERSION_FUNCION` sube con cada sistema/función nueva importante,
`VERSION_REVISION` con ajustes menores sobre esa misma función). La fecha
sale sola del último commit del repositorio.

## Correlativas

Consultá los planes disponibles y registrá tu progreso desde Discord:

- `/correlativas planes`: lista los planes disponibles.
- `/correlativas unirse plan:computacion-2024`: agrega un plan a tus planes activos. Podés agregar varios; progreso, siguientes, faltantes y aprobaciones se muestran/aplican en todos ellos, manteniendo cada progreso separado.
- `/correlativas materias plan:computacion-2024 anio:1`: lista materias de un año.
- `/correlativas aprobar materia:D1001`: registra una o varias aprobaciones por código o nombre exacto; separá varias con comas.
- `/correlativas cursando materia:D1001`: marca una o varias materias como cursando; suman al progreso estimado, pero siguen apareciendo en faltantes y no habilitan correlativas hasta aprobarlas.
  La respuesta privada también indica qué materias se habilitaron con esa aprobación.
  El campo `materia` sugiere materias pendientes y habilitadas del plan activo.
  Podés buscar por código o nombre, o escribir una materia manualmente.
- `/correlativas siguientes`: lista materias disponibles según tus aprobaciones e incluye las que ya marcaste como cursando.
- `/correlativas mejorcaso`: proyecta las materias disponibles si aprobás todas las que estás cursando, sin modificar sus estados. No incluye las ya aprobadas ni las que estás cursando.
- `/correlativas en_curso`: muestra solo las materias marcadas como cursando.
- `/correlativas faltantes`: lista todas las materias aún no aprobadas del plan activo, agrupadas por semestre y año cuando el plan lo indica.

Las respuestas son privadas. El progreso es por usuario de Discord y por plan;
si cambiás de plan, se conservan tus aprobaciones anteriores. El sistema no
calcula requisitos separados para rendir finales.

Los administradores del bot pueden usar `/correlativas agregar_plan` y
`/correlativas agregar_materia`; las previas de una materia nueva son códigos del
mismo plan separados por comas y se deben cumplir todas. También están disponibles
los siguientes comandos privados bajo `/admin correlativas` (solo para IDs de
administrador del bot):

- `/admin correlativas planes` y `/admin correlativas materias`: consultan el
  catálogo; `materias` recibe plan, año y filtro opcional por semestre.
- `/admin correlativas agregar_plan` y `/admin correlativas agregar_materia`:
  agregan al catálogo con las mismas reglas que los comandos de `/correlativas`.
- `/admin correlativas progreso usuario`: muestra el avance, las aprobadas y las
  materias en curso de todos los planes activos del usuario.
- `/admin correlativas aprobar` y `/admin correlativas cursando`: reciben usuario,
  plan y materia; asignan una o varias materias por código o nombre exacto,
  separadas por comas, únicamente en el plan indicado. El usuario
  debe haberse unido a ese plan. Se valida la solicitud completa antes de guardar;
  no se pasa una materia aprobada a cursando. No hay comandos para borrar estados
  ni editar el catálogo existente.

Para el [plan de Licenciatura en Informática 2027 (UNLP)](https://www.info.unlp.edu.ar/wp-content/uploads/2026/11/Plan-de-estudio-2027_LI.pdf),
usá `/correlativas unirse plan:informatica-2027`. El ingreso se lista junto a
primer año. Para habilitar la tesina, el bot pide que estén registradas todas
las aprobaciones de primero y segundo y dos adicionales de años superiores.
El PDF repite `0I412`: el bot conserva ese código para Inteligencia Artificial
y usa `0I412-UX` como identificador interno para Diseño de Experiencia de Usuario.
La optativa, que no tiene código en el PDF, se registra como `OPTATIVA-LI`.

Para el [plan de Analista Programador Universitario 2027 (UNLP)](https://www.info.unlp.edu.ar/wp-content/uploads/2026/11/Plan-de-estudio-2027_APU.pdf),
usá `/correlativas unirse plan:apu-2027`. El ingreso se lista junto a primer
año. En tercero, el bot marca las cuatro asignaturas del grupo del que el
plan pide elegir una; muestra las que podés cursar según sus propias
correlativas y no te obliga a elegir desde Discord.

También están disponibles estos planes (el año del identificador corresponde
al año de publicación del PDF enlazado):

| Plan | Identificador |
| --- | --- |
| [Licenciatura en Informática](https://www.info.unlp.edu.ar/wp-content/uploads/2023/09/Planes-de-estudios-Lic.-en-Informatica.pdf) | `informatica-2023` |
| [Licenciatura en Sistemas](https://www.info.unlp.edu.ar/wp-content/uploads/2023/09/Planes-de-estudios-Lic.-en-Sitemas.pdf) | `sistemas-2023` |
| [Analista Programador Universitario](https://www.info.unlp.edu.ar/wp-content/uploads/2023/09/Planes-de-estudios-APU.pdf) | `apu-2023` |
| [Analista en Tecnologías de la Información y la Comunicación](https://www.info.unlp.edu.ar/wp-content/uploads/2023/09/Planes-de-estudios-ATIC.pdf) | `atic-2023` |
| [Ciencia de Datos en Organizaciones](https://www.info.unlp.edu.ar/wp-content/uploads/2024/10/Plan-de-estudios_Ciencia-de-Datos-en-Organizaciones.pdf) | `ciencia-de-datos-2024` |
| [Ingeniería en Computación](https://www.info.unlp.edu.ar/wp-content/uploads/2024/09/Planes-de-estudios-IC-2024.pdf) | `computacion-2024` (catálogo existente, conservado sin cambios) |

En los planes de 2023 se tiene en cuenta el requisito de Inglés para cursar
tercero. Las tesinas de Informática y Sistemas 2023 y las optativas por
orientación de ATIC aparecen en el listado del año, pero no se marcan como
habilitadas porque los PDF no permiten determinar sus requisitos completos.
En Ciencia de Datos, la PPS pide 13 asignaturas aprobadas. El PDF repite
`I101`; en el bot, Base de Datos se registra como `I101-BD`. La optativa
`O407` se lista, pero sus correlativas dependen de la asignatura elegida.

- `/correlativas progreso` muestra dos avances: contando solo materias aprobadas
  y contando aprobadas más cursadas. No cuenta el ingreso; las
  optativas por grupo cuentan solo hasta el cupo exigido. No es un cálculo
  oficial de créditos ni una verificación de condiciones de graduación.
- `/correlativas materias`, `/correlativas siguientes` y `/correlativas mejorcaso` aceptan el filtro
  `semestre`: **1er Semestre**, **2do Semestre** o **Ambos** (predeterminado).
  Se usa el semestre dentro del año (por ejemplo, el tercero de la carrera
  es el primero de segundo año). **Ambos** también incluye el ingreso y
  actividades sin semestre indicado, en una sección separada.

Los listados largos de Correlativas se muestran en un único mensaje privado
con botones **Anterior** y **Siguiente**. El bot solo envía la primera página
al ejecutar el comando; al navegar, edita ese mismo mensaje.
