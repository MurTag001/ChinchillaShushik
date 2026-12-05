from django import forms
from .models import Album

class AlbumForm(forms.ModelForm):
    class Meta:
        model = Album
        fields = ['title', 'description', 'cover']
        labels = {
            'title': 'Название альбома',
            'description': 'Описание',
            'cover': 'Обложка альбома',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }