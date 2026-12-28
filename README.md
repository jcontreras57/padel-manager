# PadelClub Manager

Proyecto académico de la asignatura Proyecto de Ingeniería de Software (VIU).
Aplicación web para gestionar socios, pistas, entrenadores y reservas de un club de pádel.

## Estado

La arquitectura, el modelo de datos y los prototipos están cerrados (H1–H3).
La Iteración 3 está implementada: autenticación, roles y CRUD de socios y pistas.
La Iteración 4 está implementada: reservas con disponibilidad, prevención de solapamientos,
concurrencia, CRUD de entrenadores y configuración del club.
La Iteración 5 está implementada: caducidad automática e idempotente de reservas pendientes,
registro de ejecuciones del proceso, informes de reservas y ocupación, e indicador estadístico
de ocupación.

## Diseño

- Monolito modular con 12 apps de Django.
- PostgreSQL para integridad y concurrencia.
- Usuario personalizado con roles ADMIN, STAFF, MEMBER y COACH.
- Reservas con restricción de exclusión para evitar solapamientos.
- Prototipo navegable en HTML y CSS, sin backend.

La arquitectura está en `docs/arquitectura.md` y el modelo en `docs/modelo-datos.md`.

## Tecnologías previstas

- Python y Django
- PostgreSQL
- HTML, CSS y JavaScript
- Git y GitHub
- Jira para el seguimiento

## Cómo ejecutar

Necesitas PostgreSQL. Copia `.env.example` a `.env` y ajusta los datos de conexión:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Abre `http://127.0.0.1:8000/`.

Usuarios de demostración:

- `admin` / `admin1234` — administrador.
- `staff` / `staff1234` — personal.
- `socio` / `socio1234` — socio.
- `coach` / `coach1234` — entrenador.

Las contraseñas son solo para el entorno local del prototipo.

Para caducar las reservas pendientes cuyo plazo ha vencido:

```bash
python manage.py expire_pending_bookings
```

El comando registra cada ejecución en `ProcessRun`, marca las reservas como `EXPIRED`
y anota la acción `EXPIRE` en la auditoría. Se puede ejecutar repetidamente: las reservas
ya caducadas no se vuelven a procesar.

Los informes están disponibles para administración y personal en `/informes/reservas/`
y `/informes/ocupacion/`. La ocupación cuenta solo reservas confirmadas y se calcula como
minutos reservados / minutos disponibles × 100.

Para ejecutar las pruebas:

```bash
python manage.py test
```

La base de datos es PostgreSQL. Las pruebas de reservas usan una restricción de exclusión de PostgreSQL y se ejecutan contra una base de datos real; SQLite no aplica esa restricción.

## Documentación

- `docs/arquitectura.md` — arquitectura modular.
- `docs/modelo-datos.md` — modelo entidad-relación y relacional.
- `docs/prototipos.md` — inventario de pantallas y navegación.
- `prototypes/` — prototipo navegable en HTML y CSS.

Los documentos de planificación y los informes académicos se entregan en el campus; no se versionan aquí.

## Seguimiento

- Jira: https://padelclub-management.atlassian.net/jira/software/projects/SCRUM/boards/1/backlog
- Repositorio: https://github.com/jcontreras57/padel-manager

## Autor

José Contreras Paños
