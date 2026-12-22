from time import time

from django.db.models import F
from django.http import HttpResponse
from django.utils.crypto import salted_hmac

from .models import LoginAttempt

LOGIN_WINDOW = 15 * 60
ACCOUNT_LIMIT = 8
IP_LIMIT = 30
LOGIN_ROUTES = {"admin:login", "visitor-login"}


def reserve_attempt(scope, identifier, window_end, now, limit):
    key = salted_hmac("gallery.login.limit", f"{scope}:{identifier}", algorithm="sha256").hexdigest()
    counter, created = LoginAttempt.objects.get_or_create(
        key=key, window_end=window_end, defaults={"attempts": 0}
    )
    if scope == "ip" and created:
        LoginAttempt.objects.filter(window_end__lte=now).delete()
    return bool(LoginAttempt.objects.filter(pk=counter.pk, attempts__lt=limit)
                .update(attempts=F("attempts") + 1))


class LimitLoginAttempts:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method != "POST" or request.resolver_match.view_name not in LOGIN_ROUTES:
            return None

        now = int(time())
        window_end = (now // LOGIN_WINDOW + 1) * LOGIN_WINDOW
        address = request.META.get("REMOTE_ADDR") or "unknown"
        username = request.POST.get("username", "").strip().casefold()

        if (reserve_attempt("ip", address, window_end, now, IP_LIMIT)
                and reserve_attempt("account", username, window_end, now, ACCOUNT_LIMIT)):
            return None

        return HttpResponse(
            "Слишком много попыток входа. Попробуйте позже.",
            status=429,
            content_type="text/plain; charset=utf-8",
            headers={"Retry-After": str(window_end - now), "Cache-Control": "no-store"},
        )
