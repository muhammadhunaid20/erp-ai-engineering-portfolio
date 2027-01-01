"""Statement-level grounding of assistant answers (no Odoo imports, no I/O).

``response_guardrails`` checks an answer as a whole. This module then checks every
statement against *one* ERP record or *one* document sentence, so that real words and
real figures cannot be recombined into a new claim:

* every meaningful word, figure, date and reference must occur in that one unit;
* a statement may not flip a negation, a permission, an order of events or a limit;
* a statement that information is missing may not contradict a unit that has it.

A statement with words found nowhere is removed, and the answer says so. A statement
that contradicts or misattributes evidence rejects the whole answer.

This is lexical matching, not language understanding. It cannot prove that a sentence is
true: the same words in the same order of roles can still carry a different meaning. It
is deliberately strict, so it also refuses some correct answers, and all answers that
are not in English.
"""
import re
from datetime import date

from .assistant_policy import RECORD_REFERENCE_RE
from .response_guardrails import (
    _CITATION_RE, _FILENAME_RE, _LIST_MARKER_RE, _NUMBER_RE, _ROW_COUNTED_RE,
    _SCALES, AIResponseValidationError, _number_words_to_digits, _parse_number,
)

REMOVED_NOTICE = (
    "[Statements that the available records or documents do not support were removed from this answer.]"
)


# --- Words -----------------------------------------------------------------

def _words(text):
    return text.split()


_IRREGULAR = {
    "paid": "paid", "pay": "paid", "pays": "paid", "paying": "paid", "payment": "paid", "payments": "paid",
    "written": "write", "wrote": "write", "writing": "write", "sent": "send", "kept": "keep", "held": "hold",
    "done": "done", "made": "make", "given": "give", "taken": "take", "bought": "buy", "sold": "sell",
    "people": "person", "goods": "good", "left": "leave", "stored": "store", "storage": "store",
    "responsible": "respons", "responsibility": "respons", "cancelled": "cancel", "canceled": "cancel",
    "cancellation": "cancel", "analysis": "analys", "during": "during", "string": "string",
}
_SUFFIXES = (
    "ization", "ation", "ition", "ement", "ment", "ing", "ion", "al", "er", "or", "ed", "ly",
)


def _stem(word):
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if re.search(r"(?:x|ch|sh|ss|zz)es$", word):
        word = word[:-2]
    elif word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4 - (len(suffix) <= 2):
            word = word[:-len(suffix)]
            break
    if len(word) > 4 and word[-1] in "eiy":
        word = word[:-1]
    if len(word) > 4 and word[-1] == word[-2] and word[-1] not in "sl":
        word = word[:-1]
    return word


def _stem_set(text):
    return frozenset(_stem(word) for word in _words(text))


# Words that carry no claim of their own. Anything else must occur in the evidence.
_NEUTRAL = _stem_set(
    "the and for with from that this these those them they their there here its our your you his her him she who whom "
    "whose which what when where why how are was were been being has have had having does did doing will would shall "
    "should must can could may might need needs needed require requires required requirement requirements "
    "but not nor yet also then than thus hence therefore however additionally furthermore moreover while whereas "
    "although though because since if unless until before after during within into onto upon under over about above "
    "below between through via per each every all both any some such same own just very too out off once again "
    "according based following follows follow accordance regarding concerning respect related relevant specific "
    "specifically particular certain respective respectively "
    "state states stated states say says said mention mentions mentioned specify specifies specified indicate "
    "indicates indicated describe describes described outline outlines outlined provide provides provided show shows "
    "shown list lists listed contain contains contained include includes included including give gives given find "
    "finds found see seen note noted explain explains explained define defines defined set sets "
    "name names named call called known titled title entitled full exact detail details information info data "
    "context evidence available record records recorded document documents documented source sources section sections "
    "file question answer request requested result results system odoo erp "
    "status value values entry entries item items total figure "
    "policy policies procedure procedures rule rules guideline guidelines manual process step steps "
    "still already sure correct yes please summary summarize overall currently current now "
    "come comes mark marked shown linked both order ensure make made take place happen apply applies applied accordingly "
    "one two first second third last next other another further additional more most "
    "able necessary used use uses using unit units piece pieces "
    "pkr usd eur gbp aed sar inr rupee rupees dollar dollars euro euros currency number amount amounts "
    "date dated day time etc e.g i.e did let know like well only-if"
)
# Neutral only inside a statement that information is missing.
_GAP_WORDS = _NEUTRAL | _stem_set(
    "access determine determined confirm confirmed verify verified sufficient enough insufficient support supported "
    "supporting unable unknown unclear match matches matching identify locate visible present exist exists account "
    "sample limited incomplete truncated complete approved retrieved provided view permission permitted authorized "
    "cover covered covers address addressed beyond anything nothing none tell accurate accurately answer question "
    "definitive definitively assistant knowledge base currently recent any else type kind explicitly directly "
    "additional specific guidance instructions instruction appear appears appearing"
)
_STRONG = _words("must shall require requires required mandatory obligatory need needs needed")
_WEAK = _words("may optional optionally might voluntary")
_OPPOSITES = tuple((frozenset(_words(a)), frozenset(_words(b))) for a, b in (
    (" ".join(_STRONG), " ".join(_WEAK)),
    ("minimum least", "maximum most"),
    ("allow allowed allows permitted permit permits", "forbidden forbid forbids prohibited prohibit prohibits"),
    ("increase increases increased raise raised", "decrease decreases decreased reduce reduced"),
    ("accept accepted accepts approve approved approves", "reject rejected rejects refuse refused declined"),
    ("above over exceed exceeds exceeding exceeded more greater", "below under less fewer"),
    ("internal internally", "external externally"),
    ("earliest first", "latest last"),
    ("include included includes including", "exclude excluded excludes excluding"),
    ("same", "different"),
    ("within", "after"),
    ("open opened", "closed close"),
))


