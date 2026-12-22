"""
ovos-skill-fart - make your voice assistant a little less well-mannered.
Copyright (C) 2020-2026  Andreas Lorensen

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

Features
--------
* "fart"                -> plays a random fart, sometimes followed by a comment
* "did you fart?"       -> if it did: lies the first time, confesses the second.
                           If it didn't: offended, and blames someone else
* "what is that smell?" -> dizzy from it, and says something about the smell
* "yuck!"               -> the same, but only just after a fart, so it doesn't
                           meddle when somebody says it about the food
* "fart randomly"       -> keeps farting at random intervals until told to stop,
                           and looks innocent after each one
* "stop farting"/"stop" -> ends random mode

A screen with a face (ovos-gui-web, as on Emkay) shows what it is up to: see the
faces below. Without one the skill works the same, just with a straight face.

Settings (settings.json, or the skill's page in the control panel)
------------------------------------------------------------------
* lie_first           deny the first accusation even when guilty (default true)
* comment_chance      float 0..1, chance of a comment after a fart (default 0.5)
* random_min_minutes  shortest pause in random mode (default 5)
* random_max_minutes  longest pause in random mode (default 60)
* confess_window_sec  how long a fart is remembered: it can be caught, and
                      answers "yuck" (default 120)
* sounds_dir          optional folder with your own .mp3/.wav/.ogg files
"""

import random
import time
from os import listdir
from os.path import dirname, isdir, join
from typing import Dict, List, Optional, Tuple

from ovos_bus_client.message import Message
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills.converse import ConversationalSkill

SOUND_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac")
RANDOM_EVENT_NAME = "random_fart"

DEFAULT_COMMENT_CHANCE = 0.5
DEFAULT_RANDOM_MIN_MINUTES = 5
DEFAULT_RANDOM_MAX_MINUTES = 60
DEFAULT_CONFESS_WINDOW_SEC = 120

# ----------------------------------------------------------------------
# The faces. Each is a list of (expression, seconds) played in order; the
# names are those on ovos-gui-web's expressions sheet. A step that goes with
# something said is long enough to last until the voice has started - the eyes
# keep it while the face speaks.
FACE_MESSAGE = "ovos.face.expression"
Steps = List[Tuple[str, float]]

# while the sound plays (they last about two seconds): oops - did anyone notice?
FACE_CAUGHT: Steps = [("surprised", 0.8), ("look-left", 0.6), ("look-right", 0.6)]
# looks at the ceiling and whistles: round mouth, a note beside it
FACE_INNOCENT: Steps = [("look-up", 1.2), ("singing", 3)]
# the lie: can't look at you, then a glance at where the dog must be
FACE_LYING: Steps = [("shy", 2), ("look-right", 3)]
# it really wasn't me
FACE_OFFENDED: Steps = [("skeptical", 4)]
# owns up, and can't keep a straight face
FACE_CONFESSING: Steps = [("shy", 1.5), ("laughing", 3)]
# the smell gets to it
FACE_SMELL: Steps = [("dizzy", 5)]

# A remark after a fart is one of three kinds, each with the face that fits it,
# so it never grins while it says sorry.
COMMENT_FACES: Dict[str, Steps] = {
    "comment_sorry": [("shy", 4)],
    "comment_proud": [("proud", 4)],
    "comment_who": [("skeptical", 4)],
}


def find_sounds(folder: str) -> List[str]:
    """Return all playable sound files in ``folder`` (sorted, full paths)."""
    if not folder or not isdir(folder):
        return []
    return sorted(
        join(folder, f) for f in listdir(folder)
        if f.lower().endswith(SOUND_EXTENSIONS)
    )


