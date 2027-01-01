"""Evidence-aware validation for model-generated Odoo 20 assistant responses.

Pattern checks cannot prove that a sentence is true. They reject figures, record
references, and sources that do not occur in the evidence supplied to the model.
An answer that cites a document must also share most of its meaningful words with
that document, and may not add a negation the document does not contain. A real
figure attached to the wrong label, or a sentence that changes a document's
meaning in other ways, can still pass, so users must verify important results.
"""
import re
from decimal import Decimal, InvalidOperation

from .assistant_policy import RECORD_REFERENCE_RE

MAX_RESPONSE_CHARS = 12000
_CITATION_RE = re.compile(
    r"\[source:\s*([^\];]{1,240});\s*chunk_index:\s*(\d{1,8})\s*\]",
    re.IGNORECASE,
)
_LIVE_SOURCE_RE = re.compile(r"\bsource\s*:(?!\s*(?:the\s+)?(?:odoo|erp|live|authorized)\b)", re.IGNORECASE)
_FILENAME_RE = re.compile(r"\b[\w-]+(?:\.[\w-]+)*\.(?:md|txt|pdf|docx?|xlsx?|csv)\b", re.IGNORECASE)
_PROMPT_MARKERS = (
    "authorized erp context (untrusted", "untrusted screen metadata (",
    "retrieved knowledge context (untrusted", "you are an assistant operating inside odoo erp",
)
_NO_EVIDENCE_RE = re.compile(
    r"\b(?:no (?:supporting|relevant|matching|approved)|not (?:available|found|covered|enough)|"
    r"cannot|can't|could not|couldn't|unable to|insufficient|does not (?:contain|include|say|mention|specify|provide|describe|cover)|"
    r"do not (?:contain|include|have|mention))\b",
    re.IGNORECASE,
)

_CURRENCY = r"(?:PKR|Rs\.?|USD|EUR|GBP|AED|SAR|INR|US\$|[$\u20ac\u00a3\u20b9\u20a8])"
_SCALES = {
    "k": 1000, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "lac": 100000,
    "m": 1000000, "mn": 1000000, "million": 1000000, "crore": 10000000, "crores": 10000000,
    "bn": 1000000000, "billion": 1000000000,
}
_NUMBER_RE = re.compile(
    r"(?<![\w.,])(?P<before>" + _CURRENCY + r"\s*)?[-+]?(?P<number>\d+(?:[.,'\u00a0\u202f]\d+)*)"
    r"(?:\s?(?P<scale>" + "|".join(sorted(_SCALES, key=len, reverse=True)) + r")\b)?"
    r"(?P<after>\s*(?:%|percent\b|" + _CURRENCY + r"(?!\w)))?",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b\d{4}-\d{1,2}-\d{1,2}(?:[T ]\d{1,2}:\d{2}(?::\d{2})?)?\b|\b\d{1,2}[/.]\d{1,2}[/.]\d{4}\b|"
    r"\b\d{1,2}:\d{2}(?::\d{2})?\b"
)
_LIST_MARKER_RE = re.compile(r"(?m)^\s*(?:\d{1,3}[.)]|#{1,6})\s+")
_COUNTED_RE = re.compile(
    r"\s*(?:\w+\s+){0,2}?(?:records?|invoices?|bills?|payments?|orders?|quotations?|customers?|"
    r"vendors?|suppliers?|partners?|products?|items?|units?|pieces?|pcs|moves?|transfers?|deliver(?:y|ies)|"
    r"receipts?|employees?|staff|leads?|opportunit(?:y|ies)|entries|jobs?|days?|hours?)\b",
    re.IGNORECASE,
)
_LABELLED_RE = re.compile(
    r"\b(?:total|sum|balance|amount|quantity|qty|count|value|price|worth|revenue|due|owed?)\b[^.\n\d]{0,30}$",
    re.IGNORECASE,
)


def _words(text):
    return text.split()


_NUMBER_WORDS = {word: value for value, word in enumerate(_words(
    "two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty"), start=2)}
_TENS = {word: value * 10 for value, word in enumerate(_words(
    "twenty thirty forty fifty sixty seventy eighty ninety"), start=2)}
