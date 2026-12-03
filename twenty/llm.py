import json
import re
import time
from functools import lru_cache

from pydantic import BaseModel, ValidationError

from twenty import practice
from twenty.meter import meter
from twenty.settings import DEFAULT_MODEL, is_practice, openai_settings

class BadReply(RuntimeError):
    pass

class KeyProblem(RuntimeError):
    pass

class ModelDown(RuntimeError):
    pass

@lru_cache(maxsize=4)
def chat_model(api_key: str, model: str, max_tokens: int | None = None):
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=model, api_key=api_key, temperature=1, max_retries=1, timeout=60, max_tokens=max_tokens)

def get_llm():
    options = openai_settings()
    return chat_model(options["api_key"], options["model"])

def explain(error: Exception):
    import openai
    if isinstance(error, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return KeyProblem("OpenAI rejected the API key. Check it in Settings.")
    if isinstance(error, openai.RateLimitError):
        if "quota" in str(error).lower():
            return KeyProblem("Your OpenAI account has no credit left. Add credit or use another key in Settings.")
        return ModelDown("OpenAI is busy right now. Wait a moment and try again.")
    if isinstance(error, openai.NotFoundError):
        return KeyProblem("OpenAI does not know that model name. Check the model in Settings.")
    if isinstance(error, (openai.APIConnectionError, openai.APITimeoutError)):
        return ModelDown("Could not reach OpenAI. Check your internet connection and try again.")
    if isinstance(error, openai.APIError):
        return ModelDown("OpenAI had a problem answering. Try again in a moment.")
    return None

def call(model, messages):
    try:
        return model.invoke(messages)
    except Exception as error:
        problem = explain(error)
        if problem is None:
            raise
        raise problem from None

def ask(system: str, user: str):
    if is_practice():
        return practice.reply(system, user)
    from langchain_core.messages import HumanMessage, SystemMessage
    started = time.perf_counter()
    response = call(get_llm(), [SystemMessage(system), HumanMessage(user)])
    usage = getattr(response, "usage_metadata", None) or {}
    meter.record(time.perf_counter() - started, usage.get("input_tokens", 0), usage.get("output_tokens", 0))
    return str(response.text).strip()

def ask_json(system: str, user: str, shape: type[BaseModel], tries: int = 2):
    rule = "\nReply with only a JSON object with the fields: " + ", ".join(shape.model_fields) + "."
    for _ in range(tries):
        found = re.search(r"\{.*\}", ask(system + rule, user), re.DOTALL)
        try:
            return shape.model_validate(json.loads(found.group(0)))
        except (AttributeError, json.JSONDecodeError, ValidationError):
            continue
    raise BadReply(f"No valid {shape.__name__} in the model's answers")

def test_key(api_key: str, model: str | None = None):
    from langchain_core.messages import HumanMessage
    call(chat_model(api_key, model or DEFAULT_MODEL, 16), [HumanMessage("Reply with the word OK.")])
