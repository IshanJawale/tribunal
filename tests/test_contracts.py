"""Contracts (spec 4.1): C1, C2, C7, C8, C9."""

import json

import pytest

from tribunal.contracts import (
    AdvocateArgument,
    ChargeSheet,
    JudgeRuling,
    MalformedOutput,
    parse_output,
)

TEXT_FIELDS = [
    "case_id",
    "source",
    "defendant",
    "deceased",
    "what_happened",
    "question",
    "type_of_judgment",
    "note_to_judges",
    "excluded_evidence",
]
LIST_FIELDS = ["allowed_verdicts", "agreed_facts", "open_questions", "evidence_rules"]
NONEMPTY_LISTS = LIST_FIELDS[1:]


def words(n: int, sep: str = " ") -> str:
    return sep.join(f"w{i}" for i in range(n))


# ---- C1: charge sheet ----------------------------------------------------------


def test_c1_case_file_is_a_valid_sheet(sheet_dict):
    assert ChargeSheet.model_validate(sheet_dict).case_id == "TRB-JS-001"


@pytest.mark.parametrize("field", TEXT_FIELDS + LIST_FIELDS)
def test_c1_missing_field_is_rejected_and_named(sheet_dict, field):
    del sheet_dict[field]
    with pytest.raises(ValueError, match=field):
        ChargeSheet.model_validate(sheet_dict)


@pytest.mark.parametrize("blank", ["", "   ", "\n\t "])
@pytest.mark.parametrize("field", TEXT_FIELDS)
def test_c1_blank_text_is_rejected_and_named(sheet_dict, field, blank):
    sheet_dict[field] = blank
    with pytest.raises(ValueError, match=field):
        ChargeSheet.model_validate(sheet_dict)


@pytest.mark.parametrize("field", NONEMPTY_LISTS)
def test_c1_empty_required_list_is_rejected_and_named(sheet_dict, field):
    sheet_dict[field] = []
    with pytest.raises(ValueError, match=field):
        ChargeSheet.model_validate(sheet_dict)


@pytest.mark.parametrize("field", LIST_FIELDS)
def test_c1_blank_list_item_is_rejected(sheet_dict, field):
    sheet_dict[field] = [*sheet_dict[field], "  "]
    with pytest.raises(ValueError, match=field):
        ChargeSheet.model_validate(sheet_dict)


@pytest.mark.parametrize("bad", ["trb-js-001", "TRB_JS_001", "TRB JS 001", "TRB-JS-001!"])
def test_c1_case_id_allows_only_capitals_digits_hyphens(sheet_dict, bad):
    sheet_dict["case_id"] = bad
    with pytest.raises(ValueError, match="case_id"):
        ChargeSheet.model_validate(sheet_dict)


@pytest.mark.parametrize("good", ["TRB-JS-002", "ABC123", "A-1"])
def test_c1_case_id_valid_forms(sheet_dict, good):
    sheet_dict["case_id"] = good
    assert ChargeSheet.model_validate(sheet_dict).case_id == good


def test_c1_unknown_field_is_forbidden(sheet_dict):
    sheet_dict["extra"] = "x"
    with pytest.raises(ValueError, match="extra"):
        ChargeSheet.model_validate(sheet_dict)


# ---- C2: verdicts --------------------------------------------------------------


@pytest.mark.parametrize("verdict", ["JUSTIFIED", "NOT JUSTIFIED"])
def test_c2_allowed_verdicts_accepted(judge_payload, verdict):
    assert JudgeRuling.model_validate(judge_payload(verdict=verdict)).verdict == verdict


@pytest.mark.parametrize(
    "verdict",
    [
        "justified",
        "Not Justified",
        "NOT_JUSTIFIED",
        "UNJUSTIFIED",
        "GUILTY",
        "",
        "  ",
        "JUSTIFIED (2 of 3)",
        "JUSTIFIED.",
        "MIXED",
        "NOT  JUSTIFIED",
    ],
)
def test_c2_any_other_verdict_rejected(judge_payload, verdict):
    with pytest.raises(ValueError, match="verdict"):
        JudgeRuling.model_validate(judge_payload(verdict=verdict))


