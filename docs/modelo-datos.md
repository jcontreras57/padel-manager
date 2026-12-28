# Modelo de datos de PadelClub Manager

**Autor:** José Contreras Paños  
**Asignatura:** Proyecto de Ingeniería de Software (VIU)  
**Iteración:** 2 — Diseño  
**Historia:** H2 — Diseñar modelo de datos relacional normalizado  
**Fecha:** 02/12/2026

---

## 1. Qué resuelve este documento

Aquí dejo definido el modelo de datos del prototipo: entidades, relaciones, claves, restricciones y reglas de integridad. Es la base para crear las migraciones y los modelos de Django en la Iteración 3.

He detallado el prototipo del 20 % (club, usuarios, socios, pistas, entrenadores, reservas, auditoría e informes). Clases, torneos y pagos quedan a nivel de entidad, sin bajar a todos sus campos, porque se implementan más adelante.

El documento no sustituye al modelo físico de Django: las migraciones se escribirán a partir de estas tablas. Tampoco cierra los prototipos de pantalla (H3); las pantallas usan estos campos.

## 2. Decisiones de partida

- **PostgreSQL**: es el motor que mejor encaja con Django y con las relaciones e integridad de datos del proyecto.
- **Usuario personalizado** `accounts.User` con rol `ADMIN`, `STAFF`, `MEMBER` o `COACH`.
- **Perfiles separados**: los datos personales del socio viven en `Member`; los del entrenador, en `Coach`. `User` guarda credenciales, rol y estado.
- **Bajas lógicas** en socios, pistas y entrenadores: `is_active` y `deactivated_at`.
- **Reservas sin borrado**: el estado cuenta la historia.
- **Auditoría genérica**: `AuditLog` guarda entidad e identificador, no una FK a cada tabla.
- **Configuración única** del club en `ClubConfig` (singleton).
- **Zona horaria** `Europe/Madrid` y fechas con zona.

## 3. Entidades y relaciones

| Entidad | Papel | Relación principal |
|---|---|---|
| `ClubConfig` | Datos y parámetros del club | Registro único |
| `User` | Credenciales y rol | 1–0..1 con `Member` y `Coach` |
| `Member` | Socio | 1–N con `Booking`; 1–N con `ClassEnrollment` |
| `Court` | Pista | 1–N con `Booking`; 1–N con `Class` |
| `Coach` | Entrenador | 1–N con `CoachAvailability`; 1–N con `Class` |
| `CoachAvailability` | Franjas semanales del entrenador | N–1 con `Coach` |
| `Booking` | Reserva de pista | N–1 con `Member` y `Court`; 1–N con `AuditLog` por entidad |
| `AuditLog` | Traza de operaciones | N–1 con `User` (actor) |
| `ProcessRun` | Ejecución del proceso de caducidad | Sin FK de dominio |
| `Class` | Clase dirigida | N–1 con `Coach` y `Court` |
| `ClassEnrollment` | Inscripción en clase | N–1 con `Class` y `Member` |
| `Tournament` | Torneo | 1–N con `TournamentCategory` |
| `TournamentCategory` | Categoría del torneo | 1–N con `TournamentPair` y `TournamentResult` |
| `TournamentPair` | Pareja inscrita | N–1 con `TournamentCategory`; N–N con `Member` |
| `TournamentResult` | Resultado | N–1 con `TournamentCategory` y `TournamentPair` |
| `Rate` | Tarifa | 1–N con `Payment` |
| `Payment` | Pago administrativo | N–1 con `Member` y `Rate` |

### Diagrama entidad-relación

