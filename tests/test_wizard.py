"""Cycles 7-10: the wizard engine, driven with injected fake I/O."""

import pytest

from reviews.parsing import parse_int_range, parse_nonempty
from reviews.wizard import Question, WizardAborted, run_wizard


def make_io(answers):
    """Fake ask/wait_for_reply pair: records prompts, pops scripted answers."""
    prompts = []

    async def ask(text):
        prompts.append(text)

    async def wait_for_reply():
        return answers.pop(0)

    return prompts, ask, wait_for_reply


QUESTIONS = [
    Question("item", "Name of show?", parse_nonempty),
    Question("quality", "Quality (0-10)?", lambda t: parse_int_range(t, 0, 10)),
]


async def test_happy_path_returns_parsed_answers():
    prompts, ask, wait_for_reply = make_io(["Severance", "9"])
    result = await run_wizard(QUESTIONS, ask, wait_for_reply)
    assert result == {"item": "Severance", "quality": 9}


async def test_prompts_asked_in_order():
    prompts, ask, wait_for_reply = make_io(["Severance", "9"])
    await run_wizard(QUESTIONS, ask, wait_for_reply)
    assert prompts == ["Name of show?", "Quality (0-10)?"]


async def test_invalid_answer_reprompts_then_succeeds():
    prompts, ask, wait_for_reply = make_io(["Severance", "eleven", "9"])
    result = await run_wizard(QUESTIONS, ask, wait_for_reply)
    assert result == {"item": "Severance", "quality": 9}
    # original two prompts plus one re-prompt carrying the parser's error
    assert len(prompts) == 3
    assert "whole number" in prompts[2]
    assert "Quality (0-10)?" in prompts[2]


async def test_retry_limit_exhausted_aborts():
    bad = ["Severance", "a", "b", "c", "d"]  # 4th bad answer exceeds 3 retries
    prompts, ask, wait_for_reply = make_io(bad)
    with pytest.raises(WizardAborted):
        await run_wizard(QUESTIONS, ask, wait_for_reply)
