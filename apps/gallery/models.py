import os
from django.db import models
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.conf import settings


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


@receiver(post_delete, sender=Photo)
def delete_photo_file(sender, instance, **kwargs):
    if instance.image and os.path.isfile(instance.image.path):
        os.remove(instance.image.path)