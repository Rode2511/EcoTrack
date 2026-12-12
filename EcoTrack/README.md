# EcoTrack 3.1 para PC

Aplicación académica de monitoreo de personas en senderos del Parque Natural Metropolitano de Panamá. Esta versión conserva los roles y añade zonas delimitadas, puntos de interés y detección de ingresos restringidos. El servidor comparte la simulación entre computadoras y teléfonos conectados a la misma instancia.

## Inicio rápido

Requiere **Python 3.11 o posterior**. Extrae todo el ZIP antes de iniciar. No ejecutes el archivo dentro del visor de ZIP.

- Windows: abre `INICIAR_ECOTRACK.bat`.
- Linux / Pop!_OS: en la carpeta extraída ejecuta `bash iniciar_ecotrack.sh`. Si falta el módulo de entornos virtuales: `sudo apt install python3-venv`.
- Alternativa: `python iniciar.py` (en Linux, `python3 iniciar.py`).

El iniciador crea `.venv`, instala `requirements.txt` y abre **http://127.0.0.1:5000**. La primera instalación necesita Internet. Los siguientes inicios de la demostración funcionan sin Internet mientras las dependencias sigan instaladas. Deja la consola abierta; `Ctrl+C` detiene el servidor. **No abras `dist/index.html` directamente**: el control de roles requiere Flask.

## Zonas y lugares señalizados

La sección **Zonas y accesos** muestra cuatro áreas: conservación, investigación del dosel, vivero e invernadero, y recepción. Las tres primeras generan alertas de acceso restringido; recepción es de uso público en la demo. La leyenda distingue las áreas mediante color, trama y texto, y las capas se pueden ocultar.

Hay siete referencias: Centro de Visitantes, Búnker El Castillo, grúa del dosel, miradores Cerro Cedro, Los Trinos y Los Caobos, y Lagunita Jicotea. Cada marca abre una ficha con su descripción, condiciones de acceso y referencia del parque. El visitante puede consultar este catálogo sin ver las ubicaciones de otras personas.

**Los polígonos y las posiciones son ilustrativos.** La restricción de acceso al vivero se basa en el procedimiento publicado por el parque; los perímetros de conservación e investigación son reglas del escenario académico. Las marcas no confirman aperturas ni cierres vigentes. El Castillo se presenta como sitio histórico.

Solo el administrador puede ejecutar **Simulaciones → Ingreso a zona restringida**. Elige una de las tres zonas y crea un visitante o selecciona uno ya registrado. A 1× se observa la aproximación: la alerta se genera al cruzar el polígono, no al abrir el escenario. El guardia toma el caso y lo resuelve; el visitante vuelve a su sendero. Si corresponde al registro anónimo del teléfono, allí aparece el aviso propio.

`dist/park.json` es el catálogo compartido por Python y JavaScript. `backend/park.py` comprueba posiciones y cruces de segmentos; así también detecta un cruce al usar 20×. `dist/zones.js` dibuja los polígonos, leyendas y fichas. No utiliza GPS ni PostGIS para esta demostración.

## Actualizar una instalación anterior en Windows

Detén la aplicación anterior con Ctrl+C y extrae este ZIP completo en **una carpeta nueva**. Inicia el archivo `INICIAR_ECOTRACK.bat` de esa carpeta. Para una demostración limpia, conserva los datos anteriores en su carpeta original.

Si deseas recuperar el escenario y las cuentas, con ambos servidores detenidos copia la carpeta `data` anterior dentro de la nueva instalación, antes de iniciarla. Conserva también la carpeta original como respaldo. El formato de sesiones anteriores sigue siendo compatible. No copies `.venv`: el iniciador crea el entorno de la nueva carpeta.

En PowerShell, dentro de la carpeta nueva, el inicio para teléfono es `.\INICIAR_ECOTRACK.bat --lan`. Ejecuta `ipconfig` y usa la **Dirección IPv4 del adaptador Wi-Fi conectado**; no la de WSL, Bluetooth ni adaptadores virtuales. En el teléfono abre `http://IP_DE_LA_PC:5000` desde la misma red. Un APK no es necesario.

## Roles y cuentas de ejemplo

