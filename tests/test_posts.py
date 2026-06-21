import pytest

from apps.blog.models import Post
from tests.conftest import authenticate

pytestmark = pytest.mark.django_db(transaction=True)

POSTS_URL = "/api/v1/posts/"


def test_anonymous_can_list_posts(api_client, user):
    Post.objects.create(author=user, title="t", body="b")
    response = api_client.get(POSTS_URL)
    assert response.status_code == 200
    assert response.data["total"] == 1


def test_anonymous_can_retrieve_post(api_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    response = api_client.get(f"{POSTS_URL}{post.id}/")
    assert response.status_code == 200
    assert response.data["id"] == post.id


def test_anonymous_cannot_create_post(api_client):
    response = api_client.post(POSTS_URL, {"title": "x", "body": "y"}, format="json")
    assert response.status_code in (401, 403)


def test_authenticated_user_creates_post_with_self_as_author(auth_client, user):
    response = auth_client.post(POSTS_URL, {"title": "Hello", "body": "World"}, format="json")
    assert response.status_code == 201, response.data
    assert response.data["author"]["id"] == user.id
    assert response.data["likes_count"] == 0
    assert response.data["comments_count"] == 0
    assert Post.objects.count() == 1


def test_author_can_update_own_post(auth_client, user):
    post = Post.objects.create(author=user, title="old", body="b")
    response = auth_client.patch(f"{POSTS_URL}{post.id}/", {"title": "new"}, format="json")
    assert response.status_code == 200
    post.refresh_from_db()
    assert post.title == "new"


def test_user_cannot_update_others_post(api_client, user, other_user):
    post = Post.objects.create(author=user, title="t", body="b")
    client = authenticate(api_client, other_user)
    response = client.patch(f"{POSTS_URL}{post.id}/", {"title": "hax"}, format="json")
    assert response.status_code == 403


def test_put_is_not_allowed(auth_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    response = auth_client.put(f"{POSTS_URL}{post.id}/", {"title": "x", "body": "y"}, format="json")
    assert response.status_code == 405


def test_author_can_delete_own_post(auth_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    response = auth_client.delete(f"{POSTS_URL}{post.id}/")
    assert response.status_code == 204
    assert Post.objects.count() == 0


def test_user_cannot_delete_others_post(api_client, user, other_user):
    post = Post.objects.create(author=user, title="t", body="b")
    client = authenticate(api_client, other_user)
    response = client.delete(f"{POSTS_URL}{post.id}/")
    assert response.status_code == 403
    assert Post.objects.count() == 1
