import ast
import re
from pathlib import Path

RULE_FILE = (
    Path(__file__).resolve().parents[2]
    / "third_party/myspellchecker/src/myspellchecker/rules/orthographic_corrections.yaml"
)

ENGINE = "NOVAFLIX Myanmar Correction Engine v3"

SAFE_PHRASES = {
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

SECTION_NAMES = {
    "medial_confusion_unconditional",
    "medial_confusion_contextual",
    "aukmyit_confusion",
    "vowel_reorder",
    "colloquial_contractions",
    "stacking_completions",
}


def _scalar(value):
    value = value.strip()
    try:
        return ast.literal_eval(value)
    except Exception:
        return value.strip('"').strip("'")


def load_rules():
    if not RULE_FILE.exists():
        return {}, []

    lines = RULE_FILE.read_text(encoding="utf-8").splitlines()
    sections = {}
    current_section = None
    current_rule = None
    rules = []

    def save_rule():
        nonlocal current_rule
        if current_section and current_rule and current_rule.get("incorrect"):
            current_rule["section"] = current_section
            current_rule.setdefault("confidence", 0.8)
            current_rule.setdefault("meaning", "")
            current_rule.setdefault("followed_by", [])
            current_rule.setdefault("correct", [])
            rules.append(current_rule)
        current_rule = None

    for line in lines:
        section_match = re.match(r"^([A-Za-z_]+):\s*$", line)
        if section_match:
            save_rule()
            name = section_match.group(1)
            current_section = name if name in SECTION_NAMES else None
            if current_section:
                sections[current_section] = True
            continue

        if not current_section:
            continue

        item_match = re.match(r'^\s{2}-\s+incorrect:\s*(.+?)\s*$', line)
        if item_match:
            save_rule()
            current_rule = {
                "incorrect": str(_scalar(item_match.group(1))),
                "correct": [],
                "followed_by": [],
            }
            continue

        if current_rule is None:
            continue

        field_match = re.match(r"^\s{4}([a-z_]+):\s*(.*?)\s*$", line)
        if not field_match:
            list_match = re.match(r'^\s{6}-\s+(.+?)\s*$', line)
            if list_match and current_rule.get("_list_field"):
                current_rule[current_rule["_list_field"]].append(
                    str(_scalar(list_match.group(1)))
                )
            continue

        key, value = field_match.groups()

        if key in ("correct", "followed_by"):
            current_rule["_list_field"] = key
            if value:
                parsed = _scalar(value)
                if isinstance(parsed, list):
                    current_rule[key] = [str(x) for x in parsed]
                else:
                    current_rule[key] = [str(parsed)]
            else:
                current_rule[key] = []
        elif key == "confidence":
            try:
                current_rule[key] = float(value)
            except ValueError:
                current_rule[key] = 0.8
        elif key == "meaning":
            current_rule[key] = str(_scalar(value))

    save_rule()
    return sections, rules


def _is_boundary(text, start, end):
    def valid_left():
        if start == 0:
            return True
        return text[start - 1].isspace() or text[start - 1] in "၊။!?၊()[]{}"

    def valid_right():
        if end == len(text):
            return True
        return text[end].isspace() or text[end] in "၊။!?၊()[]{}"

    return valid_left() and valid_right()


def _find_occurrences(text, word):
    if not word:
        return
    pos = 0
    while True:
        index = text.find(word, pos)
        if index < 0:
            break
        end = index + len(word)
        if _is_boundary(text, index, end):
            yield index, end
        pos = index + 1


def _next_word(text, end):
    tail = text[end:]
    tail = re.sub(r"^[\s၊။!?၊:;()\[\]{}]+", "", tail)
    match = re.match(r"^[^\s၊။!?၊:;()\[\]{}]+", tail)
    return match.group(0) if match else ""


def _replace_at(text, start, end, replacement):
    return text[:start] + replacement + text[end:]


def normalize_myanmar_text(raw_text):
    original = str(raw_text or "")
    text = re.sub(r"[ \t]+", " ", original)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    applied = []
    suggestions = []

    # Known phrase-level spacing normalization.
    for wrong, right in SAFE_PHRASES.items():
        if wrong in text:
            text = text.replace(wrong, right)
            applied.append({
                "incorrect": wrong,
                "correct": right,
                "rule": "safe_phrase",
                "confidence": 0.99,
                "meaning": "Known phrase spacing normalization",
            })

    sections, rules = load_rules()

    for rule in rules:
        wrong = rule["incorrect"]
        candidates = rule.get("correct", [])
        followed_by = rule.get("followed_by", [])
        confidence = rule.get("confidence", 0.8)
        meaning = rule.get("meaning", "")
        section = rule.get("section", "")

        if not wrong or not candidates:
            continue

        for start, end in list(_find_occurrences(text, wrong)):
            next_word = _next_word(text, end)

            if len(candidates) > 1:
                suggestions.append({
                    "incorrect": wrong,
                    "candidates": candidates,
                    "meaning": meaning,
                    "confidence": confidence,
                    "rule": section,
                    "reason": "Multiple possible corrections; context review required",
                })
                continue

            correct = candidates[0]
            context_ok = bool(followed_by and next_word in followed_by)
            unconditional = section == "medial_confusion_unconditional"
            whole_token_rule = section in {
                "colloquial_contractions",
                "stacking_completions",
                "vowel_reorder",
            }

            if followed_by and not context_ok:
                suggestions.append({
                    "incorrect": wrong,
                    "candidates": [correct],
                    "meaning": meaning,
                    "confidence": confidence,
                    "rule": section,
                    "reason": "Required following-word context not found",
                })
                continue

            if unconditional or context_ok or whole_token_rule:
                text = _replace_at(text, start, end, correct)
                applied.append({
                    "incorrect": wrong,
                    "correct": correct,
                    "meaning": meaning,
                    "confidence": confidence,
                    "rule": section,
                    "context": next_word if context_ok else None,
                })
                break
            else:
                suggestions.append({
                    "incorrect": wrong,
                    "candidates": [correct],
                    "meaning": meaning,
                    "confidence": confidence,
                    "rule": section,
                    "reason": "Review before changing this word",
                })

    return {
        "original_text": original,
        "corrected_text": text,
        "changed": text != original,
        "corrections_applied": applied,
        "correction_count": len(applied),
        "suggestions_for_review": suggestions,
        "review_required": True,
        "engine": ENGINE,
        "rule_sections_loaded": sorted(sections.keys()),
        "rules_loaded": len(rules),
        "note": (
            "Automatic corrections use conservative boundary checks. "
            "Ambiguous or uncertain words are suggestions only. "
            "ASR output still requires human review."
        ),
    }
