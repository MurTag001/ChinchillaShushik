from django.contrib.auth import login, logout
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
from django.db.models import Count, OuterRef, Subquery, IntegerField
from django.db.models.functions import Coalesce
from django.urls import reverse_lazy
from django.views.generic import DetailView, UpdateView, CreateView, FormView
from gallery.models import Photo
from .forms import AccountDeleteForm, UserProfileForm, UserRegisterForm, UserLoginForm
from .models import User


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