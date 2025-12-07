from rest_framework import serializers
from django.contrib.auth.models import User
from .models import ChatThread, Message


class UserBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name']


class MessageSerializer(serializers.ModelSerializer):
    sender = UserBasicSerializer(read_only=True)
    receiver = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = Message
        fields = ['id', 'thread', 'sender', 'receiver', 'content',
                  'created_at', 'is_read']
        read_only_fields = ['created_at']


class ChatThreadSerializer(serializers.ModelSerializer):
    participants = UserBasicSerializer(many=True, read_only=True)
    last_message = serializers.SerializerMethodField()
    other_participant = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatThread
        fields = ['id', 'participants', 'created_at', 'updated_at',
                  'last_message', 'other_participant']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_last_message(self, obj):
        last_msg = obj.messages.order_by('-created_at').first()
        if last_msg:
            return {
                'id': last_msg.id,
                'content': last_msg.content,
                'sender': last_msg.sender.username,
                'created_at': last_msg.created_at.isoformat(),
            }
        return None
    
    def get_other_participant(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                other = obj.other_participant(request.user)
                return {
                    'id': other.id,
                    'username': other.username,
                    'first_name': other.first_name,
                    'last_name': other.last_name,
                }
            except User.DoesNotExist:
                return None
        return None


class MessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['content']
    
    def create(self, validated_data):
        thread = self.context['thread']
        sender = self.context['sender']
        receiver = thread.other_participant(sender)
        
        message = Message.objects.create(
            thread=thread,
            sender=sender,
            receiver=receiver,
            content=validated_data['content']
        )
        thread.save(update_fields=['updated_at'])
        return message

