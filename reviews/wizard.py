"""Question-sequence engine, decoupled from Discord via injected ask/reply I/O."""

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Sequence

from .parsing import ParseError


@dataclass(frozen=True)
class Question:
    key: str
    prompt: str
    parser: Callable[[str], Any]


class WizardAborted(Exception):
    """Too many invalid answers in a row."""


async def run_wizard(
    questions: Sequence[Question],
    ask: Callable[[str], Awaitable[None]],
    wait_for_reply: Callable[[], Awaitable[str]],
    *,
    max_retries: int = 3,
) -> dict[str, Any]:
    """Ask each question in order and return {key: parsed value}."""
    answers: dict[str, Any] = {}
    for question in questions:
        await ask(question.prompt)
        answers[question.key] = await _ask_until_valid(
            question, ask, wait_for_reply, max_retries
        )
    return answers


async def _ask_until_valid(
    question: Question,
    ask: Callable[[str], Awaitable[None]],
    wait_for_reply: Callable[[], Awaitable[str]],
    max_retries: int,
) -> Any:
    for attempt in range(max_retries + 1):
        reply = await wait_for_reply()
        try:
            return question.parser(reply)
        except ParseError as exc:
            if attempt < max_retries:
                await ask(f"{exc.args[0]} {question.prompt}")
    raise WizardAborted
