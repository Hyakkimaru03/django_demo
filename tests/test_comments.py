import pytest

from apps.blog.models import Comment, Post
from tests.conftest import authenticate

pytestmark = pytest.mark.django_db(transaction=True)

COMMENTS_URL = "/api/v1/comments/"


@pytest.fixture
def post(user):
    return Post.objects.create(author=user, title="t", body="b")


def test_authenticated_user_can_comment(auth_client, user, post):
    response = auth_client.post(COMMENTS_URL, {"post_id": post.id, "body": "nice"}, format="json")
    assert response.status_code == 201, response.data
    assert response.data["author"]["id"] == user.id
    assert response.data["post_id"] == post.id
    assert response.data["parent_id"] is None


def test_user_can_reply_to_a_comment(auth_client, user, other_user, post):
    parent = Comment.objects.create(post=post, author=other_user, body="parent")
    response = auth_client.post(
        COMMENTS_URL,
        {"post_id": post.id, "parent_id": parent.id, "body": "reply"},
        format="json",
    )
    assert response.status_code == 201, response.data
    assert response.data["parent_id"] == parent.id


def test_reply_parent_must_belong_to_same_post(auth_client, user):
    post1 = Post.objects.create(author=user, title="1", body="b")
    post2 = Post.objects.create(author=user, title="2", body="b")
    parent = Comment.objects.create(post=post1, author=user, body="parent")
    response = auth_client.post(
        COMMENTS_URL,
        {"post_id": post2.id, "parent_id": parent.id, "body": "reply"},
        format="json",
    )
    assert response.status_code == 400


def test_cannot_reply_to_a_reply(auth_client, user, other_user, post):
    top = Comment.objects.create(post=post, author=other_user, body="top")
    reply = Comment.objects.create(post=post, author=other_user, parent=top, body="reply")
    response = auth_client.post(
        COMMENTS_URL,
        {"post_id": post.id, "parent_id": reply.id, "body": "nested"},
        format="json",
    )
    assert response.status_code == 400


def test_anonymous_cannot_comment(api_client, post):
    response = api_client.post(COMMENTS_URL, {"post_id": post.id, "body": "x"}, format="json")
    assert response.status_code in (401, 403)


def test_only_author_can_edit_comment(api_client, user, other_user, post):
    comment = Comment.objects.create(post=post, author=user, body="mine")
    client = authenticate(api_client, other_user)
    response = client.patch(f"{COMMENTS_URL}{comment.id}/", {"body": "hax"}, format="json")
    assert response.status_code == 403


def test_anonymous_can_list_comments(api_client, user, post):
    Comment.objects.create(post=post, author=user, body="hello")
    response = api_client.get(f"{COMMENTS_URL}?post_id={post.id}")
    assert response.status_code == 200
    assert response.data["total"] == 1
