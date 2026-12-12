# EcoTrack

**Monitoreo simulado de visitantes en los senderos del Parque Natural Metropolitano de Panamá**

Proyecto semestral de Ingeniería Ambiental · Universidad Tecnológica de Panamá · Versión 3.1

EcoTrack permite ensayar cómo responder ante un desvío de un visitante. En una misma sesión, una persona puede ver su recorrido desde el teléfono, el administrador puede simular el ingreso a una zona restringida y un guardia puede atender la alerta desde otra computadora.

> **Alcance académico.** Los recorridos, los límites, los aforos y las posiciones son ilustrativos. La demostración funciona sin GPS y sin conexión a servicios de emergencia. El plano no sirve para navegar por el parque ni para consultar restricciones oficiales.

[Instalación](#instalación-en-windows) · [Roles](#roles-y-cuentas-de-demostración) · [Demostración](#demostración-de-un-cruce) · [Acceso móvil](#acceso-desde-el-teléfono) · [Pruebas](#pruebas)

## Propósito ambiental

Una ruta informal puede comenzar con un desvío breve. Si varias personas repiten el recorrido, el tránsito puede dañar la vegetación y compactar el suelo. EcoTrack permite estudiar dónde se producen los cruces y ensayar cómo orientar al visitante de regreso al sendero.

El registro de incidentes permite plantear preguntas de manejo. Por ejemplo, si los avisos se concentran en una bifurcación, ¿convendría revisar la señalización? Para evaluar el efecto de esa medida habría que comparar observaciones de campo antes y después de instalar los rótulos.

## Funciones principales

- **Mapa interactivo.** Muestra siete recorridos, siete puntos de interés y cuatro zonas con sus condiciones de acceso.
- **Panel de monitoreo.** Presenta indicadores, evolución de la afluencia, distribución por sendero y filtros de búsqueda.
- **Simulaciones.** Permite ensayar un recorrido normal, una salida del sendero, una solicitud de auxilio, una pérdida de señal, una alta afluencia o un ingreso restringido.
- **Centro de alertas.** Registra el incidente, su asignación y su resolución.
- **Reportes y sesiones.** Permite consultar la bitácora, exportar reportes en CSV o HTML y guardar el escenario en JSON para recuperarlo después.

## Instalación en Windows

Se necesita [Python 3.11 o posterior](https://www.python.org/downloads/windows/) y conexión a internet para instalar las dependencias por primera vez.

1. En GitHub, selecciona **Code → Download ZIP** y extrae el archivo completo.
2. Abre la carpeta que contiene `iniciar.py` y `requirements.txt`.
3. Haz doble clic en **`INICIAR_ECOTRACK.bat`**.
4. Espera mientras el iniciador crea el entorno virtual e instala las dependencias. Si el navegador no se abre, entra en [http://127.0.0.1:5000](http://127.0.0.1:5000).

También puedes iniciar la aplicación desde PowerShell en esa carpeta.

```powershell
.\INICIAR_ECOTRACK.bat
```

Mantén la consola abierta durante la demostración. Para detener el servidor, presiona **Ctrl + C**. La interfaz necesita el servidor Python para gestionar las sesiones y compartir los cambios entre dispositivos.

## Roles y cuentas de demostración

| Rol | Usuario | Contraseña de prueba | Acciones disponibles |
|---|---|---|---|
| Administrador | `admin` | `EcoAdmin2026!` | Iniciar escenarios, cambiar la velocidad, pausar, reiniciar y gestionar alertas. |
| Guardia de seguridad | `seguridad` | `EcoGuardia2026!` | Consultar el panel, tomar casos disponibles y resolver los que tiene asignados como G-01. |
| Visitante | Sin cuenta | Sin contraseña | Elegir un sendero, iniciar un recorrido anónimo y consultar su propio estado. |

Estas cuentas son públicas y están destinadas únicamente a una demostración local con datos ficticios. Solo el administrador puede ejecutar simulaciones.

## Demostración de un cruce

Abre el panel de administración en un navegador, la vista de seguridad en otro y el recorrido del visitante en el teléfono. Las pestañas de un mismo perfil comparten la sesión.

1. **Visitante.** Elige un sendero y activa el monitoreo de prueba.
2. **Administrador.** Abre **Simulaciones → Ingreso a zona restringida**. Selecciona al visitante registrado, elige la zona de conservación e inicia el escenario a velocidad **1×**.
3. **Equipo.** Observa la aproximación en el mapa. El aviso aparece al cruzar el límite. El visitante puede consultar su propia advertencia.
4. **Guardia.** Abre **Centro de alertas**, localiza el aviso de la zona de conservación y selecciona **Tomar caso**. Después, pulsa **Resolver mi caso**.
5. **Administrador.** Comprueba que el visitante regresó al sendero y revisa el cierre en la bitácora.

**Resultado esperado.** El cruce genera una sola alerta de acceso restringido para ese visitante. Al resolverla, su estado cambia a seguro. Para comparar el comportamiento, repite el ejercicio a **20×**.

### Zonas representadas

| Área | Acceso en la simulación | Finalidad del ejercicio |
|---|---|---|
| Zona de conservación | Restringido | Ensayar la atención de un ingreso a un sector de vegetación sensible. |
| Área de investigación del dosel | Restringido | Evitar que el tránsito interfiera con una actividad científica simulada. |
| Vivero e invernadero | Restringido | Representar la protección de plántulas y áreas de trabajo. |
| Recepción de visitantes | Público | Comprobar que un ingreso permitido no activa la alerta de restricción. |

## Acceso desde el teléfono

La interfaz se adapta al navegador del teléfono. Para compartir la simulación, conecta la computadora y el teléfono a la misma red wifi privada. Detén el servidor anterior con **Ctrl + C** y ejecuta el siguiente comando en PowerShell.

```powershell
.\INICIAR_ECOTRACK.bat --lan
```

En una segunda terminal, ejecuta `ipconfig`. Busca la **Dirección IPv4** del adaptador wifi conectado. Si fuera `192.168.1.25`, abrirías `http://192.168.1.25:5000` en el teléfono. Sustituye esa IP de ejemplo por la de tu equipo.

La computadora debe permanecer encendida y el servidor debe seguir activo. Si Windows solicita permisos de red, limita el acceso a la red privada de la demostración. Evita exponer el servidor de prueba a internet.

## Cómo funciona el sistema

El navegador dibuja el mapa con SVG y actualiza las vistas mediante JavaScript. Las pantallas activas consultan el servidor aproximadamente cada 1,5 segundos. Flask recibe las solicitudes, Python comprueba los permisos y actualiza la simulación, y SQLite conserva el estado local. Waitress sirve la aplicación web.

Para detectar un cruce, el programa examina el tramo entre la posición anterior y la actual. Así puede identificar el paso por una zona estrecha aunque el visitante virtual avance de un extremo al otro entre dos actualizaciones.

| Archivo | Responsabilidad |
|---|---|
| [iniciar.py](iniciar.py) | Prepara el entorno virtual y las dependencias. |
| [run.py](run.py) | Inicia el servidor web. |
| [backend/access.py](backend/access.py) | Gestiona las cuentas, las sesiones y los permisos. |
| [backend/simulation.py](backend/simulation.py) | Controla los recorridos, el reloj, las alertas y el estado compartido. |
| [backend/park.py](backend/park.py) | Calcula posiciones y detecta cruces de perímetros. |
| [dist/park.json](dist/park.json) | Define las zonas y los puntos de referencia del plano. |
| [dist/zones.js](dist/zones.js) | Dibuja las zonas y muestra sus fichas informativas. |
| [dist/styles.css](dist/styles.css) | Adapta la interfaz a distintos tamaños de pantalla. |

La demostración usa SQLite y funciona sin PostGIS. El módulo geográfico opcional se mantiene separado de los recorridos simulados.

## Pruebas

Después del primer inicio, detén el servidor y ejecuta los siguientes comandos desde la raíz del proyecto en PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests/test_roles.py tests/test_zones.py -q
```

Las pruebas cubren permisos, cruces a velocidades de 1× y 20×, avisos duplicados y retorno al sendero. Consulta el [registro de verificación](docs/VERIFICACION.md) y la [guía de demostración](docs/DEMOSTRACION.md) para revisar los escenarios.

## Solución de problemas

| Situación | Qué revisar |
|---|---|
| Windows no encuentra Python | Ejecuta `py -3 --version` y comprueba que sea la versión 3.11 o posterior. |
| El puerto 5000 está ocupado | Ejecuta `py -3 iniciar.py --port 5001` y abre el puerto 5001 en el navegador. |
| El teléfono no conecta | Revisa que el servidor se haya iniciado con `--lan`, que ambos equipos compartan la red y que uses la IP de la PC. |
| Cambiar de rol afecta otra pestaña | Usa navegadores o perfiles independientes para cada rol. |

## Archivos locales y privacidad

El primer inicio crea el entorno `.venv/` y los datos locales en `data/`. Mantén fuera de Git esas carpetas, los archivos `.env`, las bases de datos y las claves de sesión. Conserva `dist/` en el repositorio porque contiene la interfaz. Para una instalación nueva, deja que EcoTrack genere su propia clave de sesión.

## Referencias del parque

- [Parque Natural Metropolitano · Atractivos y senderos](https://parquemetropolitano.org/atractivos/)
- [Parque Natural Metropolitano · Regulaciones para visitantes](https://parquemetropolitano.org/regulaciones/)
- [Ministerio de Ambiente · Plan de Uso Público del Parque Natural Metropolitano](https://miambiente.gob.pa/ministerio-de-ambiente-oficializa-el-plan-de-uso-publico-del-parque-natural-metropolitano/)
