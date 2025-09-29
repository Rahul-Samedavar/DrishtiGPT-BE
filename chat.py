# chat.py
from typing import List, Optional, Dict, Any, AsyncGenerator
from database import DatabaseManager, ChatSession, Message
from ai_service import AIService

class ChatManager:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.ai_service = AIService()

    def create_session(self, user_id: int, title: str) -> ChatSession:
        """Create a new chat session"""
        return self.db_manager.create_session(user_id, title)

    def get_session(self, session_id: int, user_id: int) -> Optional[ChatSession]:
        """Get a specific session if it belongs to the user"""
        return self.db_manager.get_session(session_id, user_id)

    def get_user_sessions(self, user_id: int) -> List[ChatSession]:
        """Get all sessions for a user"""
        return self.db_manager.get_user_sessions(user_id)

    def delete_session(self, session_id: int, user_id: int) -> bool:
        """Delete a session if it belongs to the user"""
        return self.db_manager.delete_session(session_id, user_id)

    def add_message(self, session_id: int, content: str, role: str, file_paths: List[str] = None, file_urls: List[str] = None) -> Message:
        """Add a message to a session"""
        return self.db_manager.add_message(session_id, content, role, file_paths, file_urls)

    def get_session_messages(self, session_id: int) -> List[Message]:
        """Get all messages for a session"""
        return self.db_manager.get_session_messages(session_id)

    def _prepare_context_messages(self, messages: List[Message]) -> List[Dict[str, Any]]:
        """Prepare recent messages for AI context (last 5 human-bot pairs = 10 messages)"""
        # Convert Message objects to dict format for AI service
        context_messages = []
        for msg in messages:
            context_messages.append({
                'role': msg.role,
                'content': msg.content,
                'file_paths': msg.file_paths,
                'created_at': msg.created_at
            })
        return context_messages

    async def generate_ai_response(self, message: str, session_id: int, file_paths: List[str] = None) -> AsyncGenerator[str, None]:
        """
        Generate AI response with context from recent messages
        """
        try:
            # Get recent messages for context
            recent_messages = self.get_session_messages(session_id)
            context_messages = self._prepare_context_messages(recent_messages)
            
            # Generate streaming response
            async for chunk in self.ai_service.generate_chat_response(
                message=message,
                context_messages=context_messages,
                image_paths=file_paths or []
            ):
                yield chunk
        
        except Exception as e:
            error_msg = f"Error generating AI response: {str(e)}"
            print(error_msg)
            yield error_msg

    async def analyze_images_batch(self, prompt: str, image_paths: List[str]) -> List[str]:
        """
        Analyze multiple images with a single prompt
        """
        try:
            return await self.ai_service.analyze_images(prompt, image_paths)
        except Exception as e:
            error_msg = f"Error analyzing images: {str(e)}"
            print(error_msg)
            return error_msg