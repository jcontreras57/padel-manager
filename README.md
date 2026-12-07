# PadelClub Manager

Proyecto académico de la asignatura Proyecto de Ingeniería de Software (VIU).
Aplicación web para gestionar socios, pistas, entrenadores y reservas de un club de pádel.

## Estado

La arquitectura, el modelo de datos y los prototipos están cerrados (H1–H3).
La Iteración 3 está implementada: autenticación, roles y CRUD de socios y pistas.
El siguiente paso es el circuito de reservas de la Iteración 4.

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

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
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

Para ejecutar las pruebas:

```bash
python manage.py test
```

La configuración local usa SQLite para que el proyecto arranque sin instalar nada más. PostgreSQL está preparado en `.env.example` y se usará en la Iteración 4 para las restricciones de reservas.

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
