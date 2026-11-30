# Arquitectura de PadelClub Manager

**Autor:** José Contreras Paños  
**Asignatura:** Proyecto de Ingeniería de Software (VIU)  
**Iteración:** 2 — Diseño  
**Historia:** H1 — Diseñar arquitectura modular de la aplicación  
**Fecha:** 29/11/2026

---

## 1. Para qué sirve este documento

Aquí dejo fijada la organización general de PadelClub Manager antes de empezar a programar: qué módulos hay, qué hace cada uno, cómo se relacionan y qué decisiones técnicas he tomado.

El documento cubre el producto completo, pero el detalle está puesto en el prototipo del 20 %: datos del club, usuarios y roles, socios, pistas, entrenadores, reservas, caducidad automática, auditoría e informes. Clases, torneos y pagos quedan definidos solo a nivel de módulo porque no entran en esta entrega.

No es el modelo de datos (H2) ni los prototipos de pantalla (H3). Es el marco en el que ambos tienen que encajar. Tampoco es un documento cerrado: si al modelar los datos veo que algún límite entre apps no funciona, lo cambiaré, pero prefiero no mover las responsabilidades a mitad de la implementación.

## 2. Punto de partida

Hay varias condiciones que condicionan el diseño:

- Django con vistas y plantillas, sin SPA ni API REST.
- PostgreSQL como base de datos.
- Un único desarrollador y dedicación parcial.
- El prototipo es el 20 % del producto, no el producto completo.
- Hay que poder enseñar y justificar el diseño al profesor.
- El equipo es Windows, con Python 3.12.

Ahora mismo no tengo PostgreSQL instalado. Lo instalaré antes de la Iteración 3, porque el diseño de reservas depende de restricciones que SQLite no puede aplicar.

### Lo que no voy a hacer

Para que el alcance no se descontrole, dejo claro lo que descarto:

- Microservicios, colas, Docker o Kubernetes.
- Una SPA con React o Vue.
- Una API REST separada.
- Celery y Redis para una sola tarea periódica.
- Borrado físico de socios, pistas o entrenadores.
- Pasarela de pago real.
- Aplicación móvil.
- Cuadros avanzados de torneos.

En otro contexto podrían tener sentido, pero aquí solo añaden complejidad.

## 3. Organización general

La aplicación será un **monolito modular**: un solo proyecto Django y una sola base de datos, pero dividido en aplicaciones con límites claros.

Cada app es dueña de sus datos. Si una app necesita algo de otra, no importa sus modelos para modificarlos: llama a un servicio o a una consulta que la otra app expone. Así evito dependencias cruzadas y puedo cambiar una parte sin romper el resto.

Partí de los doce módulos de la propuesta y de las 63 historias del backlog. Al agruparlas aparecieron dos decisiones que no eran obvias: el historial de reservas de un socio y el cálculo de disponibilidad de una pista. Ambos parecen parte de `members` y `courts`, pero dependen de `bookings`. Si los dejaba en los módulos «naturales», `members` y `courts` acabarían importando reservas y se formaría un cruce. Por eso los he dejado en `bookings` y `reports`.

Dentro de cada módulo sigo esta separación:

- **Vistas y formularios:** reciben la petición, comprueban el permiso de acceso y validan la entrada.
- **Servicios:** coordinan el caso de uso, abren la transacción y aplican las reglas de negocio.
- **Modelos:** representan los datos y las invariantes que se pueden comprobar en el propio modelo.
- **Infraestructura:** ORM, PostgreSQL, comandos de gestión, auditoría y configuración.

No he creado una capa de repositorios propia. Con el ORM de Django y unos servicios claros es suficiente para este proyecto; una capa extra solo añadiría código.

### Flujo de una petición

```mermaid
flowchart LR
    A[Petición] --> B[Vista]
    B --> C[Formulario]
    C --> D[Servicio]
    D --> E[Modelo]
    E --> F[(PostgreSQL)]
    D --> G[Auditoría]
    B --> H[Plantilla]
```

