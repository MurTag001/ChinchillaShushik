from django.urls import path

from . import views

app_name = 'gallery'

urlpatterns = [
    path('', views.HomePageView.as_view(), name='home_page'),
    path('api/random-photo/', views.RandomPhotoAPIView.as_view(), name='random_photo_api'),
    path('album/', views.AlbumListView.as_view(), name='album_list'),
    path('album/create/', views.AlbumCreateView.as_view(), name='album_create'),
    path('album/<int:pk>/', views.AlbumDetailView.as_view(), name='album_detail'),
    path('album/<int:pk>/edit/', views.AlbumUpdateView.as_view(), name='album_update'),
    path('album/<int:pk>/delete/', views.AlbumDeleteView.as_view(), name='album_delete'),
    path('album/<int:pk>/add-photo/', views.PhotoCreateView.as_view(), name='photo_add'),
    path('album/<int:pk>/photos/delete/', views.PhotoBulkDeleteView.as_view(), name='photo_bulk_delete'),
    path('album/<int:pk>/favorite/', views.AlbumFavoriteToggleView.as_view(), name='album_favorite_toggle'),
    path('favorites/', views.FavoriteListView.as_view(), name='favorites'),
    path('photo/<int:pk>/', views.PhotoDetailView.as_view(), name='photo_detail'),
    path('photo/<int:pk>/delete/', views.PhotoDeleteView.as_view(), name='photo_delete'),
    path('photo/<int:pk>/update-title/', views.PhotoUpdateTitleView.as_view(), name='photo_update_title'),
    path('photo/<int:pk>/like/', views.PhotoLikeToggleView.as_view(), name='photo_like'),
    path('photo/<int:pk>/comment/', views.CommentCreateView.as_view(), name='photo_comment'),
    path('photo/<int:pk>/favorite/', views.PhotoFavoriteToggleView.as_view(), name='photo_favorite_toggle'),
    path('comment/<int:pk>/edit/', views.CommentUpdateView.as_view(), name='comment_edit'),
    path('comment/<int:pk>/delete/', views.CommentDeleteView.as_view(), name='comment_delete'),
]