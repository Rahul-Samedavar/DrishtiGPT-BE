# chat.py
from typing import List, Optional
from database import DatabaseManager, ChatSession, Message

class ChatManager:
    def __init__(self):
        self.db_manager = DatabaseManager()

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

    def generate_ai_response(self, message: str, file_paths: List[str] = None) -> str:
        """
        Generate AI response (currently simulated)
        In a real implementation, this would integrate with your AI model
        """
        # Simulated AI responses based on input
        responses = {
            "hello": "Hello! How can I help you today?",
            "hi": "Hi there! What would you like to chat about?",
            "how are you": "I'm doing well, thank you for asking! How are you?",
            "what can you do": "I can help you with various tasks like answering questions, having conversations, and analyzing any images you share with me.",
            "default": "That's interesting! Tell me more about that topic. I'm here to help with any questions you might have."
        }
        
        # Simple keyword matching for demo
        message_lower = message.lower()
        for key, response in responses.items():
            if key in message_lower:
                if file_paths:
                    response += f" I can see you've shared {len(file_paths)} file(s) with me."
                return response
        
        # Default response
        response = responses["default"]
        if file_paths:
            response += f" I notice you've shared {len(file_paths)} file(s) - I can help analyze those too!"
        
        return response