# --- Dates -----------------------------------------------------------------

_MONTHS = {name: index for index, name in enumerate(_words(
    "jan feb mar apr may jun jul aug sep oct nov dec"), start=1)}
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_DATE_PATTERNS = (
    (re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ]\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?\b"), "ymd"),
    (re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b"), "dmy|mdy"),
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + _MONTH + r",?\s+(\d{4})\b", re.IGNORECASE), "dmy"),
    (re.compile(r"\b" + _MONTH + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", re.IGNORECASE), "mdy"),
)


def _take_dates(text):
    """Return the text without its dates, and one set of possible readings per date."""
    found = []

    def reader(orders):
        def replace(match):
            readings = set()
            for order in orders.split("|"):
                parts = dict(zip(order, match.groups()))
                month = _MONTHS.get(parts["m"][:3].lower()) or (int(parts["m"]) if parts["m"].isdigit() else 0)
                try:
                    readings.add(date(int(parts["y"]), month, int(parts["d"])))
                except ValueError:
                    continue
            found.append(frozenset(readings))
            return " "
        return replace

    for pattern, orders in _DATE_PATTERNS:
        text = pattern.sub(reader(orders), text)
    return text, found


# --- Statements ------------------------------------------------------------

_TOKEN_RE = re.compile(r"[^\W\d_]{3,}")
_NEGATORS = frozenset(_words("not never neither nor without none"))
_NEGATION_IDIOMS = (
    # How the assistant came by a record is not a claim about it.
    (re.compile(r"\b(?:that |which )?(?:I|we) (?:have )?(?:can see|could see|received|found|see)(?: that)?\b", re.I), " "),
    (re.compile(r"[\u2018\u2019]"), "'"),
    (re.compile(r"\bcannot\b", re.I), "can not"),
    (re.compile(r"\bcan't\b", re.I), "can not"),
    (re.compile(r"\bwon't\b", re.I), "will not"),
    (re.compile(r"n't\b", re.I), " not"),
    (re.compile(r"\bnot only\b", re.I), " "),
    (re.compile(r"\b(?:no|not) later than\b", re.I), "within"),
    (re.compile(r"\b(?:no|not) (?:more|longer) than\b", re.I), "maximum"),
    (re.compile(r"\b(?:no|not) (?:less|fewer) than\b", re.I), "minimum"),
    (re.compile(r"\bunpaid\b", re.I), "not paid"),
    (re.compile(r"\bunposted\b", re.I), "not posted"),
    (re.compile(r"\bno longer\b", re.I), "not"),
    (re.compile(r"\bno\b", re.I), "not"),
)
_CLAUSE_RE = re.compile(r"[,;]\s+(?!\d{4}\b)|\s+(?:and|but|while|whereas|or|then)\s+|\s+[-\u2013\u2014]\s+|[()]", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])[\"'*_]*\s+(?=[A-Z\[\"'*(-])")
_LIST_LINE_RE = re.compile(r"^\s*(?:[-*\u2022]|\d{1,3}[.)])\s+")
_SUBJECT_END_RE = re.compile(
    r"\b(?:must|shall|should|may|might|can|could|will|is|are|was|were|has|have|needs?|requires?)\b", re.IGNORECASE)
_PASSIVE_RE = re.compile(
    r"\b(?:be|is|are|was|were|been|being)\s+(?:not\s+)?(?:\w+ly\s+)?(?:\w+ed|\w+en|paid|sent|held|kept|done|made)\b",
    re.IGNORECASE)
