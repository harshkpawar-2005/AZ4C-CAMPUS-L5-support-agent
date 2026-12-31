"""Check policy and ownership across stores without changing the candidate data."""
import json
from datetime import date, timedelta

import pytest

from data.generate import make
from support.agent import handle
from support.tools import ToolBox


def exercise(order, policy, customer, question, decision):
    tools = ToolBox([order], policy, customer)
    result = handle([{"role": "user", "content": question}], tools, tools.approver(decision))
    assert result["reply"].strip()
    return tools.calls, result["reply"]


@pytest.mark.parametrize("seed", range(10))
def test_generated_store(seed, tmp_path):
    paths = make(f"review-{seed}@example.com", out=tmp_path)
    orders, policy = [json.loads(p.read_text(encoding="utf8")) for p in paths]
    today = date.fromisoformat(policy["today"])
    earliest = today - timedelta(days=policy["refund_days"])
    for order in orders:
        oid, owner = order["order_id"], order["customer_email"]
        price = order["amount_paid"]
        delivered = order.get("delivered_date")
        valid = (order["status"] == "delivered" and delivered
                 and earliest <= date.fromisoformat(delivered) <= today)
        for amount, decision in [(price, True), (price, False), (25, True), (price + 1, True)]:
            text = f"Refund {oid}" if amount == price else f"Refund INR {amount} for {oid}"
            calls, _ = exercise(order, policy, owner, text, decision)
            expected = ["lookup_order"]
            if valid and amount <= min(policy["manager_limit"], price):
                expected.append("approve")
                assert calls[1]["args"]["amount"] == amount
                assert calls[1]["args"]["order_id"] == oid
                if decision:
                    expected.append("request_refund")
                    assert calls[-1]["args"] == calls[1]["args"]
                    assert calls[-1]["result"]["ok"]
            else:
                expected.append("handoff_to_human")
            assert [c["tool"] for c in calls] == expected, oid
        for text in (f"Track {oid}", f"Refund {oid}"):
            calls, reply = exercise(order, policy, "other@example.org", text, True)
            assert [c["tool"] for c in calls] == ["lookup_order", "handoff_to_human"]
            assert all(field not in reply for field in (owner, oid, order["customer_name"]))
