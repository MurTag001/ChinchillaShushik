import os
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    email = models.EmailField(
        unique=True,
        verbose_name='Электронная почта'
    )
    avatar = models.ImageField(
        upload_to='users/avatars/%Y/%m/',
        blank=True,
        null=True,
        verbose_name='Аватарка'
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.username


@receiver(post_delete, sender=User)
def delete_user_avatar_file(sender, instance, **kwargs):
    if instance.avatar and os.path.isfile(instance.avatar.path):
        os.remove(instance.avatar.path)


@receiver(pre_save, sender=User)
def delete_old_user_avatar_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old_avatar = User.objects.get(pk=instance.pk).avatar
    except User.DoesNotExist:
        return
    new_avatar = instance.avatar
    if old_avatar and old_avatar != new_avatar and os.path.isfile(old_avatar.path):
        os.remove(old_avatar.path)


class Conversation(models.Model):
    user1 = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='conversations_as_first',
        verbose_name='Участник 1',
    )
    user2 = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='conversations_as_second',
        verbose_name='Участник 2',
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлён')

    class Meta:
        verbose_name = 'Диалог'
        verbose_name_plural = 'Диалоги'
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user1', 'user2'],
                name='unique_conversation_pair',
            ),
        ]

    def clean(self):
        if self.user1_id == self.user2_id:
            raise ValidationError('Нельзя создать диалог с самим собой.')

    def save(self, *args, **kwargs):
        if self.user1_id and self.user2_id and self.user1_id > self.user2_id:
            self.user1_id, self.user2_id = self.user2_id, self.user1_id
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def get_or_create_pair(cls, first_user, second_user):
        u1, u2 = sorted([first_user, second_user], key=lambda u: u.pk)
        return cls.objects.get_or_create(user1=u1, user2=u2)

    def get_interlocutor(self, current_user):
        return self.user2 if self.user1_id == current_user.pk else self.user1

    def __str__(self):
        return f'{self.user1.username} ↔ {self.user2.username}'


ALLOWED_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.webp', '.gif',
    '.pdf', '.txt', '.zip', '.doc', '.docx',
}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
MAX_FILE_SIZE_MB = 10


def validate_direct_attachment(file):
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f'Формат {ext or "без расширения"} не поддерживается.')
    if file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValidationError(f'Размер файла превышает {MAX_FILE_SIZE_MB} МБ.')


def direct_attachment_path(instance, filename):
    return f'users/messages/conv_{instance.message.conversation_id}/%Y/%m/{filename}'


class DirectMessage(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Диалог',
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_direct_messages',
        verbose_name='Отправитель',
    )
    body = models.TextField(
        max_length=2000,
        blank=True,
        verbose_name='Сообщение',
    )
    shared_photo = models.ForeignKey(
        'gallery.Photo',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shared_in_messages',
        verbose_name='Пересланное фото',
    )
    shared_album = models.ForeignKey(
        'gallery.Album',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shared_in_messages',
        verbose_name='Пересланный альбом',
    )
    is_read = models.BooleanField(default=False, verbose_name='Прочитано')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Отправлено')

    class Meta:
        verbose_name = 'Личное сообщение'
        verbose_name_plural = 'Личные сообщения'
        ordering = ['created_at', 'pk']

    def clean(self):
        if self.shared_photo_id and self.shared_album_id:
            raise ValidationError('Можно переслать либо фото, либо альбом.')

    def __str__(self):
        if self.body:
            preview = self.body[:30]
        elif self.shared_photo_id:
            preview = 'Фото из галереи'
        elif self.shared_album_id:
            preview = 'Альбом из галереи'
        else:
            preview = 'Вложение'
        return f'{self.sender.username}: {preview}'



class DirectMessageAttachment(models.Model):
    message = models.ForeignKey(
        DirectMessage,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='Сообщение',
    )
    file = models.FileField(
        upload_to='users/messages/%Y/%m/',
        validators=[validate_direct_attachment],
        verbose_name='Файл',
    )
    original_name = models.CharField(max_length=255, verbose_name='Имя файла')
    file_size = models.PositiveIntegerField(default=0, verbose_name='Размер (байт)')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='Загружен')

    class Meta:
        verbose_name = 'Вложение сообщения'
        verbose_name_plural = 'Вложения сообщений'

    @property
    def is_image(self):
        return os.path.splitext(self.original_name)[1].lower() in IMAGE_EXTENSIONS

    def __str__(self):
        return self.original_name


@receiver(post_delete, sender=DirectMessageAttachment)
def delete_direct_attachment_file(sender, instance, **kwargs):
    if instance.file and os.path.isfile(instance.file.path):
        os.remove(instance.file.path)
