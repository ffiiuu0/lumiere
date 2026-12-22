from smtplib import SMTPException

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator as tokens
from django.core.cache import cache
from django.core.mail import send_mail
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from ..forms import ChatForm, Feedback, Signup
from ..models import Message


def deliver(request,subject,text,to):
    try:
        send_mail(subject,text,settings.DEFAULT_FROM_EMAIL,[to])
    except (OSError,SMTPException):
        messages.warning(request,"Не удалось отправить письмо. Проверьте подключение к SMTP.")


def confirm(request,user):
    url=request.build_absolute_uri(f"/activate/{user.pk}/{tokens.make_token(user)}/")
    deliver(request,"LUMIÈRE — подтверждение регистрации","Подтвердите адрес по ссылке:\n"+url,user.email)


def activate(request,pk,token):
    user=get_object_or_404(User,pk=pk,is_active=False,last_login=None,is_staff=False,is_superuser=False)
    if user.email and user.email==user.username and tokens.check_token(user,token):
        user.is_active=True
        user.save(update_fields=["is_active"])
        login(request,user)
        return redirect("/profile/")
    messages.error(request,"Ссылка подтверждения недействительна. Напишите в музей, чтобы восстановить доступ.")
    return redirect("/feedback/")


def account(request,mode):
    titles={"signup":"Регистрация","login":"Вход","profile":"Личный кабинет","feedback":"Письмо в музей","mail":"Проверьте почту"}
    data=request.POST if request.method=="POST" else None
    form=None
    if data is not None and mode != "login":
        key=f"{mode}:{request.META.get('REMOTE_ADDR')}"
        cache.add(key,0,60)
        if cache.incr(key)>15:
            return HttpResponse("Слишком много попыток. Повторите через минуту.",status=429)
    if mode=="profile" and not request.user.is_authenticated:
        return redirect("/login/")
    if mode=="signup":
        form=Signup(data)
        if form.is_valid():
            user=form.save(commit=False)
            user.is_active=False
            user.email=user.username
            user.save()
            confirm(request,user)
            return redirect("/mail/")
    if mode=="login":
        if data is not None:
            data=data.copy()
            data["username"]=data.get("username","").lower()
        form=AuthenticationForm(request,data=data)
        form.fields["username"].label="Электронная почта или логин"
        if form.is_valid():
            login(request,form.get_user())
            if request.GET.get("next")=="/chat/":
                return redirect("/chat/")
            return redirect("/profile/")
    if mode=="feedback":
        form=Feedback(data,request.FILES,initial={"email":getattr(request.user,"email","")})
        if form.is_valid():
            letter=form.save()
            deliver(request,"Обращение в музей",letter.email+"\n"+letter.body,settings.MUSEUM_TO)
            messages.success(request,"Обращение сохранено. Спасибо за письмо!")
            return redirect("/feedback/")
    return render(request,"visitor/account.html",dict(mode=mode,title=titles[mode],form=form))


@require_POST
def signout(request):
    logout(request)
    return redirect("/")


@login_required
@never_cache
def chat(request,pk=None):
    staff=request.user.has_perm("gallery.add_message") and request.user.has_perm("gallery.view_message")
    if pk and not staff:
        raise Http404
    visitor=get_object_or_404(User,pk=pk) if pk else request.user
    thread = Message.objects.filter(visitor=visitor)
    thread_context = {"thread": thread, "responding": pk is not None}
    if request.GET.get("partial"):
        return render(request, "visitor/thread.html", thread_context)
    form=ChatForm(request.POST if request.method=="POST" else None)
    if form.is_valid():
        message=form.save(commit=False)
        message.visitor=visitor
        message.guide=bool(pk)
        message.save()
        return redirect(request.path)
    visitors=User.objects.filter(message__isnull=False).distinct() if staff else []
    return render(request, "visitor/chat.html", {
        **thread_context,
        "form": form,
        "visitors": visitors,
        "recipient": visitor if pk else None,
    })
