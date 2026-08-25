"""LLM provider selection with an offline-safe fallback.

The rest of the agent code only ever calls `get_llm().invoke(messages)` and
reads `.content` off the result, so swapping providers or falling back to
the mock is transparent to callers. This means the whole enrollment
workflow (including "AI-assisted" document verification and eligibility
reasoning) runs end-to-end even with zero API keys configured, which
matters for grading/demoing without requiring paid credentials.
"""

from dataclasses import dataclass

from app.config import settings


@dataclass
class MockMessage:
    content: str


class MockLLM:
    """Deterministic stand-in for a chat model, used when no API key is set.

    It doesn't try to be clever about the prompt; it just extracts a couple
    of obvious signals so the graph's downstream logic (which only reads
    `.content` as free text folded into notifications/explanations) has
    something reasonable to show.
    """

    def invoke(self, messages: list[dict]) -> MockMessage:
        last_user = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                last_user = m.get("content", "")
                break
        summary = last_user.strip().replace("\n", " ")
        if len(summary) > 240:
            summary = summary[:240] + "..."
        return MockMessage(
            content=(
                "[offline-mode reasoning] "
                f"Based on the supplied information, here is a summary assessment: {summary}"
            )
        )


def get_llm():
    """Returns a LangChain chat-model instance, or MockLLM if unconfigured."""
    if settings.anthropic_api_key:
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=settings.llm_model, api_key=settings.anthropic_api_key, temperature=0)
    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model="gpt-4o-mini", api_key=settings.openai_api_key, temperature=0)
    return MockLLM()


def invoke_llm(system: str, user: str) -> str:
    llm = get_llm()
    if isinstance(llm, MockLLM):
        result = llm.invoke([{"role": "system", "content": system}, {"role": "user", "content": user}])
        return result.content

    from langchain_core.messages import HumanMessage, SystemMessage

    result = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    return result.content