@pytest.mark.parametrize(
    "allowed",
    [
        [],
        ["JUSTIFIED"],
        ["JUSTIFIED", "JUSTIFIED"],
        ["JUSTIFIED", "NOT JUSTIFIED", "UNSURE"],
        ["justified", "not justified"],
    ],
)
def test_c2_a_sheet_must_allow_exactly_the_two_verdicts(sheet_dict, allowed):
    sheet_dict["allowed_verdicts"] = allowed
    with pytest.raises(ValueError, match="allowed_verdicts"):
        ChargeSheet.model_validate(sheet_dict)


# ---- C7: advocate output -------------------------------------------------------


def test_c7_valid_advocate_output(advocate_payload):
    out = AdvocateArgument.model_validate(advocate_payload())
    assert len(out.argument) == 3
    assert out.strongest_point_against.answer


@pytest.mark.parametrize("n", [0, 1, 2, 4, 5])
def test_c7_exactly_three_points(advocate_payload, n):
    with pytest.raises(ValueError, match="argument"):
        AdvocateArgument.model_validate(
            advocate_payload(argument=[f"p{i}" for i in range(n)])
        )


@pytest.mark.parametrize("sep", [" ", "\n", "  ", "\t"])
def test_c7_closing_of_120_words_is_allowed_121_is_not(advocate_payload, sep):
    AdvocateArgument.model_validate(advocate_payload(closing=words(120, sep)))
    with pytest.raises(ValueError, match="closing"):
        AdvocateArgument.model_validate(advocate_payload(closing=words(121, sep)))


@pytest.mark.parametrize("field", ["position", "doubt", "closing"])
def test_c7_blank_or_missing_text_rejected(advocate_payload, field):
    with pytest.raises(ValueError, match=field):
        AdvocateArgument.model_validate(advocate_payload(**{field: "  "}))
    payload = advocate_payload()
    del payload[field]
    with pytest.raises(ValueError, match=field):
        AdvocateArgument.model_validate(payload)


@pytest.mark.parametrize(
    "bad",
    [
        {"point": "p"},
        {"answer": "a"},
        {"point": " ", "answer": "a"},
        {"point": "p", "answer": ""},
    ],
)
def test_c7_strongest_point_against_needs_point_and_answer(advocate_payload, bad):
    with pytest.raises(ValueError, match="strongest_point_against"):
        AdvocateArgument.model_validate(advocate_payload(strongest_point_against=bad))


def test_c7_missing_strongest_point_and_unknown_field_rejected(advocate_payload):
    payload = advocate_payload()
    del payload["strongest_point_against"]
    with pytest.raises(ValueError, match="strongest_point_against"):
        AdvocateArgument.model_validate(payload)
    with pytest.raises(ValueError, match="verdict"):
        AdvocateArgument.model_validate(advocate_payload(verdict="JUSTIFIED"))


# ---- C8: judge output ----------------------------------------------------------


@pytest.mark.parametrize("n", [2, 3, 5])
def test_c8_two_or_more_reasons_allowed(judge_payload, n):
    ruling = JudgeRuling.model_validate(
        judge_payload(reasons=[f"r{i}" for i in range(n)])
    )
    assert len(ruling.reasons) == n


@pytest.mark.parametrize("reasons", [[], ["only one"], ["one", " "]])
def test_c8_fewer_than_two_reasons_rejected(judge_payload, reasons):
    with pytest.raises(ValueError, match="reasons"):
        JudgeRuling.model_validate(judge_payload(reasons=reasons))


@pytest.mark.parametrize(
    "field", ["verdict", "main_principle", "reasons", "strongest_objection", "doubt"]
)
def test_c8_every_field_required(judge_payload, field):
    payload = judge_payload()
    del payload[field]
    with pytest.raises(ValueError, match=field):
        JudgeRuling.model_validate(payload)


