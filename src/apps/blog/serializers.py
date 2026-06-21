from adrf import serializers as aserializers
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Comment, Post

User = get_user_model()


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username"]
        read_only_fields = fields


class PostSerializer(aserializers.ModelSerializer):
    # author comes from the request; the counts come from the selector
    # annotations (with a direct count as fallback for freshly saved objects).
    author = AuthorSerializer(read_only=True)
    likes_count = serializers.SerializerMethodField(help_text="Number of likes on the post.")
    comments_count = serializers.SerializerMethodField(
        help_text="Total comments on the post, counting both top-level comments and replies."
    )

    class Meta:
        model = Post
        fields = [
            "id",
            "author",
            "title",
            "body",
            "created_at",
            "updated_at",
            "likes_count",
            "comments_count",
        ]
        read_only_fields = [
            "id",
            "author",
            "created_at",
            "updated_at",
            "likes_count",
            "comments_count",
        ]

    def get_likes_count(self, obj: Post) -> int:
        count = getattr(obj, "likes_count", None)
        return count if count is not None else obj.likes.count()

    def get_comments_count(self, obj: Post) -> int:
        count = getattr(obj, "comments_count", None)
        return count if count is not None else obj.comments.count()


class CommentSerializer(aserializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    post_id = serializers.PrimaryKeyRelatedField(
        source="post",
        queryset=Post.objects.all(),
        help_text="Id of the post being commented on.",
    )
    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Comment.objects.all(),
        required=False,
        allow_null=True,
        help_text="Id of the comment being replied to (omit for a top-level comment).",
    )
    likes_count = serializers.SerializerMethodField(help_text="Number of likes on the comment.")
    replies_count = serializers.SerializerMethodField(
        help_text="Number of direct replies to the comment."
    )

    class Meta:
        model = Comment
        fields = [
            "id",
            "post_id",
            "parent_id",
            "author",
            "body",
            "created_at",
            "updated_at",
            "likes_count",
            "replies_count",
        ]
        read_only_fields = [
            "id",
            "author",
            "created_at",
            "updated_at",
            "likes_count",
            "replies_count",
        ]

    def get_fields(self) -> dict:
        fields = super().get_fields()
        # post/parent are set at creation only
        if self.instance is not None:
            fields["post_id"].read_only = True
            fields["parent_id"].read_only = True
        return fields

    def get_likes_count(self, obj: Comment) -> int:
        count = getattr(obj, "likes_count", None)
        return count if count is not None else obj.likes.count()

    def get_replies_count(self, obj: Comment) -> int:
        count = getattr(obj, "replies_count", None)
        return count if count is not None else obj.replies.count()

    def validate(self, attrs: dict) -> dict:
        parent = attrs.get("parent")
        post = attrs.get("post") or (self.instance.post if self.instance else None)
        if parent is not None:
            if post is not None and parent.post_id != post.id:
                raise serializers.ValidationError(
                    {"parent": "A reply must belong to the same post as its parent comment."}
                )
            # only one level of nesting
            if parent.parent_id is not None:
                raise serializers.ValidationError(
                    {"parent": "You can only reply to a top-level comment."}
                )
        return attrs


class LikeResultSerializer(serializers.Serializer):
    liked = serializers.BooleanField(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