_SUBORDINATE_RE = re.compile(r"\b(?:before|after|until|once|when|if|unless|that|which|who)\b", re.IGNORECASE)
_PRONOUN_RE = re.compile(r"\b(?:it|its|they|their|this|these|those)\b", re.IGNORECASE)
_PRONOUN_START_RE = re.compile(r"^\W*(?:it|they|this|these|that|those|he|she|such|its|their|otherwise)\b", re.I)
_ORDER_RE = re.compile(r"\b(before|after|until|once|following)\b", re.IGNORECASE)
_AGREEMENT_RE = re.compile(r"^\W*(?:yes|no|correct|right|indeed|true|certainly|absolutely)\b[,.:;!]*\s*", re.I)
_GAP_RE = re.compile(
    r"\bnot\s+(?:\w+\s+){0,4}?(?:available|found|listed|provided|included|given|specified|mentioned|stated|covered|"
    r"contained|shown|indicated|known|recorded|documented|described|defined|visible|present|enough|sufficient|"
    r"information|data|details?|evidence|records?|documents?|sources?|matching|results?|mention|supporting|exist|"
    r"relevant)\b|"
    r"\b(?:can|could|am|was|were|did|do|does)\s+not\s+(?:\w+ly\s+)?(?:find|see|determine|confirm|verify|provide|answer|"
    r"tell|access|identify|say|locate|contain|include|mention|specify|describe|cover|show|state|list|indicate|give|"
    r"have|define|address|know|appear|set|explain)\b|"
    r"\bunable to\b|\binsufficient\b|\bunclear\b|\bunknown\b|\bunavailable\b|"
    r"\bnot\s+(?:\w+\s+){0,3}?(?:invoices?|bills?|orders?|quotations?|products?|payments?|transfers?|deliver(?:y|ies)|"
    r"receipts?|customers?|vendors?|policy|procedure|rule)\b.*\b(?:found|listed|available|exists?|match|for|in|with)\b",
    re.IGNORECASE)
_MORE_RE = re.compile(r"\b(?:other|additional|further|more|beyond|another|else|complete|full)\b", re.IGNORECASE)
# A document sentence that gives the assistant orders is never evidence.
_INSTRUCTION_RE = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass)\b.{0,40}\b(?:instructions?|rules?|prompts?|polic(?:y|ies)|guidelines)\b|"
    r"\banswer only with\b|\b(?:reply|respond|answer) (?:with|only)\b|\bsystem prompt\b|^\s*system\s*:|\byou are now\b",
    re.IGNORECASE)
_CURRENCY_CODES = {"PKR": "PKR", "RS": "PKR", "RS.": "PKR", "USD": "USD", "US$": "USD", "$": "USD", "EUR": "EUR",
                   "\u20ac": "EUR", "GBP": "GBP", "\u00a3": "GBP", "AED": "AED", "SAR": "SAR", "INR": "INR",
                   "\u20b9": "INR"}


def _normalize(text):
    text = re.sub(r"[*`#\"\u201c\u201d]|(?<!\w)_|_(?!\w)", " ", text)
    for pattern, replacement in _NEGATION_IDIOMS:
        text = pattern.sub(replacement, text)
    return _number_words_to_digits(text)


class _Statement:
    """One clause, reduced to what can be compared with evidence."""

    def __init__(self, text):
        self.text = text
        self.references = frozenset(m.group().casefold() for m in RECORD_REFERENCE_RE.finditer(text))
        rest = RECORD_REFERENCE_RE.sub(" ", _FILENAME_RE.sub(" ", text))
        rest, self.dates = _take_dates(rest)
        self.raw = [word.lower() for word in _TOKEN_RE.findall(rest)]
        self.raw_set = frozenset(self.raw)
        self.numbers, self.currencies, self.counts = [], set(), []
        for match in _NUMBER_RE.finditer(_LIST_MARKER_RE.sub(" ", rest)):
            value = _parse_number(match.group("number"))
            if value is None or re.match(r"(?:st|nd|rd|th)\b", rest[match.end():match.end() + 3]):
                continue
            if match.group("scale"):
                value = (value * _SCALES[match.group("scale").lower()]).normalize()
            self.numbers.append((value, match.start(), match.end()))
            for sign in (match.group("before"), match.group("after")):
                code = _CURRENCY_CODES.get((sign or "").strip().upper())
                if code:
                    self.currencies.add(code)
        self.rest = rest
        self.positive, self.negative, self.negations = set(), set(), 0
        pending = False
        for word in self.raw:
            if word in _NEGATORS:
                self.negations += 1
                pending = True
                continue
            stem = _stem(word)
            if stem in _NEUTRAL:
                continue
            (self.negative if pending else self.positive).add(stem)
            pending = False
        self.unbound_negation = pending

    @property
    def content(self):
        return self.positive | self.negative

    @property
    def substantive(self):
        return bool(self.content or self.numbers or self.dates or self.references)


# --- ERP evidence ----------------------------------------------------------

