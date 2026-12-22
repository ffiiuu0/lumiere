from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render

from ..guide import ARTISTS, STYLES
from ..models import Article, Letter, Work

works = Work.objects.filter(published=True).order_by("id")
articles = Article.objects.filter(
    Q(work__published=True) | Q(work__isnull=True), published=True
).order_by("-id")


def home(request):
    sea = list(works.filter(original__in=(1, 2, 3)))
    return render(request, "catalog/home.html", {"sea": sea, "feature": articles.filter(work__isnull=False).first()})


def painting(request,pk):
    work = get_object_or_404(works,pk=pk)
    items = list(works.values_list("pk",flat=True))
    i = items.index(pk)
    return render(request,"catalog/painting.html",dict(work=work,index=i+1,total=len(items),
        prev=items[i-1],next=items[(i+1)%len(items)],posts=articles.filter(work=work)))


def image(request,pk):
    w = get_object_or_404(works,pk=pk)
    if not w.image:
        raise Http404
    return FileResponse(w.image.open())


def document(request,kind,pk):
    if kind=="letter" and request.user.has_perm("gallery.view_letter"):
        obj=get_object_or_404(Letter,pk=pk)
    elif kind=="work":
        obj=get_object_or_404(Work if request.user.has_perm("gallery.view_work") else works,pk=pk)
    else:
        raise Http404
    if not obj.file:
        raise Http404
    return FileResponse(obj.file.open(),as_attachment=True,content_type="application/octet-stream")


def collection(request,mode):
    labels={"era":"Эпохи","artist":"Художники","style":"Направления","search":"Поиск"}
    if mode not in labels:
        raise Http404
    options={}
    rows=works.order_by({"era":"year","artist":"artist","style":"style"}.get(mode,"id"),"id")
    for field in ("era","style","artist"):
        options[field]=works.order_by(field).values_list(field,flat=True).distinct()
        if request.GET.get(field):
            rows=rows.filter(**{field:request.GET[field]})
    q=request.GET.get("q","").strip().casefold().replace("ё","е")
    def matches(*values):
        hay=" ".join(map(str,values)).casefold().replace("ё","е")
        return all(word in hay for word in q.split())
    result=[w for w in rows if matches(w.title,w.artist,w.era,w.year,w.style,w.story)]
    posts=[a for a in articles.all() if matches(a.title,a.body)] if mode=="search" and q and not any(request.GET.get(k) for k in options) else []
    guide = {"artist": ARTISTS, "style": STYLES}.get(mode)
    entries = []
    selected = None
    if guide:
        groups = {}
        for work in result:
            groups.setdefault(getattr(work, mode), []).append(work)
        for name in dict.fromkeys([*guide, *groups]):
            if name not in groups:
                continue
            query = request.GET.copy()
            query[mode] = name
            entry = dict(name=name, info=guide.get(name), cover=groups[name][0],
                         url="?" + query.urlencode(), count=len(groups[name]))
            if request.GET.get(mode) == name:
                selected = entry
            else:
                entries.append(entry)
    return render(request,"catalog/collection.html",dict(rows=result,filters=options,mode=mode,
        title=labels[mode],posts=posts,entries=entries,selected=selected))


def journal(request,pk=None):
    return render(request,"catalog/journal.html",{"posts":[get_object_or_404(articles,pk=pk)] if pk else articles.all(),"detail":pk})
