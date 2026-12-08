import json
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import TemplateView, ListView, DetailView, CreateView, FormView, DeleteView, UpdateView
from .models import Album, Photo
from .forms import AlbumForm, PhotoForm


class HomePageView(TemplateView):
    template_name = "gallery/pages/index.html"


class AlbumListView(ListView):
    model = Album
    template_name = 'gallery/pages/album_list.html'
    context_object_name = 'albums'

    def get_queryset(self):
        return Album.objects.filter(is_private=False).select_related('author')


class AlbumDetailView(DetailView):
    model = Album
    template_name = 'gallery/pages/album_detail.html'
    context_object_name = 'album'

    def get_object(self, queryset=None):
        album = super().get_object(queryset)
        if album.is_private and album.author != self.request.user:
            raise PermissionDenied('Этот альбом является приватным.')
        return album

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['photos'] = self.object.photos.all()
        context['is_author'] = (
            self.request.user.is_authenticated and self.request.user == self.object.author
        )
        return context


class AlbumCreateView(LoginRequiredMixin, CreateView):
    model = Album
    form_class = AlbumForm
    template_name = 'gallery/pages/album_form.html'
    success_url = reverse_lazy('users:profile')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class AlbumUpdateView(LoginRequiredMixin, UpdateView):
    model = Album
    form_class = AlbumForm
    template_name = 'gallery/pages/album_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            raise PermissionDenied('Вы не можете редактировать чужой альбом.')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        return context

    def get_success_url(self):
        return reverse('gallery:album_detail', kwargs={'pk': self.object.pk})


class AlbumDeleteView(LoginRequiredMixin, DeleteView):
    model = Album
    success_url = reverse_lazy('users:profile')

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            raise PermissionDenied('Вы не можете удалять чужой альбом.')
        return super().dispatch(request, *args, **kwargs)


class AlbumUpdateView(LoginRequiredMixin, UpdateView):
    model = Album
    form_class = AlbumForm
    template_name = 'gallery/pages/album_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            raise PermissionDenied('Вы не можете редактировать чужой альбом.')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        return context

    def get_success_url(self):
        return reverse('gallery:album_detail', kwargs={'pk': self.object.pk})


class AlbumDeleteView(LoginRequiredMixin, DeleteView):
    model = Album
    success_url = reverse_lazy('users:profile')

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            raise PermissionDenied('Вы не можете удалять чужой альбом.')
        return super().dispatch(request, *args, **kwargs)


class PhotoCreateView(LoginRequiredMixin, FormView):
    form_class = PhotoForm
    template_name = 'gallery/pages/photo_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.album = get_object_or_404(Album, pk=self.kwargs['pk'])
        if self.album.author != request.user:
            raise PermissionDenied('Вы не можете добавлять фото в чужой альбом.')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['album'] = self.album
        return context

    def form_valid(self, form):
        images = form.cleaned_data['images']
        title = form.cleaned_data['title']

        for image in images:
            Photo.objects.create(
                album=self.album,
                image=image,
                title=title
            )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('gallery:album_detail', kwargs={'pk': self.album.pk})


class PhotoDetailView(DetailView):
    model = Photo
    template_name = 'gallery/pages/photo_detail.html'
    context_object_name = 'photo'

    def get_object(self, queryset=None):
        photo = super().get_object(queryset)
        if photo.album.is_private and photo.album.author != self.request.user:
            raise PermissionDenied('Эта фотография находится в приватном альбоме.')
        return photo

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_author'] = (
            self.request.user.is_authenticated and self.request.user == self.object.album.author
        )
        return context


class PhotoDeleteView(LoginRequiredMixin, DeleteView):
    model = Photo

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.album.author != request.user:
            raise PermissionDenied('Вы не можете удалять фотографии из чужого альбома.')
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('gallery:album_detail', kwargs={'pk': self.object.album.pk})

class PhotoUpdateTitleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        photo = get_object_or_404(Photo, pk=pk)
        
        if photo.album.author != request.user:
            return JsonResponse({'error': 'Нет прав для редактирования'}, status=403)
        
        try:
            data = json.loads(request.body)
            new_title = data.get('title', '').strip()
            photo.title = new_title
            photo.save(update_fields=['title'])
            
            return JsonResponse({
                'status': 'ok',
                'title': photo.title or 'Без названия'
            })
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Некорректные данные'}, status=400)