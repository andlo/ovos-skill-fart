"""Every language must ship the same set of resource files, none empty,
and every dialog/intent the code references must exist."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / "locale"
LANGS = sorted(p.name for p in LOCALE.iterdir() if p.is_dir())
# the languages Emkay supports (emkay-voice/design, languages.json)
EXPECTED_LANGS = {"ca-es", "da-dk", "de-de", "en-us", "es-es", "eu-es", "fr-fr", "gl-es",
                  "it-it", "nb-no", "nl-nl", "pt-br", "pt-pt", "sv-se"}


def _files(lang):
    return {p.name for p in (LOCALE / lang).iterdir()}


def test_expected_languages_present():
    assert set(LANGS) == EXPECTED_LANGS


@pytest.mark.parametrize("lang", LANGS)
def test_same_files_as_english(lang):
    assert _files(lang) == _files("en-us")


@pytest.mark.parametrize("lang", LANGS)
def test_no_empty_resource_files(lang):
    for f in (LOCALE / lang).iterdir():
        if f.suffix in (".intent", ".dialog", ".voc"):
            lines = [l for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
            assert lines, f"{lang}/{f.name} is empty"


@pytest.mark.parametrize("lang", LANGS)
def test_skill_json_valid(lang):
    data = json.loads((LOCALE / lang / "skill.json").read_text(encoding="utf-8"))
    assert data["skill_id"] == "ovos-skill-fart.andlo"
    assert data["examples"] and data["name"]


def test_code_references_existing_resources():
    code = (ROOT / "__init__.py").read_text(encoding="utf-8")
    dialogs = set(re.findall(r'speak_dialog\(\s*"([a-z_]+)"', code))
    dialogs |= set(re.findall(r'"(comment_[a-z]+)": \[', code))
    intents = set(re.findall(r'intent_handler\("([a-z_]+\.intent)"\)', code))
    en = _files("en-us")
    for d in dialogs:
        assert f"{d}.dialog" in en, d
    for i in intents:
        assert i in en, i


def test_every_label_of_the_control_panel_page_has_a_text():
    page = (ROOT / "controlpanel.json").read_text(encoding="utf-8")
    code = (ROOT / "__init__.py").read_text(encoding="utf-8")
    bus = json.loads(page)["bus"]
    labels = set(re.findall(r'"(fart\.[a-z_]+)"', page + code)) - {"fart.intent"}
    for lang in LANGS:
        texts = json.loads((LOCALE / lang / "controlpanel.json").read_text(encoding="utf-8"))
        assert set(texts) == labels, lang
        assert all(texts.values()), lang
    # and every message the page sends is one the skill listens for
    for message in set(re.findall(r'"(ovos\.fart\.[a-z.]+[a-z])"', page)):
        assert message.startswith(bus) and f'add_event("{message}"' in code, message


@pytest.mark.parametrize("lang", LANGS)
def test_a_smell_is_not_an_accusation(lang):
    def lines(name):
        return set((LOCALE / lang / name).read_text(encoding="utf-8").splitlines())
    assert not lines("smell.intent") & lines("accuse.intent")


@pytest.mark.parametrize("lang", LANGS)
def test_no_sentence_belongs_to_two_intents(lang):
    seen = {}
    for f in (LOCALE / lang).glob("*.intent"):
        for line in f.read_text(encoding="utf-8").splitlines():
            assert line not in seen, f"{line}: {seen.get(line)} and {f.name}"
            seen[line] = f.name
