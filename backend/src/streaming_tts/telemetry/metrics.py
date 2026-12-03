from dataclasses import dataclass, field
from time import perf_counter


@dataclass
class RequestMetrics:
    started_at: float = field(default_factory=perf_counter)
    first_audio_at: float | None = None
    chunks_sent: int = 0
    completed_at: float | None = None

    def record_first_audio(self) -> None:
        if self.first_audio_at is None:
            self.first_audio_at = perf_counter()

    def record_chunk(self) -> None:
        self.record_first_audio()
        self.chunks_sent += 1

    def complete(self) -> None:
        if self.completed_at is None:
            self.completed_at = perf_counter()

    @property
    def ttfa_ms(self) -> float | None:
        if self.first_audio_at is None:
            return None
        return (self.first_audio_at - self.started_at) * 1000

    @property
    def total_duration_ms(self) -> float | None:
        if self.completed_at is None:
            return None
        return (self.completed_at - self.started_at) * 1000
