import time
from collections import defaultdict, deque


class ConversationStore:
    def __init__(self, max_history: int = 50, ttl_seconds: int = 3600):
        self.max_history = max_history
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, deque[dict]] = defaultdict(
            lambda: deque(maxlen=max_history)
        )
        self._last_active: dict[str, float] = {}

    def add(self, chat_id: str, role: str, content: str):
        self._store[chat_id].append({"role": role, "content": content})
        self._last_active[chat_id] = time.time()

    def get(self, chat_id: str) -> list[dict]:
        self._prune(chat_id)
        return list(self._store.get(chat_id, []))

    def _prune(self, chat_id: str):
        last = self._last_active.get(chat_id, 0)
        if time.time() - last > self.ttl_seconds:
            self._store.pop(chat_id, None)
            self._last_active.pop(chat_id, None)

    def clear(self, chat_id: str):
        self._store.pop(chat_id, None)
        self._last_active.pop(chat_id, None)