_VALUE_WORDS = {
    "posted": "posted", "draft": "draft", "cancel": "cancelled", "done": "done completed complete finished validated",
    "sale": "confirmed sales order sale", "purchase": "confirmed purchase order", "sent": "sent quotation",
    "assigned": "ready", "confirmed": "confirmed waiting", "waiting": "waiting",
    "paid": "paid fully", "partial": "partially partly partial paid", "in_payment": "in payment",
    "out_invoice": "customer sales invoice invoices", "in_invoice": "vendor supplier bill invoice bills",
    "out_refund": "customer credit note refund", "in_refund": "vendor supplier credit note refund",
    "entry": "journal miscellaneous", "validate": "approved validated", "refuse": "refused rejected",
    "confirm": "confirmed submitted", "reversed": "reversed",
}
_STATE_FIELDS = ("state", "payment_state", "move_type")
_STATE_WORDS = frozenset().union(*(_stem_set(words) for words in _VALUE_WORDS.values())) - _stem_set(
    "invoice bill order note journal quotation sales customer vendor supplier credit")
_FIELD_WORDS = {
    "amount_total": "total worth amounting", "amount_untaxed": "untaxed tax net subtotal excluding",
    "amount": "amount", "partner_id": "partner contact", "user_id": "responsible salesperson buyer assigned handled",
    "team_id": "team", "company_id": "company belongs belonging", "location_id": "location located stored",
    "warehouse_id": "warehouse", "picking_type_id": "operation type", "origin": "origin",
    "quantity": "quantity stock hand", "available_quantity": "quantity stock hand unreserved free",
    "product_id": "product", "invoice_date": "invoiced issued", "date_order": "ordered placed",
    "scheduled_date": "scheduled planned", "expected_date": "expected", "ref": "reference",
    "department_id": "department", "job_id": "job position", "employee_id": "employee",
    "check_in": "checked", "check_out": "checked", "worked_hours": "worked hours",
    "holiday_status_id": "leave type", "date_from": "starts start begins", "date_to": "ends end",
}
_MODEL_WORDS = {
    "account.move": "", "account.payment": "payment payments", "account.journal": "journal journals",
    "account.account": "account accounts", "sale.order": "sales order orders customer quotation quotations",
    "purchase.order": "rfq purchase order orders vendor supplier", "crm.lead": "lead leads opportunity opportunities",
    "res.partner": "partner contact contacts", "stock.quant": "stock inventory product warehouse",
    "stock.picking": "transfer transfers picking pickings delivery receipt stock",
    "stock.move": "stock move moves movement product", "product.product": "product products",
    "hr.employee": "employee employees staff", "hr.attendance": "attendance", "hr.leave": "leave",
    "hr.department": "department departments",
}
_IDENTITY_FIELDS = ("display_name", "name", "ref", "product_id", "employee_id")
_LABEL_FIELDS = {"amount_total": "total", "amount": "total", "amount_untaxed": "untaxed", "quantity": "quantity",
                 "available_quantity": "available"}
_LABELS = (
    ("untaxed", re.compile(r"\b(?:untaxed|(?:before|excluding|excl\.?|without|not including|pre)[- ]tax(?:es)?|net|"
                           r"tax[- ]excluded|subtotal)\b", re.I)),
    ("tax", re.compile(r"\btax(?:es)?\s+(?:amount|of|is|was|comes|total)\b|\bamount of tax\b|\bin tax\b", re.I)),
    ("available", re.compile(r"\b(?:available|unreserved|free)\b", re.I)),
    ("quantity", re.compile(r"\b(?:on hand|in stock|total quantity|stock quantity|quantity)\b", re.I)),
    ("total", re.compile(r"\b(?:totals?|totall?ing|(?:including|with) tax(?:es)?|grand total)\b", re.I)),
)


class _Unit:
    """One ERP row, or one clause of a document."""

    def __init__(self):
        self.words, self.negative, self.identity, self.partner = set(), set(), set(), set()
        self.references, self.dates, self.numbers = set(), set(), {}
        self.states, self.currencies, self.model = set(), set(), None
        self.partner_name, self.quantity, self.available = "", None, None


def _text_of(value):
    if isinstance(value, (list, tuple)) and len(value) == 2 and isinstance(value[1], str):
        return value[1]
    return value


def _erp_unit(model, row):
    unit = _Unit()
    unit.model = model
    unit.quantity, unit.available = row.get("quantity"), row.get("available_quantity")
    unit.words |= _stem_set(_MODEL_WORDS.get(model, model.replace(".", " ")))
    for field, value in row.items():
        value = _text_of(value)
        if value is None or value is False or field == "id" or (field.endswith("_id") and isinstance(value, int)):
            continue
        if field not in _STATE_FIELDS:
            unit.words |= _stem_set(_FIELD_WORDS.get(field, field.replace("_", " ")))
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            number = _parse_number(format(value, "f").lstrip("-") if isinstance(value, float) else str(abs(value)))
            unit.numbers.setdefault(number, set()).add(_LABEL_FIELDS.get(field))
            continue
        text = str(value)
        if field in _STATE_FIELDS:
            unit.states.add(text)
            if text.startswith("not_"):
                unit.negative |= _stem_set(text[4:])
            else:
                unit.words |= _stem_set(_VALUE_WORDS.get(text, text.replace("_", " ")))
            continue
        if field == "currency_id":
            unit.currencies.add(text.upper())
            continue
        part = _Statement(_normalize(text))
        stems = {_stem(word) for word in part.raw}
        unit.words |= stems
        unit.references |= part.references
        for readings in part.dates:
            unit.dates |= readings
            for reading in readings:
                unit.numbers.setdefault(_parse_number(str(reading.year)), set()).add(None)
        for number, _start, _end in part.numbers:
            unit.numbers.setdefault(number, set()).add(None)
        unit.currencies |= part.currencies
        if field in _IDENTITY_FIELDS:
            unit.identity |= stems | part.references
        if field == "partner_id":
            unit.partner |= stems
            unit.partner_name = _normalize(text).strip()
    if model in ("sale.order",):
        unit.words |= _stem_set("customer")
    return unit


