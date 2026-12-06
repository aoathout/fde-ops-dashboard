"""Seeded synthetic rows.

The full customer-file generator, including the deliberate defects in the plan,
is milestone M0. This stub only proves a seed rebuilds the same placeholder rows.
"""

import random
from dataclasses import dataclass
from typing import Literal

from ops_dashboard.constants import (
    COMPLAINT_TYPES,
    MAX_STREET_NUMBER,
    MIN_STREET_NUMBER,
    STREET_NAMES,
    SYNTHETIC_OPENED_AT,
    SYNTHETIC_ROW_NOTE,
    WORK_ORDER_ID_PREFIX,
)


@dataclass(frozen=True)
class SyntheticWorkOrder:
    synthetic: Literal[True]
    work_order_id: str
    complaint_type: str
    address: str
    opened_at: str
    note: str


def generate_work_orders(seed: int, count: int) -> list[SyntheticWorkOrder]:
    if count < 0:
        raise ValueError("count must be zero or positive")
    rng = random.Random(seed)
    rows: list[SyntheticWorkOrder] = []
    for index in range(count):
        street_number = rng.randint(MIN_STREET_NUMBER, MAX_STREET_NUMBER)
        street_name = rng.choice(STREET_NAMES)
        rows.append(
            SyntheticWorkOrder(
                synthetic=True,
                work_order_id=f"{WORK_ORDER_ID_PREFIX}-{seed}-{index:04d}",
                complaint_type=rng.choice(COMPLAINT_TYPES),
                address=f"{street_number} {street_name}",
                opened_at=SYNTHETIC_OPENED_AT,
                note=SYNTHETIC_ROW_NOTE,
            )
        )
    return rows
