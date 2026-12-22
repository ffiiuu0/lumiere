import django.core.validators
import django.db.models.deletion
import gallery.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Letter',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('email', models.EmailField(max_length=254, verbose_name='Электронная почта')),
                ('body', models.TextField(max_length=4000, verbose_name='Сообщение')),
                ('file', models.FileField(blank=True, upload_to='documents/%Y/%m', validators=[gallery.models.limit, django.core.validators.FileExtensionValidator(['pdf', 'doc', 'docx', 'xls', 'xlsx', 'odt'])], verbose_name='Материалы')),
                ('date', models.DateTimeField(auto_now_add=True, verbose_name='Получено')),
                ('answered', models.BooleanField(default=False, verbose_name='Обработано')),
            ],
            options={
                'verbose_name': 'обращение',
                'verbose_name_plural': 'Обратная связь',
            },
        ),
        migrations.CreateModel(
            name='Work',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=160, verbose_name='Название')),
                ('artist', models.CharField(max_length=120, verbose_name='Художник')),
                ('era', models.CharField(max_length=80, verbose_name='Эпоха')),
                ('style', models.CharField(max_length=100, verbose_name='Направление')),
                ('year', models.PositiveSmallIntegerField(verbose_name='Год')),
                ('story', models.TextField(verbose_name='История картины')),
                ('image', models.ImageField(blank=True, upload_to='art', validators=[gallery.models.limit, django.core.validators.FileExtensionValidator(['jpg', 'png', 'jpeg', 'webp'])], verbose_name='Картина')),
                ('original', models.PositiveSmallIntegerField(editable=False, null=True)),
                ('file', models.FileField(blank=True, upload_to='documents/%Y/%m', validators=[gallery.models.limit, django.core.validators.FileExtensionValidator(['pdf', 'doc', 'docx', 'xls', 'xlsx', 'odt'])], verbose_name='Материалы')),
                ('published', models.BooleanField(default=True, verbose_name='Опубликовано')),
            ],
            options={
                'verbose_name': 'картина',
                'verbose_name_plural': 'Картины',
            },
        ),
        migrations.CreateModel(
            name='Message',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('guide', models.BooleanField(default=False, verbose_name='Ответ экскурсовода')),
                ('body', models.CharField(max_length=1500, verbose_name='Сообщение')),
                ('date', models.DateTimeField(auto_now_add=True, verbose_name='Время')),
                ('visitor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL, verbose_name='Посетитель')),
            ],
            options={
                'verbose_name': 'сообщение',
                'verbose_name_plural': 'Чат',
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Article',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=180, verbose_name='Заголовок')),
                ('body', models.TextField(verbose_name='Статья')),
                ('published', models.BooleanField(default=True, verbose_name='Опубликовано')),
                ('work', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='gallery.work', verbose_name='Картина')),
            ],
            options={
                'verbose_name': 'статья',
                'verbose_name_plural': 'Журнал',
            },
        ),
    ]
