from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    PasswordChangeView,
    PasswordChangeDoneView,
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, OuterRef, Q, Subquery, IntegerField
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView, UpdateView, CreateView, FormView, View
from gallery.models import Album, Photo
from .forms import AccountDeleteForm, DirectMessageForm, UserProfileForm, UserRegisterForm, UserLoginForm
from .models import (
    Conversation,
    DirectMessage,
    DirectMessageAttachment,
    User,
    validate_direct_attachment,
)


def annotate_albums(queryset):
    likes_subquery = (
        Photo.likes.through.objects.filter(photo__album=OuterRef('pk'))
        .values('photo__album')
        .annotate(cnt=Count('pk'))
        .values('cnt')
    )
    return (
        queryset.select_related('author')
        .annotate(
            photos_count=Count('photos', distinct=True),
            likes_count=Coalesce(Subquery(likes_subquery, output_field=IntegerField()), 0),
            comments_count=Count('photos__comments', distinct=True),
        )
        .order_by('-created_at', '-pk')
    )


class RegisterView(CreateView):
    model = User
    form_class = UserRegisterForm
    template_name = 'users/pages/register.html'
    success_url = reverse_lazy('users:profile')

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend='users.backends.EmailOrUsernameBackend')
        return response


class CustomLoginView(LoginView):
    form_class = UserLoginForm
    template_name = 'users/pages/login.html'
    redirect_authenticated_user = True


class ProfileDetailView(LoginRequiredMixin, DetailView):
    model = User
    template_name = 'users/pages/profile.html'
    context_object_name = 'profile_user'

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_albums'] = annotate_albums(self.request.user.albums.all())
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = 'users/pages/profile_edit.html'
    success_url = reverse_lazy('users:profile')

    def get_object(self, queryset=None):
        return self.request.user


class PublicProfileView(DetailView):
    model = User
    template_name = 'users/pages/public_profile.html'
    context_object_name = 'profile_user'
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        albums = self.object.albums.all()
        if self.request.user != self.object:
            albums = albums.filter(is_private=False)
        context['user_albums'] = annotate_albums(albums)
        return context


class UserPasswordChangeView(PasswordChangeView):
    template_name = 'users/pages/password_change.html'
    success_url = reverse_lazy('users:password_change_done')


class UserPasswordChangeDoneView(PasswordChangeDoneView):
    template_name = 'users/pages/password_change_done.html'


class UserPasswordResetView(PasswordResetView):
    template_name = 'users/pages/password_reset.html'
    email_template_name = 'users/emails/password_reset_email.html'
    subject_template_name = 'users/emails/password_reset_subject.txt'
    success_url = reverse_lazy('users:password_reset_done')


class UserPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'users/pages/password_reset_done.html'


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'users/pages/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')


class UserPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'users/pages/password_reset_complete.html'


class AccountDeleteView(LoginRequiredMixin, FormView):
    form_class = AccountDeleteForm
    template_name = 'users/pages/account_delete.html'
    success_url = reverse_lazy('gallery:home_page')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        logout(self.request)
        user.delete()
        return super().form_valid(form)


