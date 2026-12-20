"""What each agent receives and must return. Anything else is malformed."""

import re
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
)

VERDICTS = ("JUSTIFIED", "NOT JUSTIFIED")
MAX_CLOSING_WORDS = 120

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _all_verdicts(values: list[str]) -> list[str]:
    if sorted(values) != sorted(VERDICTS):
        raise ValueError(f"must be exactly {' and '.join(VERDICTS)}")
    return values


def _short_enough(closing: str) -> str:
    words = len(closing.split())
    if words > MAX_CLOSING_WORDS:
        raise ValueError(f"has {words} words; the limit is {MAX_CLOSING_WORDS}")
    return closing


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ChargeSheet(Contract):
    case_id: Annotated[str, StringConstraints(pattern=r"\A[A-Z0-9-]+\z")]
    source: Text
    defendant: Text
    deceased: Text
    what_happened: Text
    question: Text
    allowed_verdicts: Annotated[list[str], AfterValidator(_all_verdicts)]
    type_of_judgment: Text
    agreed_facts: list[Text] = Field(min_length=1)
    open_questions: list[Text] = Field(min_length=1)
    note_to_judges: Text
    evidence_rules: list[Text] = Field(min_length=1)
    excluded_evidence: Text


class Answered(Contract):
    """A point against the speaker, and the speaker's answer to it."""

    point: Text
    answer: Text


class AdvocateArgument(Contract):
    position: Text
    argument: list[Text] = Field(min_length=3, max_length=3)
    strongest_point_against: Answered
    doubt: Text
    closing: Annotated[Text, AfterValidator(_short_enough)]


class JudgeRuling(Contract):
    verdict: Literal["JUSTIFIED", "NOT JUSTIFIED"]
    main_principle: Text
    reasons: list[Text] = Field(min_length=2)
    strongest_objection: Answered
    doubt: Text


class MalformedOutput(ValueError):
    """A model's answer does not have the required form."""


_FENCED = re.compile(r"\A```(?:json)?\s*\n(.*)\n```\Z", re.DOTALL)


def parse_output[T: BaseModel](text: str, contract: type[T]) -> T:
    """Validate a model's answer. Never repairs one, and never guesses a field."""
    text = text.strip()
    if fenced := _FENCED.match(text):
        text = fenced.group(1)
    try:
        return contract.model_validate_json(text)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc'])) or 'answer'}: {e['msg']}"
            for e in error.errors(include_input=False, include_url=False)
        )
        raise MalformedOutput(problems) from None
