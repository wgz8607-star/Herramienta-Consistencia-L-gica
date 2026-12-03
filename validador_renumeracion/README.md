# Renumeración predial · v1.1.0

Plugin QGIS 3.28 o superior para identificar provisionales, consultar máximos R1, generar una propuesta y compararla con un archivo de renumeración. Todas las consultas de base se realizan en modo de solo lectura. No aplica actualizaciones de NPN.

## Instalación

Complementos → Administrar e instalar complementos → Instalar a partir de ZIP → `renumeracion_predial_v1.1.0.zip`.

Abra **Renumeración predial** desde el menú de base de datos o el icono. La ventana abre maximizada y permite minimizar y restaurar.

## 1. Fuente y referencia

- **CICA:** consulta fija `sentencias.snc_cica_copy.cica_predio` usando el acceso configurado en el Validador de Consistencia Lógica instalado. No se incluye una copia de su contraseña en el ZIP. Requiere USAGE del esquema y SELECT de la tabla para el usuario efectivo de esa conexión.
- **Modelo Interno de Levantamiento 1.0:** conexión guardada QGIS o directa PostgreSQL y esquema con `ilc_predio`. Reconoce `numero_predial` o `numero_predial_nacional` y nombres de tabla en mayúsculas. La contraseña directa solo se utiliza durante la sesión.
- En CICA pulse **Consultar departamentos y municipios CICA**. Se listan municipios con predios `etapa = VALIDADO` y `estado_control = DESCARGADO_AL_SNC`; la identificación usa las mismas condiciones.
- Después de consultar aparece **Copia base CICA · Fecha y hora del corte**, desde `inicio` del último registro por `id` en `public.copia_cica_progreso`, como en el validador. Si falta permiso para esa tabla se indica fecha no disponible y se permite leer predios.
- **Leer R1 del municipio** consulta automáticamente la última tabla `r1_DIVIPOLA_AAAAMMDD` de `sentencias.r1_r2`. Muestra vigencia y marca Leído. Requiere permiso de lectura de esas referencias.
- **Consultar máximos del R1**, al lado de la referencia, muestra únicamente el municipio seleccionado, sin Todos los municipios. Vistas Por zona–sector (6–9) y Por manzana/vereda (1–17), sin la pestaña redundante Por prefijo 13. El prefijo 13 sigue usándose internamente.
- Los NPN R1 se cuentan sin duplicados. Los valores numéricos Excel o NPN incompletos se informan, sin reconstruir ceros o dígitos.

## 2. Alcance y diagnóstico

Pulse **Identificar predios a renumerar**. CICA confirma por separado si 7xxx y 8xxx son provisionales en posiciones 14 o 18; 9xxx siempre lo es. Modelo Interno identifica cualquier letra en esas posiciones.

- Arriba: manzanas/veredas nuevas (provisional en posición 14), agrupadas por prefijo 1–9, con detalle desplegable 1–17.
- Abajo: todos los predios identificados, en el mismo resumen desplegable 1–9 → 1–17.
- Urbano y CP se denominan **Manzana**; Rural, **Vereda**.
- El filtro de alcance aparece en este paso, después de identificar la fuente. Muestra solamente los códigos 6–7 con provisionales: Rural 00, Urbano 01 y cada CP 02–99. Se pueden combinar. Cambiarlo actualiza el diagnóstico y limita la propuesta y los resúmenes exportados.
- Se distinguen predios, terrenos distintos (1–21) y manzanas/veredas nuevas: un PH puede contener muchos predios y consumir un solo consecutivo de terreno.

**Ver estadísticas CICA** abre el informe de todas las etapas del municipio: totales, activos/cancelados, reconocimiento y control separados por estado, faltantes para el 100 %, activos sin áreas y resultado final cargados SNC. Incluye filtros independientes de zonas y detalle de NPN paginado. No modifica el alcance de la propuesta.

## 3. Propuesta y comparación

Se habilita **Generar propuesta y comparar archivo** cuando hay R1 del mismo municipio y provisionales seleccionados. Abre una ventana independiente con propuesta, comparación y filas no utilizadas.

### Reglas de generación

