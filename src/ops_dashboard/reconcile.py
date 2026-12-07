"""Match 311 requests to work orders. Rules first, fuzzy address second."""

from difflib import SequenceMatcher

from ops_dashboard.constants import (
    ADDRESS_SCORE,
    FUZZY_MIN_RATIO,
    FUZZY_SCORE,
    MATCH_THRESHOLD,
    REFERENCE_SCORE,
    TIME_WINDOW_HOURS,
    TYPE_CONFLICT_SCORE,
)
from ops_dashboard.domain import Candidate, ServiceRequest, WorkOrder
from ops_dashboard.textutil import hours_between


def reconcile(requests: list[ServiceRequest], work_orders: list[WorkOrder]) -> dict[str, Candidate]:
    usable = [order for order in work_orders if not order.invalid_reason]
    candidates: dict[str, Candidate] = {}
    for request in requests:
        best: Candidate | None = None
        for order in usable:
            scored = _score(request, order)
            if scored is None:
                continue
            if best is None or scored.score > best.score:
                best = scored
        if best is not None:
            candidates[request.request_id] = best
    return candidates


def accepted_prediction(candidates: dict[str, Candidate]) -> dict[str, str | None]:
    predicted: dict[str, str | None] = {}
    for request_id, candidate in candidates.items():
        predicted[request_id] = candidate.work_order_id if candidate.accepted else None
    return predicted


def _score(request: ServiceRequest, order: WorkOrder) -> Candidate | None:
    if order.opened_at is None:
        return None
    if order.request_ref and order.request_ref == request.request_id:
        if not order.complaint_type or order.complaint_type == request.complaint_type:
            return _candidate(request, order, REFERENCE_SCORE, "reference_number")
        return _candidate(request, order, TYPE_CONFLICT_SCORE, "type_conflict")
    if not _within_window(request, order):
        return None
    if not order.complaint_type or order.complaint_type != request.complaint_type:
        return None
    if request.address_canonical and request.address_canonical == order.address_canonical:
        return _candidate(request, order, ADDRESS_SCORE, "address_type_window")
    if request.address_canonical and order.address_canonical:
        ratio = SequenceMatcher(None, request.address_canonical, order.address_canonical).ratio()
        if ratio >= FUZZY_MIN_RATIO:
            return _candidate(request, order, FUZZY_SCORE, "fuzzy_address")
    return None


def _within_window(request: ServiceRequest, order: WorkOrder) -> bool:
    if order.opened_at is None:
        return False
    return abs(hours_between(request.created_at, order.opened_at)) <= TIME_WINDOW_HOURS


def _candidate(request: ServiceRequest, order: WorkOrder, score: float, reason: str) -> Candidate:
    return Candidate(
        request_id=request.request_id,
        work_order_id=order.work_order_id,
        score=score,
        reason=reason,
        accepted=score >= MATCH_THRESHOLD,
    )
