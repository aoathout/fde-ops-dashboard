"""Replay eval: matcher output versus the generator's known links."""

from datetime import datetime
from pathlib import Path

from ops_dashboard.domain import WorkOrder
from ops_dashboard.eval_harness import EvalReport, score_id_links
from ops_dashboard.load import load_truth, load_work_orders
from ops_dashboard.pipeline import build_dashboard


def expected_at_replay(
    truth: dict[str, str | None],
    work_orders: list[WorkOrder],
    visible_ids: set[str],
    as_of: datetime,
) -> dict[str, str | None]:
    """Drop links whose work order has not been opened yet at the replay instant."""
    by_id = {order.work_order_id: order for order in work_orders}
    expected: dict[str, str | None] = {}
    for request_id, linked in truth.items():
        if request_id not in visible_ids:
            continue
        if linked is None:
            expected[request_id] = None
            continue
        order = by_id.get(linked)
        if order is None or order.opened_at is None or order.opened_at > as_of:
            expected[request_id] = None
            continue
        expected[request_id] = linked
    return expected


def run_replay_eval(
    *,
    snapshot_dir: Path,
    customer_dir: Path,
    mart_dir: Path,
    as_of: datetime | None = None,
) -> EvalReport:
    dashboard = build_dashboard(
        snapshot_dir=snapshot_dir,
        customer_dir=customer_dir,
        mart_dir=mart_dir,
        as_of=as_of,
        llm=None,
    )
    truth = load_truth(customer_dir / "truth.jsonl")
    work_orders = load_work_orders(customer_dir / "work_orders.csv")
    visible = {request.request_id for request in dashboard.requests}
    expected = expected_at_replay(truth, work_orders, visible, dashboard.as_of)
    predicted: dict[str, str | None] = {}
    for request_id in expected:
        match = dashboard.accepted_match(request_id)
        predicted[request_id] = None if match is None else match.work_order_id
    return score_id_links(expected, predicted)
