# PadelClub Manager

Proyecto académico de la asignatura Proyecto de Ingeniería de Software (VIU).
Aplicación web para gestionar socios, pistas, entrenadores y reservas de un club de pádel.

## Estado

La arquitectura, el modelo de datos y los prototipos están cerrados (H1–H3).
Ahora cierro la Iteración 2 y empiezo la Iteración 3.
Todavía no hay código de la aplicación; la implementación empieza en la Iteración 3.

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
