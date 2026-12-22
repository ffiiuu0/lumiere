from unittest.mock import patch

from django.contrib.auth.models import Group, Permission, User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Article, Letter, Message, Work
from .security import ACCOUNT_LIMIT, IP_LIMIT, LOGIN_WINDOW


class AdminSecurityTests(TestCase):
    def setUp(self):
        self.password = "Museum-test-Password!42"
        self.owner = User.objects.create_superuser("museum-owner", password=self.password)
        self.visitor = User.objects.create_user("museum-visitor", password=self.password)
        self.staff = User.objects.create_user("museum-staff", password=self.password, is_staff=True)

    def test_staff_authorization_is_checked_on_the_server(self):
        self.client.post(reverse("visitor-login"), {"username": self.visitor.username,
                                                   "password": self.password})
        self.assertRedirects(self.client.get(reverse("admin:index")), "/admin/login/?next=/admin/", fetch_redirect_response=False)
        self.assertEqual(self.client.post(reverse("admin:login"), {
            "username": self.visitor.username, "password": self.password
        }).status_code, 200)
        for permission in Permission.objects.filter(content_type__app_label="auth"):
            self.staff.user_permissions.add(permission)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("admin:index")), "LUMIÈRE")
        self.assertEqual(self.client.get(reverse("admin:auth_user_change", args=[self.staff.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:auth_user_add")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:auth_group_changelist")).status_code, 403)

    def test_login_limit_is_shared_and_expires(self):
        with patch("gallery.security.time", return_value=LOGIN_WINDOW + 50):
            for attempt in range(ACCOUNT_LIMIT):
                route = reverse("admin:login" if attempt % 2 else "visitor-login")
                response = self.client.post(route, {"username": self.owner.username,
                                                    "password": "incorrect"})
                self.assertEqual(response.status_code, 200)
            for route in [reverse("admin:login"), reverse("visitor-login")]:
                response = self.client.post(route, {"username": self.owner.username,
                                                    "password": self.password},
                                            REMOTE_ADDR="192.0.2.1")
                self.assertEqual(response.status_code, 429)
                self.assertEqual(int(response["Retry-After"]), LOGIN_WINDOW - 50)
        with patch("gallery.security.time", return_value=2 * LOGIN_WINDOW):
            response = self.client.post(reverse("admin:login"), {
                "username": self.owner.username, "password": self.password
            })
            self.assertEqual(response.status_code, 302)
            self.assertEqual(self.client.session.get("_auth_user_id"), str(self.owner.pk))

    def test_ip_limit_ignores_client_forwarding_header(self):
        for attempt in range(IP_LIMIT):
            self.client.post(reverse("admin:login"), {"username": f"account-{attempt}"})
        response = self.client.post(reverse("admin:login"), {
            "username": self.owner.username, "password": self.password
        }, HTTP_X_FORWARDED_FOR="192.0.2.1")
        self.assertEqual(response.status_code, 429)

    def test_admin_can_delete_catalog_entries_without_deleting_articles(self):
        self.client.force_login(self.owner)
        article = Article.objects.get()
        work = article.work
        self.assertEqual(self.client.get(reverse("admin:gallery_work_delete", args=[work.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse("admin:gallery_work_delete", args=[work.pk]),
                                          {"post": "yes"}).status_code, 302)
        self.assertFalse(Work.objects.filter(pk=work.pk).exists())
        article.refresh_from_db()
        self.assertIsNone(article.work)
        self.assertContains(self.client.get(f"/journal/{article.pk}/"), article.title)

        letter = Letter.objects.create(email="visitor@example.org", body="Museum question")
        message = Message.objects.create(visitor=self.visitor, body="Museum chat")
        group = Group.objects.create(name="Museum group")
        for model, route, obj in (
            (Article, "gallery_article", article),
            (Letter, "gallery_letter", letter),
            (Message, "gallery_message", message),
            (Group, "auth_group", group),
            (User, "auth_user", self.visitor),
        ):
            response = self.client.post(reverse(f"admin:{route}_delete", args=[obj.pk]),
                                        {"post": "yes"})
            self.assertEqual(response.status_code, 302, route)
            self.assertFalse(model.objects.filter(pk=obj.pk).exists(), route)

    def test_admin_deletion_requires_permission_csrf_and_keeps_current_owner(self):
        work = Work.objects.first()
        route = reverse("admin:gallery_work_delete", args=[work.pk])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(route, {"post": "yes"}).status_code, 403)

        protected_client = Client(enforce_csrf_checks=True)
        protected_client.force_login(self.owner)
        self.assertEqual(protected_client.post(route, {"post": "yes"}).status_code, 403)
        self.assertTrue(Work.objects.filter(pk=work.pk).exists())
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(reverse("admin:auth_user_delete", args=[self.owner.pk]),
                                          {"post": "yes"}).status_code, 403)
        self.client.post(reverse("admin:auth_user_changelist"), {
            "post": "yes", "action": "delete_selected", "_selected_action": [self.owner.pk],
        })
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

