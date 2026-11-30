# Consistencia Lógica · PRUEBAS · V1.0.0

Generado el 30/11/2026. Complemento QGIS 3.28 o superior, independiente del Validador de Consistencia Lógica estable y del plugin de renumeración. Utiliza el mismo motor de validación y sus opciones de fuentes, GDB, R1/R2, alcance territorial, cancelación y exportación.

## Instalación y acceso

Instale `consistencia_logica_pruebas_v1.0.0.zip` desde Complementos → Administrar e instalar complementos → Instalar a partir de ZIP. Abra **Consistencia Lógica · PRUEBAS**, con icono de matraz violeta/naranja y nombre propio en el menú Base de datos.

Al abrir pide la clave de pruebas proporcionada por la entidad. Una clave incorrecta o cancelar impide abrir la herramienta. La ejecución también verifica que la sesión esté autorizada. Cerrar la ventana termina esa autorización. El ZIP conserva una verificación PBKDF2 de la clave, no su texto; no se guarda la clave introducida.

La clave de acceso a la herramienta es independiente de la autenticación PostgreSQL. Para el repositorio se reutiliza la configuración del validador instalado únicamente cuando coincide servidor, base y usuario; si no está disponible se pide la contraseña de PostgreSQL para esa sesión. El paquete no contiene una contraseña del servidor.

## Selección de cualquier versión

1. Seleccione Modelo Interno o CICA y el ambiente de consistencia lógica o prevalidaciones SNC.
2. Pulse **Elegir cualquier versión SQL…**. También en SNC se elige explícitamente: no se impone una única versión publicada.
3. El catálogo muestra origen, código de versión, descripción, marca/estado, fecha y conteos activos/inactivos. Incluye publicadas, no marcadas, marcas mixtas, borradores y archivadas. La búsqueda filtra todos esos campos.
4. Se descubren tablas `public.reglas_*` compatibles por sus columnas y modelo/ambiente, incluyendo nuevas nomenclaturas, y los repositorios estructurados de producción y prueba del modelo (`sql_cica`, `sql_cica_prueba`, `sql_modelo_interno`, `sql_modelo_interno_prueba`) cuando son accesibles. Una versión con el mismo código en dos orígenes conserva identidades separadas.
5. **Incluir controles no activos en esta prueba** está marcado inicialmente. Si se desmarca, se cargan solo las reglas activas de la versión elegida. Cambiarlo invalida la versión cargada y requiere seleccionarla de nuevo.
6. Configure fuente, referencias y componentes como en el validador. Las reglas con SQL vacío o los componentes no seleccionados no se ejecutan. Las reglas que requieran GDB conservan su requisito.
7. Ejecute y revise los resultados. La herramienta no publica/despublica versiones ni modifica sus marcas de activación en el servidor. Las sentencias se cargan sin alterarlas; el motor mantiene la resolución de parámetros y alcance del validador.

## Identificación visual y reportes

La interfaz usa violeta y naranja y un aviso permanente **HERRAMIENTA DE PRUEBAS**. Los botones deshabilitados se distinguen en gris. El validador estable conserva su nombre, colores y comportamiento.

Los archivos se prefijan **PRUEBAS_**. Sus índices y metadatos indican Herramienta de pruebas, origen SQL, versión, marca/estado e inclusión de reglas no activas. Así se conserva el contexto de lo efectivamente ejecutado.

## Verificación

Pruebas del nuevo complemento: `python -m unittest discover -s tests_consistencia_pruebas` con QGIS y `QT_QPA_PLATFORM=offscreen`.

Se verifican el acceso, versiones no publicadas e inactivas, selección explícita SNC, consultas de repositorio en solo lectura, ejecución del SQL cargado, separación del plugin estable y reportes marcados como PRUEBAS. La conexión al servidor institucional debe validarse desde la red de la entidad.
