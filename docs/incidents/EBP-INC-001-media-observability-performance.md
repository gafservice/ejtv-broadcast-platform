# EBP-INC-001 — Degradación del Control Center

## Identificación

- Proyecto: Enlace Broadcast Platform (EBP)
- Área: ENG-013C / NOC / Control Center
- Fecha de documentación: 2026-11-01
- Clasificación: Rendimiento y disponibilidad del backend
- Estado: Disponibilidad HTTP recuperada; seguimiento pendiente
- Alcance: Observabilidad, reconciliación y monitoreo multimedia

## 1. Contexto

Durante la evolución de ENG-013C se incorporaron componentes
de observación multimedia para video y audio.

Posteriormente se identificó una degradación importante
del rendimiento del Control Center.

No se ha demostrado que la decodificación audiovisual
fuera la causa directa de la incidencia.

## 2. Síntomas comprobados

- Uvicorn permaneció más de 46 minutos sin completar el arranque.
- El proceso consumía aproximadamente un núcleo de CPU.
- El puerto HTTP 8000 no estaba disponible.
- MediaMTX permanecía activo.
- Se detectaron tres procesos Live Monitor simultáneos.
- Se observaron numerosos descriptores SQLite abiertos.

## 3. Investigación

Se suspendieron temporalmente tres procesos Live Monitor.

Uvicorn continuó consumiendo aproximadamente un núcleo.

Por tanto, los monitores no explicaban por sí solos
el bloqueo observado de Uvicorn.

Se identificó un patrón ineficiente de reconciliación
de evidencias JSONL, con búsquedas repetidas en el historial.

## 4. Corrección implementada

Se incorporaron operaciones de escritura por lotes:

- append_events_batch
- append_alarm_transitions_batch
- _append_batch_idempotent

Se integraron en el servicio de reconciliación.

Las pruebas de regresión relacionadas reportaron
26 pruebas satisfactorias.

## 5. Recuperación

El proceso Uvicorn anterior fue terminado de forma controlada,
tras obtener autorización específica.

Se verificó:

- Integridad SQLite: OK.
- Último registro JSONL: válido.
- Terminación del JSONL con salto de línea: correcta.
- Continuidad de MediaMTX: activa.

Se inició Uvicorn con el código optimizado.

Resultados:

- PID: 3974847.
- Reconciliación: 11,52 segundos.
- Inicialización: completada.
- HTTP /openapi.json: 200 OK.
- Tiempo HTTP observado: 3,4 ms.
- CPU durante cinco segundos: 1,4 %.
- MediaMTX: activo.

Estos resultados corresponden a las mediciones realizadas
durante la recuperación, no a una garantía permanente.

## 6. Errores y omisiones de ingeniería

### 6.1 Ausencia de línea base de rendimiento

No se estableció una comparación sistemática antes
y después de incorporar nuevas observaciones.

### 6.2 Control insuficiente de concurrencia

Se detectaron varias instancias Live Monitor.
Debe verificarse su responsabilidad y posible duplicación.

### 6.3 Pruebas insuficientes con historiales grandes

El comportamiento de reconciliación debía validarse
con volúmenes representativos de producción.

### 6.4 Dependencias costosas durante el arranque

Debe revisarse qué operaciones requieren completarse
antes de declarar disponible la API.

### 6.5 Límites operativos

Deben establecerse límites explícitos de concurrencia,
frecuencia, duración, reintentos y consumo.

## 7. Hipótesis todavía no demostradas

- Fuga de conexiones SQLite.
- Decodificación audiovisual continua excesiva.
- Duplicación exacta de trabajos entre monitores.
- Insuficiencia de hardware.
- Saturación causada directamente por las señales.

No presentar estas hipótesis como causas confirmadas.

## 8. Política preventiva

La observabilidad no debe comprometer la distribución.

Cada nueva medición debe validarse en:

1. Exactitud de los datos.
2. Costo de ejecución.
3. Concurrencia.
4. Persistencia.
5. Aislamiento de fallos.
6. Recuperación.
7. Regresión.
8. Extensibilidad.

No modificar MediaMTX ni los procesos de distribución
durante diagnósticos de observabilidad sin autorización.

## 9. Trabajo pendiente

- Auditar los procesos Live Monitor actuales.
- Determinar responsabilidades y posibles duplicaciones.
- Revisar administración de conexiones SQLite.
- Medir frecuencia y costo de los observadores.
- Establecer una línea base de recursos.
- Definir umbrales y pruebas de no regresión.
- Completar INCOMING / TRANSPORT.

## 10. Próxima etapa

Retomar ENG-013C:

Dashboard INCOMING -> TRANSPORT.

Recuperar el inventario existente de campos,
identificar mediciones reales y completar pendientes.

No iniciar nuevos observadores costosos sin validar
previamente su impacto operativo.

## 11. Control de cambios

Este documento registra evidencia y decisiones.

Su creación no implica que los cambios de código
estén confirmados en Git ni respaldados remotamente.

Antes de commit/push debe realizarse una revisión
controlada del estado del repositorio.
