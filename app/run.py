import os
import secrets
import socket
import traceback
import sys
from pathlib import Path

def report_error(kind, error, tb):
    traceback.print_exception(kind, error, tb)
    try:
        log = Path(__file__).resolve().parents[1] / "startup-error.txt"
        with log.open("w", encoding="utf-8") as stream:
            traceback.print_exception(kind, error, tb, file=stream)
        print("See startup-error.txt")
    except OSError:
        pass

sys.excepthook = report_error
import django
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.conf import settings
from waitress import create_server

os.environ.setdefault("DJANGO_SETTINGS_MODULE","museum.settings")


if __name__=="__main__":
    django.setup()
    call_command("migrate",interactive=False)
    if settings.PRODUCTION:
        # До создания приложения: WhiteNoise читает список файлов при запуске.
        call_command("collectstatic",interactive=False,verbosity=0)
    if settings.DEBUG or settings.AMVERA:
        from django.contrib.auth.models import User
        if not User.objects.filter(is_superuser=True).exists():
            password=os.getenv("ADMIN_PASSWORD") or secrets.token_urlsafe(20)
            User.objects.create_superuser("curator","curator@localhost",password)
            (settings.DATA/"admin.txt").write_text("curator\n"+password)
    if settings.DEBUG and settings.EMAIL_HOST=="127.0.0.1" and settings.EMAIL_PORT==1025:
        settings.EMAIL_BACKEND = "gallery.mail.Inbox"
    app=get_wsgi_application()

    port = int(os.getenv("PORT", "8000"))
    options = dict(max_request_body_size=12000000)
    if settings.DEBUG:
        sock = socket.socket()
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        server = create_server(app, sockets=[sock], **options)
        url = f"http://127.0.0.1:{server.effective_port}/"
        print(f"LUMIERE: {url}", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if os.name == "nt":
            try:
                os.startfile(url)
            except OSError:
                print("Open the address above in your browser.")
    elif settings.AMVERA:
        # Порт совпадает с containerPort в amvera.yml. Прокси передаёт схему и IP посетителя.
        server = create_server(app, host="0.0.0.0", port=8000, trusted_proxy="*",
            trusted_proxy_headers="x-forwarded-for x-forwarded-proto", **options)
    else:
        server = create_server(app, host="127.0.0.1", port=port, **options)
    server.run()