@pytest.mark.parametrize("field", ["main_principle", "doubt"])
def test_c8_blank_text_rejected(judge_payload, field):
    with pytest.raises(ValueError, match=field):
        JudgeRuling.model_validate(judge_payload(**{field: ""}))


def test_c8_unknown_field_and_bad_objection_rejected(judge_payload):
    with pytest.raises(ValueError, match="majority"):
        JudgeRuling.model_validate(judge_payload(majority="2 of 3"))
    with pytest.raises(ValueError, match="strongest_objection"):
        JudgeRuling.model_validate(judge_payload(strongest_objection={"point": "p"}))


# ---- C9: parse_output ----------------------------------------------------------

VALID_WRAPPERS = [
    "@@",
    "\n  @@\n",
    "```json\n@@\n```",
    "```\n@@\n```",
    "```json\n@@\n```\n",
    "\n```json\n@@\n```",
]
BAD_WRAPPERS = [
    "Here is my ruling:\n@@",
    "@@\nHope this helps.",
    "Sure!\n```json\n@@\n```",
    "```json\n@@\n```\nLet me know.",
    "```json\n@@\n```\n```json\n@@\n```",
    "[@@]",
    '"@@"',
    "```json\n@@",
    '{"result": @@}',
]


@pytest.mark.parametrize("wrapper", VALID_WRAPPERS)
def test_c9_object_alone_or_in_one_fence_is_accepted(
    judge_payload, advocate_payload, wrapper
):
    ruling = parse_output(wrapper.replace("@@", json.dumps(judge_payload())), JudgeRuling)
    assert isinstance(ruling, JudgeRuling)
    advocate = parse_output(
        wrapper.replace("@@", json.dumps(advocate_payload())), AdvocateArgument
    )
    assert isinstance(advocate, AdvocateArgument)


@pytest.mark.parametrize("wrapper", BAD_WRAPPERS)
def test_c9_anything_around_the_object_is_malformed(judge_payload, wrapper):
    with pytest.raises(MalformedOutput):
        parse_output(wrapper.replace("@@", json.dumps(judge_payload())), JudgeRuling)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "null",
        "42",
        "[]",
        "{}",
        "NOT JUSTIFIED",
        "I weighed it carefully. NOT JUSTIFIED.",
        "The killing was wrong because it bypassed any process, and the risks win.",
    ],
)
def test_c9_non_objects_and_prose_never_yield_a_verdict(text):
    with pytest.raises(MalformedOutput):
        parse_output(text, JudgeRuling)


def test_c9_truncated_json_is_malformed(judge_payload):
    text = json.dumps(judge_payload())
    for cut in (len(text) // 2, len(text) - 1):
        with pytest.raises(MalformedOutput):
            parse_output(text[:cut], JudgeRuling)


def test_c9_reasoning_without_a_verdict_is_malformed(judge_payload):
    payload = judge_payload()
    del payload["verdict"]
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps(payload), JudgeRuling)


@pytest.mark.parametrize(
    "overrides",
    [
        {"verdict": "justified"},
        {"verdict": "JUSTIFIED (2 of 3)"},
        {"reasons": ["one"]},
        {"doubt": " "},
        {"extra": "field"},
    ],
)
def test_c9_judge_contract_violations_are_malformed(judge_payload, overrides):
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps(judge_payload(**overrides)), JudgeRuling)


@pytest.mark.parametrize(
    "overrides",
    [
        {"argument": ["a", "b"]},
        {"argument": ["a", "b", "c", "d"]},
        {"closing": words(121)},
        {"position": ""},
        {"extra": "field"},
    ],
)
def test_c9_advocate_contract_violations_are_malformed(advocate_payload, overrides):
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps(advocate_payload(**overrides)), AdvocateArgument)


def test_c9_array_of_valid_objects_is_malformed(judge_payload):
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps([judge_payload()]), JudgeRuling)


def test_c9_output_for_the_wrong_contract_is_malformed(judge_payload, advocate_payload):
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps(judge_payload()), AdvocateArgument)
    with pytest.raises(MalformedOutput):
        parse_output(json.dumps(advocate_payload()), JudgeRuling)