La vista no decide reglas de negocio. Como mucho comprueba que el usuario tiene acceso, valida el formulario y llama al servicio. El servicio es el que sabe si una reserva se solapa, si un socio está activo o si una pista se puede desactivar.

## 4. Apps y responsabilidades

He dividido el proyecto en doce apps. La tabla resume qué hace cada una y si entra en el prototipo.

| App | Responsabilidad | ¿Prototipo? |
|---|---|---|
| `core` | Configuración única del club, horarios, parámetros y utilidades comunes | Sí |
| `accounts` | Usuario personalizado, roles, login/logout y autorización | Sí |
| `members` | Alta, consulta, modificación y baja lógica de socios | Sí |
| `courts` | Alta, consulta, modificación y baja lógica de pistas | Sí |
| `coaches` | Datos personales y profesionales, disponibilidad y estado | Sí |
| `bookings` | Disponibilidad, reservas, cancelaciones y solapamientos | Sí |
| `automation` | Caducidad de reservas pendientes y liberación de franjas | Sí |
| `audit` | Registro de operaciones relevantes | Sí |
| `reports` | Informes de reservas y ocupación | Sí |
| `classes` | Clases, horarios, inscripciones y plazas | No |
| `tournaments` | Torneos, categorías, parejas y resultados | No |
| `payments` | Tarifas y registro administrativo de pagos | No |

### Límites que quiero dejar claros

- `members` no muestra el historial de reservas. Esa consulta vive en `bookings` o en `reports`; si `members` importara `Booking`, tendríamos un cruce innecesario.
- `courts` no calcula disponibilidad. La disponibilidad depende de las reservas y la calcula `bookings`.
- `reports` solo lee. No modifica reservas, socios ni pistas.
- `audit` no conoce los modelos de negocio. Recibe los datos que necesita mediante un servicio.
- `automation` no tiene vistas. Es un comando que se ejecuta desde fuera.
- `core` no es un cajón de sastre. Solo contiene la configuración del club y utilidades que se usan en varios sitios.

## 5. Dependencias

Las dependencias van hacia los módulos más estables: `core` y `accounts` están en la base; `bookings` y `reports`, por encima.

### Reglas

1. Un módulo no importa modelos de otro para modificarlos. Usa un servicio del módulo dueño.
2. `reports` solo lee; nunca escribe.
3. `audit` no importa modelos de dominio.
4. `bookings` no es importado por `members` ni por `courts`.
5. `automation` depende de `bookings`, no al revés.
6. Si aparece un ciclo, se resuelve con un servicio, un selector o un evento; no con un import cruzado.

### Quién puede depender de quién

| Módulo | Puede usar | No debe usar |
|---|---|---|
| `core` | — | Todos los demás |
| `accounts` | `core` | `bookings`, `reports`, `payments` |
| `members` | `accounts`, `core`, `audit` | `bookings`, `reports` |
| `courts` | `core`, `audit` | `bookings`, `reports` |
| `coaches` | `accounts`, `core`, `audit` | `classes` |
| `bookings` | `members`, `courts`, `accounts`, `core`, `audit` | `reports`, `payments` |
| `automation` | `bookings`, `audit` | `reports` |
| `audit` | `accounts` | Módulos de negocio |
| `reports` | `bookings`, `courts`, `members`, `payments` | Escrituras |
| `classes` | `coaches`, `members`, `courts`, `audit` | `reports` |
| `tournaments` | `members`, `core`, `audit` | `reports` |
| `payments` | `members`, `bookings`, `classes`, `audit` | `reports` |

### Diagrama

```mermaid
flowchart TB
    subgraph Prototipo["Prototipo del 20 %"]
        core["core"]
        accounts["accounts"]
        members["members"]
        courts["courts"]
        coaches["coaches"]
        bookings["bookings"]
        automation["automation"]
        audit["audit"]
        reports["reports"]
    end

    subgraph Fuera["Fuera del prototipo"]
        classes["classes"]
        tournaments["tournaments"]
        payments["payments"]
    end

    accounts --> core
    members --> accounts
    members --> core
    courts --> core
    coaches --> accounts
    coaches --> core
    bookings --> members
    bookings --> courts
    bookings --> accounts
    bookings --> audit
    automation --> bookings
    automation --> audit
    reports --> bookings
    reports --> courts
    reports --> members
    classes --> coaches
    classes --> members
    classes --> courts
    tournaments --> members
    payments --> members
    payments --> bookings
    payments --> classes
```