```mermaid
erDiagram
    USER ||--o| MEMBER : "perfil"
    USER ||--o| COACH : "perfil"
    MEMBER ||--o{ BOOKING : "reserva"
    COURT ||--o{ BOOKING : "recibe"
    COACH ||--o{ COACH_AVAILABILITY : "disponibilidad"
    USER ||--o{ AUDIT_LOG : "actor"
    COACH ||--o{ CLASE : "imparte"
    COURT ||--o{ CLASE : "acoge"
    CLASE ||--o{ INSCRIPCION : "inscripciones"
    MEMBER ||--o{ INSCRIPCION : "se inscribe"
    TOURNAMENT ||--o{ TOURNAMENT_CATEGORY : "categorías"
    TOURNAMENT_CATEGORY ||--o{ TOURNAMENT_PAIR : "parejas"
    TOURNAMENT_CATEGORY ||--o{ TOURNAMENT_RESULT : "resultados"
    MEMBER ||--o{ TOURNAMENT_PAIR : "juega"
    MEMBER ||--o{ PAYMENT : "paga"
    RATE ||--o{ PAYMENT : "tarifa"
```

En el diagrama uso `CLASE` e `INSCRIPCION` para que Mermaid no confunda `Class` con una palabra reservada. En el modelo relacional se llaman `Class` y `ClassEnrollment`.

## 4. Modelo relacional

### 4.1. `core.ClubConfig`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `name` | varchar(120) | No | — | Nombre comercial |
| `legal_name` | varchar(160) | Sí | — | Razón social |
| `cif` | varchar(20) | Sí | — | CIF/NIF |
| `address` | varchar(200) | No | — | Dirección |
| `city` | varchar(80) | No | — | Ciudad |
| `postal_code` | varchar(10) | No | — | Código postal |
| `phone` | varchar(30) | No | — | Teléfono |
| `email` | email | No | — | Correo de contacto |
| `website` | url | Sí | — | Web |
| `opening_time` | time | No | — | Apertura |
| `closing_time` | time | No | — | Cierre |
| `slot_minutes` | entero positivo | No | — | Duración de franja; por defecto 90 |
| `confirmation_minutes` | entero positivo | No | — | Plazo de confirmación; por defecto 15 |
| `max_advance_days` | entero positivo | No | — | Antelación máxima; por defecto 7 |
| `timezone` | varchar(64) | No | — | `Europe/Madrid` |
| `updated_at` | timestamp | No | — | Actualización |

Restricciones:

- Solo puede existir una fila. La aplicación y el admin impiden crear una segunda; el `id` es autoincremental y no se fija a mano.
- `opening_time < closing_time`.
- `slot_minutes > 0`, `confirmation_minutes >= 0`, `max_advance_days > 0`.

### 4.2. `accounts.User`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `username` | varchar(150) | No | UK | Login |
| `email` | email | No | UK | Correo |
| `password` | varchar(128) | No | — | Hash de Django |
| `first_name` | varchar(150) | Sí | — | Personal interno |
| `last_name` | varchar(150) | Sí | — | Personal interno |
| `role` | varchar(10) | No | — | `ADMIN`, `STAFF`, `MEMBER`, `COACH` |
| `is_active` | booleano | No | — | Baja de acceso |
| `is_staff` | booleano | No | — | Acceso al admin |
| `is_superuser` | booleano | No | — | Superusuario |
| `date_joined` | timestamp | No | — | Alta |
| `last_login` | timestamp | Sí | — | Último acceso |

No hay tabla `Role`: el rol es un campo cerrado. Los permisos finos se apoyan en grupos y permisos de Django. Si el proyecto creciera, se podría separar, pero ahora añadiría una tabla y una join sin necesidad.

### 4.3. `members.Member`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `user_id` | entero | Sí | FK `User` | `SET_NULL`; un socio puede no tener acceso |
| `member_number` | varchar(20) | No | UK | Número de socio |
| `first_name` | varchar(80) | No | — | — |
| `last_name` | varchar(120) | No | — | — |
| `dni` | varchar(20) | No | UK | Documento |
| `email` | email | Sí | — | Puede repetirse en familia |
| `phone` | varchar(30) | No | — | — |
| `address` | varchar(200) | Sí | — | — |
| `city` | varchar(80) | Sí | — | — |
| `postal_code` | varchar(10) | Sí | — | — |
| `birth_date` | date | Sí | — | — |
| `join_date` | date | No | — | Alta en el club |
| `is_active` | booleano | No | — | Baja lógica |
| `deactivated_at` | timestamp | Sí | — | — |
| `notes` | text | Sí | — | — |
| `created_at` | timestamp | No | — | — |
| `updated_at` | timestamp | No | — | — |

