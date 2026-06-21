import datetime as dt

from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework.filters import OrderingFilter as DRFOrderingFilter
from rest_framework.filters import SearchFilter as DRFSearchFilter

from .models import Comment, Post


class EnumOrderingFilter(DRFOrderingFilter):
    """Expose the view's ordering_fields (and their ``-desc`` variants) as an
    OpenAPI enum, so Swagger renders a dropdown instead of a free-text box."""

    def get_schema_operation_parameters(self, view):
        params = super().get_schema_operation_parameters(view)
        fields = getattr(view, "ordering_fields", None) or []
        if fields and fields != "__all__":
            choices = [value for field in fields for value in (field, f"-{field}")]
            for param in params:
                if param.get("name") == self.ordering_param:
                    param["schema"] = {"type": "string", "enum": choices}
                    param.pop("description", None)
        return params


class SearchFilter(DRFSearchFilter):
    """Drop the generic "A search term." boilerplate from the schema."""

    def get_schema_operation_parameters(self, view):
        params = super().get_schema_operation_parameters(view)
        for param in params:
            if param.get("name") == self.search_param:
                param.pop("description", None)
        return params


class CreatedAtFilterMethods:
    """Day-granular, inclusive, index-friendly created_at filtering.

    Each bound is a timezone-aware half-open datetime, so comparisons hit the
    indexed ``created_at`` column directly (sargable) — unlike
    ``DATE(created_at) = ...``, which a btree index can't satisfy.
    """

    @staticmethod
    def _start_of_day(value: dt.date) -> dt.datetime:
        return timezone.make_aware(dt.datetime.combine(value, dt.time.min))

    def filter_created_after(self, queryset, name, value):
        return queryset.filter(created_at__gte=self._start_of_day(value))

    def filter_created_before(self, queryset, name, value):
        # inclusive of the whole `value` day; a single day is after == before
        return queryset.filter(created_at__lt=self._start_of_day(value) + dt.timedelta(days=1))


class PostFilter(CreatedAtFilterMethods, filters.FilterSet):
    """Filter posts by author id and creation-date range."""

    author_id = filters.NumberFilter(field_name="author_id")
    created_after = filters.DateFilter(method="filter_created_after")
    created_before = filters.DateFilter(method="filter_created_before")

    class Meta:
        model = Post
        fields = ["author_id", "created_after", "created_before"]


class CommentFilter(CreatedAtFilterMethods, filters.FilterSet):
    """Filter comments by post, author, parent and creation-date range."""

    post_id = filters.NumberFilter(field_name="post_id")
    author_id = filters.NumberFilter(field_name="author_id")
    parent_id = filters.NumberFilter(field_name="parent_id")
    top_level = filters.BooleanFilter(field_name="parent", lookup_expr="isnull")
    created_after = filters.DateFilter(method="filter_created_after")
    created_before = filters.DateFilter(method="filter_created_before")

    class Meta:
        model = Comment
        fields = [
            "post_id",
            "author_id",
            "parent_id",
            "top_level",
            "created_after",
            "created_before",
        ]
