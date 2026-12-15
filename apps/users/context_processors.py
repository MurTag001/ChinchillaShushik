from .models import DirectMessage


def unread_messages_count(request):
    if not request.user.is_authenticated:
        return {'unread_messages_count': 0}

    count = (
        DirectMessage.objects.filter(
            conversation__user1=request.user,
            is_read=False,
        )
        .exclude(sender=request.user)
        .count()
        + DirectMessage.objects.filter(
            conversation__user2=request.user,
            is_read=False,
        )
        .exclude(sender=request.user)
        .count()
    )
    return {'unread_messages_count': count}