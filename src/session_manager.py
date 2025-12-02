import time
from collections import deque

class Session:
    def __init__(self, user_id):
        self.user_id = user_id
        self.history = [] # List of {"role": "user"|"model", "parts": [...]}
        self.buffer = [] # List of file paths or image objects
        self.last_active = time.time()

    def add_message(self, role, content):
        self.history.append({"role": role, "parts": [content]})
        self.last_active = time.time()

    def add_file(self, file_path):
        self.buffer.append(file_path)
        self.last_active = time.time()

    def clear_buffer(self):
        self.buffer = []

    def clear_history(self):
        self.history = []
        self.buffer = []

class SessionManager:
    def __init__(self):
        self.sessions = {}

    def get_session(self, user_id):
        if user_id not in self.sessions:
            self.sessions[user_id] = Session(user_id)
        return self.sessions[user_id]

    def clear_session(self, user_id):
        if user_id in self.sessions:
            self.sessions[user_id].clear_history()

    def cleanup_sessions(self, timeout=3600):
        # Optional: cleanup old sessions
        now = time.time()
        expired = [uid for uid, s in self.sessions.items() if now - s.last_active > timeout]
        for uid in expired:
            del self.sessions[uid]
