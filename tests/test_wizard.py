"""Cycles 7-10: the wizard engine, driven with injected fake I/O."""

import pytest

from reviews.parsing import parse_int_range, parse_nonempty
from reviews.wizard import Question, WizardAborted, WizardCancelled, run_wizard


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


@pytest.mark.parametrize("word", ["cancel", "CANCEL", "  Cancel "])
async def test_cancel_at_any_question(word):
    for position in range(len(QUESTIONS)):
        answers = ["Severance", "9"]
        answers[position] = word
        _, ask, wait_for_reply = make_io(answers[: position + 1])
        with pytest.raises(WizardCancelled):
            await run_wizard(QUESTIONS, ask, wait_for_reply)


async def test_cancel_beats_parsing():
    # "cancel" must cancel even where it would otherwise be a valid text answer
    _, ask, wait_for_reply = make_io(["cancel"])
    with pytest.raises(WizardCancelled):
        await run_wizard([Question("item", "Name?", parse_nonempty)], ask, wait_for_reply)


async def test_timeout_propagates():
    async def ask(text):
        pass

    async def wait_for_reply():
        raise TimeoutError

    with pytest.raises(TimeoutError):
        await run_wizard(QUESTIONS, ask, wait_for_reply)
