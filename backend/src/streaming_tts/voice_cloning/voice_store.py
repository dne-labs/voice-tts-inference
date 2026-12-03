import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class StoredVoice:
    voice_id: str
    created_at: str
    content_type: str
    reference_text: str | None
    audio: bytes


@dataclass(frozen=True)
class VoiceMetadata:
    voice_id: str
    created_at: str
    reference_text: str | None


class VoiceStore:
    _EXTENSIONS = {
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/wave": ".wav",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/flac": ".flac",
    }

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    async def create(
        self,
        audio: bytes,
        content_type: str,
        reference_text: str | None,
    ) -> VoiceMetadata:
        extension = self._EXTENSIONS[content_type]
        voice_id = f"clone_{uuid4().hex}"
        created_at = datetime.now(UTC).isoformat()
        metadata = {
            "voice_id": voice_id,
            "created_at": created_at,
            "content_type": content_type,
            "reference_text": reference_text,
            "extension": extension,
        }
        await asyncio.to_thread(self._write_voice, voice_id, extension, audio, metadata)
        return VoiceMetadata(voice_id, created_at, reference_text)

    async def get(self, voice_id: str) -> StoredVoice | None:
        if not self._valid_id(voice_id):
            return None
        return await asyncio.to_thread(self._read_voice, voice_id)

    async def list(self) -> list[VoiceMetadata]:
        return await asyncio.to_thread(self._list_voices)

    async def delete(self, voice_id: str) -> bool:
        if not self._valid_id(voice_id):
            return False
        return await asyncio.to_thread(self._delete_voice, voice_id)

    @staticmethod
    def _valid_id(voice_id: str) -> bool:
        return (
            voice_id.startswith("clone_")
            and len(voice_id) == 38
            and all(char in "0123456789abcdef" for char in voice_id[6:])
        )

    def _write_voice(
        self,
        voice_id: str,
        extension: str,
        audio: bytes,
        metadata: dict[str, str | None],
    ) -> None:
        audio_path = self.root / f"{voice_id}{extension}"
        metadata_path = self.root / f"{voice_id}.json"
        audio_temp = audio_path.with_name(f"{audio_path.name}.tmp")
        metadata_temp = metadata_path.with_name(f"{metadata_path.name}.tmp")
        audio_temp.write_bytes(audio)
        metadata_temp.write_text(json.dumps(metadata), encoding="utf-8")
        audio_temp.replace(audio_path)
        metadata_temp.replace(metadata_path)

    def _read_voice(self, voice_id: str) -> StoredVoice | None:
        metadata_path = self.root / f"{voice_id}.json"
        if not metadata_path.is_file():
            return None
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            extension = metadata.get("extension")
            content_type = metadata.get("content_type")
            if extension not in self._EXTENSIONS.values() or content_type not in self._EXTENSIONS:
                return None
            audio = (self.root / f"{voice_id}{extension}").read_bytes()
            return StoredVoice(
                voice_id=voice_id,
                created_at=metadata["created_at"],
                content_type=content_type,
                reference_text=metadata.get("reference_text"),
                audio=audio,
            )
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _list_voices(self) -> list[VoiceMetadata]:
        voices: list[VoiceMetadata] = []
        for metadata_path in self.root.glob("clone_*.json"):
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                voice_id = metadata["voice_id"]
                if not self._valid_id(voice_id):
                    continue
                voices.append(
                    VoiceMetadata(
                        voice_id=voice_id,
                        created_at=metadata["created_at"],
                        reference_text=metadata.get("reference_text"),
                    )
                )
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return sorted(voices, key=lambda voice: voice.created_at, reverse=True)

    def _delete_voice(self, voice_id: str) -> bool:
        metadata_path = self.root / f"{voice_id}.json"
        if not metadata_path.is_file():
            return False
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            extension = metadata.get("extension")
            metadata_path.unlink(missing_ok=True)
            if extension in self._EXTENSIONS.values():
                (self.root / f"{voice_id}{extension}").unlink(missing_ok=True)
            return True
        except (OSError, ValueError, TypeError):
            return False
