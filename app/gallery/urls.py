from django.urls import path

from .views import catalog, visitor

urlpatterns = [
    path("", catalog.home),
    path("painting/<int:pk>/", catalog.painting),
    path("image/<int:pk>/", catalog.image),
    path("document/<str:kind>/<int:pk>/", catalog.document),
    path("collection/<str:mode>/", catalog.collection),
    path("journal/", catalog.journal),
    path("journal/<int:pk>/", catalog.journal),
    path("chat/", visitor.chat),
    path("chat/<int:pk>/", visitor.chat),
    path("login/", visitor.account, {"mode": "login"}, name="visitor-login"),
    path("logout/", visitor.signout),
    path("activate/<int:pk>/<str:token>/", visitor.activate),
] + [
    path(f"{mode}/", visitor.account, {"mode": mode})
    for mode in ("signup", "mail", "profile", "feedback")
]
