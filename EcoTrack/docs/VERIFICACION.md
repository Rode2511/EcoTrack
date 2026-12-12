# Verificación de EcoTrack 3.1

Fecha: 28 de noviembre de 2026. Entorno de pruebas: Linux, Python 3.12 y navegador Chromium.

## Pruebas automatizadas

- 52 pruebas Python aprobadas: 19 de roles y simulación, 17 de API geográfica y 16 de zonas.
- 13 pruebas del catálogo, utilidades y motor JavaScript heredado aprobadas.
- Sintaxis de JavaScript validada con `node --check`.

Las pruebas de zonas cubren los tres perímetros a 1× y 20×, pausa, entrada exacta, ausencia de alertas duplicadas, permiso exclusivo del administrador, atención de G-01, aviso privado del visitante, importación validada, persistencia y recuperación. Comprueban que los senderos normales y recepción no generen falsas alertas. La API geográfica se prueba con geometrías sintéticas.

## Revisión del navegador

Se revisaron la sección Zonas y accesos, los polígonos y leyenda, las fichas, la aproximación al vivero y la alerta generada, la pausa del administrador y la toma y resolución por seguridad. Se comprobó el registro anónimo y la ficha de un sitio histórico en un marco móvil de 390 píxeles. Los controles del simulador no aparecen para seguridad ni visitante.

Las pantallas del personal se prepararon mediante fixtures locales; las contraseñas y permisos se probaron con el cliente HTTP de Flask. Los fixtures, la base de prueba y sus sesiones se excluyen del ZIP. Las advertencias propias del visitante se verificaron mediante API.

## Alcance

La ejecución y pruebas se realizaron en Linux. El archivo .bat está preparado para Windows, pero no se ejecutó en una máquina Windows. No se probó un teléfono físico, GPS físico ni cartografía real de PostGIS. El diseño móvil se revisó en navegador. Esta entrega actualiza la aplicación local con servidor.
