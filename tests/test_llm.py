import json

import pytest

from matcher.llm import LLMError, _validate
from matcher.questions import Question

DRAFTS = [
    Question("Kafka is a nice-to-have ...", "Missing preferred skill: Kafka", "Kafka"),
    Question('Your resume says "..."', "Verifies a claim", "claim"),
    Question("AWS ...", "Missing required skill: AWS", "AWS"),
]


def _payload(items):
    return json.dumps({"questions": items})


def test_valid_response_is_accepted():
    out = _validate(_payload([
        {"target": "Kafka", "question": "Have you run Kafka consumers in production? What broke?"},
        {"target": "claim", "question": "How did you measure the 40% latency improvement you mention?"},
        {"target": "AWS", "question": "Which AWS services have you deployed to, and how did you handle IAM?"},
    ]), DRAFTS)
    assert [q.target for q in out] == ["Kafka", "claim", "AWS"]
    assert out[0].reason == DRAFTS[0].reason  # reason always comes from our own logic


@pytest.mark.parametrize("items, msg", [
    ([{"target": "Kafka", "question": "x" * 30}], "expected 3"),
    ([
        {"target": "Rust", "question": "Tell me about your Rust experience in detail."},
        {"target": "claim", "question": "How did you measure the improvement you mention?"},
        {"target": "AWS", "question": "Which AWS services have you used in production?"},
    ], "changed the target"),
    ([
        {"target": "Kafka", "question": "Tell me about event streaming you have done."},
        {"target": "claim", "question": "How did you measure the improvement you mention?"},
        {"target": "AWS", "question": "Which AWS services have you used in production?"},
    ], "dropped the skill"),
])
def test_drifting_responses_are_rejected(items, msg):
    with pytest.raises(LLMError, match=msg):
        _validate(_payload(items), DRAFTS)


def test_non_json_is_rejected():
    with pytest.raises(LLMError):
        _validate("Sure! Here are some great questions...", DRAFTS)
