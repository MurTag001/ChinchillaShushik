from django import forms
from .models import Album


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_file_clean(d, initial) for d in data]
        return [single_file_clean(data, initial)]


class AlbumForm(forms.ModelForm):
    class Meta:
        model = Album
        fields = ['title', 'description', 'cover', 'is_private']
        labels = {
            'title': 'Название альбома',
            'description': 'Описание',
            'cover': 'Обложка альбома',
            'is_private': 'Приватный альбом (виден только мне)',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class PhotoForm(forms.Form):
    images = MultipleFileField(
        label='Выберите фотографии (можно несколько сразу)',
        required=True
    )
    title = forms.CharField(
        max_length=200,
        required=False,
        label='Общая подпись к фото (необязательно)',
        widget=forms.TextInput(attrs={'placeholder': 'Например: Шушик на прогулке'})
    )

SORT_CHOICES = (('newest', 'Сначала новые'), ('oldest', 'Сначала старые'), ('title_asc', 'По названию (А–Я)'), ('title_desc', 'По названию (Я–А)'))

class AlbumSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        label='Поиск альбомов',
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Название, описание или автор…',
                'class': 'search-input',
                'autocomplete': 'off',
                'aria-label': 'Поиск альбомов'
                }
            )
    )
    sort = forms.ChoiceField(
        required=False,
        label='Сортировка',
        choices=(('', 'Сортировка'),) + SORT_CHOICES, initial='newest')

class PhotoSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        label='Поиск фотографий',
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Введите подпись фотографии…',
                'class': 'search-input',
                'autocomplete': 'off',
                'aria-label': 'Поиск фотографий'
                }
            )
    )
    sort = forms.ChoiceField(
        required=False,
        label='Сортировка',
        choices=(('', 'Сортировка'),) + SORT_CHOICES, initial='newest')