from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User


RESERVED_USERNAMES = {'admin', 'administrator', 'register', 'login', 'logout', 'profile',
                      'password-change', 'password-reset', 'settings', 'api', 'static', 'media',
                      }


class UsernameValidationMixin:
    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if username.lower() in RESERVED_USERNAMES:
            raise forms.ValidationError(
                'Этот логин зарезервирован системой. Пожалуйста, выберите другой.'
            )
        return username


class UserRegisterForm(UsernameValidationMixin, UserCreationForm):
    email = forms.EmailField(
        required=True,
        label='Электронная почта',
        widget=forms.EmailInput(attrs={'placeholder': 'example@mail.ru'})
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name']
        labels = {
            'username': 'Логин',
            'first_name': 'Имя (необязательно)',
        }


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Email или логин',
        widget=forms.TextInput(attrs={'placeholder': 'Введите email или логин'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'placeholder': 'Введите пароль'})
    )


class UserProfileForm(UsernameValidationMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'avatar']
        labels = {
            'username': 'Логин',
            'first_name': 'Имя',
            'last_name': 'Фамилия',
            'email': 'Электронная почта',
            'avatar': 'Аватарка',
        }