Restricciones:

- `member_number` y `dni` únicos.
- `is_active` indexado.
- `user_id` único si no es nulo (un usuario no puede estar en dos socios).
- No se borra físicamente: `is_active=False` y `deactivated_at`.

### 4.4. `courts.Court`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `name` | varchar(80) | No | UK | Nombre visible |
| `court_type` | varchar(20) | No | — | `INDOOR`, `OUTDOOR`, `PANORAMIC` |
| `surface` | varchar(40) | Sí | — | Texto libre |
| `is_active` | booleano | No | — | Baja lógica |
| `deactivated_at` | timestamp | Sí | — | — |
| `observations` | text | Sí | — | — |
| `created_at` | timestamp | No | — | — |
| `updated_at` | timestamp | No | — | — |

Restricciones:

- `name` único.
- `is_active` indexado.
- Una pista inactiva no se ofrece para nuevas reservas; la regla se aplica en el servicio de reservas.

### 4.5. `coaches.Coach`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `user_id` | entero | Sí | FK `User` | `SET_NULL` |
| `first_name` | varchar(80) | No | — | — |
| `last_name` | varchar(120) | No | — | — |
| `dni` | varchar(20) | No | UK | — |
| `email` | email | Sí | — | — |
| `phone` | varchar(30) | No | — | — |
| `license_number` | varchar(40) | Sí | — | Titulación |
| `specialty` | varchar(120) | Sí | — | — |
| `is_active` | booleano | No | — | Baja lógica |
| `deactivated_at` | timestamp | Sí | — | — |
| `notes` | text | Sí | — | — |
| `created_at` | timestamp | No | — | — |
| `updated_at` | timestamp | No | — | — |

Restricciones:

- `dni` único.
- `user_id` único si no es nulo.
- `is_active` indexado.

### 4.6. `coaches.CoachAvailability`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `coach_id` | entero | No | FK `Coach` | `CASCADE` |
| `weekday` | entero | No | — | 0 = lunes, 6 = domingo |
| `start_time` | time | No | — | — |
| `end_time` | time | No | — | — |

Restricciones:

- `UNIQUE (coach_id, weekday, start_time, end_time)`.
- `start_time < end_time`.
- `weekday BETWEEN 0 AND 6`.

Esta tabla evita guardar una lista de horarios en un campo de texto. Cada franja es una fila y se puede consultar.

### 4.7. `bookings.Booking`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `member_id` | entero | No | FK `Member` | `PROTECT` |
| `court_id` | entero | No | FK `Court` | `PROTECT` |
| `start_at` | timestamp con zona | No | — | Inicio |
| `end_at` | timestamp con zona | No | — | Fin |
| `status` | varchar(10) | No | — | `PENDING`, `CONFIRMED`, `CANCELLED`, `EXPIRED` |
| `created_by_id` | entero | Sí | FK `User` | `SET_NULL`; quién la creó |
| `created_at` | timestamp | No | — | — |
| `expires_at` | timestamp con zona | Sí | — | Obligatorio en `PENDING` |
| `confirmed_at` | timestamp con zona | Sí | — | — |
| `cancelled_at` | timestamp con zona | Sí | — | — |
| `expired_at` | timestamp con zona | Sí | — | Momento en que caducó la reserva |
| `cancel_reason` | varchar(200) | Sí | — | — |
| `notes` | text | Sí | — | — |

Restricciones:

- `end_at > start_at`.
- `status` dentro de los cuatro valores.
- Si `status = PENDING`, `expires_at` no puede ser nulo.
- Índices: `(court_id, start_at)`, `(status, expires_at)`, `(member_id, start_at)`.

