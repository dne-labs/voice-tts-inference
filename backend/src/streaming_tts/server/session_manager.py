import asyncio
from dataclasses import dataclass, field

@dataclass
class SynthesisSession:
    request_id: str
    cancel_event : asyncio.Event = field(default_factory=asyncio.Event)

class SessionManager:
    def __init__(self) ->  None:
        self._sessions : dict[str, SynthesisSession] = {}

    def create(self , request_id: str) -> SynthesisSession:
        if request_id in self._sessions:
            raise ValueError(f"Session {request_id!r} already exists.")
        
        session = SynthesisSession(request_id=request_id)
        self._sessions[request_id] = session
        return session
    
    def get(self, request_id: str) -> SynthesisSession | None:
        return self._sessions.get(request_id)

    def cancel(self, request_id: str) -> bool:
        session = self.get(request_id)
        if session is None:
            return False

        session.cancel_event.set()
        return True

    def remove(self, request_id: str) -> None:
        self._sessions.pop(request_id, None)

session_manager = SessionManager()