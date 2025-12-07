from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from .models import ChatThread, Message


@login_required
def inbox(request):
    threads = (
        ChatThread.objects.filter(participants=request.user)
        .prefetch_related(
            "participants",
            Prefetch(
                "messages",
                queryset=Message.objects.select_related("sender").order_by("-created_at"),
            ),
        )
    )

    thread_items = []
    for thread in threads:
        last_message = next(iter(thread.messages.all()), None)
        try:
            other_user = thread.other_participant(request.user)
        except User.DoesNotExist:
            continue
        thread_items.append(
            {
                "thread": thread,
                "other_user": other_user,
                "last_message": last_message,
            }
        )

    context = {"threads": thread_items}
    return render(request, "chat/inbox.html", context)


@login_required
def conversation(request, thread_id: int):
    thread = get_object_or_404(
        ChatThread.objects.prefetch_related(
            "participants",
            Prefetch(
                "messages",
                queryset=Message.objects.select_related("sender").order_by("created_at"),
            ),
        ),
        pk=thread_id,
        participants=request.user,
    )

    try:
        other_user = thread.other_participant(request.user)
    except User.DoesNotExist:
        return redirect("chat:inbox")

    context = {
        "thread": thread,
        "other_user": other_user,
        "messages": thread.messages.all(),
    }
    return render(request, "chat/conversation.html", context)


@login_required
def start_chat(request, user_id: int):
    other_user = get_object_or_404(User, pk=user_id)
    if other_user == request.user:
        return redirect("chat:inbox")

    thread = ChatThread.get_or_create_for_users(request.user, other_user)
    return redirect("chat:conversation", thread_id=thread.pk)
