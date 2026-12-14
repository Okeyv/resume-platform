from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import EducationForm, ProfileForm
from .models import Education
from .utils import plural

# Порядок вкладок в боковом меню профиля.
NAV = [
    ('basic', 'Основное', 'user'),
    ('education', 'Образование', 'cap'),
]

# Всё, что отличает один раздел профиля от другого: модель, форма, подписи.
# resume_type — тип пункта в ResumeItem (нужен, чтобы показать «в 2 резюме»).
KINDS = {
    'education': {
        'model': Education,
        'form': EducationForm,
        'resume_type': 'education',
        'title': 'Образование',
        'add_label': 'Добавить образование',
        'new_title': 'Новое образование',
        'edit_title': 'Изменить образование',
        'delete_confirm': 'Удалить эту запись об образовании?',
    },
}


def page_context(active, **extra):
    """Общее для всех страниц профиля: боковое меню и активная вкладка."""
    nav = []
    for key, label, icon in NAV:
        url = reverse('profile') if key == 'basic' else reverse('item_list', args=[key])
        nav.append({'key': key, 'label': label, 'icon': icon, 'url': url})
    context = {'nav': nav, 'active': active}
    context.update(extra)
    return context


def profile_stats(profile):
    n_exp = profile.experiences.count()
    n_skill = profile.skills.count()
    n_proj = profile.projects.count()
    n_edu = profile.educations.count()
    return [
        {'n': n_exp, 'label': plural(n_exp, 'место работы', 'места работы', 'мест работы')},
        {'n': n_skill, 'label': plural(n_skill, 'навык', 'навыка', 'навыков')},
        {'n': n_proj, 'label': plural(n_proj, 'проект', 'проекта', 'проектов')},
        {'n': n_edu, 'label': plural(n_edu, 'образование', 'образования', 'образований')},
    ]


# ----------------------------------------------------------------- основное

@login_required
def profile_basic(request):
    profile = request.user.profile
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Основное сохранено.')
        return redirect('profile')
    hero_sub = ' · '.join(x for x in (profile.headline, profile.city) if x)
    return render(request, 'profiles/basic.html', page_context(
        'basic',
        profile=profile,
        form=form,
        stats=profile_stats(profile),
        hero_sub=hero_sub or 'Заполните основное — это шапка каждого резюме',
        resumes=[],
    ))


@login_required
def item_list(request, kind):
    cfg = KINDS[kind]
    objects = list(cfg['model'].objects.filter(profile=request.user.profile))
    n = len(objects)
    if kind == 'skills':
        subtitle = f"{n} {plural(n, 'навык', 'навыка', 'навыков')}"
    elif kind == 'projects':
        subtitle = f"{n} {plural(n, 'проект', 'проекта', 'проектов')}"
    else:
        subtitle = f"{n} {plural(n, 'запись', 'записи', 'записей')}"
    return render(request, 'profiles/item_list.html', page_context(
        kind, kind=kind, cfg=cfg, objects=objects, subtitle=subtitle,
    ))


# ----------------------------------------------------------------- добавить / изменить / удалить

def _after_save(kind, obj):
    return redirect('item_list', kind=kind)


@login_required
def item_add(request, kind):
    cfg = KINDS[kind]
    form = cfg['form'](request.POST or None)
    if form.is_valid():
        obj = form.save(commit=False)
        obj.profile = request.user.profile
        obj.save()
        messages.success(request, 'Запись добавлена в профиль.')
        return _after_save(kind, obj)
    return render(request, 'profiles/item_form.html', page_context(
        kind, kind=kind, cfg=cfg, form=form, page_title=cfg['new_title'],
        cancel_url=reverse('item_list', args=[kind]),
    ))


@login_required
def item_edit(request, kind, pk):
    cfg = KINDS[kind]
    obj = get_object_or_404(cfg['model'], pk=pk, profile__user=request.user)
    form = cfg['form'](request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Изменения сохранены. Они уже есть во всех резюме, где запись показана.')
        return _after_save(kind, obj)
    cancel = reverse('item_list', args=[kind])
    return render(request, 'profiles/item_form.html', page_context(
        kind, kind=kind, cfg=cfg, form=form, page_title=cfg['edit_title'], cancel_url=cancel,
    ))


@login_required
@require_POST
def item_delete(request, kind, pk):
    cfg = KINDS[kind]
    obj = get_object_or_404(cfg['model'], pk=pk, profile__user=request.user)
    obj.delete()
    messages.success(request, 'Запись удалена из профиля.')
    return redirect('item_list', kind=kind)
