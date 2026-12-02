# Prototipos de interfaz de PadelClub Manager

**Autor:** José Contreras Paños  
**Asignatura:** Proyecto de Ingeniería de Software (VIU)  
**Iteración:** 2 — Diseño  
**Historia:** H3 — Preparar prototipos de interfaz  
**Fecha:** 02/12/2026

---

## 1. Qué hay y cómo se abre

He preparado un prototipo navegable en HTML y CSS estático. No tiene backend ni base de datos: los datos son ficticios y sirven para revisar la navegación, los campos y las acciones antes de implementar el circuito real.

Para verlo, abre:

```text
prototypes/index.html
```

Desde el panel se puede navegar con el menú lateral. El selector «Ver como» cambia el rol simulado (Administrador, Personal, Socio o Entrenador) y oculta las opciones que no corresponden. Es una ayuda del prototipo, no una seguridad real.

## 2. Alcance

El prototipo cubre el circuito principal del club y los CRUD del prototipo del 20 %:

- Acceso y panel.
- Disponibilidad de pistas.
- Reservas: listado, alta y detalle.
- Socios: listado, búsqueda y alta/edición.
- Pistas: listado y alta/edición.
- Entrenadores: listado y alta/edición con disponibilidad.
- Informes de reservas y ocupación.
- Configuración del club.
- Auditoría.

No incluye clases, torneos ni pagos, porque quedan fuera de esta entrega. Tampoco incluye la lógica real de permisos ni el envío de formularios.

## 3. Inventario de pantallas

| Pantalla | Archivo | Para qué | Roles |
|---|---|---|---|
| Acceso | `login.html` | Iniciar sesión | Todos |
| Panel | `index.html` | Resumen del día, alertas y accesos rápidos | Todos |
| Disponibilidad | `disponibilidad.html` | Ver franjas libres por pista y día | Todos |
| Reservas | `reservas.html` | Listar y filtrar reservas | Admin, personal, socio |
| Nueva reserva | `reserva-form.html` | Crear una reserva | Admin, personal, socio |
| Detalle de reserva | `reserva-detalle.html` | Ver estado, datos y actividad | Admin, personal, socio |
| Socios | `socios.html` | Buscar y listar socios | Admin, personal |
| Socio | `socio-form.html` | Alta y edición de socio | Admin, personal |
| Pistas | `pistas.html` | Listar pistas y estado | Admin, personal |
| Pista | `pista-form.html` | Alta y edición de pista | Admin, personal |
| Entrenadores | `entrenadores.html` | Listar entrenadores | Admin, personal |
| Entrenador | `entrenador-form.html` | Alta, edición y disponibilidad | Admin, personal |
| Informes | `informes.html` | Reservas y ocupación | Admin, personal |
| Configuración | `configuracion.html` | Datos y parámetros del club | Admin |
| Auditoría | `auditoria.html` | Consultar operaciones | Admin |

## 4. Navegación

```mermaid
flowchart LR
    login["Acceso"] --> panel["Panel"]
    panel --> disponibilidad["Disponibilidad"]
    panel --> reservas["Reservas"]
    panel --> socios["Socios"]
    panel --> pistas["Pistas"]
    panel --> entrenadores["Entrenadores"]
    panel --> informes["Informes"]
    panel --> configuracion["Configuración"]
    panel --> auditoria["Auditoría"]
    disponibilidad --> nueva["Nueva reserva"]
    reservas --> nueva
    nueva --> detalle["Detalle de reserva"]
    socios --> socio["Alta / edición de socio"]
    pistas --> pista["Alta / edición de pista"]
    entrenadores --> entrenador["Alta / edición de entrenador"]
```

## 5. Qué se ha representado en cada pantalla

### Acceso

- Correo y contraseña.
- Botón de entrada.
- Aviso de que es un prototipo estático.

### Panel

- Contadores de socios, pistas, reservas y ocupación.
- Aviso de reservas pendientes.
- Tabla de reservas del día.
- Ocupación por pista.
- Accesos rápidos a los alta principales.