class InboxView(LoginRequiredMixin, ListView):
    template_name = 'users/pages/inbox.html'
    context_object_name = 'conversations'

    def get_queryset(self):
        user = self.request.user
        last_msg = DirectMessage.objects.filter(
            conversation=OuterRef('pk')
        ).order_by('-created_at', '-pk')

        return (
            Conversation.objects.filter(Q(user1=user) | Q(user2=user))
            .select_related('user1', 'user2')
            .annotate(
                last_body=Subquery(last_msg.values('body')[:1]),
                last_sender_id=Subquery(last_msg.values('sender_id')[:1]),
                last_created_at=Subquery(last_msg.values('created_at')[:1]),
                last_shared_photo_id=Subquery(last_msg.values('shared_photo_id')[:1]),
                last_shared_album_id=Subquery(last_msg.values('shared_album_id')[:1]),
                unread_count=Count(
                    'messages',
                    filter=Q(messages__is_read=False) & ~Q(messages__sender=user),
                ),
            )
            .order_by('-updated_at')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        items = []
        for conv in context['conversations']:
            items.append({
                'conversation': conv,
                'interlocutor': conv.get_interlocutor(self.request.user),
            })
        context['items'] = items
        return context


class ConversationView(LoginRequiredMixin, View):
    template_name = 'users/pages/conversation.html'

    def get_interlocutor(self, username):
        other = get_object_or_404(User, username=username)
        if other == self.request.user:
            return None
        return other

    def get_messages_qs(self, conversation):
        return (
            conversation.messages
            .select_related('sender', 'shared_photo__album', 'shared_album')
            .prefetch_related('attachments')
        )

    def get(self, request, username):
        other = self.get_interlocutor(username)
        if other is None:
            return redirect('users:inbox')

        conversation, _ = Conversation.get_or_create_pair(request.user, other)
        conversation.messages.filter(is_read=False).exclude(
            sender=request.user
        ).update(is_read=True)

        return render(
            request,
            self.template_name,
            {
                'conversation': conversation,
                'interlocutor': other,
                'chat_messages': self.get_messages_qs(conversation),
                'form': DirectMessageForm(),
            },
        )

    def post(self, request, username):
        other = self.get_interlocutor(username)
        if other is None:
            return redirect('users:inbox')

        conversation, _ = Conversation.get_or_create_pair(request.user, other)
        form = DirectMessageForm(request.POST, request.FILES)
        files = request.FILES.getlist('attachments')

        for f in files:
            try:
                validate_direct_attachment(f)
            except ValidationError as exc:
                form.add_error(None, exc)

        if form.is_valid():
            body = (form.cleaned_data.get('body') or '').strip()
            if not body and not files:
                form.add_error(None, 'Введите текст или прикрепите файл.')
            else:
                msg = form.save(commit=False)
                msg.conversation = conversation
                msg.sender = request.user
                msg.body = body
                msg.save()

                for f in files:
                    DirectMessageAttachment.objects.create(
                        message=msg,
                        file=f,
                        original_name=f.name,
                        file_size=f.size,
                    )

                Conversation.objects.filter(pk=conversation.pk).update(
                    updated_at=timezone.now()
                )
                return redirect(
                    reverse('users:conversation', kwargs={'username': other.username})
                )

        return render(
            request,
            self.template_name,
            {
                'conversation': conversation,
                'interlocutor': other,
                'chat_messages': self.get_messages_qs(conversation),
                'form': form,
            },
        )


def _can_share_album(album, user):
    return not album.is_private or album.author_id == user.pk


@login_required
@require_POST
def share_gallery_item(request):
    recipient = get_object_or_404(User, pk=request.POST.get('recipient_id'))
    if recipient.pk == request.user.pk:
        messages.error(request, 'Нельзя отправить сообщение самому себе.')
        return redirect(request.META.get('HTTP_REFERER', '/'))

    comment = (request.POST.get('body') or '').strip()
    photo_id = request.POST.get('photo_id')
    album_id = request.POST.get('album_id')

    shared_photo = None
    shared_album = None

    if photo_id:
        shared_photo = get_object_or_404(
            Photo.objects.select_related('album'), pk=photo_id
        )
        if not _can_share_album(shared_photo.album, request.user):
            raise PermissionDenied('Нельзя переслать фото из приватного альбома.')
    elif album_id:
        shared_album = get_object_or_404(Album, pk=album_id)
        if not _can_share_album(shared_album, request.user):
            raise PermissionDenied('Нельзя переслать приватный альбом.')
    else:
        messages.error(request, 'Не выбран объект для пересылки.')
        return redirect(request.META.get('HTTP_REFERER', '/'))

    conversation, _ = Conversation.get_or_create_pair(request.user, recipient)
    DirectMessage.objects.create(
        conversation=conversation,
        sender=request.user,
        body=comment,
        shared_photo=shared_photo,
        shared_album=shared_album,
    )
    conversation.save(update_fields=['updated_at'])
    messages.success(request, f'Отправлено пользователю {recipient.username}.')
    return redirect(request.META.get('HTTP_REFERER', '/'))