1. Se ordenan los provisionales de menor a mayor. Sus saltos no se trasladan al definitivo.
2. Cada manzana/vereda provisional completa (1–17) recibe un consecutivo desde el máximo R1 + 1 del mismo prefijo territorial 1–13. Todos sus predios comparten el nuevo bloque 14–17.
3. Dentro de una manzana/vereda existente, los terrenos se asignan desde su máximo R1 de posiciones 18–21 + 1.
4. En manzanas/veredas nuevas, solo los grupos de terreno provisionales se enumeran desde 0001. Los terrenos numéricos no provisionales conservan 18–21 y no consumen consecutivo; solo se renumera su manzana/vereda.
5. Un grupo de terreno (1–21) recibe un solo consecutivo. La condición 2 puede compartirlo con un predio base de condición 0, 3, 4, 8 o 9. Se permite además un tercer predio de condición 5 únicamente si su estado en la fuente es CANCELADO. Los predios de PH (9) y condominio (8) con el mismo prefijo 1–22 comparten el terreno.
6. Se conservan la condición en posición 22 y todo el contenido 23–30.
7. Si falta referencia R1, se agota 9999, se repite un terreno con una combinación no definida, o hay colisión de definitivos, se marca **Pendiente** sin generar NPN para esos registros. No se inventan máximos.

### Archivo de comparación

Cargue Excel `.xlsx`, elija hoja y compare **A = nuevo definitivo; B = provisional**. Se admiten cabeceras o datos desde la primera fila. Los NPN deben estar almacenados como texto para conservar precisión y ceros iniciales.

Se distinguen Coincide, Diferencia, Falta en archivo, Pendiente de generar, provisionales o definitivos duplicados y filas inválidas. Las tablas y exportación de comparación solo incluyen los provisionales de la propuesta; los registros externos se omiten y se informa su cantidad. A = B se trata como Sin cambio fuera del alcance únicamente si no corresponde a un provisional identificado; si sí corresponde se compara con el esperado.

**Coincide significa que el archivo coincide con la propuesta calculada; no acredita que el cambio ya haya sido aplicado en la base.** Generado tampoco significa aprobado ni ejecutado. Los casos pendientes conservan su explicación.

Exporte la propuesta y comparación a Excel. La hoja Renumeracion mantiene A nuevo / B provisional; Bases R1 conserva máximos utilizados. El resumen incluye fuente, corte, R1, huella SHA256, zonas, fecha y conteos. No se modifica el archivo cargado ni la base.

## Verificación

`QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 /workspace/.venvs/calidad-qgis/bin/python -m unittest discover -s tests_maximos_r1`

Pruebas de agrupación, deduplicación, aislamiento territorial, máximos y faltantes, orden sin saltos, condición 2, PH/condominio, sufijos, agotamiento, comparación, lectura Excel y exportación. La conectividad institucional debe verificarse en QGIS desde la red de la entidad.

## Agrupación y filtros en propuesta y comparación

Ambas tablas muestran dos niveles: **prefijo 1–9 → código 10–13**, con los provisionales individuales desplegables debajo. Los encabezados territoriales se mantienen al filtrar. Cada subgrupo usa el prefijo completo 1–13 para mostrar **máximo manzana/vereda R1** e **inicio (máximo + 1)**. Si un grupo 1–9 contiene varios subgrupos con referencias distintas, se indica Ver subgrupos 10–13 para evitar presentar un único inicio incorrecto. El máximo e inicio de terreno se presentan por cada manzana/vereda en las filas individuales. Agotados y referencias ausentes se muestran explícitamente.

Pulse cualquier encabezado **▾** para filtrar esa columna por texto o uno de los valores sugeridos. Los filtros de varias columnas se combinan con la búsqueda y el filtro de resultado. **Limpiar filtros de columnas** restablece los encabezados. El selector **Desagregación de la vista** controla el árbol.

El Excel conserva la hoja A nuevo / B provisional, exporta las filas visibles según los filtros y añade **Grupos y maximos R1** con claves 1–9, 10–13, referencia completa e inicios de cada subgrupo. Conserva en Resumen los filtros empleados y la cantidad de filas externas omitidas.


## Terrenos 090x del R1 con condición 9

En Propuesta y comparación aparece **Tomar terrenos 090x (0900–0909), condición 9, como máximos R1**, desmarcado por defecto. Solo afecta a posiciones 18–21 y condición 9 en posición 22; no modifica máximos de manzana/vereda ni excluye terrenos de otras condiciones o códigos fuera de 0900–0909.

