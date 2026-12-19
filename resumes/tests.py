import datetime
import unittest

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from profiles.models import Achievement, Education, Experience, Project, Skill

from .models import Resume, ResumeItem
from .services import build_resume_document, sync_items

User = get_user_model()
PASSWORD = 'test-pass-12345'

try:
    import weasyprint  # noqa: F401
    HAS_WEASYPRINT = True
except Exception:    # не установлена или не хватает системных библиотек
    HAS_WEASYPRINT = False


class IsolationTests(TestCase):
    """Пользователь B не видит и не меняет данные пользователя A."""

    def setUp(self):
        self.alice = User.objects.create_user('alice', password=PASSWORD)
        self.bob = User.objects.create_user('bob', password=PASSWORD)
        self.exp = Experience.objects.create(
            profile=self.alice.profile, company='Acme', position='Developer',
            start_date=datetime.date(2022, 3, 1),
        )
        self.resume = Resume.objects.create(user=self.alice, title='Backend')
        sync_items(self.resume, default_visible=True)
        self.item = self.resume.items.get()

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse('resume_editor', args=[self.resume.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_other_user_gets_404_on_resume_pages(self):
        self.client.login(username='bob', password=PASSWORD)
        for name in ('resume_editor', 'resume_preview', 'resume_pdf'):
            url = reverse(name, args=[self.resume.pk])
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_other_user_cannot_change_resume(self):
        self.client.login(username='bob', password=PASSWORD)
        url = reverse('item_toggle', args=[self.resume.pk, self.item.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_visible)

    def test_other_user_cannot_touch_profile_records(self):
        self.client.login(username='bob', password=PASSWORD)
        base = f'/profile/experience/{self.exp.pk}'
        self.assertEqual(self.client.get(f'{base}/edit/').status_code, 404)
        self.assertEqual(self.client.post(f'{base}/delete/').status_code, 404)
        self.assertTrue(Experience.objects.filter(pk=self.exp.pk).exists())

    def test_foreign_record_is_not_assembled(self):
        # даже если в чужое резюме попал id чужой записи, в документ она не попадёт
        bob_resume = Resume.objects.create(user=self.bob, title='Bob')
        ResumeItem.objects.create(
            resume=bob_resume, item_type='experience', item_id=self.exp.pk, position=1,
        )
        self.assertEqual(build_resume_document(bob_resume)['experience'], [])

    def test_resume_list_shows_only_own_resumes(self):
        Resume.objects.create(user=self.bob, title='Секретное резюме Боба')
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get(reverse('resume_list'))
        self.assertContains(response, 'Backend')
        self.assertNotContains(response, 'Секретное резюме Боба')


class ResumeServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alex', password=PASSWORD)
        self.exp = Experience.objects.create(
            profile=self.user.profile, company='Acme', position='Developer',
            start_date=datetime.date(2022, 3, 1), description='Из профиля',
        )
        self.resume = Resume.objects.create(user=self.user, title='Backend')

    def test_new_profile_record_appears_hidden(self):
        sync_items(self.resume)
        self.assertFalse(self.resume.items.get().is_visible)

    def test_hidden_item_is_not_in_document(self):
        sync_items(self.resume)
        self.assertEqual(build_resume_document(self.resume)['experience'], [])

    def test_deleted_profile_record_is_skipped(self):
        sync_items(self.resume, default_visible=True)
        self.exp.delete()
        self.assertEqual(build_resume_document(self.resume)['experience'], [])

    def test_profile_change_reaches_all_resumes(self):
        # главная идея проекта: резюме хранит ссылку, а не копию
        second = Resume.objects.create(user=self.user, title='Тимлид')
        for resume in (self.resume, second):
            sync_items(resume, default_visible=True)
        self.exp.company = 'NewCorp'
        self.exp.save()
        for resume in (self.resume, second):
            doc = build_resume_document(resume)
            self.assertEqual(doc['experience'][0]['company'], 'NewCorp')

    def test_override_does_not_change_profile(self):
        sync_items(self.resume, default_visible=True)
        item = self.resume.items.get()
        item.text_override = 'Для этой вакансии'
        item.save()
        doc = build_resume_document(self.resume)
        self.assertEqual(doc['experience'][0]['description'], 'Для этой вакансии')
        self.exp.refresh_from_db()
        self.assertEqual(self.exp.description, 'Из профиля')

    def test_target_role_replaces_headline_in_document(self):
        self.user.profile.headline = 'Разработчик'
        self.user.profile.save()
        self.resume.target_role = 'Тимлид'
        self.resume.save()
        self.assertEqual(build_resume_document(self.resume)['header']['headline'], 'Тимлид')


class ResumeViewsTests(TestCase):
    """Редактор: галочки, стрелки, шаблон — каждое резюме живёт независимо."""

    def setUp(self):
        self.user = User.objects.create_user('alex', password=PASSWORD)
        profile = self.user.profile
        Experience.objects.create(profile=profile, company='Alpha Corp', position='Dev',
                                  start_date=datetime.date(2021, 1, 1))
        Experience.objects.create(profile=profile, company='Beta Corp', position='Lead',
                                  start_date=datetime.date(2019, 1, 1))
        self.client.login(username='alex', password=PASSWORD)
        self.first = Resume.objects.create(user=self.user, title='Первое')
        self.second = Resume.objects.create(user=self.user, title='Второе')
        for resume in (self.first, self.second):
            sync_items(resume, default_visible=True)

    def test_create_resume_starts_with_all_items_visible(self):
        response = self.client.post(reverse('resume_new'), {
            'title': 'Backend', 'target_role': 'Dev', 'template': 'modern',
        })
        resume = Resume.objects.get(title='Backend')
        self.assertRedirects(response, reverse('resume_editor', args=[resume.pk]))
        self.assertEqual(resume.template, 'modern')
        self.assertEqual(resume.items.filter(is_visible=True).count(), 2)

    def test_create_resume_requires_title(self):
        response = self.client.post(reverse('resume_new'), {'title': '', 'template': 'classic'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Resume.objects.filter(title='').exists())

    def test_toggle_changes_only_one_resume(self):
        item = self.first.items.first()
        self.client.post(reverse('item_toggle', args=[self.first.pk, item.pk]))
        item.refresh_from_db()
        self.assertFalse(item.is_visible)
        self.assertEqual(self.second.items.filter(is_visible=False).count(), 0)

    def test_move_down_swaps_neighbours_in_one_resume_only(self):
        a, b = list(self.first.items.all())
        other_before = [i.pk for i in self.second.items.all()]
        self.client.post(reverse('item_down', args=[self.first.pk, a.pk]))
        self.assertEqual([i.pk for i in self.first.items.all()], [b.pk, a.pk])
        self.assertEqual([i.pk for i in self.second.items.all()], other_before)

    def test_move_up_on_first_item_does_nothing(self):
        a, b = list(self.first.items.all())
        self.client.post(reverse('item_up', args=[self.first.pk, a.pk]))
        self.assertEqual([i.pk for i in self.first.items.all()], [a.pk, b.pk])

    def test_set_template_accepts_only_known_templates(self):
        url = reverse('set_template', args=[self.first.pk])
        self.client.post(url, {'template': 'modern'})
        self.first.refresh_from_db()
        self.assertEqual(self.first.template, 'modern')
        self.client.post(url, {'template': 'hacker'})
        self.first.refresh_from_db()
        self.assertEqual(self.first.template, 'modern')

    def test_changing_state_requires_post(self):
        item = self.first.items.first()
        for name, args in (('item_toggle', [self.first.pk, item.pk]),
                           ('item_up', [self.first.pk, item.pk]),
                           ('set_template', [self.first.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 405, name)

    def test_editor_adds_new_profile_record_as_hidden(self):
        Experience.objects.create(profile=self.user.profile, company='Gamma Corp', position='New',
                                  start_date=datetime.date(2024, 1, 1))
        self.client.get(reverse('resume_editor', args=[self.first.pk]))
        new_item = self.first.items.get(item_id=Experience.objects.get(company='Gamma Corp').pk)
        self.assertFalse(new_item.is_visible)

    def test_text_override_saved_only_for_experience_and_projects(self):
        item = self.first.items.first()
        self.client.post(reverse('item_text', args=[self.first.pk, item.pk]),
                         {'text_override': '  Только для этой вакансии '})
        item.refresh_from_db()
        self.assertEqual(item.text_override, 'Только для этой вакансии')
        self.assertEqual(Experience.objects.get(pk=item.item_id).description, '')

    def test_preview_contains_resume_text_and_hidden_items_are_absent(self):
        item = self.first.items.first()
        self.client.post(reverse('item_toggle', args=[self.first.pk, item.pk]))
        response = self.client.get(reverse('resume_preview', args=[self.first.pk]))
        self.assertEqual(response.status_code, 200)
        hidden = Experience.objects.get(pk=item.item_id)
        self.assertNotContains(response, hidden.company)

    def test_preview_can_be_embedded_in_iframe_on_same_site(self):
        response = self.client.get(reverse('resume_preview', args=[self.first.pk]))
        self.assertEqual(response.headers.get('X-Frame-Options'), 'SAMEORIGIN')


class PageSmokeTests(TestCase):
    """Каждая страница открывается и не падает на шаблоне."""

    def setUp(self):
        self.user = User.objects.create_user('alex', password=PASSWORD)
        profile = self.user.profile
        profile.full_name = 'Алексей Иванов'
        profile.headline = 'Backend-разработчик'
        profile.city = 'Москва'
        profile.save()
        self.exp = Experience.objects.create(
            profile=profile, company='Acme', position='Backend-разработчик',
            start_date=datetime.date(2022, 3, 1), description='Серверная часть.',
        )
        Achievement.objects.create(experience=self.exp, text='Перевёл уведомления в фон')
        self.skill = Skill.objects.create(profile=profile, name='Python', level=5)
        self.project = Project.objects.create(profile=profile, title='Сервис задач',
                                              technologies='Django', url='https://example.com')
        self.edu = Education.objects.create(profile=profile, institution='Университет',
                                            degree='Информатика', start_year=2016, end_year=2020)
        self.resume = Resume.objects.create(user=self.user, title='Backend', target_role='Backend')
        sync_items(self.resume, default_visible=True)

    def test_public_pages(self):
        for name in ('home', 'login', 'register'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_logged_in_pages(self):
        self.client.login(username='alex', password=PASSWORD)
        urls = [reverse('home'), reverse('profile'), reverse('resume_list'),
                reverse('resume_new'), reverse('resume_editor', args=[self.resume.pk]),
                reverse('experience_detail', args=[self.exp.pk])]
        objects = {'experience': self.exp, 'skills': self.skill,
                   'projects': self.project, 'education': self.edu}
        for kind, obj in objects.items():
            urls += [reverse('item_list', args=[kind]), reverse('item_add', args=[kind]),
                     reverse('item_edit', args=[kind, obj.pk])]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_both_templates_render(self):
        self.client.login(username='alex', password=PASSWORD)
        for template in ('classic', 'modern'):
            self.resume.template = template
            self.resume.save()
            response = self.client.get(reverse('resume_preview', args=[self.resume.pk]))
            self.assertContains(response, 'Алексей Иванов')
            self.assertContains(response, 'Перевёл уведомления в фон')

    @unittest.skipUnless(HAS_WEASYPRINT, 'WeasyPrint не установлен или не хватает системных библиотек')
    def test_pdf_is_downloaded(self):
        self.client.login(username='alex', password=PASSWORD)
        for template in ('classic', 'modern'):
            self.resume.template = template
            self.resume.save()
            response = self.client.get(reverse('resume_pdf', args=[self.resume.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn('attachment', response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF'))
