# <img src='https://raw.githubusercontent.com/andlo/ovos-skill-fart/main/icon.png' card_color='#8BC34A' width='50' height='50' style='vertical-align:bottom'/> Fart

Makes your voice assistant fart – when you ask, or when nobody expects it. Ask who did it, and it blames the dog. Ask again, and it owns up. Works on any OpenVoiceOS, and on [Emkay](https://emkay.ai) the face plays along.

[![Tests](https://github.com/andlo/ovos-skill-fart/actions/workflows/test.yml/badge.svg)](https://github.com/andlo/ovos-skill-fart/actions/workflows/test.yml)
[![PyPI version](https://img.shields.io/pypi/v/ovos-skill-fart.svg)](https://pypi.org/project/ovos-skill-fart/)

## Examples

- "Fart", or "let one rip"
- "Did you fart?" – *"It wasn't me. It was the dog"*
- "Was that you?" – asked again: *"OK, you got me"*
- "What is that smell?" – *"Phew, somebody open a window"*
- "Yuck!" – right after a fart
- "Fart randomly", or "let one slip now and then"
- "Stop farting", or just "stop"

In Danish: *"prut"*, *"var det dig der pruttede?"*, *"hvad er det der lugter?"*, *"adr!"*, *"prut tilfældigt"*, *"stop med at prutte"*.

## How it works

**A fart when you ask.** It plays one of 12 sounds, and about every other time it says something afterwards: sorry, proud, or *"who let the dog inside?"*. Everything works offline.

**It lies first.** A fart is remembered for two minutes. Ask who did it in that time, and it says it wasn't me; ask again, and it confesses. If it really didn't do it, it is offended.

**It can smell it too.** *"What is that smell?"* and *"yuck!"* are not accusations, so it doesn't confess – it gets dizzy. *"Yuck!"* only counts right after a fart, and only when it is all you say, so the skill stays out of it when you say it about the food.

**Random farts.** *"Fart randomly"*, and it lets one slip every 5 to 60 minutes. It never says a word about it. It just looks innocent. *"Stop"* ends it, and so does a restart.

**The face plays along.** On a screen with [ovos-gui-web](https://github.com/emkay-voice/ovos-gui-web), as on Emkay:

| When | The face |
|---|---|
| It farts | Surprised, then a look to each side: did anyone notice? |
| … and says nothing | Looks at the ceiling and whistles |
| … and says something | Shy, proud or skeptical, to fit the remark |
| It lies | Shy, and a glance at where the dog must be |
| It really is innocent | Skeptical |
| It confesses | Shy, then laughing |
| It notices the smell | Dizzy |

It is one `ovos.face.expression` message at each moment, with the expressions in order – a GUI without faces just ignores it. The lists are at the top of [`__init__.py`](https://github.com/andlo/ovos-skill-fart/blob/main/__init__.py).

## Settings

On the skill's page in the control panel (*Fart*), where you can also make it fart right away and turn random farts on and off:

- *Lies first* (on) – off, it confesses at once
- *How often it says something after a fart* (0.5) – 0 is never, 1 is every time
- *Shortest* and *longest pause between random farts* (5 and 60 minutes)
- *How long a fart is remembered* (120 seconds)
- *Folder with your own sounds* – mp3, wav, ogg or flac files on the device, used instead of the ones it came with

Without the control panel, the same settings go in the skill's `settings.json`: `lie_first`, `comment_chance`, `random_min_minutes`, `random_max_minutes`, `confess_window_sec` and `sounds_dir`.

## Languages

Everything it says and hears is in all of Emkay's languages: ca-ES, da-DK, de-DE, en-US, es-ES, eu-ES, fr-FR, gl-ES, it-IT, nb-NO, nl-NL, pt-BR, pt-PT and sv-SE. Basque, Brazilian Portuguese, Catalan, Galician, Norwegian and Swedish are machine translated, and so are the newest texts in German, Spanish, French, Italian, Dutch and Portuguese – corrections are very welcome.

All languages come from one table, [tools/gen_locale.py](https://github.com/andlo/ovos-skill-fart/blob/main/tools/gen_locale.py). Edit the table, run `python tools/gen_locale.py`, and open a pull request.

## Install

```
pip install ovos-skill-fart
```

## Development

```
pip install -e . -r requirements-test.txt
pytest tests
python tools/gen_locale.py    # locale/<lang>/* from the table
```

A pushed `v*` tag is published to PyPI and becomes a GitHub release.

## Category

**Entertainment**

## Tags

#fun #humor #prank #fart #kids #offline

## Questions and ideas

Ask, or share an idea, in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/andlo/ovos-skill-fart/issues).

## License

GPL-3.0-or-later. Made by [Andreas Lorensen](https://github.com/andlo), based on the original Mycroft farting skill by [aussieW](https://github.com/aussieW).

The sounds are from [SoundBible.com](https://soundbible.com) – see [sounds/ATTRIBUTION.md](https://github.com/andlo/ovos-skill-fart/blob/main/sounds/ATTRIBUTION.md).
