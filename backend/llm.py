import os
import json
import uuid
import logging
from emergentintegrations.llm.chat import LlmChat, UserMessage

logger = logging.getLogger(__name__)

MODEL_PROVIDER = "anthropic"
MODEL_NAME = "claude-sonnet-4-6"


def _new_chat(system_message: str) -> LlmChat:
    return LlmChat(
        api_key=os.environ["EMERGENT_LLM_KEY"],
        session_id=f"burokratix-{uuid.uuid4()}",
        system_message=system_message,
    ).with_model(MODEL_PROVIDER, MODEL_NAME)


async def generate_text(system_message: str, prompt: str) -> str:
    chat = _new_chat(system_message)
    return await chat.send_message(UserMessage(text=prompt))


def _extract_json(text: str):
    """Pull a JSON object/array out of an LLM response."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip("` \n")
    start = min(
        [i for i in (text.find("{"), text.find("[")) if i != -1],
        default=-1,
    )
    if start == -1:
        raise ValueError("No JSON found in response")
    # find matching end
    end_obj = text.rfind("}")
    end_arr = text.rfind("]")
    end = max(end_obj, end_arr)
    return json.loads(text[start:end + 1])


async def generate_json(system_message: str, prompt: str):
    raw = await generate_text(system_message, prompt)
    return _extract_json(raw)
