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


class WizardCancelled(Exception):
    """The user typed the cancel keyword."""


async def run_wizard(
    questions: Sequence[Question],
    ask: Callable[[str], Awaitable[None]],
    wait_for_reply: Callable[[], Awaitable[str]],
    *,
    max_retries: int = 3,
    cancel_word: str = "cancel",
) -> dict[str, Any]:
    """Ask each question in order and return {key: parsed value}.

    Raises WizardCancelled on the cancel keyword, WizardAborted after too many
    invalid answers; timeouts from wait_for_reply propagate to the caller.
    """
    answers: dict[str, Any] = {}
    for question in questions:
        await ask(question.prompt)
        answers[question.key] = await _ask_until_valid(
            question, ask, wait_for_reply, max_retries, cancel_word
        )
    return answers


async def _ask_until_valid(
    question: Question,
    ask: Callable[[str], Awaitable[None]],
    wait_for_reply: Callable[[], Awaitable[str]],
    max_retries: int,
    cancel_word: str,
) -> Any:
    for attempt in range(max_retries + 1):
        reply = await wait_for_reply()
        if reply.strip().casefold() == cancel_word:
            raise WizardCancelled
        try:
            return question.parser(reply)
        except ParseError as exc:
            if attempt < max_retries:
                await ask(f"{exc.args[0]} {question.prompt}")
    raise WizardAborted
