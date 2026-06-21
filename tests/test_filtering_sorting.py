from datetime import UTC, date, datetime

import pytest
from django.contrib.contenttypes.models import ContentType

from apps.blog.models import Comment, Like, Post

pytestmark = pytest.mark.django_db(transaction=True)

POSTS_URL = "/api/v1/posts/"


def test_filter_posts_by_author_id(api_client, user, other_user):
    Post.objects.create(author=user, title="a", body="b")
    Post.objects.create(author=other_user, title="c", body="d")
    response = api_client.get(f"{POSTS_URL}?author_id={user.id}")
    assert response.status_code == 200
    assert response.data["total"] == 1
    assert response.data["data"][0]["author"]["id"] == user.id


def test_filter_posts_by_created_date_range(api_client, user):
    older = Post.objects.create(author=user, title="old", body="b")
    # bypass auto_now_add to pin specific timestamps
    Post.objects.filter(pk=older.pk).update(created_at=datetime(2026, 6, 1, 12, 0, tzinfo=UTC))
    recent = Post.objects.create(author=user, title="new", body="b")
    Post.objects.filter(pk=recent.pk).update(created_at=datetime(2026, 6, 21, 23, 30, tzinfo=UTC))

    # a single day is after == before; the whole 21 June is included despite the
    # late timestamp (no off-by-one)
    on_day = api_client.get(
        f"{POSTS_URL}?created_after={date(2026, 6, 21)}&created_before={date(2026, 6, 21)}"
    )
    assert on_day.data["total"] == 1
    assert on_day.data["data"][0]["id"] == recent.id

    before = api_client.get(f"{POSTS_URL}?created_before={date(2026, 6, 1)}")
    assert before.data["total"] == 1
    assert before.data["data"][0]["id"] == older.id

    after = api_client.get(f"{POSTS_URL}?created_after={date(2026, 6, 21)}")
    assert after.data["total"] == 1
    assert after.data["data"][0]["id"] == recent.id


def test_order_posts_by_likes_count(api_client, user, other_user):
    Post.objects.create(author=user, title="p1", body="b")
    p2 = Post.objects.create(author=user, title="p2", body="b")
    content_type = ContentType.objects.get_for_model(Post)
    Like.objects.create(user=user, content_type=content_type, object_id=p2.id)
    Like.objects.create(user=other_user, content_type=content_type, object_id=p2.id)

    response = api_client.get(f"{POSTS_URL}?ordering=-likes_count")
    assert response.status_code == 200
    assert response.data["data"][0]["id"] == p2.id
    assert response.data["data"][0]["likes_count"] == 2


def test_order_posts_by_comments_count(api_client, user):
    p1 = Post.objects.create(author=user, title="p1", body="b")
    Post.objects.create(author=user, title="p2", body="b")
    Comment.objects.create(post=p1, author=user, body="c")

    response = api_client.get(f"{POSTS_URL}?ordering=-comments_count")
    assert response.data["data"][0]["id"] == p1.id
    assert response.data["data"][0]["comments_count"] == 1


def test_order_posts_by_title(api_client, user):
    Post.objects.create(author=user, title="banana", body="b")
    Post.objects.create(author=user, title="apple", body="b")
    response = api_client.get(f"{POSTS_URL}?ordering=title")
    titles = [p["title"] for p in response.data["data"]]
    assert titles == ["apple", "banana"]


def test_pagination_limit_offset(api_client, user):
    for i in range(15):
        Post.objects.create(author=user, title=f"t{i}", body="b")

    first = api_client.get(POSTS_URL)
    assert first.data["total"] == 15
    assert first.data["limit"] == 10
    assert first.data["offset"] == 0
    assert len(first.data["data"]) == 10

    second = api_client.get(f"{POSTS_URL}?offset=10")
    assert second.data["offset"] == 10
    assert len(second.data["data"]) == 5
