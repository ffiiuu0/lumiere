from uuid import uuid4

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class Inbox(BaseEmailBackend):
    """Сохраняет письма в файлы, когда SMTP не настроен."""

    def send_messages(self, messages):
        folder = settings.DATA / "mail"
        folder.mkdir(exist_ok=True)
        for mail in messages:
            text = f"{', '.join(mail.to)}\n{mail.subject}\n{mail.body}"
            (folder / f"{uuid4()}.txt").write_text(text, encoding="utf-8")
        return len(messages)
