"""Вся логика резюме живёт здесь. Вью только вызывают эти функции,
а шаблоны листа получают готовый документ (словарь) и ничего не знают о базе."""
from django.db.models import Max

from profiles.models import Education, Experience, Project, Skill

from .models import ResumeItem

MODELS = {
    'experience': Experience,
    'skill': Skill,
    'project': Project,
    'education': Education,
}
SECTIONS = {
    'experience': 'experience',
    'project': 'projects',
    'skill': 'skills',
    'education': 'education',
}


def sync_items(resume, default_visible=False):
    # добавляет в резюме пункты для записей профиля, которых там ещё нет
    profile = resume.user.profile
    for item_type, model in MODELS.items():
        items = resume.items.filter(item_type=item_type)
        known = set(items.values_list('item_id', flat=True))
        next_pos = (items.aggregate(m=Max('position'))['m'] or 0) + 1
        for obj in model.objects.filter(profile=profile).exclude(pk__in=known):
            ResumeItem.objects.create(
                resume=resume, item_type=item_type, item_id=obj.pk,
                position=next_pos, is_visible=default_visible,
            )
            next_pos += 1


def serialize(item, obj):
    if item.item_type == 'experience':
        end = f'{obj.end_date:%m.%Y}' if obj.end_date else 'наст. время'
        data = {
            'company': obj.company,
            'position': obj.position,
            'period': f'{obj.start_date:%m.%Y} — {end}',
            'description': obj.description,
            'achievements': [a.text for a in obj.achievements.all()],
        }
    elif item.item_type == 'skill':
        data = {'name': obj.name, 'category': obj.category, 'level': obj.level}
    elif item.item_type == 'project':
        data = {'title': obj.title, 'description': obj.description,
                'url': obj.url, 'technologies': obj.technologies}
    else:
        end = obj.end_year or 'наст. время'
        data = {'institution': obj.institution, 'degree': obj.degree,
                'years': f'{obj.start_year}–{end}'}
    return data


def build_resume_document(resume):
    profile = resume.user.profile
    doc = {
        'title': resume.title,
        'template': resume.template,
        'header': {
            'full_name': profile.full_name,
            'headline': resume.target_role or profile.headline,
            'email': profile.email, 'phone': profile.phone,
            'city': profile.city, 'links': profile.links,
        },
        'summary': profile.summary,
        'experience': [], 'projects': [], 'skills': [], 'education': [],
    }
    for item in resume.items.filter(is_visible=True):
        # profile=profile: даже если в ResumeItem попадёт чужой item_id,
        # сборка не вернёт чужую запись.
        obj = MODELS[item.item_type].objects.filter(pk=item.item_id, profile=profile).first()
        if obj is None:
            continue    # запись удалена из профиля
        doc[SECTIONS[item.item_type]].append(serialize(item, obj))
    return doc