- Sin marcar: el inicio usa el mayor terreno elegible de la misma manzana/vereda, excluyendo esos registros PH.
- Marcado: el cálculo considera también esos terrenos del R1.
- Cambiar la opción regenera la propuesta y recalcula una comparación ya cargada. Los NPN originales del R1 y de la fuente permanecen intactos.
- Si no queda ningún terreno elegible, el caso queda Pendiente con motivo específico; no se supone máximo cero. Un definitivo ya existente en el R1 también queda Pendiente, sin saltar automáticamente números.
- La elección se registra en Resumen del Excel; Bases R1 refleja los máximos efectivos usados. Para recalcular sin volver a consultar el servidor se conserva en memoria la colección de NPN únicos del R1 leído.

La comparación genera resultados únicamente para provisionales de la propuesta seleccionada. Los no provisionales y otros registros externos del archivo no se incorporan como filas a la tabla ni a la exportación de comparación; se informa su cantidad omitida.


## Vista por sectores en Propuesta y Comparación

Ambas pestañas presentan un árbol como el diagnóstico, con **Prefijo territorial** y **Agrupación** como primeras columnas. El sector muestra el prefijo 1–9; debajo, la subdivisión 10–13 identificada con su prefijo completo 1–13; al desplegar, los provisionales muestran su manzana o vereda 1–17 y el NPN en su columna correspondiente. Los encabezados de grupo se resaltan visualmente.

El selector **Desagregación de la vista** permite alternar entre **Sectores · 1–9**, **Sector y subdivisión · 1–9 → 10–13** (inicial) y **Detalle de provisionales**. Se aplica a las dos pestañas, conserva filtros y no recalcula la numeración ni crea un reporte adicional. También se puede desplegar manualmente cada sector con su flecha.

El paquete configurado puede incluir una configuración local de sentencias, que prevalece sobre la del validador instalado y se aplica a CICA y R1 precargado. Esa configuración se entrega solo en el ZIP privado y no se versiona en el repositorio.


## Selección de esquemas del Modelo Interno

El botón **Consultar esquemas** aparece antes del selector. El desplegable agrupa **Departamento → Municipio (DIVIPOLA) → Esquema**, con conteos por municipio y selección exclusiva de los esquemas. Los nombres sin código reconocido aparecen en Sin ubicación identificada. Al seleccionar uno se consulta el municipio real desde los NPN de ILC_Predio y se muestra en **Municipio a validar**; si solo hay uno se selecciona automáticamente. Si contiene varios, se elige entre los encontrados. No se muestra el antiguo campo manual Municipio · DIVIPOLA. La lectura de provisionales y el R1 utilizan ese municipio real. La ubicación del esquema seleccionado se actualiza en el árbol según los datos consultados.

El ZIP público v1.0.0 se descarga desde GitHub y no contiene contraseñas. Configura sentencias con admin_ant. Reutiliza el acceso del validador solo si coincide con ese usuario y servidor; de lo contrario pide la contraseña una vez por sesión. La configuración local privada continúa teniendo prioridad si existe.

La versión V1 (1.0.3) muestra en la parte superior de sus ventanas **Renumeración predial · V1 · Generado el 25/11/2026**. La fecha identifica la generación del paquete y es independiente del corte CICA y de la vigencia R1.


## V1.0.1 · Estado del predio y tercer registro de condición 5

- **CICA:** el estado se lee directamente de `snc_cica_copy.cica_predio.estado`, conservando los filtros VALIDADO / DESCARGADO_AL_SNC.
- **Modelo Interno:** CANCELADO si existe alguna novedad asociada al predio cuyo `ilicode` contenga `cancelacion`, sin distinguir mayúsculas ni tilde; ACTIVO si no existe tal novedad. Se usan las relaciones `ilc_datosadicionaleslevantamientocatastral`, `ilc_estructuranovedadnumeropredial` y su dominio `ilc_estructuranovedadnumeropredial_tipo_novedad`, como en el validador, con `EXISTS` para no multiplicar predios. No se utiliza el campo estado del Modelo Interno como sustituto de esa regla.
- Si faltan las relaciones para comprobar el estado, se muestra SIN INFORMACIÓN y no se inventa ACTIVO. Estados contradictorios del mismo NPN se señalan como ESTADO INCONSISTENTE.
- El terreno compartido puede tener un predio base 0/3/4/8/9, su compañero de condición 2 y un tercero de condición 5 CANCELADO. Se admiten uno o varios adicionales de condición 5 por terreno, todos cancelados. La condición 5 activa, desconocida o no asociada a la pareja válida queda Pendiente. Todos los miembros de un grupo válido reciben el mismo terreno; se conserva la condición y el sufijo de cada predio.
- **Estado del predio** aparece en proyección/propuesta, comparación y exportaciones (incluida columna C de Renumeracion, manteniendo A nuevo / B provisional). Es el estado de la fuente consultada, no del Excel de comparación. Se conserva al recalcular la opción 090x.

