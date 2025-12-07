from django.conf import settings
from django.db import migrations, models


def assign_threads(apps, schema_editor):
    ChatThread = apps.get_model("chat", "ChatThread")
    Message = apps.get_model("chat", "Message")

    thread_cache = {}

    for message in Message.objects.all().iterator():
        key = tuple(sorted((message.sender_id, message.receiver_id)))
        thread = thread_cache.get(key)
        if thread is None:
            thread = ChatThread.objects.create()
            thread.participants.add(*key)
            thread_cache[key] = thread
        message.thread = thread
        message.save(update_fields=["thread"])


def noop_reverse(apps, schema_editor):
    # No-op: thread information would be lost, so we leave data in place.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("chat", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ChatThread",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "participants",
                    models.ManyToManyField(related_name="chat_threads", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "ordering": ["-updated_at"],
            },
        ),
        migrations.RenameField(
            model_name="message",
            old_name="timestamp",
            new_name="created_at",
        ),
        migrations.AddField(
            model_name="message",
            name="is_read",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="message",
            name="thread",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.CASCADE,
                related_name="messages",
                to="chat.chatthread",
            ),
        ),
        migrations.AlterModelOptions(
            name="message",
            options={"ordering": ["created_at"]},
        ),
        migrations.RunPython(assign_threads, noop_reverse),
        migrations.AlterField(
            model_name="message",
            name="thread",
            field=models.ForeignKey(
                on_delete=models.deletion.CASCADE,
                related_name="messages",
                to="chat.chatthread",
            ),
        ),
    ]

