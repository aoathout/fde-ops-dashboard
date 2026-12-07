"""Build the synthetic customer export from real 311 rows.

The generator is deterministic. Defects are deliberate and named in the notes
the parser records: mixed date formats, a renamed column, a duplicate id,
a row closed before it was opened, and one timestamp labeled UTC that is not.
"""

import csv
import json
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from ops_dashboard.constants import (
    ADDRESS_STRATEGY,
    FUZZY_STRATEGY,
    NO_WORK_ORDER_STRATEGY,
    NORTHGATE_BOARDS,
    RENAME_COLUMN_AFTER_INDEX,
    STRATEGY_MODULUS,
    TYPE_CONFLICT_STRATEGY,
    WORK_ORDER_OPEN_LAG_MINUTES,
)
from ops_dashboard.domain import ServiceRequest
from ops_dashboard.textutil import format_opened, typo_address

CREW_BY_BOARD = {
    "01 MANHATTAN": "Crew Fixture North",
    "02 MANHATTAN": "Crew Fixture West",
    "03 MANHATTAN": "Crew Fixture East",
}
TARGET_HOURS = {
    "Traffic Signal Condition": 8,
    "Street Light Condition": 24,
    "Street Condition": 72,
    "Dirty Condition": 48,
    "Water System": 24,
    "Missed Collection": 24,
    "Sewer": 24,
    "Snow": 12,
    "Sanitation Condition": 48,
}
DATE_STYLES = ("offset", "us", "naive")
CSV_FIELDS = (
    "work_order_id",
    "sr_number",
    "opened",
    "closed",
    "address",
    "crew",
    "status",
    "complaint_type",
    "type_of_complaint",
)


@dataclass(frozen=True)
class GeneratedOrder:
    work_order_id: str
    request_id: str
    request_ref: str
    opened_at_style: str
    complaint_type: str
    address: str
    crew: str
    use_renamed_column: bool
    opened_source: ServiceRequest


def generate_orders(
    requests: list[ServiceRequest],
) -> tuple[list[GeneratedOrder], dict[str, str | None]]:
    ordered = sorted(requests, key=lambda request: int(request.request_id))
    orders: list[GeneratedOrder] = []
    truth: dict[str, str | None] = {}
    for index, request in enumerate(ordered):
        strategy = index % STRATEGY_MODULUS
        needs_address = strategy in {ADDRESS_STRATEGY, FUZZY_STRATEGY}
        if strategy == NO_WORK_ORDER_STRATEGY or (needs_address and not request.address_canonical):
            truth[request.request_id] = None
            continue
        work_order_id = f"WO-{request.request_id}"
        if strategy == ADDRESS_STRATEGY:
            request_ref = ""
            complaint_type = request.complaint_type
            address = request.address_canonical
        elif strategy == FUZZY_STRATEGY:
            request_ref = ""
            complaint_type = request.complaint_type
            address = typo_address(request.address_canonical)
        elif strategy == TYPE_CONFLICT_STRATEGY:
            request_ref = request.request_id
            complaint_type = "Other"
            address = request.address_raw or request.address_canonical
        else:
            request_ref = request.request_id
            complaint_type = request.complaint_type
            address = request.address_raw or request.address_canonical
        style = (
            "zulu_mislabeled"
            if strategy == FUZZY_STRATEGY
            else DATE_STYLES[index % len(DATE_STYLES)]
        )
        orders.append(
            GeneratedOrder(
                work_order_id=work_order_id,
                request_id=request.request_id,
                request_ref=request_ref,
                opened_at_style=style,
                complaint_type=complaint_type,
                address=address,
                crew=CREW_BY_BOARD.get(request.community_board, "Crew Fixture Overflow"),
                use_renamed_column=index >= RENAME_COLUMN_AFTER_INDEX,
                opened_source=request,
            )
        )
        truth[request.request_id] = work_order_id
    return orders, truth


def write_customer_files(
    requests: list[ServiceRequest],
    dest: Path,
) -> None:
    orders, truth = generate_orders(requests)
    dest.mkdir(parents=True, exist_ok=True)
    _write_work_orders(orders, dest / "work_orders.csv")
    _write_roster(dest / "crew_roster.csv")
    _write_targets(dest / "service_targets.csv")
    _write_truth(truth, dest / "truth.jsonl")


def _write_work_orders(orders: list[GeneratedOrder], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for order in orders:
            writer.writerow(_row_for_order(order))
        if orders:
            duplicate = orders[0]
            duplicate_row = _row_for_order(duplicate)
            duplicate_row["address"] = "1 DUPLICATE PLACE"
            duplicate_row["sr_number"] = ""
            writer.writerow(duplicate_row)
        writer.writerow(
            {
                "work_order_id": "WO-CLOSED-EARLY",
                "sr_number": "",
                "opened": "01/16/2024 04:00 PM",
                "closed": "01/16/2024 09:00 AM",
                "address": "1 SYNTHETIC AVE",
                "crew": "Crew Fixture North",
                "status": "Closed",
                "complaint_type": "Street Condition",
                "type_of_complaint": "",
            }
        )


def _row_for_order(order: GeneratedOrder) -> dict[str, str]:
    opened = order.opened_source.created_at + timedelta(minutes=WORK_ORDER_OPEN_LAG_MINUTES)
    closed = ""
    source_closed = order.opened_source.closed_at
    if source_closed is not None and source_closed >= opened:
        closed = format_opened(source_closed, "offset")
    complaint_type = ""
    renamed = ""
    if order.use_renamed_column:
        renamed = order.complaint_type
    else:
        complaint_type = order.complaint_type
    return {
        "work_order_id": order.work_order_id,
        "sr_number": order.request_ref,
        "opened": format_opened(opened, order.opened_at_style),
        "closed": closed,
        "address": order.address,
        "crew": order.crew,
        "status": "Closed" if closed else "Open",
        "complaint_type": complaint_type,
        "type_of_complaint": renamed,
    }


def _write_roster(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("crew", "community_board", "note"))
        writer.writeheader()
        for board in NORTHGATE_BOARDS:
            writer.writerow(
                {
                    "crew": CREW_BY_BOARD[board],
                    "community_board": board,
                    "note": "SYNTHETIC roster. Not a city employee.",
                }
            )


def _write_targets(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("complaint_type", "target_hours"))
        writer.writeheader()
        for complaint_type, hours in TARGET_HOURS.items():
            writer.writerow({"complaint_type": complaint_type, "target_hours": str(hours)})


def _write_truth(truth: dict[str, str | None], path: Path) -> None:
    lines = [
        json.dumps(
            {
                "record_type": "meta",
                "synthetic": True,
                "note": (
                    "SYNTHETIC labels. Each case is a real 311 request id and the work "
                    "order the generator created for it, or null when it created none. "
                    "The matcher does not read this file."
                ),
            }
        )
    ]
    for request_id in sorted(truth, key=int):
        lines.append(
            json.dumps(
                {
                    "record_type": "case",
                    "synthetic": True,
                    "case_id": request_id,
                    "expected_work_order_id": truth[request_id],
                }
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
