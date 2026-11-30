# PadelClub Manager

Proyecto académico de la asignatura Proyecto de Ingeniería de Software (VIU).
Aplicación web para gestionar socios, pistas, entrenadores y reservas de un club de pádel.

## Estado

La arquitectura está cerrada (H1). Ahora estoy con el modelo de datos (H2) y los prototipos (H3).
Todavía no hay código de la aplicación; la implementación empieza en la Iteración 3.

## Diseño

- Monolito modular con 12 apps de Django.
- PostgreSQL para integridad y concurrencia.
- Usuario personalizado con roles ADMIN, STAFF, MEMBER y COACH.
- Reservas con restricción de exclusión para evitar solapamientos.

La arquitectura completa está en `docs/arquitectura.md`.

## Tecnologías previstas

- Python y Django
- PostgreSQL
- HTML, CSS y JavaScript
- Git y GitHub
- Jira para el seguimiento

## Documentación

- `docs/arquitectura.md` — arquitectura modular.
- `docs/Planificacion_1.docx` — planificación de la Iteración 2.
- `docs/Planificacion_1.pdf` — versión en PDF.

## Seguimiento

- Jira: https://padelclub-management.atlassian.net/jira/software/projects/SCRUM/boards/1/backlog
- Repositorio: https://github.com/jcontreras57/padel-manager

## Autor

José Contreras Paños
