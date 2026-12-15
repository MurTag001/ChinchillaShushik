from django.contrib import admin
from django.db.models import Count
from .models import Conversation, DirectMessage, User


admin.site.register(User)


class DirectMessageInline(admin.TabularInline):
    model = DirectMessage
    extra = 0
    fields = ('sender', 'body', 'is_read', 'created_at')
    readonly_fields = ('sender', 'body', 'is_read', 'created_at')
    can_delete = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user1', 'user2', 'messages_count', 'updated_at')
    search_fields = ('user1__username', 'user2__username')
    readonly_fields = ('updated_at',)
    raw_id_fields = ('user1', 'user2')
    inlines = (DirectMessageInline,)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related('user1', 'user2')
            .annotate(_messages_count=Count('messages'))
        )

    @admin.display(description='Сообщений', ordering='_messages_count')
    def messages_count(self, obj):
        return obj._messages_count


@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'sender', 'short_body', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender__username', 'body')
    readonly_fields = ('created_at',)
    list_select_related = ('conversation__user1', 'conversation__user2', 'sender')

    @admin.display(description='Текст')
    def short_body(self, obj):
        return obj.body[:60] + '…' if len(obj.body) > 60 else obj.body