| Rol | Usuario | Contraseña de demostración | Funciones |
|---|---|---|---|
| Administrador | `admin` | `EcoAdmin2026!` | Todas las vistas, simulaciones, configuración, importación y gestión de alertas |
| Guardia de seguridad | `seguridad` | `EcoGuardia2026!` | Dashboard, mapa, visitantes, reportes; toma casos disponibles y resuelve los asignados a G-01 |
| Visitante | Sin cuenta | No requiere | Registra un recorrido ficticio sin datos personales y consulta solo su propio estado |

G-02 y G-03 son integrantes ficticios del equipo de asignación; no tienen cuentas de acceso. La cuenta `seguridad` representa a G-01. Los permisos se comprueban en el servidor: no dependen únicamente de ocultar botones.

## Qué incluye

Siete rutas ilustrativas, búsqueda y filtros, mapa SVG con posiciones simuladas, cuatro indicadores principales, gráfica de evolución, distribución por sendero, alertas, bitácora, exportaciones CSV/HTML/JSON y diseño adaptable. Escenarios: recorrido normal, salida del sendero, auxilio, pérdida de señal y alta afluencia. El administrador puede iniciar, pausar, usar 1×/5×/20×, reiniciar y restaurar una sesión exportada.

Los datos iniciales contienen 38 visitantes y dos alertas ficticias. El visitante puede activar un registro anónimo, pero no controlar el reloj ni crear incidentes. La app no solicita datos personales ni GPS al visitante.

## Demostrar roles simultáneamente

Usa navegadores o perfiles diferentes: por ejemplo Chrome para administrador, Edge para seguridad y Firefox o una ventana privada para visitante. Dos pestañas del mismo perfil comparten las cookies y, por tanto, el rol. Las tres vistas consultan el mismo servidor y se actualizan aproximadamente cada 1,5 segundos cuando están visibles.

1. Administrador: crea una solicitud de auxilio en Simulaciones y pausa el reloj.
2. Seguridad: entra a Centro de alertas, pulsa Tomar caso y luego Resolver mi caso.
3. Administrador: comprueba que la alerta aparece resuelta y descarga un reporte.
4. Visitante: activa un monitoreo de prueba. El administrador lo verá en Visitantes como Usuario de demostración.
5. Administrador: reproduce a 20×. El visitante observa cómo avanza su recorrido.

## Usar el teléfono en la misma red

Inicia con `INICIAR_ECOTRACK.bat --lan` o `bash iniciar_ecotrack.sh --lan`. Consulta la IPv4 de tu PC con `ipconfig` en Windows o `hostname -I` en Linux. En el teléfono abre `http://IP_DE_LA_PC:5000`. Usa la misma Wi-Fi; si Windows solicita acceso, permite Python en la red privada. Este modo usa HTTP para una demostración local y no debe publicarse directamente en Internet con las cuentas de ejemplo.

Para otro puerto: `python iniciar.py --port 5001`. También admite `--no-browser`.

## Instalación manual

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Linux / Pop!_OS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

## Tecnologías y archivos

| Archivo | Responsabilidad |
|---|---|
| `dist/index.html` | Contenedor HTML de la interfaz |
| `dist/styles.css` | Diseño, componentes, menú y adaptación a pantallas |
| `dist/app.js` | Vistas, eventos, solicitudes HTTP y reportes |
| `dist/engine.js` | Catálogo y funciones JavaScript de representación y métricas; conserva el motor anterior como referencia |
| `app_postgis.py` | Crea Flask, sirve la interfaz y conserva la API geográfica opcional |
| `backend/access.py` | Cuentas, hash de contraseñas, sesiones, CSRF y permisos |
| `backend/simulation.py` | Estado compartido y motor autoritativo de la simulación |
| `backend/demo_catalog.json` | Senderos, escenarios y estado inicial |
| `dist/park.json` | Zonas, polígonos y puntos de interés compartidos |
| `dist/zones.js` | Capas SVG, leyenda y catálogo público |
| `backend/park.py` | Detección geométrica de entradas a perímetros |
| `iniciar.py` | Prepara el entorno e instala dependencias al primer inicio |
| `run.py` | Inicia Waitress y abre el navegador |
| `backend/geofencing.py` | Evaluación geográfica opcional con PostGIS |
| `backend/original_postgis.py` | Referencia histórica de la API original; no se ejecuta |
| `tests/` | Pruebas de permisos, simulación y API |

La demostración usa HTML, CSS, JavaScript, SVG, Python, Flask, Werkzeug, SQLite y Waitress. No requiere React, Node.js ni una base de datos externa. El navegador representa los datos; **los cambios reales de la sesión los aplica Python**. La API intercambia JSON mediante `fetch`.

