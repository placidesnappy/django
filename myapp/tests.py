from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Post, Profile, Tag


class RelationshipTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="aline", password="secret")

    def test_one_to_one_profile_crud(self):
        # Create profile
        resp = self.client.post(
            reverse("profile_create", args=[self.user.id]),
            {"bio": "Django learner", "location": "Kigali", "birth_date": "2000-01-01"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(hasattr(self.user, "profile"))
        profile = self.user.profile
        self.assertEqual(str(profile), "Profile of aline")

        # Detail
        resp = self.client.get(reverse("profile_detail", args=[profile.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Kigali")

        # Update
        resp = self.client.post(
            reverse("profile_update", args=[profile.pk]),
            {"bio": "Updated bio", "location": "Musanze", "birth_date": "2000-01-01"},
        )
        self.assertEqual(resp.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.location, "Musanze")

        # Delete
        resp = self.client.post(reverse("profile_delete", args=[profile.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Profile.objects.filter(pk=profile.pk).exists())

    def test_one_to_many_and_many_to_many_crud(self):
        # Create tags via view
        resp = self.client.post(reverse("tag_create"), {"name": "django"})
        self.assertEqual(resp.status_code, 302)
        resp = self.client.post(reverse("tag_create"), {"name": "python"})
        self.assertEqual(resp.status_code, 302)

        dj = Tag.objects.get(name="django")
        py = Tag.objects.get(name="python")
        self.assertEqual(str(dj), "django")

        # Create post with ticked tags (tests form.save_m2m())
        resp = self.client.post(
            reverse("post_create", args=[self.user.id]),
            {
                "title": "My First Post",
                "content": "Hello Kigali!",
                "tags": [dj.pk, py.pk],
            },
        )
        self.assertEqual(resp.status_code, 302)
        post = Post.objects.get(title="My First Post")
        self.assertEqual(str(post), "My First Post")
        self.assertEqual(post.author, self.user)
        self.assertEqual(list(post.tags.all()), [dj, py])

        # Verify post_detail renders tags inside content block
        resp = self.client.get(reverse("post_detail", args=[post.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "django")
        self.assertContains(resp, "python")

        # Verify tag_list and tag_detail
        resp = self.client.get(reverse("tag_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "(1 posts)")

        resp = self.client.get(reverse("tag_detail", args=[dj.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "My First Post")

        # Verify post_list, user_list, user_posts, home
        for url in [
            reverse("home"),
            reverse("user_list"),
            reverse("post_list"),
            reverse("user_posts", args=[self.user.id]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)

        # Update post to untick python tag
        resp = self.client.post(
            reverse("post_update", args=[post.pk]),
            {
                "title": "Updated Post",
                "content": "Updated content",
                "tags": [dj.pk],
            },
        )
        self.assertEqual(resp.status_code, 302)
        post.refresh_from_db()
        self.assertEqual(list(post.tags.all()), [dj])

        # Delete post: tag must remain
        resp = self.client.get(reverse("post_delete", args=[post.pk]))
        self.assertEqual(resp.status_code, 200)
        resp = self.client.post(reverse("post_delete", args=[post.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())
        self.assertTrue(Tag.objects.filter(pk=dj.pk).exists())
