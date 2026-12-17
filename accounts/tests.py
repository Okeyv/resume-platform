from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from profiles.models import Profile

User = get_user_model()
PASSWORD = 'Str0ng-pass-987'


class AuthFlowTests(TestCase):
    def test_register_logs_in_and_creates_empty_profile(self):
        response = self.client.post(reverse('register'), {
            'username': 'newbie', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertRedirects(response, '/profile/')
        user = User.objects.get(username='newbie')
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(reverse('register'), {
            'username': 'newbie', 'password1': PASSWORD, 'password2': PASSWORD + '1',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newbie').exists())

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user('taken', password=PASSWORD)
        response = self.client.post(reverse('register'), {
            'username': 'taken', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='taken').count(), 1)

    def test_login_logout_login_again(self):
        User.objects.create_user('alex', password=PASSWORD)
        response = self.client.post(reverse('login'), {'username': 'alex', 'password': PASSWORD})
        self.assertRedirects(response, '/profile/')

        # выход — только POST (в Django 5 GET на LogoutView возвращает 405)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, '/')
        self.assertEqual(self.client.get(reverse('profile')).status_code, 302)

        response = self.client.post(reverse('login'), {'username': 'alex', 'password': PASSWORD})
        self.assertRedirects(response, '/profile/')

    def test_wrong_password_shows_form_again(self):
        User.objects.create_user('alex', password=PASSWORD)
        response = self.client.post(reverse('login'), {'username': 'alex', 'password': 'nope'})
        self.assertEqual(response.status_code, 200)

    def test_anonymous_is_redirected_to_login(self):
        for url in ('/profile/', '/resumes/'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn('/login/', response['Location'])

    def test_logged_in_user_is_redirected_away_from_login_and_register(self):
        User.objects.create_user('alex', password=PASSWORD)
        self.client.login(username='alex', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('register')).status_code, 302)
        self.assertEqual(self.client.get(reverse('login')).status_code, 302)
