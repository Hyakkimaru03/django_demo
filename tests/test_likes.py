import pytest

from apps.blog.models import Comment, Post
from tests.conftest import authenticate

pytestmark = pytest.mark.django_db(transaction=True)


def test_like_then_unlike_post(auth_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    url = f"/api/v1/posts/{post.id}/like/"

    response = auth_client.post(url)
    assert response.status_code == 200, response.data
    assert response.data == {"liked": True, "likes_count": 1}

    # Liking again is idempotent.
    response = auth_client.post(url)
    assert response.data["likes_count"] == 1

    response = auth_client.delete(url)
    assert response.data == {"liked": False, "likes_count": 0}


def test_user_can_like_others_post(api_client, user, other_user):
    post = Post.objects.create(author=user, title="t", body="b")
    client = authenticate(api_client, other_user)
    response = client.post(f"/api/v1/posts/{post.id}/like/")
    assert response.status_code == 200
    assert response.data["liked"] is True


def test_anonymous_cannot_like(api_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    response = api_client.post(f"/api/v1/posts/{post.id}/like/")
    assert response.status_code in (401, 403)


def test_like_a_comment(auth_client, user):
    post = Post.objects.create(author=user, title="t", body="b")
    comment = Comment.objects.create(post=post, author=user, body="c")
    response = auth_client.post(f"/api/v1/comments/{comment.id}/like/")
    assert response.status_code == 200
    assert response.data == {"liked": True, "likes_count": 1}


def test_two_users_like_same_post(api_client, user, other_user):
    post = Post.objects.create(author=user, title="t", body="b")
    authenticate(api_client, user).post(f"/api/v1/posts/{post.id}/like/")
    response = authenticate(api_client, other_user).post(f"/api/v1/posts/{post.id}/like/")
    assert response.data["likes_count"] == 2
