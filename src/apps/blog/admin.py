from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline

from .models import Comment, Like, Post


class LikeInline(GenericTabularInline):
    model = Like
    extra = 0
    raw_id_fields = ("user",)
    readonly_fields = ("created_at",)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "created_at")
    list_display_links = ("id", "title")
    list_filter = ("created_at", "author")
    search_fields = ("title", "body", "author__username")
    raw_id_fields = ("author",)
    date_hierarchy = "created_at"
    inlines = [LikeInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "author", "parent", "created_at")
    list_display_links = ("id",)
    list_filter = ("created_at",)
    search_fields = ("body", "author__username")
    raw_id_fields = ("post", "author", "parent")
    date_hierarchy = "created_at"
    inlines = [LikeInline]


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "content_type", "object_id", "created_at")
    list_display_links = ("id",)
    list_filter = ("content_type", "created_at")
    raw_id_fields = ("user",)
