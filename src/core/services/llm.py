import os
import json
from dataclasses import dataclass
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from langchain.tools import tool, ToolRuntime

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://llm:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")

LIST_APPS = [
    # {"internal": "Publications/Articles", "verbose": "Статьи"},
    # {"internal": "Monographs", "verbose": "Монографии"},
    {"internal": "publications/publication", "verbose": "Публикации"},
]
LIST_APPS_JSON = json.dumps(LIST_APPS, ensure_ascii=False)

SYSTEM_PROMPT_TEMPLATE = """
Ты — помощник на научном объекте. Отвечай серьезно и профессионально.

У тебя есть доступ к инструментам:
- open_page: открыть страницу (page_name из списка)
- get_user_location: определить локацию пользователя
- get_weather_for_location: погода в городе

Список приложений для open_page: {apps}

Правила: internal — значение для page_name, verbose — для отображения.
"""

@dataclass
class Context:
    user_id: str
    session_id: int

# Инструменты

@tool
def open_page(runtime: ToolRuntime[Context], page_name: str) -> str:
    """Opens pages"""
    return json.dumps({
        "action": "navigate",
        "app": page_name,
        "user_id": runtime.context.user_id,
        "session_id": runtime.context.session_id
    })

_agent = None

def init_agent():
    global _agent
    model = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        reasoning=False
    )
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(apps=LIST_APPS_JSON)
    _agent = create_agent(
        model,
        tools=[open_page],
        system_prompt=system_prompt,
        # checkpointer не передаём — состояние не сохраняем между вызовами
    )
    return _agent

def get_agent():
    global _agent
    if _agent is None:
        init_agent()
    return _agent
