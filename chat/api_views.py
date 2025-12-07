from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User

from .models import ChatThread, Message
from .serializers import (
    ChatThreadSerializer, MessageSerializer, MessageCreateSerializer
)


class ChatThreadViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ChatThreadSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ChatThread.objects.filter(
            participants=self.request.user
        ).prefetch_related('participants', 'messages__sender').order_by('-updated_at')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    @action(detail=False, methods=['post'])
    def start(self, request):
        """Start a new chat thread with another user"""
        user_id = request.data.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            other_user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if other_user == request.user:
            return Response(
                {'error': 'Cannot start chat with yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        thread = ChatThread.get_or_create_for_users(request.user, other_user)
        serializer = self.get_serializer(thread)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Get messages for a thread"""
        thread = self.get_object()
        messages = thread.messages.select_related('sender', 'receiver').order_by('created_at')
        serializer = MessageSerializer(messages, many=True)
        return Response(serializer.data)


class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        thread_id = self.request.query_params.get('thread_id')
        if thread_id:
            return Message.objects.filter(
                thread_id=thread_id,
                thread__participants=self.request.user
            ).select_related('sender', 'receiver').order_by('created_at')
        return Message.objects.filter(
            thread__participants=self.request.user
        ).select_related('sender', 'receiver').order_by('-created_at')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return MessageCreateSerializer
        return MessageSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        thread_id = self.request.data.get('thread_id')
        if thread_id:
            try:
                thread = ChatThread.objects.get(
                    pk=thread_id,
                    participants=self.request.user
                )
                context['thread'] = thread
                context['sender'] = self.request.user
            except ChatThread.DoesNotExist:
                pass
        return context
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark a message as read"""
        message = self.get_object()
        if message.receiver == request.user:
            message.mark_read()
            return Response({'status': 'marked as read'})
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

