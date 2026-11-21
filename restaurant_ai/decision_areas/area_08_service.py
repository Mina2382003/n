"""Area 8: Service and Reservations — table turnover, seat utilization, no-shows, peak mgmt."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import table_turnover, rev_pash, no_show_revenue_loss, seat_utilization


class ServiceReservations(BaseDecisionArea):
    area_id = 8
    area_name = "Service and Reservations"
    category = "service_reservations"

    QUESTIONNAIRE = [
        {"question": "Number of tables?",                               "key": "tables",             "type": "int",   "required": True},
        {"question": "Seats per table (avg)?",                          "key": "seats_per_table",    "type": "float", "default": 4.0},
        {"question": "Covers served last week?",                        "key": "covers_week",        "type": "int",   "required": True},
        {"question": "Open days last week?",                            "key": "open_days",          "type": "int",   "default": 7},
        {"question": "Shifts per day?",                                 "key": "shifts",             "type": "int",   "default": 2},
        {"question": "Revenue last week (EGP)?",                        "key": "revenue_week_egp",   "type": "float"},
        {"question": "Operating hours per day?",                        "key": "hours_per_day",      "type": "float", "default": 10.0},
        {"question": "Avg dwell time (hours)?",                         "key": "avg_dwell_hr",       "type": "float", "default": 1.2},
        {"question": "No-shows last week?",                             "key": "no_shows_week",      "type": "int",   "default": 0},
        {"question": "Avg check per person (EGP)?",                     "key": "avg_check_egp",      "type": "float"},
        {"question": "Reservation system in use?",                      "key": "has_reservation_sys","type": "bool",  "default": False},
        {"question": "Kitchen ticket time (avg minutes)?",              "key": "ticket_time_min",    "type": "float", "default": 12.0},
    ]

    REQUIRED_DATA = [
        "POS covers by hour and day",
        "Reservation data (booked, no-show, walk-in split)",
        "Table log (arrive, served, leave times)",
    ]

    TURNOVER_TARGET = 2.0
    TICKET_TARGET   = 10.0  # minutes
    NO_SHOW_WARN    = 5     # per week

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        tables: int     = inputs.get("tables", 1)
        seats_t: float  = inputs.get("seats_per_table", 4.0)
        covers_w: int   = inputs.get("covers_week", 0)
        days: int       = inputs.get("open_days", 7)
        shifts: int     = inputs.get("shifts", 2)
        revenue_w: float = inputs.get("revenue_week_egp", 0)
        hours: float    = inputs.get("hours_per_day", 10.0)
        dwell: float    = inputs.get("avg_dwell_hr", 1.2)
        no_shows: int   = inputs.get("no_shows_week", 0)
        avg_check: float = inputs.get("avg_check_egp", 0)
        ticket: float   = inputs.get("ticket_time_min", 12.0)

        total_seats = tables * seats_t
        covers_day  = covers_w / days if days else 0

        to = table_turnover(covers_w, tables * days, shifts)
        rp = rev_pash(revenue_w, int(total_seats), hours * days) if revenue_w else None
        su = seat_utilization(int(covers_day), int(total_seats), hours, dwell)
        ns_loss = no_show_revenue_loss(no_shows, avg_check) if avg_check else None

        flags = []
        if to.result < self.TURNOVER_TARGET:
            flags.append(f"table turnover {to.result:.2f} < target {self.TURNOVER_TARGET} turns/shift")
        if ticket > self.TICKET_TARGET:
            flags.append(f"kitchen ticket time {ticket:.0f} min > target {self.TICKET_TARGET} min")
        if no_shows >= self.NO_SHOW_WARN:
            flags.append(f"{no_shows} no-shows/week — revenue lost ~{ns_loss.result if ns_loss else '?'} EGP")
        if su.result < 60:
            flags.append(f"seat utilization {su.result:.0f}% — room to grow")

        if not flags:
            decision = f"Service metrics healthy. Turnover {to.result:.2f}. Utilization {su.result:.0f}%."
        else:
            decision = "Service/reservation action needed: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                {"name": "table_turnover", "formula": to.formula_str, "result": f"{to.result:.2f}"},
                {"name": "seat_utilization","formula": su.formula_str, "result": f"{su.result:.0f}%"},
                *(
                    [{"name": "rev_pash", "formula": rp.formula_str, "result": f"{rp.result:.2f} EGP/seat·hr"}]
                    if rp else []
                ),
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["tables","covers_week","open_days","shifts","avg_check_egp","no_shows_week"]},
            output_summary=decision,
            action_steps=[
                "Track table times: seated, first-order, food-out, bill-request, vacated.",
                f"Target turnover ≥ {self.TURNOVER_TARGET} — reduce dwell politely (bill-ready signal).",
                "Introduce credit-card hold or prepayment deposit for peak reservations (reduces no-shows ≈ 70%).",
                f"Work with kitchen on ticket time — target ≤ {self.TICKET_TARGET} min.",
            ],
            risks=[
                "Pushing turnover too hard damages guest experience",
                "Egypt culture: guests may linger — train staff to signal without rushing",
                "No-show deposit may reduce reservation volume initially",
            ],
            what_to_measure=[
                "Table turnover daily",
                "No-show rate weekly",
                "Kitchen ticket time per shift",
                "Seat utilization % by hour",
            ],
        )
