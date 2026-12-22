from django.db import models
from django.contrib.auth.models import User
from django.templatetags.static import static
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError


def limit(file):
    if file.size > 10 * 1024**2:
        raise ValidationError("Максимум 10 МБ.")


def document():
    return models.FileField("Материалы", upload_to="documents/%Y/%m", blank=True,
        validators=[limit, FileExtensionValidator(["pdf","doc","docx","xls","xlsx","odt"])])


class Work(models.Model):
    title = models.CharField("Название",max_length=160)
    artist = models.CharField("Художник",max_length=120)
    era = models.CharField("Эпоха",max_length=80)
    style = models.CharField("Направление",max_length=100)
    year = models.PositiveSmallIntegerField("Год")
    story = models.TextField("История картины")
    image = models.ImageField("Картина",upload_to="art",blank=True,validators=[limit,FileExtensionValidator(["jpg","png","jpeg","webp"])])
    original = models.PositiveSmallIntegerField(null=True,editable=False)
    file = document()
    published = models.BooleanField("Опубликовано",default=True)

    def clean(self):
        if not self.image and not self.original:
            raise ValidationError({"image":"Выберите репродукцию."})

    @property
    def src(self):
        return f"/image/{self.pk}/" if self.image else static(f"art/{self.original}.webp")

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "картина"
        verbose_name_plural = "Картины"


class Article(models.Model):
    title = models.CharField("Заголовок",max_length=180)
    work = models.ForeignKey(Work, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Картина")
    body = models.TextField("Статья")
    published = models.BooleanField("Опубликовано",default=True)
    def __str__(self):
        return self.title
    class Meta:
        verbose_name = "статья"
        verbose_name_plural = "Журнал"


class Letter(models.Model):
    email = models.EmailField("Электронная почта")
    body = models.TextField("Сообщение",max_length=4000)
    file = document()
    date = models.DateTimeField("Получено",auto_now_add=True)
    answered = models.BooleanField("Обработано",default=False)
    def __str__(self):
        return self.email
    class Meta:
        verbose_name = "обращение"
        verbose_name_plural = "Обратная связь"


class Message(models.Model):
    visitor = models.ForeignKey(User,on_delete=models.CASCADE,verbose_name="Посетитель")
    guide = models.BooleanField("Ответ экскурсовода",default=False)
    body = models.CharField("Сообщение",max_length=1500)
    date = models.DateTimeField("Время",auto_now_add=True)
    class Meta:
        verbose_name = "сообщение"
        verbose_name_plural = "Чат"
        ordering = ["id"]



class LoginAttempt(models.Model):
    key = models.CharField(max_length=64)
    window_end = models.PositiveBigIntegerField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("key", "window_end"), name="unique_login_window"),
        ]