## V1.0.2 · Condición 5 como segundo predio

Además del tercer registro junto al predio base y la condición 2, se admite un segundo registro de condición 5 CANCELADO junto a un predio base de condición distinta de 2 y 5 (0/1/3/4/6/7/8/9), sin exigir compañero de condición 2. Ambos reciben el mismo terreno definitivo. Si el único acompañante es condición 2, o la condición 5 está activa o sin estado comprobado, el grupo queda Pendiente. Las demás reglas de condición 2 se conservan; la V1.0.3 amplía el número de adicionales de condición 5 cancelados.


## V1.0.3 · Resalte de provisionales y múltiples condiciones 5

Las menciones y cantidades de provisionales se resaltan en negrita y ámbar en los textos de fuente, alcance, diagnóstico y propuesta. Las columnas de NPN provisionales y los conteos se destacan también en las tablas y en Excel, diferenciándolos de los definitivos sin cambiar datos ni estados de validación.

Se permiten uno o varios predios de condición 5 compartiendo un terreno con el predio base válido, con o sin compañero de condición 2 según las reglas anteriores. Todos los adicionales de condición 5 deben estar CANCELADOS. Reciben un único consecutivo compartido y conservan sus respectivas condiciones y sufijos. Una condición 5 activa o de estado no comprobado mantiene el grupo Pendiente. La ampliación no modifica las reglas de repetición de otras condiciones; PH y condominios conservan su tratamiento propio. Los NPN idénticos siguen contándose una sola vez y los estados contradictorios se señalan.

El botón **Ver lógica de renumeración**, disponible en la ventana principal y en Propuesta y comparación, abre una explicación de las reglas, posiciones del NPN, ejemplo de consecutivos sin saltos, repetición de terrenos, estados y casos pendientes. Desde la propuesta indica además la política 090x seleccionada. La condición 2 conserva un único compañero por terreno; la ampliación de varios adicionales corresponde a condición 5 cancelada.

## V1.0.4 · Excel con dimensiones internas incorrectas

La comparación y lectura R1 recorren las filas reales de las hojas, incluso si el exportador declara incorrectamente un rango A1. No se modifica el Excel de origen. Verificado con un archivo real de 5.003 registros y con una prueba de regresión para columnas fuera de ese rango declarado.

## V1.0.5 · Solo cambia la manzana/vereda si el terreno no es provisional

Cuando 14–17 es provisional pero 18–21 no lo es, la propuesta modifica únicamente la manzana/vereda, conservando el terreno, la condición y el sufijo. Esos terrenos no se incluyen en el contador de asignación de terrenos provisionales, ni se vuelven a validar como una nueva agrupación de terreno compartido. Los casos de estado contradictorio o colisión de NPN siguen pendientes. La observación muestra Solo manzana/vereda; terreno conservado y el inicio de terreno indica No aplica. Ejemplo: el terreno 0008 permanece 0008 y el provisional 9001 inicia en 0001. El diagnóstico distingue terrenos por renumerar y terrenos que se conservan.


## V1.1.0 · Flujo numerado, R1 temporal y máximos adicionales

