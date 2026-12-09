"""Mock LLM: API key lage na. Tool-calling agent er moto kaj kore (demo, test, offline):
1st call e user er message dekhe tool bechhe nei, 2nd call e tool er result theke uttor banay.
Asol LLM (Claude/OpenAI/DeepSeek) er jonno .env e LLM_PROVIDER change korlei hobe."""
import json
import re
from typing import Optional

from app.core.formatting import fmt_bdt
from app.integrations.llm.base import LLMMessage, LLMResponse, ToolCall, ToolSpec

LOCATIONS = {
    "Gulshan": ["gulshan", "gulsan", "গুলশান"], "Baridhara": ["baridhara", "বারিধারা"],
    "Banani": ["banani", "বনানী"], "Dhanmondi": ["dhanmondi", "dhanmandi", "ধানমন্ডি"],
    "Uttara": ["uttara", "উত্তরা"], "Bashundhara R/A": ["bashundhara", "বসুন্ধরা"],
    "Motijheel": ["motijheel", "মতিঝিল"], "Mohammadpur": ["mohammadpur", "মোহাম্মদপুর"],
    "Mirpur": ["mirpur", "মিরপুর"], "Malibagh": ["malibagh", "মালিবাগ"], "Badda": ["badda", "বাড্ডা"],
    "Wari": ["wari", "ওয়ারী"], "Rampura": ["rampura", "রামপুরা"],
    "Khilgaon": ["khilgaon", "khilgao", "khiulgao", "খিলগাঁও"], "Jatrabari": ["jatrabari", "যাত্রাবাড়ী"],
}
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
KNOWLEDGE = re.compile(r"\b(legal|deed|dolil|mutation|namjari|khatian|rajuk|documents?|papers?|checklist|hidden|"
                       r"loan|registration|tax|handover|agreement|verify|lawyer|scam|fraud|inspection)\b|দলিল|নামজারি|কাগজ")
PRICE = re.compile(r"\b(price|dam|predict|estimate|worth|fair|valuation)\b|koto taka|দাম|কত টাকা")
STATS = re.compile(r"\b(average|avg|per sqft|rate)\b")
HELP = ("I can help you search flats (e.g. 'flats in Gulshan around 1800 sqft'), estimate a fair price "
        "('price of 1500 sqft in Mirpur'), or explain buying steps and documents ('what documents should I check?').")


def _slots(texts: list[str]) -> dict:
    """Shesh message theke shuru kore, jeta pai nai seta ager message theke nei (multi-turn)."""
    slots: dict = {}
    for raw in reversed(texts):
        t = raw.lower().translate(BN_DIGITS)
        if "location" not in slots:
            for canonical, aliases in LOCATIONS.items():
                if any(a in t for a in aliases):
                    slots["location"] = canonical
                    break
        budget = None
        for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(crore|koti|cr\b|কোটি|lakh|lac|লাখ)", t):
            budget = float(num) * (10_000_000 if unit in ("crore", "koti", "cr", "কোটি") else 100_000)
        if budget and "max_price" not in slots:
            slots["max_price"] = int(budget)
        m = re.search(r"(\d)\s*(?:bed|bedroom|bedrooms|br\b|bhk|বেড|রুম)", t)
        if m and "bedrooms" not in slots:
            slots["bedrooms"] = int(m.group(1))
        cleaned = re.sub(r"\d+(?:\.\d+)?\s*(?:crore|koti|cr\b|কোটি|lakh|lac|লাখ|bed\w*|br\b|bhk)", " ", t)
        sizes = [int(n) for n in re.findall(r"\b(\d{3,4})\b", cleaned) if 500 <= int(n) <= 6000]
        if sizes and "size" not in slots:
            slots["size"] = (min(sizes), max(sizes))
    return slots


