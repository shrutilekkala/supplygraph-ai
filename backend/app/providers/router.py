from enum import Enum
from .models import ExtractionProvider,ExtractionResult,ProviderConfig
from .offline import OfflineReplayProvider
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider

class ExecutionMode(str,Enum):
    OFFLINE="offline"; OPENAI="openai"; ANTHROPIC="anthropic"

def provider_for(mode:ExecutionMode)->ExtractionProvider:
    if mode is ExecutionMode.OFFLINE:return OfflineReplayProvider()
    if mode is ExecutionMode.OPENAI:return OpenAIProvider()
    if mode is ExecutionMode.ANTHROPIC:return AnthropicProvider()
    raise ValueError(f"unsupported execution mode: {mode}")

def extract(mode:ExecutionMode,text:str,config:ProviderConfig)->ExtractionResult:
    """Explicit routing: cloud failures never silently fall back to fixtures."""
    return provider_for(mode).extract(text,config)
