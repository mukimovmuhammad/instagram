from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from notifications.models import Notification
from PIL import Image
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken
from users.models import Block

from hashtags.models import Hashtag

from .models import Comment, Post, PostLike


class PostsAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create(username="author", email="author@example.com")
        cls.viewer = users.create(username="viewer", email="viewer@example.com")
        cls.other = users.create(username="other", email="other@example.com")

    def setUp(self):
        self.post = Post.objects.create(author=self.author, caption="Original")
        self.authenticate(self.author)

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def url(self, name="detail", **kwargs):
        if name not in {"list", "user-list"}:
            kwargs.setdefault("post_id", self.post.pk)
        return reverse(f"posts:{name}", kwargs=kwargs)

    def upload(self, format="PNG", name="test.png"):
        data = BytesIO()
        Image.new("RGB", (8, 8)).save(data, format=format)
        return SimpleUploadedFile(name, data.getvalue(), content_type=f"image/{format.lower()}")

    def test_requires_jwt(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.url("list")).status_code, 401)
        self.assertEqual(self.client.post(self.url("like")).status_code, 401)

    def test_create_text_and_edit_are_owned(self):
        self.assertEqual(self.client.post(self.url("list"), {"caption": "  "}, format="json").status_code, 400)
        response = self.client.post(self.url("list"), {
            "caption": "New post", "author_id": self.other.pk,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        data = response.data["data"]
        self.assertEqual(data["author_id"], self.author.pk)
        self.assertEqual(data["images"], [])
        self.assertEqual(data["hashtags"], [])
        self.assertTrue(data["created_at"].endswith("Z"))

        self.authenticate(self.viewer)
        self.assertEqual(self.client.patch(self.url(), {"caption": "Changed"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(self.url()).status_code, 403)

        self.authenticate(self.author)
        self.assertEqual(self.client.patch(self.url(), {"caption": "  "}, format="json").status_code, 400)
        updated = self.client.patch(self.url(), {"caption": "Changed"}, format="json")
        self.assertEqual(updated.data["data"]["caption"], "Changed")
        self.assertGreater(updated.data["data"]["updated_at"], updated.data["data"]["created_at"])
        self.assertEqual(self.client.delete(self.url()).status_code, 204)
        self.assertEqual(self.client.get(self.url()).status_code, 404)

    def test_images_are_validated_and_available_only_on_visible_posts(self):
        with TemporaryDirectory() as root, override_settings(MEDIA_ROOT=root):
            bad_images = [
                self.upload("GIF", "test.gif"),
                SimpleUploadedFile("invalid.png", b"not an image"),
                SimpleUploadedFile("oversized.png", b"x" * (5 * 1024 * 1024 + 1)),
            ]
            for image in bad_images:
                with self.subTest(image=image.name):
                    response = self.client.post(self.url("images"), {"image": image})
                    self.assertEqual(response.status_code, 400)

            created = self.client.post(self.url("list"), {"image": self.upload()})
            self.assertEqual(created.status_code, 201)
            created_data = created.data["data"]
            self.assertEqual(created_data["caption"], "")
            self.assertEqual(len(created_data["images"]), 1)

            added = self.client.post(self.url("images"), {"image": self.upload("JPEG", "test.jpg")})
            self.assertEqual(added.status_code, 201)
            self.assertEqual(added.data["data"]["post_id"], self.post.pk)
            self.post.refresh_from_db()
            self.assertGreater(self.post.updated_at, self.post.created_at)
            cleared = self.client.patch(self.url(), {"caption": ""}, format="json")
            self.assertEqual(cleared.status_code, 200)
            self.assertEqual(cleared.data["data"]["caption"], "")

            media = added.data["data"]["image"]
            self.authenticate(self.viewer)
            response = self.client.get(media)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["Content-Type"], "image/jpeg")
            response.close()
            self.assertEqual(self.client.post(self.url("images"), {"image": self.upload()}).status_code, 403)
            Block.objects.create(blocker=self.viewer, blocked=self.author)
            self.assertEqual(self.client.get(media).status_code, 404)

            name = self.post.images.get().image.name
            storage = self.post.images.get().image.storage
            self.authenticate(self.author)
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.delete(self.url()).status_code, 204)
            self.assertFalse(storage.exists(name))

    def test_tags_are_returned_and_update_timestamp(self):
        tag = Hashtag.objects.create(name="dushanbe")
        self.post.hashtags.add(tag)
        data = self.client.get(self.url()).data["data"]
        self.assertEqual(data["hashtags"], [{"id": tag.pk, "name": "dushanbe"}])
        self.assertGreater(data["updated_at"], data["created_at"])
        tag.posts.clear()
        data = self.client.get(self.url()).data["data"]
        self.assertEqual(data["hashtags"], [])

    def test_lists_filter_before_paginating_in_newest_first_order(self):
        hidden_post = Post.objects.create(author=self.other, caption="Hidden")
        visible_posts = [Post.objects.create(author=self.author, caption=str(i)) for i in range(20)]
        Block.objects.create(blocker=self.other, blocked=self.viewer)
        self.authenticate(self.viewer)
        response = self.client.get(self.url("list"))
        self.assertEqual(response.data["pagination"]["count"], 21)
        self.assertEqual([row["id"] for row in response.data["data"]], [post.pk for post in reversed(visible_posts)])
        self.assertEqual(self.client.get(response.data["pagination"]["next"]).data["data"][0]["id"], self.post.pk)
        self.assertEqual(self.client.get(self.url("user-list", user_id=self.author.pk)).data["pagination"]["count"], 21)
        self.assertEqual(self.client.get(self.url("user-list", user_id=self.other.pk)).status_code, 404)
        self.assertEqual(self.client.get(self.url(post_id=hidden_post.pk)).status_code, 404)
        self.assertEqual(self.client.post(self.url("like", post_id=hidden_post.pk)).status_code, 404)

    def test_like_is_idempotent_and_notifies_only_on_creation(self):
        self.assertEqual(self.client.post(self.url("like")).status_code, 201)
        self.assertFalse(Notification.objects.exists())
        self.authenticate(self.viewer)
        first = self.client.post(self.url("like"))
        second = self.client.post(self.url("like"))
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(first.data, second.data)
        self.assertEqual(PostLike.objects.filter(post=self.post, user=self.viewer).count(), 1)
        notice = Notification.objects.get()
        self.assertEqual((notice.kind, notice.target_id, notice.recipient_id), ("like", self.post.pk, self.author.pk))
        self.assertEqual(self.client.delete(self.url("like")).status_code, 204)
        self.assertEqual(self.client.delete(self.url("like")).status_code, 204)
        self.assertFalse(PostLike.objects.filter(post=self.post, user=self.viewer).exists())

    def test_comments_filter_both_blocks_and_enforce_parent_and_owner(self):
        self.authenticate(self.viewer)
        self.assertEqual(self.client.post(self.url("comments"), {"text": "  "}, format="json").status_code, 400)
        response = self.client.post(self.url("comments"), {"text": "Hello"}, format="json")
        self.assertEqual(response.status_code, 201)
        comment_id = response.data["data"]["id"]
        self.assertEqual(Notification.objects.get().target_id, self.post.pk)
        other = Comment.objects.create(post=self.post, author=self.other, text="Other")
        self.assertEqual(self.client.get(self.url("comments")).data["data"][0]["id"], other.pk)
        foreign_post = Post.objects.create(author=self.author, caption="Another post")
        self.assertEqual(self.client.delete(self.url("comment-detail", post_id=foreign_post.pk, comment_id=comment_id)).status_code, 404)
        self.assertEqual(self.client.delete(self.url("comment-detail", comment_id=other.pk)).status_code, 403)

        for blocker, blocked in [(self.viewer, self.other), (self.other, self.author)]:
            with self.subTest(blocker=blocker, blocked=blocked):
                block = Block.objects.create(blocker=blocker, blocked=blocked)
                comments = self.client.get(self.url("comments")).data
                self.assertEqual(comments["pagination"]["count"], 1)
                self.assertEqual(comments["data"][0]["id"], comment_id)
                self.assertEqual(self.client.delete(self.url("comment-detail", comment_id=other.pk)).status_code, 404)
                block.delete()

        self.assertEqual(self.client.delete(self.url("comment-detail", comment_id=comment_id)).status_code, 204)

    def test_post_notifications_follow_actor_and_target_visibility(self):
        self.authenticate(self.viewer)
        self.assertEqual(self.client.post(self.url("like")).status_code, 201)
        self.assertEqual(self.client.post(self.url("comments"), {"text": "Hello"}, format="json").status_code, 201)

        self.authenticate(self.author)
        url = "/api/v1/notifications/"
        self.assertEqual(self.client.get(url).data["count"], 2)
        block = Block.objects.create(blocker=self.viewer, blocked=self.author)
        self.assertEqual(self.client.get(url).data["count"], 0)
        block.delete()
        self.assertEqual(self.client.get(url).data["count"], 2)
        self.assertEqual(self.client.delete(self.url()).status_code, 204)
        self.assertEqual(self.client.get(url).data["count"], 0)

    def test_swagger_documents_posts_routes(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        response = self.client.get("/api/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json")
        self.assertEqual(response.status_code, 200)
        schema = response.json()
        paths = schema["paths"]
        self.assertIn("multipart/form-data", paths["/api/v1/posts/"]["post"]["requestBody"]["content"])
        self.assertIn({"jwtAuth": []}, paths["/api/v1/posts/{post_id}/"]["patch"]["security"])
        for path in ("/api/v1/posts/", "/api/v1/users/{user_id}/posts/", "/api/v1/posts/{post_id}/comments/"):
            component = paths[path]["get"]["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
            fields = schema["components"]["schemas"][component.split("/")[-1]]["properties"]
            self.assertEqual(set(fields), {"data", "pagination"})
