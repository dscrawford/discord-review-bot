"""Question-sequence engine, decoupled from Discord via injected ask/reply I/O."""

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Sequence


@dataclass(frozen=True)
class Question:
    key: str
    prompt: str
    parser: Callable[[str], Any]


async def run_wizard(
    questions: Sequence[Question],
    ask: Callable[[str], Awaitable[None]],
    wait_for_reply: Callable[[], Awaitable[str]],
) -> dict[str, Any]:
    """Ask each question in order and return {key: parsed value}."""
    answers: dict[str, Any] = {}
    for question in questions:
        await ask(question.prompt)
        reply = await wait_for_reply()
        answers[question.key] = question.parser(reply)
    return answers
