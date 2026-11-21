"""
The 40-judge committee (Part 6 of the Decision Intelligence Model).
Each judge has: id, name, lens, group (business_mind | operational).
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Judge:
    id: int
    name: str
    lens: str
    group: str  # "business_mind" | "operational"
    keywords: list[str] = field(default_factory=list)

    def evaluate(self, solution: dict, context: dict) -> dict:
        """
        Return a scored position dict.
        Real scoring uses keyword matching against the solution + context;
        the pipeline layer overrides this with LLM or rule-based scoring.
        """
        score = self._heuristic_score(solution, context)
        vote = 1 if score >= 0.5 else 0
        return {
            "judge_id": self.id,
            "judge_name": self.name,
            "lens": self.lens,
            "score": round(score, 3),
            "vote": vote,
            "position": self._position_text(solution, score),
            "objection": self._objection_text(solution) if score < 0.5 else None,
        }

    # ── private helpers ──────────────────────────────────────────────────────

    def _heuristic_score(self, solution: dict, context: dict) -> float:
        """
        Simple keyword-match heuristic.  Returns 0.0 – 1.0.
        The pipeline replaces this with deeper reasoning per run.
        """
        text = (
            str(solution.get("title", ""))
            + " " + str(solution.get("steps", ""))
            + " " + str(context.get("user_situation", ""))
        ).lower()
        hits = sum(1 for kw in self.keywords if kw.lower() in text)
        base = 0.55  # slight optimistic prior (most solutions are reasonable)
        return min(1.0, base + hits * 0.05)

    def _position_text(self, solution: dict, score: float) -> str:
        direction = "supports" if score >= 0.5 else "questions"
        return f"{self.name} ({self.lens}) {direction} this solution (score {score:.2f})."

    def _objection_text(self, solution: dict) -> str:
        return f"{self.name} ({self.lens}): one way this proposal fails — not examined from {self.lens} angle."


# ─── THE 40 JUDGES ───────────────────────────────────────────────────────────

JUDGES: list[Judge] = [
    # ── 10 Business minds ────────────────────────────────────────────────────
    Judge(1,  "Elon Musk style",          "first-principles cost, challenge every requirement",
          "business_mind", ["cost","efficiency","first principles","challenge","remove","simplify"]),
    Judge(2,  "Steve Jobs style",         "simplicity, experience, cut the non-essential",
          "business_mind", ["simplify","experience","design","remove","focus","customer"]),
    Judge(3,  "Jeff Bezos style",         "customer obsession, long-term over short-term margin",
          "business_mind", ["customer","long-term","retention","loyalty","review"]),
    Judge(4,  "Mark Zuckerberg style",    "growth loops, fast iteration, data-driven tests",
          "business_mind", ["growth","iteration","test","data","scale","loop"]),
    Judge(5,  "Warren Buffett style",     "durable margin, downside protection",
          "business_mind", ["margin","downside","risk","moat","durable","conservative"]),
    Judge(6,  "Sam Walton style",         "lowest cost, supplier negotiation",
          "business_mind", ["supplier","cost","negotiate","price","bulk","procurement"]),
    Judge(7,  "Ray Kroc style",           "standardization, repeatable systems, franchising",
          "business_mind", ["standard","process","checklist","system","franchise","repeat"]),
    Judge(8,  "Howard Schultz style",     "brand and third-place experience, store growth",
          "business_mind", ["brand","experience","atmosphere","store","community"]),
    Judge(9,  "Danny Meyer style",        "guest and staff emotion first, hospitality economics",
          "business_mind", ["hospitality","staff","guest","emotion","culture","service"]),
    Judge(10, "Egyptian market tycoon",   "local deals, relationships, cash discipline, purchasing power",
          "business_mind", ["egypt","local","cash","egp","relationship","supplier","market"]),

    # ── 30 Operational judges ─────────────────────────────────────────────────
    Judge(11, "Executive chef",           "kitchen quality, recipe standards, food cost",
          "operational", ["recipe","quality","kitchen","chef","food cost","standard"]),
    Judge(12, "Sous chef",                "kitchen speed, prep workflow, staff training",
          "operational", ["prep","workflow","kitchen","training","speed","mise"]),
    Judge(13, "Line cook",                "daily execution, fatigue, equipment reliability",
          "operational", ["execute","daily","fatigue","station","equipment"]),
    Judge(14, "Pastry chef",              "dessert margins, perishability, skill gap",
          "operational", ["dessert","pastry","perishable","margin","skill"]),
    Judge(15, "Bar manager",              "beverage cost, pour control, upsell",
          "operational", ["beverage","bar","pour","upsell","cocktail","spirits"]),
    Judge(16, "Waiter",                   "service pace, customer complaint, tip income",
          "operational", ["service","complaint","tip","table","guest","pace"]),
    Judge(17, "Host",                     "wait time, reservation flow, first impression",
          "operational", ["wait","reservation","queue","first impression","host"]),
    Judge(18, "Floor manager",            "shift execution, complaint handling, staff coordination",
          "operational", ["shift","floor","complaint","staff","coordinate","escalate"]),
    Judge(19, "General manager",          "P&L ownership, team leadership, multi-shift view",
          "operational", ["profit","loss","team","multi-shift","manager","kpi"]),
    Judge(20, "Cashier and payments lead","payment accuracy, tip recording, cash reconciliation",
          "operational", ["cash","payment","reconcile","tip","accuracy","register"]),
    Judge(21, "Purchasing manager",       "supplier reliability, price negotiation, lead time",
          "operational", ["purchase","supplier","price","lead time","order","reliability"]),
    Judge(22, "Storekeeper",              "inventory accuracy, FIFO, spoilage prevention",
          "operational", ["inventory","fifo","spoilage","stock","par","count"]),
    Judge(23, "Food safety officer",      "hygiene compliance, temperature control, audit risk",
          "operational", ["hygiene","temperature","safety","audit","compliance","haccp"]),
    Judge(24, "Delivery lead",            "delivery time, packaging cost, platform fee",
          "operational", ["delivery","packaging","platform","talabat","logistics","time"]),
    Judge(25, "Finance director",         "cash flow, margins, break-even, P&L",
          "operational", ["cash flow","margin","break-even","profit","finance","cost"]),
    Judge(26, "Tax and accounting",       "Egyptian VAT, income tax, compliance cost",
          "operational", ["tax","vat","compliance","accounting","egp","egypt","invoice"]),
    Judge(27, "Restaurant investor",      "ROI, payback period, exit value, risk",
          "operational", ["roi","payback","return","invest","exit","risk","multiple"]),
    Judge(28, "Lawyer",                   "contracts, liability, licensing, labor law",
          "operational", ["contract","liability","license","law","permit","legal","egypt"]),
    Judge(29, "HR and training manager",  "headcount, turnover, training cost, labor law",
          "operational", ["hr","turnover","training","staff","hire","labor","schedule"]),
    Judge(30, "Marketing director",       "demand generation, brand, acquisition cost",
          "operational", ["marketing","brand","campaign","acquisition","social","reach"]),
    Judge(31, "Sales manager",            "upsell, revenue per cover, event booking",
          "operational", ["upsell","revenue","event","booking","sell","cover"]),
    Judge(32, "Data analyst",             "evidence quality, statistical confidence",
          "operational", ["data","evidence","confidence","trend","statistical","signal"]),
    Judge(33, "POS and tech specialist",  "systems, automation, integration cost",
          "operational", ["pos","system","automation","integration","tech","software"]),
    Judge(34, "Supplier representative",  "pricing, minimum order, payment terms",
          "operational", ["supplier","price","minimum","payment terms","delivery","credit"]),
    Judge(35, "Landlord / property",      "rent terms, lease clauses, renovation rules",
          "operational", ["rent","lease","renovation","property","clause","deposit"]),
    Judge(36, "Kitchen design engineer",  "layout efficiency, safety, equipment ROI",
          "operational", ["layout","kitchen design","equipment","safety","flow","roi"]),
    Judge(37, "Insurance and risk",       "coverage gaps, liability, what can go wrong",
          "operational", ["insurance","coverage","risk","liability","accident","claim"]),
    Judge(38, "Food critic",              "dish quality, presentation, consistency",
          "operational", ["quality","presentation","consistency","taste","review","critic"]),
    Judge(39, "Regular customer",         "value for money, experience, loyalty",
          "operational", ["value","experience","loyal","repeat","customer","price"]),
    Judge(40, "Local Egypt market expert","Egypt-specific regulations, purchasing power, culture",
          "operational", ["egypt","egp","local","culture","regulation","purchasing power"]),
]

JUDGE_MAP: dict[int, Judge] = {j.id: j for j in JUDGES}
PASS_THRESHOLD = 36  # 90% of 40, as per Part 6
