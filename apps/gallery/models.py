from django.conf import settings
from django.db import models


class Album(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='albums',
        verbose_name='Автор',
        null=True,
        blank=True
    )
    title = models.CharField(
        max_length=200,
        verbose_name='Название альбома'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )
    cover = models.ImageField(
        upload_to='gallery/covers/',
        blank=True,
        null=True,
        verbose_name='Обложка альбома'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    class Meta:
        verbose_name = 'Альбом'
        verbose_name_plural = 'Альбомы'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Photo(models.Model):
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name='photos',
        verbose_name='Альбом'
    )
    title = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Подпись к фото'
    )
    image = models.ImageField(
        upload_to='gallery/photos/%Y/%m/',
        verbose_name='Фотография'
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата загрузки'
    )

    class Meta:
        verbose_name = 'Фотография'
        verbose_name_plural = 'Фотографии'
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title or f'Фото #{self.id} ({self.album.title})'