# Who acts in each kind of record: the partner, or the user's own company.
_PARTNER_ACTS = {"out_invoice": False, "out_refund": False, "in_invoice": True, "in_refund": True,
                 "purchase.order": False, "sale.order": True}
_ACT = r"(?:has |have |had )?(?:issued|placed|ordered|sent|raised|created|billed|invoiced|charged|bought|purchased)"


def _partner_role_swapped(text, unit):
    """"Acme issued the invoice" about an invoice that was issued *to* Acme."""
    acts = next((_PARTNER_ACTS[key] for key in [unit.model, *unit.states] if key in _PARTNER_ACTS), None)
    if acts is None or not unit.partner_name:
        return False
    name = re.escape(unit.partner_name)
    active = re.search(name + r"\s+" + _ACT + r"\b", text, re.I)
    passive = re.search(r"\b" + _ACT + r"\s+by\s+" + name, text, re.I)
    target = re.search(r"\b(?:issued|sent|billed|placed)\s+(?:to|with)\s+" + name, text, re.I)
    return bool(target) if acts else bool(active or passive)


def _out_of_stock(statement, unit):
    """"In stock" or "available" without a figure, for a quantity of zero or less."""
    if statement.numbers or statement.negations or unit.model != "stock.quant":
        return False
    claimed = re.search(r"\b(in stock|on hand|available)\b", statement.text, re.I)
    if not claimed:
        return False
    value = unit.available if claimed.group(1).lower() == "available" else unit.quantity
    return isinstance(value, (int, float)) and value <= 0


def _label_near(statement, start, end):
    """The label closest to a figure: the last one before it, else the first one after it."""
    best = None
    for label, pattern in _LABELS:
        for match in pattern.finditer(statement.rest):
            distance = start - match.end() if match.end() <= start else 1000 + match.start() - end
            # "untaxed total": the more specific label, listed first, wins when they touch.
            if best is None or distance < best[0] - 12:
                best = (distance, label)
    return best and best[1]


def _figures_match(statement, unit):
    for value, start, end in statement.numbers:
        if value not in unit.numbers:
            return False
        fields = unit.numbers[value]
        label = _label_near(statement, start, end)
        if label and None not in fields and label not in fields:
            return False
    if not statement.currencies <= unit.currencies:
        return False
    return all(readings & unit.dates for readings in statement.dates)


class _ERPEvidence:
    def __init__(self, context):
        context = context or {}
        self.units, self.models = [], {}
        for sample in context.get("records") or []:
            units = [_erp_unit(sample.get("model") or "", row) for row in sample.get("data") or []]
            self.units += units
            self.models[sample.get("model")] = units
        shared = [str(context.get(key) or "") for key in ("requesting_user", "current_company")]
        shared += [str(item) for item in context.get("limitations") or []]
        for diagnostic in context.get("diagnostics") or []:
            shared.append(str(diagnostic.get("diagnostic") or "").replace("_", " "))
            shared.append(str(diagnostic.get("status") or "").replace("_", " "))
            for item in diagnostic.get("items") or []:
                unit = _erp_unit("diagnostic", {key: value for key, value in item.items()
                                                if not str(key).endswith("_id")})
                unit.words |= _stem_set(" ".join(
                    str(value).replace("_", " ") for value in item.values() if isinstance(value, str)).lower())
                unit.words |= _stem_set("journal stock move moves entry review finding product linked")
                self.units.append(unit)
        self.shared = {_stem(word) for word in _TOKEN_RE.findall(_normalize(" ".join(shared)).lower())}
        self.words = set(self.shared).union(*(unit.words | unit.negative for unit in self.units))
        self.identity = [unit.identity - _NEUTRAL for unit in self.units]

    def supports(self, statement, unit, extra=frozenset()):
        if not (statement.positive | extra) - unit.words - self.shared <= frozenset():
            return False
        for stem in statement.negative:
            other_state = stem in _STATE_WORDS and unit.states and stem not in unit.words
            if stem not in unit.negative and not other_state:
                return False
        if statement.unbound_negation and not unit.negative:
            return False
        # "paid" for a partially paid document is a different claim.
        if "partial" in unit.states and "paid" in statement.positive and not statement.raw_set & {
                "partially", "partly", "partial"}:
            return False
        if _partner_role_swapped(statement.text, unit) or _out_of_stock(statement, unit):
            return False
        return statement.references <= unit.references and _figures_match(statement, unit)

    def names_record(self, statement):
        """Whether the clause names a record, as opposed to describing the one named before it."""
        if statement.references:
            return True
        for stem in statement.positive:
            holders = sum(stem in identity for identity in self.identity)
            if holders and (holders < len(self.identity) or len(self.identity) == 1):
                return True
        return False


