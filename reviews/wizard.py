"""Question-sequence engine, decoupled from Discord via injected ask/reply I/O."""

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Sequence

from . import parsing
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


def build_questions(category: dict) -> list[Question]:
    """The fixed 8-question review sequence, labeled from a category dict."""
    return [
        Question("item", f"{category['item_label']}?", parsing.parse_nonempty),
        Question("sub_item", f"{category['sub_item_label']}?", parsing.parse_nonempty),
        Question(
            "quality",
            f"{category['quality_label']} (0-10)?",
            lambda t: parsing.parse_int_range(t, 0, 10),
        ),
        Question(
            "scale",
            f"{category['scale_label']} (0-5)?",
            lambda t: parsing.parse_int_range(t, 0, 5),
        ),
        Question(
            "liked", "Do I like it? (👍/👎 — neutral counts as 👎)", parsing.parse_thumbs
        ),
        Question("recommend", "Would I recommend it? (✅/❌)", parsing.parse_check),
        Question("again", f"{category['again_label']}? (✅/❌)", parsing.parse_check),
        Question(
            "comment", "Comment? (type `skip` to leave it empty)", parsing.parse_comment
        ),
    ]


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
