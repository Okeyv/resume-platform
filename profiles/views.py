from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import ProfileForm
from .utils import plural

# Порядок вкладок в боковом меню профиля.
NAV = [
    ('basic', 'Основное', 'user'),
]

# Всё, что отличает один раздел профиля от другого: модель, форма, подписи.
# resume_type — тип пункта в ResumeItem (нужен, чтобы показать «в 2 резюме»).
KINDS = {
}


def page_context(active, **extra):
    """Общее для всех страниц профиля: боковое меню и активная вкладка."""
    nav = []
    for key, label, icon in NAV:
        url = reverse('profile')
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