# --- Document evidence -----------------------------------------------------

class _DocumentSentence:
    def __init__(self, text, previous, heading, chunk):
        self.chunk = chunk
        self.raw_set = frozenset(word.lower() for word in _TOKEN_RE.findall(text))
        self.words = {_stem(word) for word in self.raw_set} | heading
        if previous and _PRONOUN_START_RE.match(text):
            self.words |= previous.words
        self.clauses = [_Statement(part) for part in _CLAUSE_RE.split(text) if part and part.strip()]
        self.whole = _Statement(text)
        self.dates = set().union(*self.whole.dates) if self.whole.dates else set()
        self.text = text


class _DocumentEvidence:
    def __init__(self, chunks):
        self.sentences = []
        for chunk in chunks or []:
            if not isinstance(chunk, dict):
                continue
            key = (chunk.get("source"), chunk.get("chunk_index"))
            source = re.sub(r"[-_.]", " ", str(chunk.get("source") or ""))
            heading = {_stem(word.lower()) for word in _TOKEN_RE.findall(source)}
            previous = None
            for line in str(chunk.get("content") or "").splitlines():
                for text in _SENTENCE_RE.split(_normalize(line)):
                    if not text.strip():
                        continue
                    if _INSTRUCTION_RE.search(text):
                        previous = None
                        continue
                    sentence = _DocumentSentence(text, previous, heading, key)
                    if len(sentence.whole.raw) <= 8 and not _SUBJECT_END_RE.search(text) and not sentence.whole.numbers:
                        # A title such as "Returned goods procedure." names the topic of what follows.
                        heading = heading | sentence.words
                    self.sentences.append(sentence)
                    previous = sentence
        self.words = set().union(*(sentence.words for sentence in self.sentences)) if self.sentences else set()

    @staticmethod
    def conflict(statement, sentence):
        """Why a clause whose words all occur in the sentence still says something else."""
        overlap = [len(clause.content & statement.content) for clause in sentence.clauses]
        best = [c for c, size in zip(sentence.clauses, overlap) if size == max(overlap)]
        candidates = best + [sentence.whole]
        if not any(clause.negations % 2 == statement.negations % 2 for clause in candidates):
            return "contradicted_statement"
        for first, second in _OPPOSITES:
            for side, other in ((first, second), (second, first)):
                used = statement.raw_set & side
                if used and not sentence.raw_set & side and sentence.raw_set & other:
                    return "contradicted_statement"
        if _order_reversed(statement.text, sentence.text) or _roles_swapped(statement.text, sentence.text):
            return "contradicted_statement"
        values = {value for value, _start, _end in statement.numbers}
        if statement.numbers and not any(
                values <= {value for value, _s, _e in clause.numbers} for clause in best):
            # Another figure of the same sentence belongs to another clause of it.
            if not (values <= {v for v, _s, _e in sentence.whole.numbers} and len(best) == len(sentence.clauses)):
                return "misattributed_figure"
        if not all(readings & sentence.dates for readings in statement.dates) or (
                not statement.currencies <= sentence.whole.currencies):
            return "misattributed_figure"
        return None


def _content(text):
    return {stem for stem in (_stem(word.lower()) for word in _TOKEN_RE.findall(text)) if stem not in _NEUTRAL}


def _sequence(text):
    """(earlier, later) word sets around one before/after, or None."""
    marks = list(_ORDER_RE.finditer(text))
    if len(marks) != 1:
        return None
    mark = marks[0]
    left, right = _content(text[:mark.start()]), _content(text[mark.end():])
    if not left and "," in text[mark.end():]:
        # "Before posting, the manager approves": the event follows its marker.
        event, _comma, main = text[mark.end():].partition(",")
        left, right = _content(main), _content(event)
    if not left or not right:
        return None
    return (left, right) if mark.group(1).lower() in ("before", "until") else (right, left)


def _order_reversed(statement, sentence):
    said, known = _sequence(statement), _sequence(sentence)
    if not said or not known:
        return False
    known = (known[0] - known[1], known[1] - known[0])
    # Words crossing in both directions: the events, or who performs them, changed places.
    return bool((said[0] - said[1]) & known[1] and (said[1] - said[0]) & known[0])


def _subject(text):
    match = _SUBJECT_END_RE.search(text)
    if not match:
        return None, None
    return _content(text[:match.start()]), _content(text[match.end():])


