import re


# Conservative Myanmar ASR text normalization.
# Only apply corrections that are explicitly configured.
SAFE_PHRASE_CORRECTIONS = {
    "ဒီ နေ့": "ဒီနေ့",
    "ဥ တု": "ဥတု",
    "အ ရမ်း": "အရမ်း",
    "သာ ယာ": "သာယာ",
    "ကျွန် တော်": "ကျွန်တော်",
    "မ နက် ဖြန်": "မနက်ဖြန်",
    "နေ ပူ": "နေပူ",
    "ဖြစ် ပါ တယ်": "ဖြစ်ပါတယ်",
    "ကျ ရင်": "ကျရင်",
    "မှာ ဖြစ် ပါ တယ်": "မှာဖြစ်ပါတယ်",
}


def normalize_myanmar_text(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    original = text.strip()
    corrected = re.sub(r"\s+", " ", original)

    for source, replacement in SAFE_PHRASE_CORRECTIONS.items():
        corrected = corrected.replace(source, replacement)

    return {
        "original_text": original,
        "corrected_text": corrected,
        "changed": original != corrected,
        "review_required": True,
        "note": (
            "Spacing normalization only. "
            "Possible ASR word errors still require audio review."
        ),
    }


if __name__ == "__main__":
    sample = (
        "မင်္ဂ လာ ဟာ ဒီ နေ့ ရာ သီ ဥ တု က အ ရမ်း ကို "
        "သာ ယာ ပါ တယ် ကျွန် တော် တို့ မ နက် ဖြန် ကျ ရင် "
        "နေ ပူ မှာ ဖြစ် ပါ တယ်"
    )

    import json
    print(json.dumps(
        normalize_myanmar_text(sample),
        ensure_ascii=False,
        indent=2
    ))
