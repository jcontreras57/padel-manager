from .models import AuditLog


def log_event(*, actor, action, entity, object_id, changes=None, result="OK", ip_address=None):
    """Registra una operación relevante. No guarda datos sensibles."""
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity=entity,
        object_id=str(object_id),
        changes=changes or {},
        result=result,
        ip_address=ip_address,
    )
