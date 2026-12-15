from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import DirectMessage, User 


RESERVED_USERNAMES = {'admin', 'administrator', 'register', 'login', 'logout', 'profile',
                      'password-change', 'password-reset', 'settings', 'api', 'static', 'media',
                      'messages',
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


class AccountDeleteForm(forms.Form):
    password = forms.CharField(
        label='Текущий пароль',
        widget=forms.PasswordInput(attrs={'placeholder': 'Введите пароль для подтверждения'}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if not self.user.check_password(password):
            raise forms.ValidationError('Неверный пароль.')
        return password


class DirectMessageForm(forms.ModelForm):
    class Meta:
        model = DirectMessage
        fields = ['body']
        labels = {'body': ''}
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Напишите сообщение...',
                    'maxlength': 2000,
                }
            ),
        }

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if not body:
            raise forms.ValidationError('Сообщение не может быть пустым.')
        return body
