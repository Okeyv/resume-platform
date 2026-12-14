from collections import Counter

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from resumes.models import Resume, ResumeItem
from resumes.services import resume_summary

from .forms import (
    AchievementForm,
    EducationForm,
    ExperienceForm,
    ProfileForm,
    ProjectForm,
    SkillForm,
)
from .models import Achievement, Education, Experience, Project, Skill
from .utils import plural

# Порядок вкладок в боковом меню профиля.
NAV = [
    ('basic', 'Основное', 'user'),
    ('experience', 'Опыт', 'briefcase'),
    ('skills', 'Навыки', 'bars'),
    ('projects', 'Проекты', 'folder'),
    ('education', 'Образование', 'cap'),
]

# Всё, что отличает один раздел профиля от другого: модель, форма, подписи.
# resume_type — тип пункта в ResumeItem (нужен, чтобы показать «в 2 резюме»).
KINDS = {
    'experience': {
        'model': Experience,
        'form': ExperienceForm,
        'resume_type': 'experience',
        'title': 'Опыт',
        'add_label': 'Добавить место работы',
        'new_title': 'Новое место работы',
        'edit_title': 'Изменить место работы',
        'delete_confirm': 'Удалить это место работы вместе с достижениями?',
    },
    'skills': {
        'model': Skill,
        'form': SkillForm,
        'resume_type': 'skill',
        'title': 'Навыки',
        'add_label': 'Добавить навык',
        'new_title': 'Новый навык',
        'edit_title': 'Изменить навык',
        'delete_confirm': 'Удалить этот навык?',
    },
    'projects': {
        'model': Project,
        'form': ProjectForm,
        'resume_type': 'project',
        'title': 'Проекты',
        'add_label': 'Добавить проект',
        'new_title': 'Новый проект',
        'edit_title': 'Изменить проект',
        'delete_confirm': 'Удалить этот проект?',
    },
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


def resume_links(user):
    """Короткий список резюме для правой колонки на странице профиля."""
    rows = []
    for resume in Resume.objects.filter(user=user):
        included = resume_summary(resume)['included']
        label = resume.get_template_display()
        rows.append({
            'resume': resume,
            'template': resume.template,
            'meta': f"{label} · {included} {plural(included, 'пункт', 'пункта', 'пунктов')}",
        })
    return rows


def attach_usage(user, item_type, objects):
    """Каждой записи добавляет used_in: в скольких резюме она сейчас показана."""
    visible = Counter(
        ResumeItem.objects.filter(
            resume__user=user, item_type=item_type, is_visible=True,
            item_id__in=[o.pk for o in objects],
        ).values_list('item_id', flat=True)
    )
    has_resumes = Resume.objects.filter(user=user).exists()
    for obj in objects:
        obj.used_in = visible.get(obj.pk, 0)
        obj.has_resumes = has_resumes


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
        resumes=resume_links(request.user),
    ))


# ----------------------------------------------------------------- списки

def _experience_page(request, selected_pk=None):
    profile = request.user.profile
    objects = list(Experience.objects.filter(profile=profile).prefetch_related('achievements'))
    attach_usage(request.user, 'experience', objects)
    for obj in objects:
        n = len(obj.achievements.all())
        obj.ach_label = (
            f"{n} {plural(n, 'достижение', 'достижения', 'достижений')}" if n else 'нет достижений'
        )
    selected = None
    if selected_pk is not None:
        selected = next((o for o in objects if o.pk == selected_pk), None)
    elif objects:
        selected = objects[0]
    if objects:
        first_year = min(o.start_date.year for o in objects)
        n = len(objects)
        subtitle = f"{n} {plural(n, 'место работы', 'места работы', 'мест работы')} с {first_year} года"
    else:
        subtitle = 'Пока ничего не добавлено'
    return render(request, 'profiles/experience_list.html', page_context(
        'experience',
        kind='experience',
        cfg=KINDS['experience'],
        objects=objects,
        selected=selected,
        achievements=list(selected.achievements.all()) if selected else [],
        achievement_form=AchievementForm(),
        subtitle=subtitle,
    ))


@login_required
def item_list(request, kind):
    if kind == 'experience':
        return _experience_page(request)
    cfg = KINDS[kind]
    objects = list(cfg['model'].objects.filter(profile=request.user.profile))
    attach_usage(request.user, cfg['resume_type'], objects)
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


@login_required
def experience_detail(request, pk):
    get_object_or_404(Experience, pk=pk, profile__user=request.user)
    return _experience_page(request, selected_pk=pk)


# ----------------------------------------------------------------- добавить / изменить / удалить

def _after_save(kind, obj):
    if kind == 'experience':
        return redirect('experience_detail', pk=obj.pk)    # сразу к достижениям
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
    cancel = reverse('experience_detail', args=[obj.pk]) if kind == 'experience' \
        else reverse('item_list', args=[kind])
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


# ----------------------------------------------------------------- достижения

@login_required
@require_POST
def achievement_add(request, pk):
    experience = get_object_or_404(Experience, pk=pk, profile__user=request.user)
    form = AchievementForm(request.POST)
    if form.is_valid():
        achievement = form.save(commit=False)
        achievement.experience = experience
        achievement.save()
    else:
        messages.error(request, 'Достижение не сохранено: впишите одну строку до 300 символов.')
    return redirect('experience_detail', pk=experience.pk)


@login_required
@require_POST
def achievement_delete(request, pk, aid):
    experience = get_object_or_404(Experience, pk=pk, profile__user=request.user)
    achievement = get_object_or_404(Achievement, pk=aid, experience=experience)
    achievement.delete()
    return redirect('experience_detail', pk=experience.pk)