### Disponibilidad

- Fecha y filtro por pista.
- Leyenda de libre, ocupada y pendiente.
- Rejilla de franjas por pista.
- Enlace desde una franja libre al alta de reserva.

### Reservas

- Filtros por fecha, estado y pista.
- Tabla con fecha, hora, pista, socio y estado.
- Estados: pendiente, confirmada, cancelada y caducada.
- Acceso al detalle.

### Nueva reserva

- Socio, pista, fecha, hora de inicio y fin.
- Observaciones.
- Resumen de la reserva.
- Aviso del plazo de confirmación.
- Botones de crear y cancelar.

### Detalle de reserva

- Estado y datos principales.
- Fecha de creación y caducidad.
- Acciones de confirmar y cancelar.
- Línea temporal y tabla de actividad.

### Socios

- Búsqueda por nombre, DNI o número.
- Filtro por estado.
- Tabla con número, nombre, teléfono, correo, alta y estado.
- Acciones de editar y desactivar.

### Socio

- Datos personales.
- Contacto.
- Número de socio, fecha de alta y estado.
- Notas.
- Validación visual de campos obligatorios.

### Pistas

- Nombre, tipo, superficie y próxima reserva.
- Estado: activa, mantenimiento o inactiva.
- Acciones de editar y desactivar.

### Pista

- Nombre, tipo, superficie, estado y observaciones.
- Aviso de que una pista inactiva no admite reservas nuevas.

### Entrenadores

- Nombre, titulación, especialidad, disponibilidad y estado.
- Acciones de editar y desactivar.

### Entrenador

- Datos personales y profesionales.
- Disponibilidad semanal representada con mañana y tarde.
- Estado.

### Informes

- Filtros por periodo y pista.
- Totales de reservas, ocupación y cancelaciones.
- Tabla por pista.
- Barras de ocupación.
- Fórmula de ocupación documentada.

### Configuración

- Datos del club.
- Horario de apertura y cierre.
- Duración de franja.
- Plazo de confirmación.
- Antelación máxima.

### Auditoría

- Filtros por fecha, entidad y acción.
- Tabla con fecha, usuario, acción, entidad y resultado.
- Solo visible para administración.

## 6. Roles

El selector «Ver como» permite comprobar la navegación con cuatro perfiles:

- **Administrador:** todo.
- **Personal:** operación, socios, pistas, entrenadores e informes; sin configuración ni auditoría.
- **Socio:** panel, disponibilidad y sus reservas; sin gestión.
- **Entrenador:** panel y disponibilidad; sin gestión.

En el prototipo, el cambio de rol solo oculta opciones del menú. La autorización real se implementará en las vistas de Django y se probará con permisos y objetos.

## 7. Cobertura y límites

- 15 pantallas, incluyendo acceso, panel, disponibilidad, reservas, CRUD de socios, pistas y entrenadores, informes, configuración y auditoría.
- Cubre el 100 % de las pantallas previstas para el prototipo del 20 % y más del 50 % del producto.
- Los datos son ficticios.
- No hay backend, envío de formularios ni persistencia.
- El selector de rol es una simulación visual.
- Las fechas y horas son estáticas.

## 8. Revisión

Antes de implementar, revisar:

- [ ] La navegación permite completar el flujo de reserva.
- [ ] Los CRUD de socios y pistas tienen listado, alta y edición.
- [ ] Los roles ocultan las opciones que no corresponden.
- [ ] Los estados de reserva se distinguen.
- [ ] Los campos y acciones son suficientes para implementar las plantillas.
- [ ] La configuración del club y los informes están representados.

## 9. Relación con Django

Los archivos están en `prototypes/`, separados del futuro proyecto Django. La idea es reutilizar la estructura, los estilos y los formularios como base de las plantillas de la Iteración 3, cambiando los datos estáticos por variables de Django.

No se ha creado todavía ninguna vista Django ni se ha conectado el prototipo a PostgreSQL.
