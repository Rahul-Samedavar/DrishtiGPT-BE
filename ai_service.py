# ai_service.py
import os
import openai
import asyncio
import base64
from typing import List, Dict, Any, AsyncGenerator
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class AIService:
    def __init__(self):
        self.api_key = os.getenv("ROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("ROUTER_API_KEY not found. Please check your .env file.")
        
        self.client = openai.OpenAI(
            api_key=self.api_key,
            base_url="https://router.requesty.ai/v1",
            default_headers={"Authorization": f"Bearer {self.api_key}"}
        )
        self.model = "vertex/google/gemini-2.5-flash"
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64"""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            print(f"Error encoding image {image_path}: {e}")
            return ""
    
    def _get_image_mime_type(self, image_path: str) -> str:
        """Get MIME type based on file extension"""
        extension = Path(image_path).suffix.lower()
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        return mime_types.get(extension, 'image/jpeg')
    
    def _build_message_content(self, text: str, image_paths: List[str] = None) -> List[Dict[str, Any]]:
        """Build message content with text and images"""
        content = []
        
        # Add text content
        if text:
            content.append({
                "type": "text",
                "text": text
            })
        
        # Add image content
        if image_paths:
            for image_path in image_paths:
                if os.path.exists(image_path):
                    base64_image = self._encode_image(image_path)
                    if base64_image:
                        mime_type = self._get_image_mime_type(image_path)
                        content.append({
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        })
        
        return content
    
    def _prepare_context_messages(self, messages: List[Dict[str, Any]], current_message: str, current_images: List[str] = None) -> List[Dict[str, Any]]:
        """Prepare the last 5 messages for context"""
        context_messages = []
        
        # Add last 5 messages (or fewer if not available)
        recent_messages = messages[-10:] if len(messages) > 10 else messages  # Get last 10 to ensure 5 pairs
        
        for msg in recent_messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            file_paths = msg.get('file_paths', [])
            
            # Build content with images if present
            message_content = self._build_message_content(content, file_paths)
            
            if message_content:
                context_messages.append({
                    "role": role,
                    "content": message_content if len(message_content) > 1 else content
                })
        
        # Add current message
        current_content = self._build_message_content(current_message, current_images)
        context_messages.append({
            "role": "user",
            "content": current_content if len(current_content) > 1 else current_message
        })
        
        return context_messages
    
    async def generate_chat_response(self, 
                                   message: str, 
                                   context_messages: List[Dict[str, Any]] = None,
                                   image_paths: List[str] = None) -> AsyncGenerator[str, None]:
        """Generate streaming chat response"""
        try:
            # Prepare messages with context
            if context_messages is None:
                context_messages = []
            
            messages = self._prepare_context_messages(context_messages, message, image_paths)
            
            # Create streaming chat completion
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                max_tokens=2048,
                temperature=0.7
            )
            
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    yield content
                    # Add small delay to prevent overwhelming the client
                    await asyncio.sleep(0.01)
        
        except openai.OpenAIError as e:
            error_msg = f"AI API error: {str(e)}"
            print(error_msg)
            yield error_msg
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            print(error_msg)
            yield error_msg
    
    async def analyze_single_image(self, prompt: str, image_path: str) -> str:
        """Analyze a single image with a prompt"""
        try:
            # Build content with single image
            content = self._build_message_content(prompt, [image_path])
            
            messages = [
                {
                    "role": "user",
                    "content": content
                }
            ]
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_completion_tokens=2048,
                temperature=0.3
            )
            
            if response.choices and response.choices[0].message.content:
                return response.choices[0].message.content
            else:
                return "No response generated from the AI model."
        
        except openai.OpenAIError as e:
            error_msg = f"AI API error during image analysis: {str(e)}"
            print(error_msg)
            return error_msg
        except Exception as e:
            error_msg = f"Unexpected error during image analysis: {str(e)}"
            print(error_msg)
            return error_msg

    async def analyze_images(self, prompt: str, image_paths: List[str]) -> List[str]:
        """Analyze multiple images in parallel with individual LLM calls"""
        import asyncio
        
        # Create tasks for parallel execution
        tasks = []
        for image_path in image_paths:
            task = asyncio.create_task(self.analyze_single_image(prompt, image_path))
            tasks.append(task)
        
        # Wait for all tasks to complete
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Convert exceptions to error messages
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_msg = f"Error analyzing image {i+1}: {str(result)}"
                    print(error_msg)
                    processed_results.append(error_msg)
                else:
                    processed_results.append(result)
            
            return processed_results
            
        except Exception as e:
            error_msg = f"Error in parallel analysis: {str(e)}"
            print(error_msg)
            return [error_msg] * len(image_paths)