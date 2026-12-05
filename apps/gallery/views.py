from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import TemplateView, ListView, DetailView, CreateView, FormView
from .models import Album, Photo
from .forms import AlbumForm, PhotoForm


class HomePageView(TemplateView):
    template_name = "gallery/pages/index.html"


class AlbumListView(ListView):
    model = Album
    template_name = 'gallery/pages/album_list.html'
    context_object_name = 'albums'


class AlbumDetailView(DetailView):
    model = Album
    template_name = 'gallery/pages/album_detail.html'
    context_object_name = 'album'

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