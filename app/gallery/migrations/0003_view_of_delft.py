from django.db import migrations


def replace(apps, schema_editor):
    works = apps.get_model("gallery", "Work").objects.using(schema_editor.connection.alias)
    works.filter(original=5, image="", title="Девушка с жемчужной серёжкой").update(
        title="Вид Делфта", original=6, year=1660,
        story="Вермеер написал этот вид города около 1660–1661 года. "
              "На ближнем берегу беседуют люди, у городских ворот стоят лодки. "
              "Облака оставляют набережную в тени, а за крышами в солнечном свете сияет башня Новой церкви."
    )


def restore(apps, schema_editor):
    works = apps.get_model("gallery", "Work").objects.using(schema_editor.connection.alias)
    works.filter(original=6, image="", title="Вид Делфта").update(
        title="Девушка с жемчужной серёжкой", original=5, year=1665,
        story="Девушка оборачивается на мгновение. На тёмном фоне видны светлые точки — отблеск в глазу, свет на губе и блик на серьге. Граница жемчужины почти не прописана."
    )


class Migration(migrations.Migration):
    dependencies = [("gallery", "0002_exhibition")]
    operations = [migrations.RunPython(replace, restore)]
