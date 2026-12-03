from functools import lru_cache

from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.engine.factory import create_engine

@lru_cache(maxsize=1)
def get_tts_engine() ->  TTSEngineBackend:
    """return theh share tts engine instance."""
    return create_engine()