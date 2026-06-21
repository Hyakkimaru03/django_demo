from adrf import viewsets
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response

from . import selectors, services
from .filters import CommentFilter, EnumOrderingFilter, PostFilter, SearchFilter
from .permissions import IsAuthorOrReadOnly
from .serializers import CommentSerializer, LikeResultSerializer, PostSerializer

_LIKE_EXAMPLES = [
    OpenApiExample("Liked", value={"liked": True, "likes_count": 4}, response_only=True),
    OpenApiExample("Unliked", value={"liked": False, "likes_count": 3}, response_only=True),
]


class AnnotatedAsyncModelViewSet(viewsets.ModelViewSet):
    """ModelViewSet that re-reads writes through the annotated queryset so the
    create/update response carries the count annotations.

    Full-replacement PUT is disabled; edits go through PATCH.
    """

    # drop PUT — posts/comments are edited via PATCH only
    http_method_names = [m for m in viewsets.ModelViewSet.http_method_names if m != "put"]

    async def perform_acreate(self, serializer):
        await serializer.asave(author=self.request.user)
        await self._reload_with_annotations(serializer)

    async def perform_aupdate(self, serializer):
        await serializer.asave()
        await self._reload_with_annotations(serializer)

    async def _reload_with_annotations(self, serializer):
        serializer.instance = await self.get_queryset().aget(pk=serializer.instance.pk)


@extend_schema(tags=["posts"])
class PostViewSet(AnnotatedAsyncModelViewSet):
    """Posts: read for anyone, write for the author only.

    Filter by author/date, order by created_at/likes_count/comments_count/title,
    search title/body.
    """

    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    filter_backends = [
        DjangoFilterBackend,
        EnumOrderingFilter,
        SearchFilter,
    ]
    filterset_class = PostFilter
    ordering_fields = ["created_at", "likes_count", "comments_count", "title"]
    ordering = ["-created_at"]
    search_fields = ["title", "body"]

    def get_queryset(self):
        return selectors.post_list_queryset()

    @extend_schema(
        summary="Like or unlike a post",
        description="POST to like, DELETE to remove your like. Idempotent.",
        request=None,
        responses={200: OpenApiResponse(LikeResultSerializer, examples=_LIKE_EXAMPLES)},
        tags=["likes"],
    )
    @action(detail=True, methods=["post", "delete"], permission_classes=[IsAuthenticated])
    async def like(self, request: Request, **kwargs) -> Response:
        post = await self.aget_object()
        result = await services.set_like(
            user=request.user, obj=post, liked=request.method == "POST"
        )
        return Response(LikeResultSerializer(result).data)


@extend_schema(tags=["comments"])
class CommentViewSet(AnnotatedAsyncModelViewSet):
    """Comments and one-level replies (set `parent_id` to reply). Author-only writes."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    filter_backends = [DjangoFilterBackend, EnumOrderingFilter]
    filterset_class = CommentFilter
    ordering_fields = ["created_at", "likes_count", "replies_count"]
    ordering = ["created_at"]

    def get_queryset(self):
        return selectors.comment_list_queryset()

    @extend_schema(
        summary="Like or unlike a comment",
        description="POST to like, DELETE to remove your like. Idempotent.",
        request=None,
        responses={200: OpenApiResponse(LikeResultSerializer, examples=_LIKE_EXAMPLES)},
        tags=["likes"],
    )
    @action(detail=True, methods=["post", "delete"], permission_classes=[IsAuthenticated])
    async def like(self, request: Request, **kwargs) -> Response:
        comment = await self.aget_object()
        result = await services.set_like(
            user=request.user, obj=comment, liked=request.method == "POST"
        )
        return Response(LikeResultSerializer(result).data)
