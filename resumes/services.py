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
SECTION_TITLES = {
    'experience': 'Опыт',
    'projects': 'Проекты',
    'skills': 'Навыки',
    'education': 'Образование',
}
LABELS = {
    'experience': lambda o: f'{o.position} — {o.company}',
    'skill': lambda o: o.name,
    'project': lambda o: o.title,
    'education': lambda o: o.institution,
}
# Вторая строка под названием пункта в редакторе.
SUBS = {
    'experience': lambda o: o.period,
    'skill': lambda o: f'уровень {o.level} из 5',
    'project': lambda o: o.technologies,
    'education': lambda o: ' · '.join(x for x in (o.degree, o.years) if x),
}
# Только у этих пунктов есть описание, которое можно подменить в резюме.
OVERRIDABLE = ('experience', 'project')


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
    if item.text_override and 'description' in data:
        data['description'] = item.text_override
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


def editor_sections(resume):
    """Все пункты резюме — и показанные, и скрытые — сгруппированные по разделам."""
    profile = resume.user.profile
    sections = {name: [] for name in SECTION_TITLES}
    for item in resume.items.all():
        obj = MODELS[item.item_type].objects.filter(pk=item.item_id, profile=profile).first()
        if obj is None:
            continue    # запись удалена из профиля
        sections[SECTIONS[item.item_type]].append({
            'item': item,
            'label': LABELS[item.item_type](obj),
            'sub': SUBS[item.item_type](obj),
            'can_override': item.item_type in OVERRIDABLE,
            'original': getattr(obj, 'description', ''),
        })
    return [
        {
            'key': name,
            'title': SECTION_TITLES[name],
            'rows': rows,
            'visible': sum(1 for r in rows if r['item'].is_visible),
            'total': len(rows),
        }
        for name, rows in sections.items()
    ]


def resume_summary(resume):
    """Сколько пунктов включено и из чего (для списка резюме и шапки редактора)."""
    profile = resume.user.profile
    existing = {
        item_type: set(model.objects.filter(profile=profile).values_list('pk', flat=True))
        for item_type, model in MODELS.items()
    }
    counts = {name: 0 for name in SECTION_TITLES}
    included = 0
    for item in resume.items.all():
        if item.item_id not in existing[item.item_type]:
            continue    # висячая ссылка: запись удалена из профиля
        if item.is_visible:
            included += 1
            counts[SECTIONS[item.item_type]] += 1
    total = sum(len(ids) for ids in existing.values())
    percent = round(100 * included / total) if total else 0
    return {'included': included, 'total': total, 'counts': counts, 'percent': percent}


def resume_card(resume):
    """Данные карточки резюме на странице «Мои резюме»."""
    summary = resume_summary(resume)
    counts = [(SECTION_TITLES[key], n) for key, n in summary['counts'].items() if n]
    return {
        'resume': resume,
        'template': resume.template,
        'template_label': resume.get_template_display(),
        'role': resume.target_role or resume.user.profile.headline or 'не указана',
        'counts': counts,
        'included': summary['included'],
        'total': summary['total'],
        'percent': summary['percent'],
    }