Estados y transiciones:

```text
PENDING -> CONFIRMED
PENDING -> CANCELLED
PENDING -> EXPIRED
CONFIRMED -> CANCELLED
CANCELLED y EXPIRED son finales
```

### 4.8. `audit.AuditLog`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `actor_id` | entero | Sí | FK `User` | `SET_NULL` |
| `action` | varchar(40) | No | — | `CREATE`, `UPDATE`, `DEACTIVATE`, `CONFIRM`, `CANCEL`, `EXPIRE` |
| `entity` | varchar(40) | No | — | `Member`, `Court`, `Booking`, etc. |
| `object_id` | varchar(64) | No | — | Identificador como texto |
| `changes` | jsonb | Sí | — | Campos modificados |
| `result` | varchar(10) | No | — | `OK` o `ERROR` |
| `ip_address` | inet | Sí | — | Origen |
| `created_at` | timestamp | No | — | — |

No hay FK a las entidades de negocio: la auditoría debe sobrevivir a cambios y no crear dependencias circulares. El campo `changes` no guarda contraseñas ni datos sensibles.

### 4.9. `automation.ProcessRun`

| Campo | Tipo | Nulo | Clave | Notas |
|---|---|---|---|---|
| `id` | entero | No | PK | — |
| `process_name` | varchar(80) | No | — | `expire_pending_bookings` |
| `started_at` | timestamp | No | — | — |
| `finished_at` | timestamp | Sí | — | — |
| `status` | varchar(10) | No | — | `RUNNING`, `OK`, `ERROR` |
| `processed_count` | entero | No | — | Reservas procesadas |
| `error_message` | text | Sí | — | — |

Es opcional para el prototipo, pero deja traza de cada ejecución sin mezclarla con la auditoría funcional.

### 4.10. Entidades del producto completo

| Entidad | Campos principales | Relaciones |
|---|---|---|
| `Class` | nombre, día, hora inicio/fin, capacidad, estado | `Coach`, `Court` |
| `ClassEnrollment` | fecha de inscripción, estado | `Class`, `Member`; único por clase y socio |
| `Tournament` | nombre, fechas, estado, descripción | — |
| `TournamentCategory` | nombre, nivel, género | `Tournament` |
| `TournamentPair` | estado | `TournamentCategory`, dos `Member` |
| `TournamentResult` | ronda, marcador, ganador | `TournamentCategory`, `TournamentPair` |
| `Rate` | concepto, importe, vigencia, estado | — |
| `Payment` | importe, fecha, concepto, método, estado, referencia | `Member`, `Rate` |

No detallo todos sus campos porque no entran en el prototipo. Sí dejo clara su dependencia: `Class` necesita `Coach` y `Court`; `Payment` necesita `Member` y, si se aplica, `Rate`.

## 5. Prevención de solapamientos

La regla es que no puede haber dos reservas activas de la misma pista con intervalos que se solapen.

En PostgreSQL se resuelve con una restricción de exclusión:

- Columna de rango: `tstzrange(start_at, end_at, '[)')`.
- Igualdad por `court_id`.
- Condición: `status IN ('PENDING', 'CONFIRMED')`.
- Extensión necesaria: `btree_gist`.

En Django se declara con `ExclusionConstraint` y `RangeOperators.OVERLAPS`. La migración debe crear la extensión antes de la restricción.

La aplicación también valida antes de guardar, para dar un mensaje claro. Pero la garantía final es la base de datos: aunque dos peticiones pasen la validación a la vez, solo una puede persistir.

Para la concurrencia, la creación y la modificación se ejecutan dentro de `transaction.atomic()` y bloquean la fila de la pista con `select_for_update()`. Si la restricción salta, se captura `IntegrityError` y se devuelve un conflicto.

## 6. Bajas lógicas y auditoría

### Bajas lógicas

