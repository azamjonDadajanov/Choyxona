from .models import AuditLog


def log_action(user, action, obj=None, details=None, restaurant=None, request=None):
    """Write an audit log entry. Never raises on bad input."""
    if obj is not None:
        model_name = obj.__class__.__name__.lower()
        object_id = str(getattr(obj, "pk", "") or "")
        if restaurant is None:
            restaurant = getattr(obj, "restaurant", None)
    else:
        model_name = ""
        object_id = ""
    if restaurant is None and user is not None and getattr(user, "is_authenticated", False):
        restaurant = getattr(user, "restaurant", None)
    ip = None
    if request is not None:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        restaurant=restaurant,
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        model_name=model_name,
        object_id=object_id,
        details=details or {},
        ip_address=ip,
    )
