import os
from django.db import models
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.conf import settings
from django.urls import reverse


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
    is_private = models.BooleanField(
        default=False,
        verbose_name='Приватный альбом'
    )
    favorites = models.ManyToManyField(
    settings.AUTH_USER_MODEL,
    related_name='favorite_albums',
    blank=True,
    verbose_name='В избранном у пользователей',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    class Meta:
        verbose_name = 'Альбом'
        verbose_name_plural = 'Альбомы'
        ordering = ['-created_at']

    def get_absolute_url(self):
        return reverse('gallery:album_detail', kwargs={'pk': self.pk})

    def __str__(self):
        return self.title


@receiver(post_delete, sender=Album)
def delete_album_cover_file(sender, instance, **kwargs):
    if instance.cover and os.path.isfile(instance.cover.path):
        os.remove(instance.cover.path)


@receiver(pre_save, sender=Album)
def delete_old_album_cover_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old_cover = Album.objects.get(pk=instance.pk).cover
    except Album.DoesNotExist:
        return
    new_cover = instance.cover
    if old_cover and old_cover != new_cover and os.path.isfile(old_cover.path):
        os.remove(old_cover.path)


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
    likes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='liked_photos',
        blank=True,
        verbose_name='Лайки'
    )
    favorites = models.ManyToManyField(
    settings.AUTH_USER_MODEL,
    related_name='favorite_photos',
    blank=True,
    verbose_name='В избранном у пользователей',
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата загрузки'
    )

    class Meta:
        verbose_name = 'Фотография'
        verbose_name_plural = 'Фотографии'
        ordering = ['-uploaded_at']

    def get_absolute_url(self):
        return reverse('gallery:photo_detail', kwargs={'pk': self.pk})

    def __str__(self):
        return self.title or f'Фото #{self.id} ({self.album.title})'


@receiver(post_delete, sender=Photo)
def delete_photo_file(sender, instance, **kwargs):
    if instance.image and os.path.isfile(instance.image.path):
        os.remove(instance.image.path)


class Comment(models.Model):
    photo = models.ForeignKey(
        Photo,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Фотография',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='photo_comments',
        verbose_name='Автор',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name='Родительский комментарий',
    )
    text = models.TextField(
        max_length=1000,
        verbose_name='Текст комментария'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    updated_at = models.DateTimeField(
         auto_now=True,
         verbose_name='Дата изменения',
    )

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    @property
    def is_edited(self):
        return (self.updated_at - self.created_at).total_seconds() > 1

    def __str__(self):
        return f'{self.author}: {self.text[:30]}'
