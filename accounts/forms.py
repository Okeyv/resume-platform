from django.contrib.auth.forms import AuthenticationForm, UserCreationForm


class LoginForm(AuthenticationForm):
    """Форма входа: стандартная логика Django, оформление под макет."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(
            {'class': 'input', 'autocomplete': 'username'}
        )
        self.fields['password'].widget.attrs.update(
            {'class': 'input', 'autocomplete': 'current-password'}
        )


class RegisterForm(UserCreationForm):
    """Форма регистрации: поля username, password1, password2."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(
            {'class': 'input', 'autocomplete': 'username', 'autofocus': True}
        )
        self.fields['password1'].widget.attrs.update(
            {'class': 'input', 'autocomplete': 'new-password'}
        )
        self.fields['password2'].widget.attrs.update(
            {'class': 'input', 'autocomplete': 'new-password'}
        )