## Persistencia y autenticación

Al primer inicio se generan `data/locations.sqlite3` (tablas `accounts`, `demo_state` y `locations`) y `data/session.key` (clave aleatoria para firmar cookies). No se incluyen cuentas ya iniciadas ni datos de prueba del desarrollo en el ZIP.

Las contraseñas se guardan como hashes scrypt de Werkzeug. Las cuentas son de demostración y sus contraseñas aparecen deliberadamente en esta guía. La cookie está firmada, es HttpOnly y SameSite=Lax; la sesión tiene una vigencia de ocho horas, renovada mientras permanece activa. Cada operación de escritura de la demo requiere un token CSRF. Los intentos fallidos se limitan a cinco por usuario y dirección durante un minuto; el contador se mantiene en memoria.

El simulador mantiene una copia en memoria protegida por un bloqueo y la persiste en SQLite al cambiar controles y periódicamente durante la marcha. Al reiniciar el proceso queda en pausa. Solo se debe ejecutar **una instancia de servidor por base de datos**. El JSON exportado conserva el escenario, pero no las cuentas ni las contraseñas. Importar o reiniciar invalida la asociación del visitante anónimo con su recorrido anterior.

Para usar contraseñas propias al crear una instalación nueva, establece `ECOTRACK_ADMIN_PASSWORD` y `ECOTRACK_GUARD_PASSWORD` en el entorno antes del primer inicio. No cambian las cuentas ya existentes. `.env.example` es una referencia; el programa no carga archivos `.env` automáticamente. No existe una pantalla de administración de cuentas en esta versión.

## API principal

| Método y ruta | Acceso |
|---|---|
| GET `/api/auth/session` | Cualquiera; identifica el rol y entrega el token CSRF |
| POST `/api/auth/login` | Usuario y contraseña válidos más CSRF |
| POST `/api/auth/logout` | Sesión actual más CSRF |
| GET `/api/demo/state` | Administrador y seguridad |
| POST `/api/demo/action` | Administrador; seguridad solo `assign` y `resolve` bajo sus restricciones |
| GET `/api/visitor/status` | Solo el registro anónimo asociado a la cookie actual |
| POST `/api/visitor/join` | Alta de recorrido anónimo con CSRF; no crea incidentes |

## GPS y PostGIS opcionales

La demostración no usa GPS. Se conserva el módulo geográfico del proyecto para estudiar una integración futura. Instala `requirements-postgis.txt`, configura `DATABASE_URL` y `ECOTRACK_API_KEY` y carga cartografía verificada antes de intentar monitoreo real. La clave de esa API es independiente de las cuentas de la demo. La pantalla GPS está disponible solo en la navegación del administrador; los endpoints geográficos conservan autorización Bearer para clientes de integración.

Tablas originales requeridas: `senderos` (`nombre`, `tipo`, `geom`), `limites_pnm`, `parcela_1ha_pnm`, `pluma_grua_pnm` y `lineas_tension` (cada una con `geom`). Distancias calculadas en UTM 17N; geometrías con SRID válido. Sin capas completas o precisión suficiente no se confirma una posición como segura. El acceso a PostGIS es de lectura. Para geolocalización desde teléfonos fuera de localhost se requiere HTTPS. Las alertas y reportes de la demo no están conectados a GPS ni a servicios de emergencia.

## Pruebas

Para las pruebas nuevas de roles y simulación:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_roles.py tests/test_zones.py -q
```

Para añadir las pruebas del módulo geográfico: instala también `requirements-postgis.txt` y ejecuta `python -m pytest -q`. El código JavaScript heredado se verifica opcionalmente con `node --test tests/engine.test.cjs`; Node.js solo se usa para esa prueba, no para ejecutar EcoTrack.

## Alcance del proyecto

Los nombres de los siete senderos corresponden a la información publicada en https://parquemetropolitano.org/atractivos/. Trazados, visitantes, baterías, aforos y coordenadas del plano son ilustrativos. No son estadísticas oficiales ni cartografía para navegación. Esta versión permite demostrar roles, monitoreo e incidentes en clase. No implementa notificaciones reales, seguimiento móvil en segundo plano, registro de personas reales ni operación de rescate.

Para comprender el código y preparar la exposición, lee `Guia_EcoTrack_Roles.docx`.
