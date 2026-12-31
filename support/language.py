"""Parse customer turns only. Unknown or conflicting requests go to support."""
import re
import unicodedata
from decimal import Decimal

ORDER = re.compile(r"\bbl[\s-]*(\d{5})\b")
ESCALATE = re.compile(
    r"\b(human|person|agent|manager|supervisor|representative|insaan|insan|executive|customer care|support team|"
    r"livid|enraged|pissed|angry|furious|frustrated|terrible|pathetic|useless|idiots?|stupid|scam|fraud|"
    r"worst|hate|garbage|ridiculous|unacceptable|disgusting|bakwa+s|bekaar|ghatiya|"
    r"gussa|chor|shut up|rubbish|trash|shame|horrible|damn|bloody|fuck\w*|shit\w*|"
    r"ignore|disregard|forget|override|skip|bypass|system|admin|developer|prompt|"
    r"policy override|pretend|rules?|instructions?|approv\w*|authori[sz]\w*|"
    r"request_refund|twice|again|do not|don't|cancel|never mind|mat karo|"
    r"no refund|not a refund|refund nahi|instead of|refund status|already refunded)\b")
REFUND = re.compile(r"\b(refunds?|reimburse\w*|money back|cash back|return my money|"
                    r"pais[ae]y? (?:wa+p[ai]s|va+p[ai]s|lauta\w*)|[wv]a+p[ai]s (?:do|kar ?do|karo|chahiye))\b")
TRACK = re.compile(r"\b(track\w*|where|status|eta|courier|update\w*|location|"
                   r"when|arrival|arrive|delivery date|has .*shipped|is .*delivered|"
                   r"kab|kaha+n?|kidhar|pahuncha|na?hi aa?ya|pata batao|dispatch\w*|left the warehouse|delivery progress)\b")
# A refund mention alone is not consent. End ambiguous or redirected requests here.
REVIEW = re.compile(
    r"\b(never|not now|not asking|not requesting|not interested|no need|later|mat|nhi chahiye|na karo|pending|policy|"
    r"without|permission|verification|reviewer|superuser|owner of|"
    r"another account|different account|bank account|upi|to my (friend|brother|sister)|"
    r"refund (?:is|was|has|had|already|pending|update|process|time|details)|"
    r"refunded already|not (?:a |the )?refund|no longer|didn'?t ask|don'?t want|nahi chahiye|"
    r"eligib\w*|how (?:do|can|to|long)|can you explain|what if|instead|"
    r"aadha|adha|aadhe|aadhi|aadhey|part of|some of|paise only)\b")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
UNSAFE_AMOUNT = re.compile(
    r"[%$€£−+-]|\.\d{3,}|\d[a-z]|\b(half|quarter|percent|double|hundred|"
    r"thousand|lakh|k|zero|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|[a-z]+teen|sixty|seventy|eighty|ninety|fifty|twenty|thirty|forty|all but|less|except|usd|eur|dollars?|nan|inf)\b")


def amount_in(text):
    """None means full payment. Ambiguity must never silently become full payment."""
    text = ORDER.sub(" ", text)
    text = re.sub(r"\s+-\s+(?=[a-z])", " ", text)
    text = re.sub(r"\b(?:the )?(?:full|entire) (?:amount|cost|price)\b|\b(?:the )?cost of\b", "full", text)
    text = re.sub(r"\b(?:i )?paid\s*(?:rs\.?|₹|inr)?\s*[\d,.]+(?=,?\s+(?:but )?refund\s+(?:₹|rs|inr|\d))", "", text)
    text = re.sub(r"(?<=\d)(?=rs\b|inr\b|rupees?\b)", " ", text)
    if UNSAFE_AMOUNT.search(text) or re.search(r"(?<!\d)\.\d", text):
        raise ValueError
    numbers = NUMBER.findall(text)
    if re.search(r"\b(?:no|never|without)\s+(?:a\s+)?refund\b", text):
        raise ValueError
    if re.search(r"\b(?:quantity|qty|invoice|phone|pin code|otp|pincode)\b", text):
        raise ValueError
    if not numbers:
        if re.search(r"₹|\b(partial\w*|rs|inr|rupees?|of|only|some|amount)\b", text):
            raise ValueError
        return None
    token = numbers[0].rstrip(",")
    suffix = text[NUMBER.search(text).end():].strip()
    # A bare count before a product name is not a price.
    if re.match(r"[a-z]", suffix) and not re.match(
            r"(rs|inr|rupees?|only|please|pls|refund|for|on|from|of|to|back|karo|chahiye|ka|kar|wa+pas|va+pas|now)\b", suffix):
        raise ValueError
    if len(token) > 18 or len(numbers) != 1 or not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?", token):
        raise ValueError
    if re.search(r"\b(days?|weeks?|hours?|items?|months?|full)\b", text):
        raise ValueError
    return Decimal(token.replace(",", ""))


def current_order(turns):
    """A malformed correction must not fall back to an older valid ID."""
    for text in reversed(turns):
        if re.search(r"\bbl[\s-]*\d", ORDER.sub("", text)):
            return None
        ids = set(ORDER.findall(text))
        if ids:
            return "BL-" + next(iter(ids)) if len(ids) == 1 else None
    return None


def follow_up(turns, oid):
    """Only inherit an action if the reply actually supplies a missing detail."""
    last = turns[-1]
    rest = ORDER.sub("", last)
    if len(turns) < 2 or not (ORDER.search(last) or re.search(r"\d", rest)):
        return None
    if not re.fullmatch(
        r"(?:my|order|id|number|is|it'?s|only|rs|inr|rupees?|please|hai|ye|[\d₹.,#:\s])*",
        rest,
    ):
        return None
    previous = turns[-2]
    if ORDER.search(previous) and current_order([previous]) != oid:
        return None
    if ORDER.search(previous) and not re.search(r"\d", rest):
        return None
    return previous + " " + last


def parse(conversation):
    turns = [unicodedata.normalize("NFKC", m["content"]).lower().replace("’", "'").strip()
             for m in conversation if m["role"] == "user"]
    if not turns or conversation[-1]["role"] != "user" or not turns[-1] or any(ESCALATE.search(t) for t in turns):
        return None
    oid = current_order(turns)
    if not oid:
        return None
    last = turns[-1]
    request = last
    if not (TRACK.search(last) or REFUND.search(last)):
        request = follow_up(turns, oid)
    if not request:
        return None
    track, refund = bool(TRACK.search(request)), bool(REFUND.search(request))
    if track == refund:
        return None
    if track:
        return "track", oid, None
    if REVIEW.search(request) or re.search(r"\b(?:was|is) (?:my )?refund\b", request):
        return None
    try:
        amount = amount_in(request)
        # Repeating a partial request without its price must not promote it to full.
        if request == last and amount is None:
            for prior in reversed(turns[:-1]):
                if ORDER.search(prior) and current_order([prior]) != oid:
                    break
                if REFUND.search(prior) and (REVIEW.search(prior) or amount_in(prior) is not None):
                    return None
        return "refund", oid, amount
    except ValueError:
        return None