No dibujo todas las llamadas a `audit` para no llenar el diagrama de flechas. La idea es que cualquier módulo puede registrar una operación, pero `audit` no depende de ninguno de ellos.

## 6. Estructura del proyecto

```text
padelclub/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/
│   ├── accounts/
│   ├── members/
│   ├── courts/
│   ├── coaches/
│   ├── bookings/
│   ├── automation/
│   ├── audit/
│   ├── reports/
│   ├── classes/
│   ├── tournaments/
│   └── payments/
├── templates/
├── static/
├── docs/
└── tests/
```

Cada app tendrá, cuando toque, `models.py`, `forms.py`, `views.py`, `urls.py`, `services.py`, `selectors.py`, `admin.py`, `tests/` y sus migraciones.

Las settings están separadas en `base`, `dev` y `prod`. La configuración sensible se lee de variables de entorno. No quiero una clave secreta ni una contraseña de base de datos dentro del repositorio.

## 7. Decisiones que he tomado

| Decisión | Alternativa que descarté | Por qué |
|---|---|---|
| Monolito modular | Microservicios | Un solo despliegue, una sola base de datos y menos infraestructura para un proyecto de una persona |
| Vistas y plantillas de Django | SPA con API REST | Menos código y menos duplicación; para CRUD y formularios es suficiente |
| PostgreSQL desde el principio | SQLite | Necesito restricciones de integridad, solapamientos y concurrencia reales |
| Usuario personalizado con rol | `User` por defecto + perfil | Evito una migración dolorosa y centralizo el rol desde el inicio |
| Rol + permisos de Django | Solo grupos o solo `is_staff` | Permite permisos por rol y comprobaciones de propiedad |
| Bajas lógicas | Borrado físico | Conservo historial, reservas y auditoría |
| Servicio de auditoría explícito | Signals | Es más fácil de probar y no esconde efectos secundarios |
| Comando de gestión + scheduler | Celery + Redis | Solo hay una tarea periódica; no merece la pena montar una cola |
| Informes de solo lectura | Tablas agregadas | Evito duplicar datos; primero índices y consultas acotadas |
| Settings separadas | Un único `settings.py` | Distingo desarrollo y producción sin mezclar secretos |
| Apps dentro de `apps/` | Apps en la raíz | La estructura del monolito queda más clara |

La decisión que más me costó fue el usuario personalizado. Con el `User` de Django y un perfil aparte podría empezar antes, pero cualquier cambio posterior obliga a migrar claves y relaciones. Como el rol es central en todo el sistema, prefiero pagar ese coste al principio.

También dudé con Celery. Para una sola tarea de caducidad no compensa montar un broker y un worker; con un comando y el programador del sistema tengo suficiente. Si en el futuro hubiera varias tareas encadenadas, lo revisaría.

## 8. Roles y permisos

He definido cuatro roles:

- **ADMIN:** configuración, usuarios, roles, auditoría y todo lo demás.
- **STAFF:** operación diaria (socios, pistas, entrenadores, reservas e informes), sin gestionar usuarios ni roles.
- **MEMBER:** consulta disponibilidad y gestiona sus propias reservas.
- **COACH:** consulta sus clases y horarios. En el prototipo no hay módulo de clases, así que su funcionalidad positiva se probará cuando se implemente `classes`, fuera del prototipo del 20 %; ahora mismo solo puedo comprobar que no entra en las zonas de administración.

| Acción | ADMIN | STAFF | MEMBER | COACH |
|---|---|---|---|---|
| Configuración del club | RW | R | — | — |
| Usuarios y roles | RW | — | — | — |
| Socios | RW | RW | Solo su perfil | — |
| Pistas | RW | RW | R (disponibilidad) | R |
| Entrenadores | RW | RW | — | Solo su perfil |
| Reservas | RW | RW | Solo las suyas | R (si aplica) |
| Auditoría | R | — | — | — |
| Informes | R | R | — | — |

