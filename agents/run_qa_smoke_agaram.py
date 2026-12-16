"""Run qa_smoke against agaram-tamil via a sync LiteLLM wrapper."""
import os

os.environ["SANGAM_AGENT_BACKEND"] = "ollama"
os.environ["SANGAM_AGENT_MODEL"] = "agaram-tamil"
os.environ["SANGAM_MODEL_API_BASE"] = "http://127.0.0.1:11434"

import asyncio
import avai.config
from avai.models.sync_litellm import SyncLiteLlm

avai.config.get_model = lambda **kwargs: SyncLiteLlm(
    model="openai/agaram-tamil",
    api_base="http://127.0.0.1:11434/v1",
    api_key="not-needed",
)

from avai.evals.qa_smoke import main

if __name__ == "__main__":
    asyncio.run(main())
