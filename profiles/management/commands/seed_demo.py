"""Создаёт демо-аккаунты: python manage.py seed_demo  (с ключом --reset пересоздаёт их заново).

alexey / demo-pass-2026 — полный профиль и два резюме («Backend-разработчик», «Тимлид»);
maria  / demo-pass-2026 — другой пользователь, нужен, чтобы показать изоляцию данных.
"""
import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from profiles.models import Achievement, Education, Experience, Project, Skill
from resumes.models import Resume
from resumes.services import sync_items

User = get_user_model()
PASSWORD = 'demo-pass-2026'


def arrange(resume, item_type, ordered_ids):
    """Включает перечисленные записи в заданном порядке, остальные скрывает и ставит после них."""
    items = {i.item_id: i for i in resume.items.filter(item_type=item_type)}
    position = 1
    for item_id in ordered_ids:
        item = items.pop(item_id)
        item.position, item.is_visible = position, True
        item.save()
        position += 1
    for item in sorted(items.values(), key=lambda i: i.position):
        item.position, item.is_visible = position, False
        item.save()
        position += 1


class Command(BaseCommand):
    help = 'Создаёт демо-аккаунты alexey и maria с заполненным профилем и резюме'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='сначала удалить демо-аккаунты, если они уже есть')

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            User.objects.filter(username__in=['alexey', 'maria']).delete()
        if User.objects.filter(username='alexey').exists():
            self.stdout.write(self.style.WARNING(
                'Демо-аккаунты уже есть. Запустите с --reset, чтобы пересоздать их.'))
            return
        self._alexey()
        self._maria()
        self.stdout.write(self.style.SUCCESS(
            f'Готово. Входите как alexey или maria, пароль: {PASSWORD}'))

    def _alexey(self):
        user = User.objects.create_user('alexey', password=PASSWORD)
        profile = user.profile
        profile.full_name = 'Алексей Иванов'
        profile.headline = 'Backend-разработчик'
        profile.email = 'alexey@example.com'
        profile.phone = '+7 900 000-00-00'
        profile.city = 'Москва'
        profile.links = 'github.com/alexey-ivanov'
        profile.summary = ('Пять лет пишу серверный код на Python и Django, '
                           'люблю простые архитектуры и понятные интерфейсы.')
        profile.save()

        acme = Experience.objects.create(
            profile=profile, position='Backend-разработчик', company='Acme',
            start_date=datetime.date(2022, 3, 1),
            description='Проектирование и поддержка серверной части внутренних сервисов.')
        for text in ('Перевёл отправку уведомлений в фоновые задачи',
                     'Описал API и покрыл ключевые сценарии автотестами',
                     'Помог новым коллегам освоить кодовую базу'):
            Achievement.objects.create(experience=acme, text=text)

        forma = Experience.objects.create(
            profile=profile, position='Python-разработчик', company='Студия «Форма»',
            start_date=datetime.date(2019, 7, 1), end_date=datetime.date(2022, 2, 1),
            description='Делал сайты и административные панели на Django.')
        for text in ('Подключил приём платежей на сайтах клиентов',
                     'Сделал выгрузку отчётов для администраторов'):
            Achievement.objects.create(experience=forma, text=text)

        freelance = Experience.objects.create(
            profile=profile, position='Фриланс', company='Разработка сайтов',
            start_date=datetime.date(2017, 9, 1), end_date=datetime.date(2019, 6, 1),
            description='Небольшие сайты и боты под заказ.')

        skills = {}
        for name, category, level in (
                ('Python', 'Языки', 5), ('Django', 'Фреймворки', 5), ('PostgreSQL', 'Базы данных', 4),
                ('Docker', 'Инструменты', 3), ('Git', 'Инструменты', 5),
                ('Управление командой', 'Управление', 3), ('Figma', 'Дизайн', 2)):
            skills[name] = Skill.objects.create(profile=profile, name=name, category=category, level=level)

        tasks = Project.objects.create(
            profile=profile, title='Сервис учёта задач', technologies='Django, SQLite, Bootstrap',
            description='Учебный проект: пользователи ведут задачи и делятся ими.')
        Project.objects.create(
            profile=profile, title='Бот-напоминатель', technologies='Python, Telegram API',
            description='Присылает напоминания о делах в Telegram.')

        university = Education.objects.create(
            profile=profile, institution='Технический университет',
            degree='Прикладная информатика', start_year=2016, end_year=2020)

        # Резюме 1: Backend-разработчик, шаблон Classic — 9 пунктов из 13.
        backend = Resume.objects.create(user=user, title='Backend-разработчик',
                                        target_role='Backend-разработчик', template='classic')
        sync_items(backend)
        arrange(backend, 'experience', [acme.pk, forma.pk])
        arrange(backend, 'project', [tasks.pk])
        arrange(backend, 'skill', [skills[n].pk for n in ('Python', 'Django', 'PostgreSQL', 'Docker', 'Git')])
        arrange(backend, 'education', [university.pk])

        # Резюме 2: Тимлид, шаблон Modern — 7 пунктов из 13, другой набор и порядок.
        lead = Resume.objects.create(user=user, title='Тимлид',
                                     target_role='Руководитель группы разработки', template='modern')
        sync_items(lead)
        arrange(lead, 'experience', [acme.pk, forma.pk])
        arrange(lead, 'project', [])
        arrange(lead, 'skill', [skills[n].pk for n in ('Управление командой', 'Python', 'Django', 'Git')])
        arrange(lead, 'education', [university.pk])
        return freelance

    def _maria(self):
        user = User.objects.create_user('maria', password=PASSWORD)
        profile = user.profile
        profile.full_name = 'Мария Петрова'
        profile.headline = 'Дизайнер интерфейсов'
        profile.email = 'maria@example.com'
        profile.city = 'Казань'
        profile.summary = 'Рисую понятные интерфейсы и веду дизайн-системы.'
        profile.save()
        job = Experience.objects.create(
            profile=profile, position='Продуктовый дизайнер', company='Студия «Линия»',
            start_date=datetime.date(2020, 5, 1), description='Дизайн мобильных приложений.')
        Achievement.objects.create(experience=job, text='Собрала дизайн-систему для трёх продуктов')
        Skill.objects.create(profile=profile, name='Figma', category='Дизайн', level=5)
        resume = Resume.objects.create(user=user, title='Дизайнер', target_role='Продуктовый дизайнер',
                                       template='modern')
        sync_items(resume, default_visible=True)