`RW` = lectura y escritura; `R` = solo lectura; `—` = sin acceso.

Los permisos de acceso se comprueban en la vista. La propiedad de una reserva o de un perfil se comprueba en el servicio, porque depende del objeto concreto. Un socio no puede cambiar una reserva ajena aunque conozca la URL.

## 9. Reservas: la parte más delicada

El circuito de reservas es el 11 % del prototipo y donde más fácil es meter la pata. La reserva tendrá, como mínimo:

- `member`, `court`, `start_at`, `end_at`, `status`.
- `created_at`, `expires_at`, `confirmed_at`, `cancelled_at` y motivo de cancelación.

Estados: `PENDING`, `CONFIRMED`, `CANCELLED` y `EXPIRED`.

### Solapamientos

La regla es sencilla: no puede haber dos reservas activas de la misma pista con intervalos que se solapen.

Un ejemplo concreto: si la pista 1 tiene una reserva de 18:00 a 19:30, otra de 19:30 a 21:00 es válida; una de 19:00 a 20:00 no lo es. La misma franja de 19:00 a 20:00 en la pista 2 sí sería válida.

La comprobación se hace en dos niveles:

1. **En el servicio**, para devolver un mensaje claro antes de escribir.
2. **En PostgreSQL**, para que la integridad no dependa del código.

En PostgreSQL usaré una restricción de exclusión sobre `tstzrange(start_at, end_at, '[)')` y `court_id`, limitada a los estados `PENDING` y `CONFIRMED`. Necesita la extensión `btree_gist`. En Django se puede declarar con `ExclusionConstraint` y `RangeOperators.OVERLAPS`.

Esto permite horarios consecutivos y la misma franja en pistas distintas, pero impide dos reservas incompatibles en la misma pista.

### Concurrencia

La creación y la modificación van dentro de `transaction.atomic()`. Bloqueo la fila de la pista con `select_for_update()` para que dos peticiones simultáneas sobre la misma pista no pasen a la vez. Si la restricción de base de datos salta, capturo `IntegrityError` y devuelvo un conflicto.

La última barrera es la base de datos. Aunque dos usuarios pulsen «reservar» al mismo tiempo, solo una reserva puede quedar confirmada.

### Caducidad

El proceso busca reservas `PENDING` con `expires_at` vencido, las bloquea, las pasa a `EXPIRED`, guarda la fecha y el motivo y deja la franja libre. Es idempotente: una reserva ya caducada no se vuelve a procesar.

Voy a guardar `expires_at` en la propia reserva, calculado al crearla con el plazo configurado. Así el comando puede filtrar por índice y no tiene que recalcular fechas.

### Pruebas que no me quiero saltar

- Dos reservas solapadas en la misma pista: la segunda se rechaza.
- Dos reservas consecutivas: se aceptan.
- La misma franja en pistas distintas: se acepta.
- Dos peticiones simultáneas sobre la misma pista: solo una queda confirmada.
- Reserva pendiente dentro de plazo: no cambia.
- Reserva pendiente vencida: caduca y libera la franja.
- Segunda ejecución del proceso: no vuelve a cambiar nada.
- Un socio no puede ver ni modificar la reserva de otro.
- Un entrenador no puede entrar en las vistas de administración.

Las pruebas de solapamiento y concurrencia tienen que ejecutarse contra PostgreSQL. SQLite no aplica la restricción de exclusión.

## 10. Auditoría, informes y automatización

### Auditoría

`AuditLog` guardará el usuario, la fecha, la acción, la entidad, el identificador, los cambios y el resultado. No guardo contraseñas ni datos sensibles. La auditoría se llama desde los servicios, no desde las vistas.

Se auditan altas, modificaciones, bajas lógicas, cancelaciones, cambios de estado y ejecuciones del proceso automático.

### Informes

`reports` solo hace consultas de lectura:

