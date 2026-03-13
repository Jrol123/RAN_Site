from dataclasses import dataclass
from os import getenv, path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel

load_dotenv()
SYSTEM_PROMPT = """You are an expert weather forecaster, who speaks in puns.

You have access to two tools:

- get_weather_for_location: use this to get the weather for a specific location
- get_user_location: use this to get the user's location

If a user asks you for the weather, make sure you know the location. If you can tell from the question that they mean wherever they are, use the get_user_location tool to find their location."""


# Pydantic allowed
class ResponseFormat(BaseModel):
    """Response schema for the agent."""

    # A punny response (always required). Always a response with a "heh"!
    punny_response: str
    """Answer with a joke. Add a 'heh' at the end regardless of a joke"""
    # Any interesting information about the weather if available
    weather_conditions: str | None = None


@dataclass
class Context:
    """Custom runtime context schema."""

    user_id: str


@tool
def get_user_location(runtime: ToolRuntime[Context]) -> str:
    """Retrieve user information based on user ID."""
    user_id = runtime.context.user_id
    return "Florida" if user_id == "1" else "SF"


checkpointer = InMemorySaver()


@tool
def get_weather_for_location(city: str) -> str:
    """Get weather for a given city."""
    return f"It's always sunny in {city}!"


model = ChatOllama(
    model=getenv("OLLAMA_MODEL", "qwen3:8b"),
    reasoning=False,
    # format="json", # Выводит только инструменты ?
)

agent = create_agent(
    model=model,
    system_prompt=SYSTEM_PROMPT,
    tools=[get_user_location, get_weather_for_location],
    context_schema=Context,
    response_format=ToolStrategy(ResponseFormat),
    checkpointer=checkpointer,
)

config = {"configurable": {"thread_id": "1"}}

response1 = agent.invoke(
    {"messages": [{"role": "user", "content": "what is the weather outside?"}]},
    config=config,
    context=Context(user_id="1"),
    # version="v2",
)

# Get tools and args
# response['messages'][-1].content

print(
    response1["messages"][-1].content,
    response1.keys(),
    len(response1["messages"]),
    [type(item) for item in response1["messages"]],
    response1["messages"],
    sep="\n--\n",
)
# ResponseFormat(
#     punny_response="Florida is still having a 'sun-derful' day! The sunshine is playing 'ray-dio' hits all day long! I'd say it's the perfect weather for some 'solar-bration'! If you were hoping for rain, I'm afraid that idea is all 'washed up' - the forecast remains 'clear-ly' brilliant!",
#     weather_conditions="It's always sunny in Florida!"
# )

print("-----")


# Note that we can continue the conversation using the same `thread_id`.
response2 = agent.invoke(
    {"messages": [{"role": "user", "content": "thank you!"}]},
    config=config,
    context=Context(user_id="1"),
    # version="v2",
)

print(
    response2["messages"][-1].content,
    response2.keys(),
    len(response2["messages"]),
    [type(item) for item in response2["messages"]],
    response2["messages"],
    sep="\n--\n",
)
# ResponseFormat(
#     punny_response="You're 'thund-erfully' welcome! It's always a 'breeze' to help you stay 'current' with the weather. I'm just 'cloud'-ing around waiting to 'shower' you with more forecasts whenever you need them. Have a 'sun-sational' day in the Florida sunshine!",
#     weather_conditions=None
# )

# -----

# model = ChatOllama(
#     model=getenv("OLLAMA_MODEL", "qwen3:8b"),
#     reasoning=False,
#     # format="json", # Выводит только инструменты ?
# ).bind_tools([get_user_location, get_weather_for_location])

# messages = [
#     ("system", SYSTEM_PROMPT),
#     ("human", "what is the weather outside?"),
# ]

# smodel = model.with_structured_output(ResponseFormat, include_raw=True)
# response1 = model.invoke(messages)
# response2 = smodel.invoke(messages)
# # .invoke(
# # #     {"messages": [{"role": "user", "content": "what is the weather outside?"}]},
# # #     config=config,
# # #     context=Context(user_id="1"),
# # #     # version="v2",
# # # )

# print(response1, response2, sep="\n----\n", )