class FartSkill(ConversationalSkill):
    """Fart on request, at random, and deny everything.

    A ConversationalSkill because of "yuck": it is only listened for just after
    a fart (see can_converse), which an ordinary intent can't do.
    """

    def initialize(self):
        self.random_mode = False
        self.last_fart_ts: Optional[float] = None
        # has it already lied about the latest fart? the next accusation gets the truth
        self.has_denied = False
        self.sounds = self._load_sounds()
        if not self.sounds:
            self.log.error("No fart sounds found - the skill will stay silent")
        # the control panel may change the settings while the skill runs
        self.settings_change_callback = self.on_settings_changed
        # what the skill's page in the control panel (controlpanel.json) asks
        self.add_event("ovos.fart.status", self.handle_panel_status)
        self.add_event("ovos.fart.now", self.handle_panel_fart)
        self.add_event("ovos.fart.random.start", self.handle_panel_random_start)
        self.add_event("ovos.fart.random.stop", self.handle_panel_random_stop)

    def on_settings_changed(self):
        """Only the sounds are kept in memory; the rest is read when needed."""
        self.sounds = self._load_sounds()

    # ------------------------------------------------------------------
    # settings helpers
    def _setting_float(self, key: str, default: float) -> float:
        try:
            return float(self.settings.get(key, default))
        except (TypeError, ValueError):
            return default

    @property
    def comment_chance(self) -> float:
        return min(1.0, max(0.0, self._setting_float("comment_chance", DEFAULT_COMMENT_CHANCE)))

    @property
    def random_interval_seconds(self) -> tuple:
        lo = max(1.0, self._setting_float("random_min_minutes", DEFAULT_RANDOM_MIN_MINUTES))
        hi = max(lo, self._setting_float("random_max_minutes", DEFAULT_RANDOM_MAX_MINUTES))
        return lo * 60, hi * 60

    @property
    def confess_window(self) -> float:
        return self._setting_float("confess_window_sec", DEFAULT_CONFESS_WINDOW_SEC)

    @property
    def lie_first(self) -> bool:
        return bool(self.settings.get("lie_first", True))

    def _load_sounds(self) -> List[str]:
        custom = self.settings.get("sounds_dir")
        if custom:
            sounds = find_sounds(custom)
            if sounds:
                return sounds
            self.log.warning(f"sounds_dir '{custom}' has no sound files - using the built-in ones")
        return find_sounds(join(dirname(__file__), "sounds"))

    # ------------------------------------------------------------------
    # the face
    def _face(self, steps: Steps):
        """Play expressions on the screen's face, one after the other.

        Sent just before the line it goes with. Nobody answers it, so without
        a face on the device nothing happens.
        """
        self.bus.emit(Message(FACE_MESSAGE, {
            "steps": [{"name": name, "seconds": seconds} for name, seconds in steps]}))

    # ------------------------------------------------------------------
    # core behaviour
    def fart(self, comment: Optional[bool] = None) -> bool:
        """Play a random fart, and either remark on it or look innocent.

        ``comment`` True or False decides it; None leaves it to comment_chance.
        Audio is queued with TTS, so the remark is spoken after the sound.
        Returns False if there is nothing to play.
        """
        if not self.sounds:
            return False
        self.play_audio(random.choice(self.sounds))
        self.last_fart_ts = time.time()
        self.has_denied = False  # a new fart, a new lie
        # stay active for as long as the fart is remembered, so "yuck" reaches
        # converse - also after a random fart, which no one asked for
        self.activate(duration_minutes=self.confess_window / 60)
        if comment is None:
            comment = random.random() < self.comment_chance
        if comment:
            dialog = random.choice(list(COMMENT_FACES))
            # one sequence: a second message would cut the first one short
            self._face(FACE_CAUGHT + COMMENT_FACES[dialog])
            self.speak_dialog(dialog)
        else:
            self._face(FACE_CAUGHT + FACE_INNOCENT)
        return True

    def recently_farted(self) -> bool:
        return (self.last_fart_ts is not None
                and time.time() - self.last_fart_ts <= self.confess_window)

    def _schedule_next_random_fart(self):
        lo, hi = self.random_interval_seconds
        self.cancel_scheduled_event(RANDOM_EVENT_NAME)
        self.schedule_event(self._handle_random_fart,
                            time.time() + random.uniform(lo, hi),
                            name=RANDOM_EVENT_NAME)

    def _handle_random_fart(self, message: Optional[Message] = None):
        if not self.random_mode:
            return
        # never a word: a fart out of nowhere, and then the innocent face
        self.fart(comment=False)
        self._schedule_next_random_fart()

    def _start_random_mode(self):
        self.random_mode = True
        self._schedule_next_random_fart()

    def _stop_random_mode(self) -> bool:
        """Leave random mode. Returns True if it was active."""
        was_active = self.random_mode
        self.random_mode = False
        self.cancel_scheduled_event(RANDOM_EVENT_NAME)
        return was_active

    # ------------------------------------------------------------------
    # intents
    @intent_handler("fart.intent")
    def handle_fart(self, message: Message):
        if not self.fart():
            self.speak_dialog("no_sounds")

    @intent_handler("accuse.intent")
    def handle_accuse(self, message: Message):
        """"Did you fart?" """
        if not self.recently_farted():
            self._face(FACE_OFFENDED)
            self.speak_dialog("deny")
        elif self.lie_first and not self.has_denied:
            self.has_denied = True
            self._face(FACE_LYING)
            self.speak_dialog("deny")
        else:
            self._face(FACE_CONFESSING)
            self.speak_dialog("confess")

    @intent_handler("smell.intent")
    def handle_smell(self, message: Message):
        """"What is that smell?" - not an accusation, so it is no confession either."""
        if self.recently_farted():
            self._react_to_smell()
        else:
            self._face(FACE_OFFENDED)
            self.speak_dialog("deny")

    def _react_to_smell(self):
        self._face(FACE_SMELL)
        self.speak_dialog("smell")

    @intent_handler("random_start.intent")
    def handle_random_start(self, message: Message):
        if not self.sounds:
            self.speak_dialog("no_sounds")
            return
        if self.random_mode:
            self.speak_dialog("random_already_running")
            return
        self.speak_dialog("random_started")
        self._start_random_mode()

    @intent_handler("random_stop.intent")
    def handle_random_stop(self, message: Message):
        if self._stop_random_mode():
            self.speak_dialog("random_stopped")
        else:
            self.speak_dialog("random_not_running")

    # ------------------------------------------------------------------
    # "yuck!" - only just after a fart, and only when it is all that is said
    def _is_yuck(self, message: Message) -> bool:
        return any(self.voc_match(utterance, "yuck", exact=True)
                   for utterance in message.data.get("utterances") or [])

    def can_converse(self, message: Message) -> bool:
        return self.recently_farted() and self._is_yuck(message)

    def converse(self, message: Message) -> bool:
        # asked again: older ovos-core calls converse without can_converse first
        if not self.can_converse(message):
            return False
        self._react_to_smell()
        return True

    # ------------------------------------------------------------------
    # the control panel: answers only, nothing is said aloud
    def handle_panel_status(self, message: Message):
        self.bus.emit(message.response({"random": self.random_mode}))

    def handle_panel_fart(self, message: Message):
        # an error is a label in locale/<lang>/controlpanel.json
        self.bus.emit(message.response({} if self.fart() else {"error": "fart.no_sounds"}))

    def handle_panel_random_start(self, message: Message):
        if not self.sounds:
            self.bus.emit(message.response({"error": "fart.no_sounds"}))
            return
        if not self.random_mode:
            self._start_random_mode()
        self.bus.emit(message.response({}))

    def handle_panel_random_stop(self, message: Message):
        self._stop_random_mode()
        self.bus.emit(message.response({}))

    # ------------------------------------------------------------------
    # global stop ("stop") ends random mode
    def can_stop(self, message: Message) -> bool:
        return self.random_mode

    def stop(self):
        self._stop_random_mode()

    def shutdown(self):
        self._stop_random_mode()
