from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from tempfile import TemporaryDirectory
from .models import Work,Message,Letter,Article
from io import BytesIO
from zipfile import ZipFile
from PIL import Image


class MuseumTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user("test@example.org")
        self.staff=User.objects.create_superuser("guide","guide@example.org","only-test")
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        ctx=override_settings(MEDIA_ROOT=temp.name)
        ctx.enable()
        self.addCleanup(ctx.disable)

    def test_no_resend(self):
        for path in ("/login/", "/signup/", "/mail/"):
            self.assertNotContains(self.client.get(path), "/resend/")
        self.assertEqual(self.client.get("/resend/").status_code, 404)
        self.assertEqual(self.client.post("/resend/").status_code, 404)
        self.user.is_active = False
        self.user.save()
        self.assertRedirects(self.client.get(f"/activate/{self.user.pk}/invalid/"), "/feedback/")
        self.assertEqual(len(mail.outbox), 0)

    def test_password_hints(self):
        data=dict(first_name="Anna",username="test2@example.org",password1="123",password2="123")
        for confirmation, count in [("123",3),("124",1)]:
            response=self.client.post("/signup/", {**data,"password2":confirmation})
            self.assertContains(response, "failed-rule", count=count)
            self.assertContains(response, 'role="alert"><span>', count=count)
            self.assertNotContains(response, 'class="errorlist"')
        self.assertFalse(mail.outbox)

    def test_registration(self):
        data=dict(first_name="Анна",username="Anna@example.org",password1="StrongWinter29!",password2="StrongWinter29!")
        self.client.post("/signup/",{**data,"first_name":"<>!"})
        self.assertEqual(len(mail.outbox),0)
        self.assertRedirects(self.client.post("/signup/",data),"/mail/")
        user=User.objects.get(username="anna@example.org")
        self.assertFalse(user.is_active)
        link=mail.outbox[0].body.split("http://testserver")[1]
        self.assertRedirects(self.client.get(link),"/profile/")
        self.assertEqual(self.client.get(link).status_code,404)
        self.client.post("/logout/")
        self.assertRedirects(self.client.post("/login/",{"username":data["username"],"password":data["password1"]}),"/profile/")

    def test_chat_privacy(self):
        self.client.force_login(self.user)
        self.client.post("/chat/",{"body":"Вопрос"})
        path=f"/chat/{self.user.pk}/"
        self.assertEqual(self.client.get(path).status_code,404)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(path),"Вопрос")
        self.client.post(path,{"body":"Ответ"})
        self.client.force_login(self.user)
        self.assertContains(self.client.get("/chat/?partial=1"),"Ответ")
        self.assertTrue(Message.objects.last().guide)

    def test_documents(self):
        data=dict(email="test@example.org",body="Здравствуйте")
        def zipped(*entries):
            buffer = BytesIO()
            with ZipFile(buffer, "w") as archive:
                for name, contents in entries:
                    archive.writestr(name, contents)
            return buffer.getvalue()

        ole = bytes.fromhex("D0CF11E0A1B11AE1")
        fixtures = {
            "pdf": b"%PDF-1.4",
            "doc": ole,
            "xls": ole,
            "docx": zipped(("[Content_Types].xml", ""), ("word/document.xml", "")),
            "xlsx": zipped(("[Content_Types].xml", ""), ("xl/workbook.xml", "")),
            "odt": zipped(("mimetype", "application/vnd.oasis.opendocument.text"), ("content.xml", "")),
            "exe": b"example",
        }
        for ext, contents in fixtures.items():
            self.client.post("/feedback/", dict(**data, file=SimpleUploadedFile("file."+ext, contents)))
        rejected = self.client.post("/feedback/", dict(**data, file=SimpleUploadedFile("wrong.pdf", b"example")))
        self.assertContains(rejected, "Содержимое файла не соответствует указанному формату.")
        self.client.post("/feedback/", {**data, "body": "   "})
        self.client.post("/feedback/", {**data, "body": "Invalid\x01text"})
        self.assertEqual(Letter.objects.count(),6)
        self.assertEqual(len(mail.outbox),6)
        path=f"/document/letter/{Letter.objects.first().pk}/"
        self.assertEqual(self.client.get(path).status_code,404)
        self.client.force_login(self.staff)
        self.assertEqual(b"".join(self.client.get(path).streaming_content),fixtures["pdf"])

    def test_filters(self):
        self.assertEqual(len(self.client.get("/collection/search/",{"q":"ТЕРНЕР"}).context["rows"]),3)
        self.assertEqual(len(self.client.get("/collection/era/",{"era":"XIX век","style":"Романтизм"}).context["rows"]),5)

    def test_collection_guides(self):
        for mode, count in (("artist", 5), ("style", 4)):
            path = f"/collection/{mode}/"
            directory = self.client.get(path)
            self.assertContains(directory, 'class="filters"')
            entries = directory.context["entries"]
            self.assertEqual(len(entries), count)
            self.assertEqual(sum(item["count"] for item in entries), 12)
            for entry in entries:
                page = self.client.get(path + entry["url"])
                self.assertContains(page, entry["info"].detail)
                self.assertNotContains(page, 'class="filters"')
                self.assertContains(page, f'<h1>{entry["name"]}</h1>')
                self.assertContains(page, f'class="collection-back" href="{path}"')
                self.assertEqual(len(page.context["rows"]), entry["count"])
                self.assertTrue(all(getattr(w,mode)==entry["name"] for w in page.context["rows"]))

    def test_publication(self):
        self.client.force_login(self.staff)
        raw=BytesIO()
        Image.new("RGB",(20,20)).save(raw,"PNG")
        data=dict(title="Натюрморт",artist="Автор",year=1921,era="XX век",style="Реализм",story="Текст",published="on",
                  image=SimpleUploadedFile("work.png",raw.getvalue(),content_type="image/png"))
        response=self.client.post("/admin/gallery/work/add/",data)
        self.assertEqual(response.status_code,302)
        w=Work.objects.get(title="Натюрморт")
        self.client.post("/admin/gallery/article/add/",dict(title="Обзор",work=w.pk,body="История",published="on"))
        self.client.logout()
        self.assertContains(self.client.get("/journal/"),"Обзор")
        response=self.client.get(w.src)
        self.assertEqual(response.status_code,200)
        response.close()
        w.published=False
        w.save()
        self.assertEqual(self.client.get(w.src).status_code,404)
        self.assertNotContains(self.client.get("/journal/"),"Обзор")


