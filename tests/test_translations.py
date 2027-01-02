"""`translations/fr.json` must answer exactly the keys of `translations/en.json` (#216).

A key missing from a translation falls back in silence, and a key that only the translation
carries is dead text: neither raises, so the form simply stops being French, one field at a
time. The comparison is on the full key paths, values ignored.
"""
import json
from pathlib import Path

KLEREO_DIR = Path(__file__).resolve().parent.parent / "custom_components/klereo"
TRANSLATIONS = KLEREO_DIR / "translations"


def _leaf_items(node, prefix=()):
    """Every leaf of a translation file, as `(path, value)` pairs."""
    if not isinstance(node, dict):
        return [(prefix, node)]
    return [item for key, value in node.items() for item in _leaf_items(value, (*prefix, key))]


def _key_paths(node, prefix=()):
    """Every leaf of a translation file, as its full path of keys."""
    return {path for path, _ in _leaf_items(node, prefix)}


def _keys(name):
    return _key_paths(json.loads((TRANSLATIONS / name).read_text(encoding="utf-8")))


def test_french_covers_exactly_the_english_keys():
    english, french = _keys("en.json"), _keys("fr.json")

    assert english - french == set(), "missing from fr.json"
    assert french - english == set(), "absent from en.json"


def test_strings_covers_exactly_the_english_keys():
    strings = _key_paths(json.loads((KLEREO_DIR / "strings.json").read_text(encoding="utf-8")))
    english = _keys("en.json")

    assert strings - english == set(), "missing from en.json"
    assert english - strings == set(), "absent from strings.json"


def test_runtime_translations_have_no_unexpanded_key_references():
    """Custom integrations have no HA core build step that expands `[%key:...%]` at runtime."""
    for name in ("en.json", "fr.json"):
        data = json.loads((TRANSLATIONS / name).read_text(encoding="utf-8"))
        unresolved = [
            ".".join(path)
            for path, value in _leaf_items(data)
            if isinstance(value, str) and "[%key:" in value
        ]
        assert unresolved == [], f"unresolved [%key:...] references in translations/{name}: {unresolved}"


def test_the_comparison_reads_nested_keys():
    """Positive control: a key buried in the tree is seen, so an empty diff means something."""
    assert ("config", "error", "no_pools") in _keys("en.json")
    assert ("options", "step", "init", "data", "power_Filtration") in _keys("en.json")