1. **Consultar fuente y municipio.**
2. **Cargar R1:** opción 1 por defecto, archivo Excel/TXT temporal dentro del plugin, con selección de hoja y columna NPN. Se restringe al municipio seleccionado y se informa cuántos registros de otros municipios se omiten. No se sube el archivo a PostgreSQL ni se modifica. La opción 2 conserva el R1 precargado. Cambiar el origen invalida la referencia anterior. El botón 2.1 consulta los máximos cargados.
3. **Identificar provisionales.** CICA pregunta con dos casillas independientes: 7xxx y 8xxx. Se puede seleccionar una, ambas o ninguna; 9xxx siempre es provisional. Cancelar evita consultar la fuente. La elección se conserva en el diagnóstico, la generación, la comparación y cualquier recálculo, incluido 090x, y queda en la procedencia exportada. Las series desmarcadas se tratan como números no provisionales.
4. **Generar propuesta.** La opción 4.2 permite añadir un máximo de terreno temporal por manzana/vereda 1–17. Se puede escribir el NPN completo del predio máximo (debe pertenecer a esa misma manzana/vereda) o un número de terreno y una observación. Se aplica el mayor entre el máximo R1 elegible y el adicional; un adicional puede completar una referencia de terreno ausente, pero no inventa máximos de manzana/vereda 1–13.
5. **Cargar archivo de renumeración.**
6. **Comparar A nuevo / B provisional.**
7. **Exportar.** Se conservan los criterios CICA, la procedencia R1 y los máximos adicionales en su propia hoja. Las columnas distinguen máximo R1/inicial, máximo adicional y máximo aplicado.

Al guardar un máximo adicional se regenera la propuesta y, si ya existe un archivo comparado, se vuelve a comparar automáticamente con las filas cargadas. Quitar un adicional y guardar restaura el cálculo sin ese aporte. No se consulta de nuevo el Excel ni se escriben cambios en la base.


## V1.2.0 · 02/12/2026

- Integridad de no provisionales: en CICA y Modelo Interno, A debe conservar exactamente B cuando B no es provisional. Respeta las series 7xxx/8xxx confirmadas por el usuario. Los cambios indebidos aparecen en una pestaña independiente y en el Excel, con estado del predio y fila de origen. Los iguales se cuentan sin llenar la comparación de provisionales.
- Opción 3 para máximos: listado Excel de activos y cancelados, con MUNICIPIO_CODIGO, NUMERO_PREDIAL y ESTADO. Filtra el municipio seleccionado, incorpora ambos estados y deduplica por NPN. No modifica ni sube el archivo a la base.
- CICA: condición 5 cancelada con MODIFICACION_INSCRIPCION_CATASTRAL utiliza el NPN definitivo informado en numero_predial_renumerado. Se distingue como Asignado en CICA y conserva su procedencia; un dato inválido queda pendiente. No se propaga esa asignación a otros registros.


## V1.2.1 · Referencia periódica en PostgreSQL

La opción 3 consulta `sentencias.public.estado_predios`, con nombre de tabla editable. Requiere `municipio_codigo`, `numero_predial` (texto de 30 posiciones) y `estado` (ACTIVO/CANCELADO). Incluye ambos estados del municipio seleccionado y calcula máximos deduplicando el NPN. Usa la conexión habitual a sentencias, en modo de solo lectura. El plugin no importa ni actualiza la tabla.

Después de actualizar o reemplazar los registros en PostgreSQL y confirmar la transacción, pulse **2. Leer / actualizar listado public** para recalcular la referencia y vuelva a generar la propuesta. Cada lectura usa una conexión y una instantánea nuevas; no depende de una copia local del Excel. Se registra la hora de consulta, que no se presenta como fecha de corte de los datos. Una lectura fallida invalida la referencia anterior.


## V1.3.0 · 03/12/2026 · Interfaz por pasos

- Configuración a la izquierda, con tarjetas separadas para fuente/municipio y referencia de máximos; diagnóstico a la derecha, con más espacio vertical para sus tablas. La configuración dispone de desplazamiento independiente para conexiones extensas.
- Guía superior que indica el siguiente paso según municipio, referencia leída, diagnóstico y zonas seleccionadas.
- Secuencia principal 1 consultar fuente, 2 leer referencia, 3 identificar provisionales, 4 generar propuesta, 5 cargar archivo, 6 comparar y 7 exportar.
- Estadísticas junto a la fuente; consulta de máximos junto a la referencia; controles de detalle junto al diagnóstico. Ayuda independiente de la numeración del flujo.
- Generar propuesta permanece en el pie de la ventana, como acción principal verde; acciones auxiliares con fondo blanco y deshabilitadas en gris.
- En propuesta/comparación, los ajustes opcionales de máximos 090x y adicionales están en un panel desplegable. Cargar y comparar quedan juntos; exportar y volver al diagnóstico en el pie.
- Conserva las reglas de renumeración y las tres fuentes de referencia de la V1.2.1.
