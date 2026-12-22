from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AdminLabelTests(TestCase):
    def test_add_labels_and_form_headings(self):
        admin = User.objects.create_superuser("label-review")
        self.client.force_login(admin)

        for model, noun in (
            ("gallery_article", "статью"),
            ("gallery_work", "картину"),
            ("gallery_letter", "обращение"),
            ("gallery_message", "сообщение"),
            ("auth_user", "пользователя"),
            ("auth_group", "группу"),
        ):
            with self.subTest(model=model):
                title = f"Добавить {noun}"
                items = self.client.get(reverse(f"admin:{model}_changelist"))
                form = self.client.get(reverse(f"admin:{model}_add"))
                self.assertContains(items, title)
                self.assertContains(items, f"Выберите {noun} для изменения")
                self.assertContains(form, f"<h1>{title}</h1>", html=True)
                self.assertContains(form, title, count=3)
