from dataclasses import dataclass


@dataclass(frozen=True)
class VerificationResult:
    status: str  # exact | normalized | unverified
    verified: bool
    start_offset: int | None
    end_offset: int | None


_CHAR_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
)


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Normalize case, punctuation variants, and whitespace while keeping source offsets."""
    norm_chars: list[str] = []
    offsets: list[int] = []
    prev_space = True

    for idx, ch in enumerate(text):
        mapped = ch.translate(_CHAR_MAP)
        if mapped.isspace():
            if not prev_space:
                norm_chars.append(" ")
                offsets.append(idx)
                prev_space = True
            continue
        norm_chars.append(mapped.lower())
        offsets.append(idx)
        prev_space = False

    if norm_chars and norm_chars[-1] == " ":
        norm_chars.pop()
        offsets.pop()

    return "".join(norm_chars), offsets


def verify_quote(quote: str, source_text: str) -> VerificationResult:
    """Verify that a quoted clause appears in the source document text."""
    cleaned = (quote or "").strip()
    if not cleaned or not source_text:
        return VerificationResult("unverified", False, None, None)

    exact_idx = source_text.find(cleaned)
    if exact_idx != -1:
        return VerificationResult(
            status="exact",
            verified=True,
            start_offset=exact_idx,
            end_offset=exact_idx + len(cleaned),
        )

    norm_source, offset_map = _normalize_with_map(source_text)
    norm_quote, _ = _normalize_with_map(cleaned)
    if not norm_quote:
        return VerificationResult("unverified", False, None, None)

    norm_idx = norm_source.find(norm_quote)
    if norm_idx != -1:
        start_offset = offset_map[norm_idx]
        end_offset = offset_map[norm_idx + len(norm_quote) - 1] + 1
        return VerificationResult(
            status="normalized",
            verified=True,
            start_offset=start_offset,
            end_offset=end_offset,
        )

    return VerificationResult("unverified", False, None, None)

