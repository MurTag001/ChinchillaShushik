from django.views.generic import TemplateView, ListView, DetailView
from .models import Album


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
        return context