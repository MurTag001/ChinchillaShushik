import json
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Count, OuterRef, Subquery, IntegerField
from django.db.models.functions import Coalesce
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    TemplateView,
    ListView,
    DetailView,
    CreateView,
    FormView,
    DeleteView,
    UpdateView,
)
from .models import Album, Photo, Comment
from .forms import (
    AlbumForm,
    PhotoForm,
    AlbumSearchForm,
    PhotoSearchForm,
)

User = get_user_model()

def is_ajax_request(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def annotate_albums(queryset):
    likes_subquery = (
        Photo.likes.through.objects.filter(photo__album=OuterRef('pk'))
        .values('photo__album')
        .annotate(cnt=Count('pk'))
        .values('cnt')
    )
    return queryset.annotate(
        photos_count=Count('photos', distinct=True),
        likes_count=Coalesce(Subquery(likes_subquery, output_field=IntegerField()), 0),
        comments_count=Count('photos__comments', distinct=True),
    )


class HomePageView(TemplateView):
    template_name = 'gallery/pages/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        public_albums = Album.objects.filter(is_private=False).select_related('author')
        public_photos = Photo.objects.filter(album__is_private=False).select_related('album', 'album__author')

        context['best_photo'] = (
            public_photos.annotate(likes_count=Count('likes', distinct=True))
            .order_by('-likes_count', '-uploaded_at', '-pk')
            .first()
        )
        context['random_photo'] = public_photos.order_by('?').first()
        context['featured_albums'] = public_albums.order_by('-created_at', '-pk')[:3]
        context['albums_count'] = public_albums.count()
        context['photos_count'] = public_photos.count()

        used_photo_ids = [
            photo.pk
            for photo in (context['best_photo'], context['random_photo'])
            if photo is not None
        ]

        context['side_chinchillas'] = list(
            public_photos
            .exclude(pk__in=used_photo_ids)
            .order_by('?')[:4]
        )
        return context


class RandomPhotoAPIView(View):
    def get(self, request, *args, **kwargs):
        exclude_id = request.GET.get('exclude')
        photos = Photo.objects.select_related('album').all()

        if exclude_id and exclude_id.isdigit() and photos.count() > 1:
            photos = photos.exclude(id=int(exclude_id))

        photo = photos.order_by('?').first()

        if not photo:
            return JsonResponse({'error': 'Нет фотографий'}, status=404)

        return JsonResponse({
            'id': photo.id,
            'image_url': photo.image.url,
            'title': photo.title or 'Сюрприз из галереи',
            'album_title': photo.album.title if photo.album else 'Без альбома',
            'url': photo.get_absolute_url(),
        })


class AlbumListView(ListView):
    model = Album
    template_name = 'gallery/pages/album_list.html'
    context_object_name = 'albums'
    paginate_by = 12

    def get_queryset(self):
        queryset = annotate_albums(
            Album.objects.filter(is_private=False).select_related('author')
        )
        self.filter_form = AlbumSearchForm(self.request.GET or None)

        if self.filter_form.is_valid():
            query = self.filter_form.cleaned_data.get('q', '').strip()
            sort = self.filter_form.cleaned_data.get('sort') or 'newest'

            if query:
                queryset = queryset.filter(
                    Q(title__icontains=query)
                    | Q(description__icontains=query)
                    | Q(author__username__icontains=query)
                    | Q(author__first_name__icontains=query)
                    | Q(author__last_name__icontains=query)
                )

            ordering = {
                'newest': ('-created_at', '-pk'),
                'oldest': ('created_at', 'pk'),
                'title_asc': ('title', '-created_at'),
                'title_desc': ('-title', '-created_at'),
                'popular': ('-likes_count', '-comments_count', '-created_at'),
            }
            queryset = queryset.order_by(
                *ordering.get(sort, ordering['newest'])
            )
        else:
            queryset = queryset.order_by('-created_at', '-pk')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = getattr(
            self,
            'filter_form',
            AlbumSearchForm(self.request.GET or None),
        )
        return context

    def render_to_response(self, context, **kwargs):
        if is_ajax_request(self.request):
            page_obj = context.get('page_obj')
            template = (
                'gallery/includes/_album_grid.html'
                if isinstance(self, AlbumListView)
                else 'gallery/includes/_photo_grid.html'
            )
            html = render_to_string(
                template,
                context,
                request=self.request,
            )
            return JsonResponse({
                'html': html,
                'has_next': page_obj.has_next() if page_obj else False,
                'next_page': page_obj.next_page_number() if page_obj and page_obj.has_next() else None,
            })
        return super().render_to_response(context, **kwargs)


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
        self.filter_form = PhotoSearchForm(self.request.GET or None)
        context['is_favorited'] = (
            self.request.user.is_authenticated
            and self.object.favorites.filter(pk=self.request.user.pk).exists()
        )

        photos = self.object.photos.annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
        )

        user = self.request.user
        if user.is_authenticated:
            context['share_recipients'] = (
                User.objects.exclude(pk=user.pk)
                .only('id', 'username')
                .order_by('username')
            )
        else:
            context['share_recipients'] = User.objects.none()

        if self.filter_form.is_valid():
            query = self.filter_form.cleaned_data.get('q', '').strip()
            sort = self.filter_form.cleaned_data.get('sort') or 'newest'

            if query:
                photos = photos.filter(title__icontains=query)

            ordering = {
                'newest': ('-uploaded_at', '-pk'),
                'oldest': ('uploaded_at', 'pk'),
                'title_asc': ('title', '-uploaded_at'),
                'title_desc': ('-title', '-uploaded_at'),
                'popular': ('-likes_count', '-comments_count', '-uploaded_at'),
            }
            photos = photos.order_by(
                *ordering.get(sort, ordering['newest'])
            )
        else:
            photos = photos.order_by('-uploaded_at', '-pk')

        paginator = Paginator(photos, 16)
        page_number = self.request.GET.get('page', 1)
        page_obj = paginator.get_page(page_number)

        context['photos'] = page_obj
        context['page_obj'] = page_obj
        context['filter_form'] = self.filter_form
        context['is_author'] = (
            self.request.user.is_authenticated
            and self.request.user == self.object.author
        )
        return context

    def render_to_response(self, context, **kwargs):
        if is_ajax_request(self.request):
            page_obj = context.get('page_obj')
            template = (
                'gallery/includes/_album_grid.html'
                if isinstance(self, AlbumListView)
                else 'gallery/includes/_photo_grid.html'
            )
            html = render_to_string(
                template,
                context,
                request=self.request,
            )
            return JsonResponse({
                'html': html,
                'has_next': page_obj.has_next() if page_obj else False,
                'next_page': page_obj.next_page_number() if page_obj and page_obj.has_next() else None,
            })
        return super().render_to_response(context, **kwargs)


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
                title=title,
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
        user = self.request.user
        context['is_author'] = user.is_authenticated and self.request.user == self.object.album.author
        context['is_liked'] = user.is_authenticated and self.object.likes.filter(pk=user.pk).exists()
        context['is_favorited'] = user.is_authenticated and self.object.favorites.filter(pk=user.pk).exists()

        if user.is_authenticated:
            context['share_recipients'] = (
                User.objects.exclude(pk=user.pk)
                .only('id', 'username')
                .order_by('username')
            )
        else:
            context['share_recipients'] = User.objects.none()

        all_comments = list(self.object.comments.select_related('author'))
        comment_map = {c.pk: c for c in all_comments}
        root_comments = []

        for comment in all_comments:
            comment.children = []

        for comment in all_comments:
            if comment.parent_id and comment.parent_id in comment_map:
                comment_map[comment.parent_id].children.append(comment)
            else:
                root_comments.append(comment)

        context['comments'] = root_comments
        context['total_comments'] = len(all_comments)
        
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
            photo.title = data.get('title', '').strip()
            photo.save(update_fields=['title'])
            return JsonResponse({
                'status': 'ok',
                'title': photo.title or 'Без названия',
            })
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Некорректные данные'}, status=400)


class PhotoLikeToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        photo = get_object_or_404(Photo, pk=pk)
        if photo.album.is_private and photo.album.author != request.user:
            return JsonResponse({'error': 'Доступ запрещён'}, status=403)

        if photo.likes.filter(pk=request.user.pk).exists():
            photo.likes.remove(request.user)
            liked = False
        else:
            photo.likes.add(request.user)
            liked = True

        return JsonResponse({
            'status': 'ok',
            'liked': liked,
            'likes_count': photo.likes.count()
        })


class CommentCreateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        photo = get_object_or_404(Photo, pk=pk)
        if photo.album.is_private and photo.album.author != request.user:
            return JsonResponse({'error': 'Доступ запрещён'}, status=403)

        try:
            data = json.loads(request.body)
            text = data.get('text', '').strip()
            parent_id = data.get('parent_id')

            if not text:
                return JsonResponse({'error': 'Комментарий не может быть пустым'}, status=400)

            parent = None
            if parent_id:
                parent = get_object_or_404(Comment, pk=parent_id, photo=photo)

            comment = Comment.objects.create(
                photo=photo,
                author=request.user,
                parent=parent,
                text=text
            )
            author_name = request.user.first_name or request.user.username
            return JsonResponse({
                'status': 'ok',
                'id': comment.pk,
                'parent_id': comment.parent_id,
                'author': author_name,
                'author_url': reverse('users:public_profile', kwargs={'username': request.user.username}),
                'text': comment.text,
                'created_at': comment.created_at.isoformat(),
                'edit_url': reverse('gallery:comment_edit', args=[comment.id]),
                'delete_url': reverse('gallery:comment_delete', args=[comment.id]),
            })
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Некорректные данные'}, status=400)


class CommentUpdateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        comment = get_object_or_404(Comment, pk=pk)

        if comment.author != request.user:
            return JsonResponse(
                {'status': 'error', 'message': 'Нет прав на редактирование.'},
                status=403,
            )

        try:
            data = json.loads(request.body)
            new_text = data.get('text', '').strip()
        except json.JSONDecodeError:
            new_text = request.POST.get('text', '').strip()

        if not new_text:
            return JsonResponse(
                {'status': 'error', 'message': 'Текст не может быть пустым.'},
                status=400,
            )

        if len(new_text) > 1000:
            return JsonResponse(
                {'status': 'error', 'message': 'Максимум 1000 символов.'},
                status=400,
            )

        comment.text = new_text
        comment.save(update_fields=['text', 'updated_at'])

        return JsonResponse({
            'status': 'ok',
            'id': comment.id,
            'parent_id': comment.parent_id,
            'author': comment.author.first_name or comment.author.username,
            'author_url': reverse('users:public_profile', args=[comment.author.username]),
            'text': comment.text,
            'is_edited': True,
            'created_at': comment.created_at.isoformat(),
            'edit_url': reverse('gallery:comment_edit', args=[comment.id]),
            'delete_url': reverse('gallery:comment_delete', args=[comment.id]),
        })


class CommentDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        comment = get_object_or_404(
            Comment.objects.select_related('photo__album'),
            pk=pk,
        )
        photo = comment.photo
        is_comment_author = comment.author == request.user
        is_photo_owner = photo.album.author == request.user

        if not (is_comment_author or is_photo_owner):
            return JsonResponse(
                {'status': 'error', 'message': 'Нет прав на удаление.'},
                status=403,
            )

        comment.delete()
        total_comments = photo.comments.count()

        return JsonResponse({
            'status': 'ok',
            'total_comments': total_comments,
        })


class PhotoBulkDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        album = get_object_or_404(Album, pk=pk)

        if album.author != request.user:
            return JsonResponse(
                {'status': 'error', 'message': 'Нет прав на удаление фотографий из этого альбома.'},
                status=403,
            )

        try:
            data = json.loads(request.body)
            photo_ids = data.get('photo_ids', [])
        except json.JSONDecodeError:
            return JsonResponse(
                {'status': 'error', 'message': 'Некорректные данные.'},
                status=400,
            )

        if not photo_ids or not isinstance(photo_ids, list):
            return JsonResponse(
                {'status': 'error', 'message': 'Не выбраны фотографии для удаления.'},
                status=400,
            )

        photos_to_delete = Photo.objects.filter(album=album, pk__in=photo_ids)
        deleted_count = photos_to_delete.count()
        photos_to_delete.delete()

        return JsonResponse({
            'status': 'ok',
            'deleted_count': deleted_count,
            'remaining_count': album.photos.count(),
        })


class AlbumFavoriteToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        album = get_object_or_404(Album, pk=pk)
        if album.is_private and album.author != request.user:
            return JsonResponse({'error': 'Доступ запрещён'}, status=403)

        if album.favorites.filter(pk=request.user.pk).exists():
            album.favorites.remove(request.user)
            is_favorited = False
        else:
            album.favorites.add(request.user)
            is_favorited = True

        return JsonResponse({
            'status': 'ok',
            'is_favorited': is_favorited,
            'favorites_count': album.favorites.count(),
        })


class PhotoFavoriteToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        photo = get_object_or_404(Photo, pk=pk)
        if photo.album.is_private and photo.album.author != request.user:
            return JsonResponse({'error': 'Доступ запрещён'}, status=403)

        if photo.favorites.filter(pk=request.user.pk).exists():
            photo.favorites.remove(request.user)
            is_favorited = False
        else:
            photo.favorites.add(request.user)
            is_favorited = True

        return JsonResponse({
            'status': 'ok',
            'is_favorited': is_favorited,
            'favorites_count': photo.favorites.count(),
        })


class FavoriteListView(LoginRequiredMixin, TemplateView):
    template_name = 'gallery/pages/favorites.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        fav_albums = user.favorite_albums.filter(
            Q(is_private=False) | Q(author=user)
        ).select_related('author')
        context['albums'] = annotate_albums(fav_albums)

        fav_photos = (
            user.favorite_photos.filter(
                Q(album__is_private=False) | Q(album__author=user)
            )
            .annotate(
                likes_count=Count('likes', distinct=True),
                comments_count=Count('comments', distinct=True),
            )
            .order_by('-uploaded_at', '-pk')
        )
        context['photos'] = fav_photos
        return context