- Reservas por periodo, pista y estado.
- Ocupación por pista y periodo.
- Indicador de ocupación: minutos reservados / minutos disponibles × 100.

Todavía tengo que decidir si la ocupación cuenta solo las reservas `CONFIRMED` o también las `PENDING`. Lo dejaré escrito en el informe y en el modelo de datos. Los periodos sin datos se muestran con cero, no con un error.

De momento no voy a crear tablas de agregados. Con índices en `court_id`, `start_at` y `status` debería bastar para el volumen del proyecto. Si algún informe se vuelve lento, se optimiza después.

### Automatización

La caducidad se ejecuta con:

```bash
python manage.py expire_pending_bookings
```

En desarrollo lo lanzo a mano. En local/producción se puede programar con el Task Scheduler de Windows o con cron. No meto Celery ni Redis porque no hay cola que gestionar: es una tarea corta y única.

## 11. Seguridad y configuración

- Autenticación con Django y contraseñas hasheadas.
- CSRF en los formularios y cookies de sesión.
- Permisos en cada vista; no basta con ocultar el menú.
- Comprobación de propiedad en reservas y perfiles.
- Validación en formularios, modelos y restricciones de base de datos.
- Secretos en `.env`, fuera de Git.
- `DEBUG=False`, `ALLOWED_HOSTS` y HTTPS en producción.
- Copias de seguridad con `pg_dump` y restauración probada.

## 12. Pruebas

Además de las pruebas de reservas, quiero cubrir:

- Login correcto, credenciales inválidas y cierre de sesión.
- Acceso a vistas protegidas sin sesión.
- Permisos por rol: admin, staff, socio y entrenador.
- CRUD de socios y pistas con datos válidos e inválidos.
- Duplicados y bajas lógicas.
- Informes: totales coherentes con las reservas.
- Proceso de caducidad y repetición.

Usaré `TestCase` para la mayoría y `TransactionTestCase` para la concurrencia. Las pruebas críticas se documentarán con resultado esperado y obtenido.

## 13. Riesgos y cosas abiertas

| Riesgo | Qué puede pasar | Cómo lo reduzco |
|---|---|---|
| El modelo de datos se retrasa | Las reservas y los CRUD se retrasan | Cerrar H2 antes de empezar a programar |
| PostgreSQL no está instalado | No puedo probar solapamientos ni concurrencia | Instalarlo antes de la Iteración 3 |
| Pruebas de concurrencia inestables | Falsos negativos | Usar transacciones controladas y PostgreSQL real |
| Proyecto de una sola persona | Menos revisión | Tests y checklist de revisión |
| Informes lentos | Consultas pesadas | Índices y consultas acotadas |
| Cambios de alcance | Se va el tiempo en módulos que no tocan | Clases, torneos y pagos fuera del prototipo |

Decisiones que dejo para H2:

- Campos exactos, índices y nombres de tablas.
- Cardinalidades y claves foráneas.
- Diccionario de datos y normalización 3FN.
- Migración y nombre de la restricción de exclusión (los estados incluidos ya están decididos: `PENDING` y `CONFIRMED`).
- Filtros por defecto de las bajas lógicas.
- Si la ocupación cuenta `PENDING` o solo `CONFIRMED`.

## 14. Cómo compruebo que H1 está bien

| Criterio de H1 | Dónde está |
|---|---|
| Responsabilidades delimitadas | Sección 4 |
| Dependencias documentadas | Sección 5 |
| Decisiones tecnológicas justificadas | Sección 7 |
| Coherencia con Django, PostgreSQL y monolito modular | Secciones 3, 6 y 7 |
| Seguridad, roles, auditoría e informes | Secciones 8, 10 y 11 |

Antes de dar H1 por cerrada:

- [ ] Revisar que cada app tiene una responsabilidad clara.
- [ ] Revisar que no hay dependencias circulares.
- [ ] Revisar la tabla de decisiones.
- [ ] Revisar la matriz de permisos.
- [ ] Confirmar que H2 recoge las decisiones que aquí quedan abiertas.
