"""Read queries with the count annotations used for serialization and ordering.
distinct=True because annotating two relations in one query inflates the counts.
"""

from django.db.models import Count, QuerySet

from .models import Comment, Post


def post_list_queryset() -> QuerySet[Post]:
    return (
        Post.objects.select_related("author")
        .annotate(
            likes_count=Count("likes", distinct=True),
            comments_count=Count("comments", distinct=True),
        )
        .order_by("-created_at")
    )


def comment_list_queryset() -> QuerySet[Comment]:
    return (
        Comment.objects.select_related("author", "post", "parent")
        .annotate(
            likes_count=Count("likes", distinct=True),
            replies_count=Count("replies", distinct=True),
        )
        .order_by("created_at")
    )
