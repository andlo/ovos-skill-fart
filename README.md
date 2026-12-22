# <img src='icon.png' card_color='#8BC34A' width='50' height='50' style='vertical-align:bottom'/> Fart

Makes your OpenVoiceOS assistant fart - on request, or quietly at random
until someone begs it to stop. Ask it who did it, and it blames the dog. Ask
again, and it owns up - if it really was guilty.

A silly skill that should earn a laugh or two (and a few more from the
kids). Fully offline, 12 sounds, 8 languages.

[![Tests](https://github.com/andlo/ovos-skill-fart/actions/workflows/test.yml/badge.svg)](https://github.com/andlo/ovos-skill-fart/actions/workflows/test.yml)
[![PyPI version](https://img.shields.io/pypi/v/ovos-skill-fart.svg)](https://pypi.org/project/ovos-skill-fart/)

## Usage

| Say | What happens |
|---|---|
| "fart" / "let one rip" | Plays a random fart, sometimes followed by a remark |
| "did you fart?" | If it farted in the last two minutes: denies it the first time, confesses the second. Otherwise it is offended, and denies everything |
| "what is that smell?" | Just after a fart: gets dizzy and suggests opening a window. Otherwise: it wasn't me |
| "yuck!" / "ew" / "phew" | The same, but only just after a fart - so it stays out of it when you say it about the food |
| "fart randomly" / "let one slip now and then" | Random mode: a fart every 5-60 minutes, without a word |
| "stop farting" - or just "stop" | Ends random mode |

In Danish: *"prut"*, *"var det dig der pruttede?"*, *"hvad er det der
lugter?"*, *"adr!"*, *"prut tilfældigt"*, *"stop med at prutte"*.

## The face

On a device whose screen has a face that takes `ovos.face.expression`
([ovos-gui-web](https://github.com/emkay-voice/ovos-gui-web), as on Emkay), the
face plays along:

| When | The face |
|---|---|
| It farts | Surprised, then a look to each side: did anyone notice? |
| ... and says nothing | Looks at the ceiling and whistles |
| ... and says something | Shy, proud or skeptical, to fit the remark |
| It lies | Shy, and a glance at where the dog must be |
| It really is innocent | Skeptical |
| It confesses | Shy, then laughing |
| The smell | Dizzy |

It is all in the lists at the top of [`__init__.py`](__init__.py). Without a
screen the skill works the same.

## Languages

English, Danish, German, Spanish, French, Italian, Dutch and Portuguese.

All language files are generated from one table in
[`tools/gen_locale.py`](tools/gen_locale.py), so every language has the
same intents, dialogs and control panel texts. Native-speaker improvements are very welcome -
edit the table, run `python tools/gen_locale.py`, and open a PR.

## Settings

On the skill's page in
[OpenVoiceOS' control panel](https://github.com/OpenVoiceOS/ovos-control-panel)
(*Fart*, under *More*), which can also make it fart right away and turn random
mode on and off. Or in the skill's `settings.json`:

| Key | Default | Meaning |
|---|---|---|
| `lie_first` | `true` | Deny the first accusation even when guilty. `false`: confess at once |
| `comment_chance` | `0.5` | Chance (0-1) of a remark after a fart you asked for |
| `random_min_minutes` | `5` | Shortest pause in random mode |
| `random_max_minutes` | `60` | Longest pause in random mode |
| `confess_window_sec` | `120` | How long a fart is remembered: it can be caught, and it answers "yuck" |
| `sounds_dir` | - | Folder with your own `.mp3`/`.wav`/`.ogg`/`.flac` files |

## Install

```bash
pip install ovos-skill-fart
```

## Development

```bash
pip install -e . -r requirements-test.txt
pytest tests/
```

Releases are published to PyPI automatically when a `v*` tag is pushed.

## Credits

- Andreas Lorensen ([@andlo](https://github.com/andlo))
- Based on the original Mycroft farting skill by [@aussieW](https://github.com/aussieW)
- Sounds from [SoundBible.com](https://soundbible.com) - see
  [sounds/ATTRIBUTION.md](sounds/ATTRIBUTION.md)

## License

GPL-3.0-or-later

## Category
**Entertainment**

## Tags
#fun #humor #prank #fart