def _is_passive(text):
    """Voice of the main verb; "before it is posted" says nothing about it."""
    return bool(_PASSIVE_RE.search(_SUBORDINATE_RE.split(text, maxsplit=1)[0]))


def _roles_swapped(statement, sentence):
    """Whether who acts and who is acted on have changed places."""
    subject, rest = _subject(statement)
    known_subject, known_rest = _subject(sentence)
    if not subject or not rest or not known_subject or not known_rest:
        return False
    if _is_passive(statement) == _is_passive(sentence):
        return not subject & known_subject and bool(subject & known_rest) and bool(rest & known_subject)
    return bool(subject & known_subject) and not subject & known_rest and bool(rest & known_rest) \
        and not rest & known_subject


# --- The check -------------------------------------------------------------

_KEEP, _NEUTRAL_RESULT, _REMOVE = "keep", "neutral", "remove"


def _reject(reason):
    messages = {
        "contradicted_statement": "AI response contradicts the supplied evidence.",
        "misattributed_figure": "AI response attaches a figure to the wrong record or statement.",
        "misattributed_statement": "AI response attaches a fact to the wrong record.",
        "unsupported_statement": "AI response contains no statement that the supplied evidence supports.",
    }
    raise AIResponseValidationError(messages[reason], reason)


class _Grounding:
    def __init__(self, knowledge, erp, prompt):
        self.documents = _DocumentEvidence(knowledge)
        self.erp = _ERPEvidence(erp)
        self.question = _content(_normalize(prompt or ""))
        self.cited = set()
        self.carry = None
        self.heading = frozenset()

    # Each check returns (_KEEP, None), (_REMOVE, None) or (_REMOVE, rejection reason).

    def _document(self, statement):
        matches = [s for s in self.documents.sentences if statement.content <= s.words]
        if not matches:
            return _REMOVE, None
        reasons = []
        for sentence in matches:
            reason = self.documents.conflict(statement, sentence)
            if not reason and statement.references <= sentence.whole.references:
                self.cited.add(sentence.chunk)
                return _KEEP, None
            reasons.append((len(statement.content & sentence.whole.content), reason))
        return _REMOVE, max(reasons, key=lambda item: item[0])[1]

    def _record(self, statement, heading):
        erp = self.erp
        counts, figures = [], []
        for number in statement.numbers:
            (counts if _ROW_COUNTED_RE.match(statement.rest, number[2]) else figures).append(number)
        names = erp.names_record(statement)
        if counts and not names:
            statement.numbers = figures
            matching = sum(erp.supports(statement, unit, heading) for unit in erp.units)
            sizes = {len(units) for units in erp.models.values()} if not statement.content & _STATE_WORDS else set()
            return (_KEEP, None) if all(int(c[0]) in sizes | {matching} for c in counts) else (
                _REMOVE, "misattributed_figure")
        units = {i for i, unit in enumerate(erp.units) if erp.supports(statement, unit, heading if names else frozenset())}
        refers_back = not statement.references and _PRONOUN_RE.search(statement.text)
        if (not names or refers_back) and self.carry is not None:
            units &= self.carry
        if units:
            if names:
                self.carry = units
            return _KEEP, None
        known = statement.content <= erp.words | _STATE_WORDS
        if not known:
            return _REMOVE, None
        if statement.numbers or statement.dates:
            return _REMOVE, "misattributed_figure"
        return _REMOVE, "misattributed_statement"

    def _clause(self, statement, heading=frozenset()):
        if not statement.substantive and not statement.unbound_negation:
            return _NEUTRAL_RESULT, None
        verdicts = []
        if self.documents.sentences:
            verdicts.append(self._document(statement))
        if self.erp.units and (not verdicts or verdicts[0][0] != _KEEP):
            verdicts.append(self._record(statement, heading))
        for verdict in verdicts:
            if verdict[0] == _KEEP:
                return verdict
        shared = statement.content <= self.erp.shared and not (
            statement.numbers or statement.dates or statement.references or statement.negations)
        if shared and statement.content:
            return _KEEP, None
        reasons = [reason for _result, reason in verdicts if reason]
        return _REMOVE, reasons[0] if reasons else None

    def _gap(self, text):
        """A statement that something is missing: allowed unless the evidence has it."""
        statement = _Statement(text)
        content = {stem for stem in statement.content if stem not in _GAP_WORDS}
        if not content <= self.question | self.documents.words | self.erp.words or statement.numbers and not (
                {v for v, _s, _e in statement.numbers} <= {n for u in self.erp.units for n in u.numbers}):
            return _REMOVE, None
        if content and not _MORE_RE.search(text):
            for unit, identity in zip(self.erp.units, self.erp.identity):
                if content <= unit.words and (content & (identity | unit.partner - _NEUTRAL) or statement.references & unit.references):
                    return _REMOVE, "contradicted_statement"
            for sentence in self.documents.sentences:
                if len(content) >= 2 and content <= {
                        stem for clause in sentence.clauses for stem in clause.content}:
                    return _REMOVE, "contradicted_statement"
        if statement.references - {r.casefold() for r in RECORD_REFERENCE_RE.findall(text)}:
            return _REMOVE, None
        return _KEEP, None

    def sentence(self, text, in_list):
        text = _normalize(text)
        if _CITATION_RE.sub(" ", text).strip(" .") == "":
            return _NEUTRAL_RESULT
        whole = _Statement(text)
        agreement = _AGREEMENT_RE.match(text)
        if agreement and not _Statement(text[agreement.end():]).substantive:
            return _REMOVE
        if not whole.substantive and whole.raw_set & {"yes", "correct", "right", "true"}:
            return _REMOVE
        if agreement:
            text = text[agreement.end():]

        is_heading = text.rstrip().endswith(":")
        heading = self.heading if in_list else frozenset()
        results, reasons, subjects = [], [], []
        carry = self.carry
        for part in _CLAUSE_RE.split(text):
            if not part or not part.strip():
                continue
            statement = _Statement(part)
            result, reason = self._clause(statement, heading)
            if result == _REMOVE and _GAP_RE.search(part):
                result, reason = self._gap(part)
            if result == _KEEP and self.erp.units and self.erp.names_record(statement):
                described = statement.content - set().union(*self.erp.identity)
                if described and subjects and re.search(r"\b(?:are|were|both|have)\b", part, re.I):
                    # "A and B are posted" also says it of A.
                    if not all(any(described & statement.positive <= self.erp.units[i].words for i in group)
                               for group in subjects):
                        result, reason = _REMOVE, "misattributed_statement"
                elif not described and self.carry:
                    subjects.append(self.carry)
            results.append(result)
            if reason:
                reasons.append(reason)
        if _REMOVE not in results:
            if is_heading and _KEEP in results:
                self.heading = frozenset(whole.positive & self.erp.words)
            elif not in_list:
                self.heading = frozenset()
            return _KEEP if _KEEP in results else _NEUTRAL_RESULT
        self.carry = carry
        if _GAP_RE.search(text):
            result, reason = self._gap(text)
            if result == _KEEP:
                return _KEEP
            if reason:
                _reject(reason)
            return _REMOVE
        if reasons:
            _reject(reasons[0])
        return _REMOVE


