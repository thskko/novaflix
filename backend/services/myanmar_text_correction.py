import json
import re
from pathlib import Path

RULE_FILE = (
    Path(__file__).resolve().parents[2]
    / "third_party/myspellchecker/src/myspellchecker/rules/orthographic_corrections.yaml"
)

SAFE_PHRASE_CORRECTIONS = {
    "မှာ ဖြစ် ပါ တယ်": "မှာဖြစ်ပါတယ်",
    "မ နက် ဖြန်": "မနက်ဖြန်",
    "ကျွန် တော်": "ကျွန်တော်",
    "ဖြစ် ပါ တယ်": "ဖြစ်ပါတယ်",
    "ဒီ နေ့": "ဒီနေ့",
    "ဥ တု": "ဥတု",
    "အ ရမ်း": "အရမ်း",
    "သာ ယာ": "သာယာ",
    "နေ ပူ": "နေပူ",
    "ကျ ရင်": "ကျရင်",
}


def _load_simple_yaml_rules():
    """Load the six simple rule sections without third-party YAML packages."""
    if not RULE_FILE.exists():
        return {}

    text = RULE_FILE.read_text(encoding="utf-8")
    sections = {}
    current = None
    entry = None

    for line in text.splitlines():
        section_match = re.match(r"^([a-z_]+):\s*$", line)

        if section_match:
            if entry and current:
                sections[current].append(entry)
                entry = None
            current = section_match.group(1)
            sections.setdefault(current, [])
            continue

        if current not in {
            "medial_confusion_unconditional",
            "medial_confusion_contextual",
            "aukmyit_confusion",
            "vowel_reorder",
            "colloquial_contractions",
            "stacking_completions",
        }:
            continue

        item_match = re.match(r'^\s+- incorrect: "([^"]*)"', line)
        if item_match:
            if entry:
                sections[current].append(entry)
            entry = {"incorrect": item_match.group(1)}
            continue

        if entry is None:
            continue

        correct_match = re.match(r'^\s+correct: "([^"]*)"', line)
        if correct_match:
            entry["correct"] = correct_match.group(1)
            continue

        followed_match = re.match(r'^\s+followed_by: \[(.*)\]', line)
        if followed_match:
            entry["followed_by"] = re.findall(
                r'"([^"]*)"', followed_match.group(1)
            )
            continue

        confidence_match = re.match(r"^\s+confidence: ([0-9.]+)", line)
        if confidence_match:
            entry["confidence"] = float(confidence_match.group(1))
            continue

    if entry and current:
        sections[current].append(entry)

    return sections


def normalize_myanmar_text(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    original = text.strip()
    corrected = re.sub(r"\s+", " ", original)
    applied = []

    for source, replacement in sorted(
        SAFE_PHRASE_CORRECTIONS.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        count = corrected.count(source)
        if count:
            corrected = corrected.replace(source, replacement)
            applied.append({
                "source": source,
                "replacement": replacement,
                "count": count,
                "type": "spacing",
            })

    rules = _load_simple_yaml_rules()
    review = []

    # Only unconditional rules with a single correction are auto-applied.
    for rule in rules.get("medial_confusion_unconditional", []):
        source = rule.get("incorrect")
        target = rule.get("correct")
        if not source or not isinstance(target, str):
            continue

        count = corrected.count(source)
        if count:
            corrected = corrected.replace(source, target)
            applied.append({
                "source": source,
                "replacement": target,
                "count": count,
                "type": "orthographic",
                "confidence": rule.get("confidence"),
            })

    # Contextual and ambiguous rules are suggestions, never automatic edits.
    for section in (
        "medial_confusion_contextual",
        "aukmyit_confusion",
        "vowel_reorder",
        "colloquial_contractions",
        "stacking_completions",
    ):
        for rule in rules.get(section, []):
            source = rule.get("incorrect")
            target = rule.get("correct")
            if not source or source not in corrected:
                continue

            candidates = target if isinstance(target, list) else [target]
            if not all(isinstance(x, str) for x in candidates):
                continue

            followed_by = rule.get("followed_by")
            if followed_by:
                matched = any(
                    source + token in corrected for token in followed_by
                )
                if not matched:
                    continue

            review.append({
                "source": source,
                "suggestions": candidates,
                "type": section,
                "confidence": rule.get("confidence"),
                "meaning": rule.get("meaning"),
            })

    return {
        "original_text": original,
        "corrected_text": corrected,
        "changed": original != corrected,
        "corrections_applied": applied,
        "correction_count": sum(x["count"] for x in applied),
        "suggestions_for_review": review,
        "review_required": True,
        "engine": "NOVAFLIX Myanmar Correction Engine v2",
        "rule_sections_loaded": list(rules),
        "note": (
            "Only spacing and single-target unconditional rules are "
            "automatically applied. Contextual and ambiguous rules "
            "are returned for human review."
        ),
    }


if __name__ == "__main__":
    sample = (
        "ကြေးဇူး မျြန်မာ ကျနော် "
        "မင်္ဂ လာ ဟာ ဒီ နေ့ ရာ သီ ဥ တု က အ ရမ်း ကို "
        "သာ ယာ ပါ တယ် ကျွန် တော် တို့ မ နက် ဖြန် ကျ ရင် "
        "နေ ပူ မှာ ဖြစ် ပါ တယ်"
    )

    print(json.dumps(
        normalize_myanmar_text(sample),
        ensure_ascii=False,
        indent=2,
    ))
