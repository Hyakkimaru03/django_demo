"""Write operations. sync_to_async lets these run from adrf's async views
while keeping a normal transaction.atomic (Django has no async one yet)."""

from asgiref.sync import sync_to_async
from django.contrib.contenttypes.models import ContentType
from django.db import models, transaction

from .models import Like


@sync_to_async
def set_like(*, user, obj: models.Model, liked: bool) -> dict:
    """Like (liked=True) or unlike (liked=False) obj. Idempotent."""
    content_type = ContentType.objects.get_for_model(obj.__class__)

    with transaction.atomic():
        if liked:
            Like.objects.get_or_create(
                user=user,
                content_type=content_type,
                object_id=obj.pk,
            )
        else:
            Like.objects.filter(
                user=user,
                content_type=content_type,
                object_id=obj.pk,
            ).delete()

    likes_count = Like.objects.filter(
        content_type=content_type,
        object_id=obj.pk,
    ).count()

    return {"liked": liked, "likes_count": likes_count}