`Member`, `Court` y `Coach` tienen:

- `is_active = True` por defecto.
- `deactivated_at` nulo hasta la baja.
- Un manager por defecto que filtra `is_active=True`.
- Un manager `all_objects` para consultar el histórico.

No se borran filas. Una pista inactiva no se ofrece para reservar; un socio inactivo no puede crear reservas nuevas; un entrenador inactivo no se asigna a clases.

### Auditoría

La auditoría se registra desde los servicios, no desde las vistas. Cada operación relevante crea un `AuditLog` con:

- Actor.
- Acción.
- Entidad e identificador.
- Campos modificados.
- Resultado.
- Fecha e IP.

No se guardan contraseñas, tokens ni datos sensibles. La auditoría es append-only: no se edita ni se borra desde la aplicación.

## 7. Normalización

El modelo está en tercera forma normal (3FN):

- Cada tabla tiene una clave primaria simple.
- Los atributos son atómicos: no hay listas de horarios ni de participantes en un campo.
- Los datos del socio no se repiten en la reserva: la reserva guarda `member_id`.
- Los datos de la pista no se repiten en la reserva: guarda `court_id`.
- La disponibilidad del entrenador está en `CoachAvailability`, no en un texto.
- Las inscripciones están en `ClassEnrollment`, no en un campo de la clase.
- Las parejas y resultados están en tablas propias.

Hay dos excepciones conscientes:

1. `AuditLog.changes` es un JSON con los cambios. Es un registro histórico, no una entidad normalizada; normalizarlo lo haría más difícil de leer y no aportaría integridad.
2. `Payment.amount` guarda el importe cobrado, no solo la tarifa. Es una foto del momento: si la tarifa cambia, el pago histórico no debe cambiar.

## 8. Índices

| Tabla | Índice | Para qué |
|---|---|---|
| `accounts.User` | `email` único | Login y búsqueda |
| `members.Member` | `member_number`, `dni` únicos | Identificación |
| `members.Member` | `is_active` | Listados activos |
| `courts.Court` | `name` único, `is_active` | Listado y reservas |
| `coaches.Coach` | `dni` único, `is_active` | Listado |
| `bookings.Booking` | `(court_id, start_at)` | Disponibilidad y solapamientos |
| `bookings.Booking` | `(status, expires_at)` | Caducidad |
| `bookings.Booking` | `(member_id, start_at)` | Historial del socio |
| `audit.AuditLog` | `(created_at)`, `(entity, object_id)` | Consulta de auditoría |

## 9. Decisiones que dejo abiertas

- Duración de franja: 60 o 90 minutos. Lo dejaré configurable; el valor inicial se decide al crear el club.
- Plazo de confirmación: 15 o 30 minutos. Configurable.
- Antelación máxima: 7 o 14 días. Configurable.
- Si la ocupación cuenta solo `CONFIRMED` o también `PENDING`.
- Si todos los socios y entrenadores deben tener `User` o pueden existir sin acceso.
- Si se permite más de una reserva activa del mismo socio en la misma franja. El prototipo no lo impide; se puede añadir una regla después.
- Si las pistas deben tener nombres únicos sin distinguir mayúsculas. Lo dejo en `unique` simple y lo reviso al implementar.

## 10. Trazabilidad con H2

| Criterio de H2 | Dónde está |
|---|---|
| Modelo cubre los módulos | Secciones 3 y 4 |
| PK, FK y restricciones | Sección 4 |
| Decisiones documentadas | Secciones 2, 7 y 9 |
| Soporta el circuito de reservas | Sección 5 |
| Normalización 3FN | Sección 7 |

Antes de dar H2 por cerrada:

- [ ] Revisar entidades y relaciones.
- [ ] Revisar claves y restricciones.
- [ ] Revisar la restricción de exclusión.
- [ ] Revisar la normalización y las excepciones.
- [ ] Confirmar las decisiones abiertas antes de crear las migraciones.