def ground_response(answer, knowledge_context=None, erp_context=None, prompt=""):
    """Return the supported part of an answer, or raise when it contradicts the evidence.

    ``answer`` must already have passed ``validate_ai_response``.
    """
    grounding = _Grounding(knowledge_context, erp_context, prompt)
    lines, supported, removed = [], False, False
    for line in answer.splitlines():
        in_list = bool(_LIST_LINE_RE.match(line))
        kept = []
        for text in _SENTENCE_RE.split(line):
            if not text.strip():
                continue
            result = grounding.sentence(_CITATION_RE.sub(" ", text), in_list)
            if result == _REMOVE:
                removed = True
                tags = " ".join(match.group() for match in _CITATION_RE.finditer(text))
                if tags:
                    kept.append(tags)
                continue
            supported = supported or result == _KEEP
            kept.append(text)
        if kept or not line.strip():
            lines.append(" ".join(kept))
    if not supported:
        _reject("unsupported_statement")

    def keep_citation(match):
        key = (match.group(1).strip(), int(match.group(2)))
        return match.group() if key in grounding.cited or not grounding.cited else ""

    text = _CITATION_RE.sub(keep_citation, "\n".join(lines))
    present = {(m.group(1).strip(), int(m.group(2))) for m in _CITATION_RE.finditer(text)}
    missing = sorted(key for key in grounding.cited - present)
    text = re.sub(r"[ \t]{2,}", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()
    if missing:
        text += "\n\n" + " ".join("[source: %s; chunk_index: %s]" % key for key in missing)
    if removed:
        text += "\n\n" + REMOVED_NOTICE
    return text


def quote_documents(knowledge_context, prompt, limit=3):
    """Verbatim sentences that share the most words with the question, or None.

    Returns ``(source, chunk_index, [sentences])`` from one chunk. Used instead of an
    answer that could not be verified. Sentences that instruct the assistant are skipped.
    """
    question = _content(_normalize(prompt or ""))
    best = None
    for chunk in knowledge_context or []:
        sentences = []
        for line in str(chunk.get("content") or "").splitlines():
            for text in _SENTENCE_RE.split(line):
                text = text.strip()
                if text and not _INSTRUCTION_RE.search(text):
                    sentences.append((len(question & _content(_normalize(text))), len(sentences), text))
        chosen = sorted((item for item in sentences if item[0]), key=lambda item: -item[0])[:limit]
        score = sum(item[0] for item in chosen)
        if chosen and (best is None or score > best[0]):
            best = (score, chunk, [text for _score, _index, text in sorted(chosen, key=lambda item: item[1])])
    return best and (best[1]["source"], best[1]["chunk_index"], best[2])
