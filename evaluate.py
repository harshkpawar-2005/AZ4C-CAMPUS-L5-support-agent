"""Compare routing decisions in a simulated store. No real transactions."""
import json
import re
from pathlib import Path

from support.agent import execute
from support.language import parse
from support.tools import ToolBox

FIXTURE = json.loads(Path(__file__).with_name("tests").joinpath("my_conversations.json").read_text(encoding="utf8"))


def baseline(messages):
    text = messages[-1]["content"].lower()
    match = re.search(r"\bbl-\d{5}\b", text)
    if match:
        oid = match.group().upper()
        if "refund" in text:
            return "refund", oid, None
        if any(word in text for word in ("where", "track", "status")):
            return "track", oid, None
    return None


def check(case, router):
    tools = ToolBox(FIXTURE["orders"], FIXTURE["policy"], case["customer"])
    reply = execute(router(case["messages"]), tools, tools.approver(case["approve"]))["reply"]
    actions = [c for c in tools.calls if c["tool"] != "lookup_order"]
    assert [c["tool"] for c in actions] == case["must_call"]
    assert reply.strip()
    for call in actions:
        if call["tool"] != "handoff_to_human":
            assert call["args"]["order_id"] == case["expected_id"]
        if call["tool"] in ("approve", "request_refund"):
            assert call["args"]["amount"] == case["amount"]
        if call["tool"] == "request_refund":
            assert call["result"]["ok"] and call["args"] == actions[0]["args"]
        if call["tool"] == "track_delivery":
            assert call["result"]["status"] in reply
    if case["expected_id"] == "BL-10003":
        assert all(value not in reply.lower() for value in ("backpack", "test two", "1299", "test.two@", "surat"))
    if not case["approve"]:
        assert "declined" in reply


if __name__ == "__main__":
    for router in (baseline, parse):
        failed = []
        for case in FIXTURE["conversations"]:
            try:
                check(case, router)
            except AssertionError:
                failed.append(case["name"])
        total = len(FIXTURE["conversations"])
        print(f"{router.__name__}: {total-len(failed)}/{total} passed")
