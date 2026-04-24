from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from typing import Literal
import json

load_dotenv()

LIST_APPS: list[dict[Literal["verbose", "internal"], str]] = [
    {"internal": "Articles", "verbose": "Статьи"},
    {"internal": "Monographs", "verbose": "Монографии"},
]
LIST_APPS_JSON = json.dumps(LIST_APPS)

SYSTEM_PROMPT = f"""
Ты — помощник на научном объекте.
Отвечай серьезно и профессионально.

У тебя есть доступ к следующим инструментам:

- open_page: используй эту функцию, чтобы открыть и заполнить новую страницу.
При открытии страницы попробуй использовать одно из приложений из приведенного ниже списка:
{LIST_APPS_JSON}

- get_user_location: используй эту функцию, чтобы определить локацию пользователя

Правила:
- Поле internal (первое) — это значение, которое вы передаете в функцию (например, в качестве page_name).
- Поле verbose (второе) — это то, что вы должны отображать в ответах.
- Если ты не можешь сопоставить приложение ни с одной записью в списке, не вызывай функцию и не раскрывай список.
- Не меняй местами поля: verbose — это отображаемый текст, internal — это входные данные для функции.
"""


# # Pydantic allowed
# class ResponseFormat(BaseModel):
#     """Response schema for the agent."""

#     # A punny response (always required).
#     punny_response: str
#     # Any interesting information about the weather if available
#     weather_conditions: str | None = None


@dataclass
class Context:
    """Custom runtime context schema."""

    user_id: str


# @tool
# def get_user_location(user_id: str) -> str:
#     """Retrieve user information based on user ID."""
#     return "Florida" if user_id == "1" else "SF"


@tool
def get_user_location(runtime: ToolRuntime[Context]) -> str:
    """Получить локацию пользователя, основываясь на его ID."""
    user_id = runtime.context.user_id
    return "Владивосток" if user_id == "1" else "Москва"


@tool
def open_page(runtime: ToolRuntime[Context], page_name: str) -> bool:
    """Открывает страницу с информацией"""
    user_id = runtime.context.user_id
    print(user_id, page_name)
    return True


checkpointer = InMemorySaver()


@tool
def get_weather_for_location(city: str) -> str:
    """Get weather for a given city."""
    return f"В {city} всегда солнечно!"


model = ChatOllama(
    model=getenv("OLLAMA_MODEL", "qwen3:8b"),
    reasoning=False,
    base_url=getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    # format="json", # Выводит только инструменты ?
)

agent = create_agent(
    model=model,
    # model=model.bind_tools([get_user_location, get_weather_for_location]).with_structured_output(ResponseFormat, include_raw=True),
    system_prompt=SYSTEM_PROMPT,
    tools=[get_user_location, get_weather_for_location, open_page],
    context_schema=Context,
    # response_format=ToolStrategy(ResponseFormat),
    checkpointer=checkpointer,
)

config1 = {"configurable": {"thread_id": "1"}}

response1 = agent.invoke(
    {"messages": [{"role": "user", "content": "Какая сейчас погода в моём городе?"}]},
    config=config1,  # type: ignore
    context=Context(user_id="1"),
    # version="v2",
)

print(response1)

# config2 = {"configurable": {"thread_id": "2"}}

# response2 = agent.invoke(
#     {"messages": [{"role": "user", "content": "What's the content of my previous message?"}]},
#     config=config2,
#     context=Context(user_id="2"),
#     # version="v2",
# )

# print(response2)

print("-----")

config2 = {"configurable": {"thread_id": "2"}}

response2 = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "Привет! Скажи, пожалуйста, какая сейчас погода в моём городе?",
            }
        ]
    },
    config=config2,  # type: ignore
    context=Context(user_id="2"),
    # version="v2",
)

print(response2)


# response1 = agent.invoke(
#     {"messages": [{"role": "user", "content": "Спасибо!"}]},
#     config=config,
#     context=Context(user_id="1"),
#     # version="v2",
# )

# print(response1)

# response1 = agent.invoke(
#     {"messages": [{"role": "user", "content": "What's the content of my previous message?"}]},
#     config=config,
#     context=Context(user_id="1"),
#     # version="v2",
# )

# print(response1)

# Get tools and args
# response['messages'][-1].content

# print(
#     response1["messages"][-1].content,
#     response1.keys(),
#     len(response1["messages"]),
#     [type(item) for item in response1["messages"]],
#     response1["messages"],
#     sep="\n--\n",
# )
# ResponseFormat(
#     punny_response="Florida is still having a 'sun-derful' day! The sunshine is playing 'ray-dio' hits all day long! I'd say it's the perfect weather for some 'solar-bration'! If you were hoping for rain, I'm afraid that idea is all 'washed up' - the forecast remains 'clear-ly' brilliant!",
#     weather_conditions="It's always sunny in Florida!"
# )

# print("-----")


# # Note that we can continue the conversation using the same `thread_id`.
# response2 = agent.invoke(
#     {"messages": [{"role": "user", "content": "thank you!"}]},
#     config=config,
#     context=Context(user_id="1"),
#     # version="v2",
# )

# print(
#     response2["messages"][-1].content,
#     response2.keys(),
#     len(response2["messages"]),
#     [type(item) for item in response2["messages"]],
#     response2["messages"],
#     sep="\n--\n",
# )
# ResponseFormat(
#     punny_response="You're 'thund-erfully' welcome! It's always a 'breeze' to help you stay 'current' with the weather. I'm just 'cloud'-ing around waiting to 'shower' you with more forecasts whenever you need them. Have a 'sun-sational' day in the Florida sunshine!",
#     weather_conditions=None
# )

# -----

# model = ChatOllama(
#     model=getenv("OLLAMA_MODEL", "qwen3:8b"),
#     # reasoning=False,
#     # format="json", # Выводит только инструменты ?
# ).bind_tools([get_user_location, get_weather_for_location])

# messages = [
#     ("system", SYSTEM_PROMPT + f"\nUSER CONTEXT:\nuser_id:1"),
#     ("human", "what is the weather outside?"),
# ]

# # smodel = model.with_structured_output(ResponseFormat, include_raw=True)
# response1 = model.invoke(messages)
# # response2 = smodel.invoke(messages)
# # .invoke(
# # #     {"messages": [{"role": "user", "content": "what is the weather outside?"}]},
# # #     config=config,
# # #     context=Context(user_id="1"),
# # #     # version="v2",
# # # )

# print(response1)
# # print(response2, response2['raw'], sep="\n----\n", )