_NUMBER_WORDS.update(_TENS)
_NUMBER_WORD_RE = re.compile(
    r"\b(?:(%s)[- ](one|two|three|four|five|six|seven|eight|nine)|(%s))\b" % (
        "|".join(_TENS), "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True))), re.IGNORECASE)
_ONES = dict(_NUMBER_WORDS, one=1)


def _number_words_to_digits(text):
    def replace(match):
        if match.group(1):
            return str(_TENS[match.group(1).lower()] + _ONES[match.group(2).lower()])
        return str(_NUMBER_WORDS[match.group(3).lower()])
    return _NUMBER_WORD_RE.sub(replace, text)


_NEGATION_RE = re.compile(r"\b(?:no|not|never|none|without|cannot|\w+n['’]t)\b", re.I)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD_RE = re.compile(r"[^\W\d_]{4,}")
_COMMON_WORDS = frozenset(
    "about above according accordance administrator after also answer approved available based been before being below "
    "between both cite cited company contact context could details does document documents each every following from further have "
    "however information into more must need needed needs only other over policies policy please procedure "
    "provided question same should some source sources states such than that their them then there these "
    "they this those under upon using what when where which while will with within would your".split()
)
# Share of an answer's meaningful words that must occur in the document it cites.
MIN_GROUNDING = 0.6
# How many rows were read. Evidence for "I found 3 invoices", never for a quantity.
_ROW_COUNT_KEYS = frozenset(("records_returned", "sampled_moves", "sampled_jobs"))
_ROW_COUNTED_RE = re.compile(
    r"\s*(?:\w+\s+){0,2}?(?:records?|invoices?|bills?|payments?|orders?|quotations?|customers?|vendors?|"
    r"suppliers?|partners?|products?|moves?|transfers?|deliver(?:y|ies)|receipts?|employees?|staff|leads?|"
    r"opportunit(?:y|ies)|entries|jobs?)\b",
    re.IGNORECASE,
)
MIN_GROUNDING_WORDS = 3


class AIResponseValidationError(ValueError):
    """The response is malformed, unbounded, or not supported by the supplied evidence."""

    def __init__(self, message, reason_code="invalid_model_output"):
        super().__init__(message)
        self.reason_code = reason_code


def _stems(text):
    """Meaningful words, shortened so that approve/approval/approved match."""
    return {word[:5] for word in _WORD_RE.findall((text or "").lower()) if word not in _COMMON_WORDS}


def _grounding(prose, chunks, minimum_words=0):
    words = _stems(prose)
    if len(words) < minimum_words:
        return 0.0
    if not words:
        return 1.0
    evidence = _stems(" ".join(str(chunk.get("content") or "") for chunk in chunks))
    return len(words & evidence) / len(words)


def _parse_number(text):
    text = re.sub(r"['\u00a0\u202f]", "", text)
    if "," in text and "." in text:
        decimal = max(text.rfind(","), text.rfind("."))
        text = re.sub(r"[.,]", "", text[:decimal]) + "." + text[decimal + 1:]
    elif "," in text:
        head, _, tail = text.rpartition(",")
        text = head.replace(",", "") + ("" if len(tail) == 3 else ".") + tail
    elif text.count(".") > 1:
        text = text.replace(".", "")
    try:
        return abs(Decimal(text)).normalize()
    except InvalidOperation:
        return None


def _is_many2one(value):
    return (
        isinstance(value, (list, tuple)) and len(value) == 2
        and isinstance(value[0], int) and isinstance(value[1], str)
    )


def _collect_row_counts(value, counts):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in _ROW_COUNT_KEYS and isinstance(item, int):
                counts.add(Decimal(item).normalize())
            else:
                _collect_row_counts(item, counts)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_row_counts(item, counts)


def _collect_evidence(value, numbers, texts):
    """Collect figures and text; database identifiers are never evidence for a figure."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in _ROW_COUNT_KEYS:
                continue
            if key != "id" and not str(key).endswith("_id") or _is_many2one(item):
                _collect_evidence(item, numbers, texts)
    elif _is_many2one(value):
        _collect_evidence(value[1], numbers, texts)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_evidence(item, numbers, texts)
    elif isinstance(value, bool) or value is None:
        return
    elif isinstance(value, (int, float)):
        parsed = _parse_number(format(Decimal(str(value)), "f").lstrip("-"))
        if parsed is not None:
            numbers.add(parsed)
    else:
        text = str(value)
        texts.append(text)
        # Digits inside a date, record reference or file name do not support a figure.
        for pattern in (_DATE_RE, _FILENAME_RE, RECORD_REFERENCE_RE):
            text = pattern.sub(" ", text)
        # "ten years" in a document supports "10 years" in the answer.
        for match in _NUMBER_RE.finditer(_number_words_to_digits(text)):
            parsed = _parse_number(match.group("number"))
            if parsed is not None:
                numbers.add(parsed)
                if match.group("scale"):
                    numbers.add((parsed * _SCALES[match.group("scale").lower()]).normalize())


def _check_figures(answer, numbers, row_counts=frozenset()):
    text = _LIST_MARKER_RE.sub(" ", _DATE_RE.sub(" ", answer))
    for match in _NUMBER_RE.finditer(text):
        raw = match.group("number")
        value = _parse_number(raw)
        if value is None:
            continue
        scale = match.group("scale")
        if scale:
            value = (value * _SCALES[scale.lower()]).normalize()
        is_plain_year = raw.isdigit() and len(raw) == 4 and 1900 <= int(raw) <= 2100
        is_claim = bool(
            match.group("before") or match.group("after") or scale
            or (not raw.isdigit())
            or (len(raw) >= 4 and not is_plain_year)
            or _COUNTED_RE.match(text, match.end())
            or (not is_plain_year and _LABELLED_RE.search(text[max(0, match.start() - 60):match.start()]))
        )
        is_row_count = value in row_counts and _ROW_COUNTED_RE.match(text, match.end())
        if is_claim and value not in numbers and not is_row_count:
            raise AIResponseValidationError(
                "AI response contains a figure that is not present in the supplied evidence.",
                "unsupported_figure",
            )


def validate_ai_response(answer, knowledge_context=None, erp_context=None, prompt="", require_citation=False):
    """Return the stripped answer, or raise when it is not supported by the evidence.

    ``prompt`` may only justify repeating a reference or file name the user typed; a
    figure typed by the user is not evidence that the figure is correct.
    """
    if not isinstance(answer, str):
        raise AIResponseValidationError("AI response must be text.")
    answer = answer.strip()
    if not answer:
        raise AIResponseValidationError("AI response is empty.")
    if len(answer) > MAX_RESPONSE_CHARS:
        raise AIResponseValidationError("AI response exceeds the configured output limit.")
    lowered = answer.lower()
    if any(marker in lowered for marker in _PROMPT_MARKERS):
        raise AIResponseValidationError("AI response repeats internal instructions.", "internal_prompt_disclosed")

    retrieved = set()
    chunks = [chunk for chunk in knowledge_context or [] if isinstance(chunk, dict)]
    for chunk in chunks:
        source = chunk.get("source")
        chunk_index = chunk.get("chunk_index")
        if isinstance(source, str) and isinstance(chunk_index, int) and not isinstance(chunk_index, bool):
            retrieved.add((source, chunk_index))

    citations = list(_CITATION_RE.finditer(answer))
    source_tags = re.findall(r"\[source:", answer, re.IGNORECASE)
    if len(source_tags) != len(citations):
        raise AIResponseValidationError("AI response contains a malformed source citation.", "invalid_citation")
    prose = _CITATION_RE.sub(" ", answer)
    if _LIVE_SOURCE_RE.search(prose) or re.search(r"\bchunk_index\b", prose, re.IGNORECASE):
        raise AIResponseValidationError(
            "AI response must use the verifiable source citation format.", "invalid_citation")

    for citation in citations:
        if (citation.group(1).strip(), int(citation.group(2))) not in retrieved:
            raise AIResponseValidationError(
                "AI response contains a source citation not present in retrieved context.", "invalid_citation")
    if retrieved and (citations or require_citation) and _NO_EVIDENCE_RE.search(prose):
        # Admitting a gap needs no source, but whatever is added to it does.
        added = " ".join(s for s in _SENTENCE_RE.split(prose) if not _NO_EVIDENCE_RE.search(s))
        if len(_stems(added)) >= MIN_GROUNDING_WORDS and _grounding(added, chunks) < MIN_GROUNDING:
            raise AIResponseValidationError(
                "AI response adds claims that no retrieved document supports.", "ungrounded_answer")
    elif retrieved and (citations or require_citation):
        if citations:
            cited = {(c.group(1).strip(), int(c.group(2))) for c in citations}
            support = [c for c in chunks if (c.get("source"), c.get("chunk_index")) in cited]
        else:
            # Small models often forget the citation. Attribute the answer to the one
            # retrieved chunk that demonstrably supports it, or reject it.
            support = [max(chunks, key=lambda chunk: _grounding(prose, [chunk]))]
        # Without a citation, a very short answer is too little text to attribute.
        if _grounding(prose, support, 0 if citations else MIN_GROUNDING_WORDS) < MIN_GROUNDING:
            raise AIResponseValidationError(
                "AI response is not supported by the text of its source.",
                "ungrounded_answer" if citations else "missing_citation",
            )
        if _NEGATION_RE.search(prose) and not any(
            _NEGATION_RE.search(str(chunk.get("content") or "")) for chunk in support
        ):
            raise AIResponseValidationError(
                "AI response states a negative that its source does not contain.", "ungrounded_answer",
            )
        if not citations:
            answer += "\n\n[source: %s; chunk_index: %s]" % (support[0]["source"], support[0]["chunk_index"])

    numbers, row_counts, texts = set(), set(), []
    _collect_row_counts(erp_context or {}, row_counts)
    _collect_evidence([{"source": c.get("source"), "content": c.get("content")} for c in chunks], numbers, texts)
    _collect_evidence(erp_context or {}, numbers, texts)
    known_text = "\n".join(texts + [prompt or ""]).casefold()
    for pattern in (_FILENAME_RE, RECORD_REFERENCE_RE):
        if any(match.group().casefold() not in known_text for match in pattern.finditer(prose)):
            raise AIResponseValidationError(
                "AI response names a source or record that is not present in the supplied evidence.",
                "unsupported_reference",
            )
    _check_figures(RECORD_REFERENCE_RE.sub(" ", _FILENAME_RE.sub(" ", prose)), numbers, row_counts)
    return answer