class MockLLMClient:
    async def chat(self, system: str, messages: list[LLMMessage], tools: list[ToolSpec]) -> LLMResponse:
        last_user = max((i for i, m in enumerate(messages) if m.role == "user"), default=-1)
        tool_msgs = [m for m in messages[last_user + 1:] if m.role == "tool"]
        if tool_msgs:                                   # Round 2: tool result theke answer
            return LLMResponse(text=self._compose(tool_msgs))
        texts = [m.content for m in messages if m.role == "user"]
        calls, reply = self._plan(texts)                # Round 1: kon tool lagbe
        return LLMResponse(text=reply or "", tool_calls=calls)

    def _plan(self, texts: list[str]) -> tuple[list[ToolCall], Optional[str]]:
        latest = texts[-1].lower().translate(BN_DIGITS)
        slots = _slots(texts)
        if KNOWLEDGE.search(latest):
            return [ToolCall("call_1", "search_knowledge", {"query": texts[-1], "top_k": 3})], None
        if PRICE.search(latest):
            if "location" not in slots or "size" not in slots:
                return [], "To estimate a price I need the area and the flat size, e.g. 'price of a 1800 sqft flat in Gulshan'."
            lo, hi = slots["size"]
            args = {"location": slots["location"], "size_sqft": (lo + hi) // 2}
            if "bedrooms" in slots:
                args["bedrooms"] = slots["bedrooms"]
            return [ToolCall("call_1", "predict_price", args)], None
        if STATS.search(latest):
            return [ToolCall("call_1", "area_stats", {"location": slots.get("location")})], None
        if slots:
            args: dict = {}
            if "location" in slots:
                args["location"] = slots["location"]
            if "size" in slots:
                lo, hi = slots["size"]
                args["min_size"], args["max_size"] = (int(lo * 0.9), int(hi * 1.1)) if lo == hi else (lo, hi)
            for key in ("bedrooms", "max_price"):
                if key in slots:
                    args[key] = slots[key]
            return [ToolCall("call_1", "search_flats", args)], None
        return [], HELP

    @staticmethod
    def _compose(tool_msgs: list[LLMMessage]) -> str:
        parts = []
        for m in tool_msgs:
            try:
                data = json.loads(m.content)
            except json.JSONDecodeError:
                data = {"error": "unreadable tool result"}
            if "error" in data:
                parts.append(f"Sorry, I couldn't complete that: {data['error']}")
            elif m.name == "search_flats":
                parts.append(MockLLMClient._flats(data))
            elif m.name == "predict_price":
                text = (f"Estimated price for {data['size_sqft']} sqft in {data['location']}: about "
                        f"৳{fmt_bdt(data['estimate_bdt'])} (likely range ৳{fmt_bdt(data['low_bdt'])} to "
                        f"৳{fmt_bdt(data['high_bdt'])}).")
                if data.get("assumptions"):
                    text += " I assumed: " + ", ".join(f"{k}={v}" for k, v in data["assumptions"].items()) + "."
                parts.append(text + " " + data["note"])
            elif m.name == "area_stats":
                lines = [f"- {s['location']}: {s['flats']} flats, avg ৳{fmt_bdt(s['avg_price_bdt'])}, "
                         f"~৳{s['avg_price_per_sqft']:,}/sqft" for s in data["areas"]]
                parts.append("Average prices by area:\n" + "\n".join(lines))
            elif m.name == "search_knowledge":
                if data["found"]:
                    hits = data["results"][:2]
                    body = "\n\n".join(h["content"][:450] for h in hits)
                    parts.append(f"From the buying guide ({hits[0]['title']}):\n\n{body}\n\n"
                                 "This is general guidance, not legal advice. Confirm with a lawyer.")
                else:
                    parts.append("I couldn't find anything about that in my knowledge base, so I can't answer it "
                                 "reliably. A lawyer or the local sub-registrar office is the right place to ask.")
        return "\n\n".join(parts) or HELP

    @staticmethod
    def _flats(data: dict) -> str:
        if data["total"] == 0:
            return "I found no flats matching that. Try a wider size range, a higher budget or a different area."
        lines = [f"- {f['project_name']} ({f['builder_name']}), {f['location']}, {f['size_sqft']} sqft, "
                 f"{f['bedrooms']} bed, {f['status']}: ৳{fmt_bdt(f['price_bdt'])}" for f in data["showing"]]
        return (f"I found {data['total']} matching flat(s). Showing {len(lines)}:\n" + "\n".join(lines))
