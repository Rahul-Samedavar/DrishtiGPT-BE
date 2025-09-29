# database.py
import sqlite3
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass
import json

@dataclass
class User:
    id: int
    username: str
    email: str
    password_hash: str
    salt: str
    created_at: datetime

@dataclass
class ChatSession:
    id: int
    user_id: int
    title: str
    created_at: datetime

@dataclass
class Message:
    id: int
    session_id: int
    content: str
    role: str  # 'user' or 'assistant'
    file_paths: List[str]
    file_urls: List[str]  # URLs for frontend to access images
    created_at: datetime

@dataclass
class Analysis:
    id: int
    user_id: int
    title: str
    prompt: str
    created_at: datetime

@dataclass
class AnalysisResult:
    id: int
    analysis_id: int
    file_path: str
    file_url: str
    response: str
    created_at: datetime

class DatabaseManager:
    def __init__(self, db_path: str = "chatbot.db"):
        self.db_path = db_path

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Initialize database with required tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create chat_sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        """)
        
        # Create messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                file_paths TEXT DEFAULT '[]',
                file_urls TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES chat_sessions (id) ON DELETE CASCADE
            )
        """)
        
        # Create analyses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                prompt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        """)
        
        # Create analysis_results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                file_url TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (analysis_id) REFERENCES analyses (id) ON DELETE CASCADE
            )
        """)

        # cursor.execute("""
        #     DELETE FROM analysis_results
        # """)

        # cursor.execute("""
        #     DELETE FROM analyses
        # """)

        cursor.execute("""
            SELECT * FROM analysis_results
        """)

        rows = cursor.fetchall()
        print("Rows:", [list(x) for x in rows])
        
        conn.commit()
        conn.close()

    def create_user(self, username: str, email: str, password_hash: str, salt: str) -> User:
        """Create a new user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, salt) VALUES (?, ?, ?, ?)",
            (username, email, password_hash, salt)
        )
        user_id = cursor.lastrowid
        conn.commit()
        
        # Get the created user
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        return User(
            id=row['id'],
            username=row['username'],
            email=row['email'],
            password_hash=row['password_hash'],
            salt=row['salt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return User(
            id=row['id'],
            username=row['username'],
            email=row['email'],
            password_hash=row['password_hash'],
            salt=row['salt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return User(
            id=row['id'],
            username=row['username'],
            email=row['email'],
            password_hash=row['password_hash'],
            salt=row['salt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return User(
            id=row['id'],
            username=row['username'],
            email=row['email'],
            password_hash=row['password_hash'],
            salt=row['salt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def create_session(self, user_id: int, title: str) -> ChatSession:
        """Create a new chat session"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO chat_sessions (user_id, title) VALUES (?, ?)",
            (user_id, title)
        )
        session_id = cursor.lastrowid
        conn.commit()
        
        # Get the created session
        cursor.execute("SELECT * FROM chat_sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()
        
        return ChatSession(
            id=row['id'],
            user_id=row['user_id'],
            title=row['title'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_user_sessions(self, user_id: int) -> List[ChatSession]:
        """Get all sessions for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM chat_sessions WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        return [
            ChatSession(
                id=row['id'],
                user_id=row['user_id'],
                title=row['title'],
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]

    def get_session(self, session_id: int, user_id: int) -> Optional[ChatSession]:
        """Get a specific session if it belongs to the user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM chat_sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id)
        )
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return ChatSession(
            id=row['id'],
            user_id=row['user_id'],
            title=row['title'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def delete_session(self, session_id: int, user_id: int) -> bool:
        """Delete a session if it belongs to the user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "DELETE FROM chat_sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id)
        )
        affected_rows = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected_rows > 0

    def add_message(self, session_id: int, content: str, role: str, file_paths: List[str] = None, file_urls: List[str] = None) -> Message:
        """Add a message to a session"""
        if file_paths is None:
            file_paths = []
        if file_urls is None:
            file_urls = []
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO messages (session_id, content, role, file_paths, file_urls) VALUES (?, ?, ?, ?, ?)",
            (session_id, content, role, json.dumps(file_paths), json.dumps(file_urls))
        )
        message_id = cursor.lastrowid
        conn.commit()
        
        # Get the created message
        cursor.execute("SELECT * FROM messages WHERE id = ?", (message_id,))
        row = cursor.fetchone()
        conn.close()
        
        return Message(
            id=row['id'],
            session_id=row['session_id'],
            content=row['content'],
            role=row['role'],
            file_paths=json.loads(row['file_paths']),
            file_urls=json.loads(row['file_urls']),
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_session_messages(self, session_id: int) -> List[Message]:
        """Get all messages for a session"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
            (session_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        return [
            Message(
                id=row['id'],
                session_id=row['session_id'],
                content=row['content'],
                role=row['role'],
                file_paths=json.loads(row['file_paths']),
                file_urls=json.loads(row['file_urls']),
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]

    # Analysis methods
    def create_analysis(self, user_id: int, title: str, prompt: str) -> Analysis:
        """Create a new analysis"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO analyses (user_id, title, prompt) VALUES (?, ?, ?)",
            (user_id, title, prompt)
        )
        analysis_id = cursor.lastrowid
        conn.commit()
        
        # Get the created analysis
        cursor.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
        row = cursor.fetchone()
        conn.close()
        
        return Analysis(
            id=row['id'],
            user_id=row['user_id'],
            title=row['title'],
            prompt=row['prompt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def add_analysis_result(self, analysis_id: int, file_path: str, file_url: str, response: str) -> AnalysisResult:
        """Add an analysis result"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO analysis_results (analysis_id, file_path, file_url, response) VALUES (?, ?, ?, ?)",
            (analysis_id, file_path, file_url, response)
        )
        result_id = cursor.lastrowid
        conn.commit()
        
        # Get the created result
        cursor.execute("SELECT * FROM analysis_results WHERE id = ?", (result_id,))
        row = cursor.fetchone()
        conn.close()
        
        return AnalysisResult(
            id=row['id'],
            analysis_id=row['analysis_id'],
            file_path=row['file_path'],
            file_url=row['file_url'],
            response=row['response'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_user_analyses(self, user_id: int) -> List[Analysis]:
        """Get all analyses for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM analyses WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        return [
            Analysis(
                id=row['id'],
                user_id=row['user_id'],
                title=row['title'],
                prompt=row['prompt'],
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]

    def get_analysis(self, analysis_id: int, user_id: int) -> Optional[Analysis]:
        """Get a specific analysis if it belongs to the user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id)
        )
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return Analysis(
            id=row['id'],
            user_id=row['user_id'],
            title=row['title'],
            prompt=row['prompt'],
            created_at=datetime.fromisoformat(row['created_at'])
        )

    def get_analysis_results(self, analysis_id: int) -> List[AnalysisResult]:
        """Get all results for an analysis"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM analysis_results WHERE analysis_id = ? ORDER BY created_at ASC",
            (analysis_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        return [
            AnalysisResult(
                id=row['id'],
                analysis_id=row['analysis_id'],
                file_path=row['file_path'],
                file_url=row['file_url'],
                response=row['response'],
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]