import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from resumes.models import Resume
from resumes.services import build_resume_document, sync_items

from .models import Achievement, Education, Experience, Profile, Project, Skill

User = get_user_model()
PASSWORD = 'test-pass-12345'


class ProfileCreationTests(TestCase):
    def test_profile_is_created_for_every_new_user(self):
        user = User.objects.create_user('newbie', password=PASSWORD)
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_profile_is_created_for_superuser_too(self):
        user = User.objects.create_superuser('boss', 'boss@example.com', PASSWORD)
        self.assertTrue(Profile.objects.filter(user=user).exists())


class ProfileCrudTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alex', password=PASSWORD)
        self.client.login(username='alex', password=PASSWORD)

    def test_basic_info_is_saved(self):
        response = self.client.post(reverse('profile'), {
            'full_name': 'Алексей Иванов', 'headline': 'Backend-разработчик',
            'email': 'alexey@example.com', 'phone': '+7 900', 'city': 'Москва',
            'links': 'github.com/alexey-ivanov', 'summary': 'Пять лет пишу код.',
        })
        self.assertRedirects(response, reverse('profile'))
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.full_name, 'Алексей Иванов')
        self.assertEqual(profile.initials, 'АИ')

    def test_add_edit_delete_skill(self):
        response = self.client.post(reverse('item_add', args=['skills']),
                                    {'name': 'Python', 'category': 'Языки', 'level': 5})
        self.assertRedirects(response, reverse('item_list', args=['skills']))
        skill = Skill.objects.get(profile__user=self.user)
        self.assertEqual(skill.level, 5)

        self.client.post(reverse('item_edit', args=['skills', skill.pk]),
                         {'name': 'Python 3', 'category': 'Языки', 'level': 4})
        skill.refresh_from_db()
        self.assertEqual((skill.name, skill.level), ('Python 3', 4))

        self.client.post(reverse('item_delete', args=['skills', skill.pk]))
        self.assertFalse(Skill.objects.filter(pk=skill.pk).exists())

    def test_skill_level_must_be_between_1_and_5(self):
        for bad in (0, 6, 9):
            response = self.client.post(reverse('item_add', args=['skills']),
                                        {'name': 'Rust', 'category': '', 'level': bad})
            self.assertEqual(response.status_code, 200)
        self.assertFalse(Skill.objects.filter(name='Rust').exists())

    def test_experience_end_date_cannot_precede_start(self):
        response = self.client.post(reverse('item_add', args=['experience']), {
            'position': 'Dev', 'company': 'Acme',
            'start_date': '2022-03-01', 'end_date': '2021-01-01', 'description': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Experience.objects.exists())

    def test_current_job_can_have_empty_end_date(self):
        response = self.client.post(reverse('item_add', args=['experience']), {
            'position': 'Dev', 'company': 'Acme', 'start_date': '2022-03-01',
            'end_date': '', 'description': '',
        })
        exp = Experience.objects.get()
        self.assertRedirects(response, reverse('experience_detail', args=[exp.pk]))
        self.assertIsNone(exp.end_date)
        self.assertEqual(exp.period, '03.2022 — наст. время')

    def test_education_years_are_validated(self):
        response = self.client.post(reverse('item_add', args=['education']), {
            'institution': 'Университет', 'degree': '', 'start_year': 2020, 'end_year': 2016,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Education.objects.exists())

    def test_add_project(self):
        self.client.post(reverse('item_add', args=['projects']), {
            'title': 'Сервис задач', 'technologies': 'Django', 'url': '', 'description': 'Учебный.',
        })
        self.assertEqual(Project.objects.get().title, 'Сервис задач')

    def test_achievements_add_and_delete(self):
        exp = Experience.objects.create(profile=self.user.profile, company='Acme', position='Dev',
                                        start_date=datetime.date(2022, 3, 1))
        self.client.post(reverse('achievement_add', args=[exp.pk]), {'text': 'Ускорил сборку вдвое'})
        achievement = Achievement.objects.get(experience=exp)
        self.assertEqual(achievement.text, 'Ускорил сборку вдвое')
        self.client.post(reverse('achievement_delete', args=[exp.pk, achievement.pk]))
        self.assertFalse(Achievement.objects.exists())

    def test_achievement_longer_than_300_chars_is_rejected(self):
        exp = Experience.objects.create(profile=self.user.profile, company='Acme', position='Dev',
                                        start_date=datetime.date(2022, 3, 1))
        self.client.post(reverse('achievement_add', args=[exp.pk]), {'text': 'x' * 301})
        self.assertFalse(Achievement.objects.exists())

    def test_delete_requires_post(self):
        skill = Skill.objects.create(profile=self.user.profile, name='Go', level=3)
        response = self.client.get(reverse('item_delete', args=['skills', skill.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())

    def test_deleting_profile_record_removes_it_from_resumes(self):
        skill = Skill.objects.create(profile=self.user.profile, name='Go', level=3)
        resume = Resume.objects.create(user=self.user, title='R')
        sync_items(resume, default_visible=True)
        self.client.post(reverse('item_delete', args=['skills', skill.pk]))
        self.assertEqual(build_resume_document(resume)['skills'], [])


class ProfileIsolationTests(TestCase):
    """Записи профиля пользователя A недоступны пользователю B во всех разделах."""

    def setUp(self):
        self.alice = User.objects.create_user('alice', password=PASSWORD)
        self.bob = User.objects.create_user('bob', password=PASSWORD)
        profile = self.alice.profile
        self.records = {
            'experience': Experience.objects.create(profile=profile, company='Acme', position='Dev',
                                                    start_date=datetime.date(2022, 3, 1)),
            'skills': Skill.objects.create(profile=profile, name='Python', level=5),
            'projects': Project.objects.create(profile=profile, title='Секретный проект'),
            'education': Education.objects.create(profile=profile, institution='Университет',
                                                  start_year=2016),
        }
        self.client.login(username='bob', password=PASSWORD)

    def test_other_user_gets_404_for_edit_and_delete_in_every_section(self):
        for kind, obj in self.records.items():
            self.assertEqual(self.client.get(reverse('item_edit', args=[kind, obj.pk])).status_code,
                             404, kind)
            self.assertEqual(self.client.post(reverse('item_delete', args=[kind, obj.pk])).status_code,
                             404, kind)
            self.assertTrue(type(obj).objects.filter(pk=obj.pk).exists(), kind)

    def test_other_user_does_not_see_foreign_records_in_lists(self):
        for kind in self.records:
            response = self.client.get(reverse('item_list', args=[kind]))
            self.assertNotContains(response, 'Секретный проект')
            self.assertNotContains(response, 'Acme')

    def test_other_user_cannot_open_foreign_experience_or_add_achievement(self):
        exp = self.records['experience']
        self.assertEqual(self.client.get(reverse('experience_detail', args=[exp.pk])).status_code, 404)
        response = self.client.post(reverse('achievement_add', args=[exp.pk]), {'text': 'чужое'})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Achievement.objects.exists())

    def test_other_user_cannot_delete_foreign_achievement(self):
        exp = self.records['experience']
        achievement = Achievement.objects.create(experience=exp, text='Достижение Алисы')
        url = reverse('achievement_delete', args=[exp.pk, achievement.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Achievement.objects.filter(pk=achievement.pk).exists())

    def test_anonymous_is_redirected_from_profile_pages(self):
        self.client.logout()
        for url in (reverse('profile'), reverse('item_list', args=['skills']),
                    reverse('item_add', args=['projects'])):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn('/login/', response['Location'])
