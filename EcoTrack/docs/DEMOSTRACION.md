# Presentación con zonas y los tres roles

## Preparación en Windows

Abre `INICIAR_ECOTRACK.bat`. Para usar el teléfono inicia desde PowerShell con `.\INICIAR_ECOTRACK.bat --lan` y abre `http://IP_DE_LA_PC:5000` desde la misma Wi-Fi. Usa la IPv4 del adaptador conectado que aparece en `ipconfig`. Mantén la consola abierta.

Usa navegadores o perfiles diferentes: administrador, seguridad y visitante. Las pestañas del mismo perfil comparten cookies. Antes de empezar puedes reiniciar la demo como administrador para partir de 38 visitantes y dos alertas.

## Secuencia para la exposición

1. **Visitante:** continúa sin cuenta, elige un sendero y activa el monitoreo de prueba. Anota su ID, por ejemplo V-039. No introduce datos personales.
2. **Administrador:** entra con `admin` / `EcoAdmin2026!`. Abre **Zonas y accesos**, muestra los cuatro polígonos y explica la leyenda. Abre la ficha del vivero y la del Búnker El Castillo.
3. **Administrador:** en **Simulaciones → Ingreso a zona restringida**, selecciona Vivero e invernadero y el ID del visitante del primer paso. Inicia a 1×. También puedes crear un visitante nuevo si solo quieres mostrarlo en el panel.
4. Observa el marcador aproximarse. **La alerta aparece cuando cruza el límite.** Entonces aparece en el centro de alertas y, si es el visitante registrado en el teléfono, en su propia pantalla. Puedes pausar para explicarlo.
5. **Seguridad:** entra con `seguridad` / `EcoGuardia2026!`. No tiene controles del simulador. Localiza la alerta, pulsa **Tomar caso** y después **Resolver mi caso**.
6. Comprueba que el caso está en Resueltas y que el marcador vuelve al sendero. El catálogo de zonas sigue disponible para el visitante.
7. **Administrador o seguridad:** descarga el resumen HTML o CSV de alertas. El reporte identifica la zona del incidente.

## Explicación técnica breve

“El mapa SVG contiene polígonos de demostración. Python obtiene la posición del visitante y comprueba si su desplazamiento entra en alguno de los polígonos restringidos. Al detectar el cruce crea una alerta con la zona y el visitante. Flask verifica los permisos de cada rol y guarda el estado en SQLite. Los navegadores consultan el mismo servidor, por eso todos ven el resultado.”

La comprobación del segmento evita perder el cruce cuando se acelera a 20×. Cada visitante mantiene una sola incidencia activa. Resolver un acceso restringido representa su regreso al sendero.

## Qué representan las marcas

Los lugares se apoyan en información publicada por el parque. El vivero tiene una referencia oficial de acceso autorizado. La forma de todos los polígonos y las restricciones de conservación e investigación son ilustrativas. El Castillo se presenta como sitio histórico. Antes de una visita real deben consultarse al parque sus accesos y cierres vigentes.

## Otros escenarios

Siguen disponibles recorrido normal, salida del sendero, solicitud de auxilio, pérdida de señal y alta afluencia. Usa recorrido normal y 20× para explicar el avance, y vuelve a 1× para demostrar con claridad el cruce de una zona.
