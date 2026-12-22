"""Behaviour tests for the fart skill."""
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from ovos_bus_client.message import Message

import fart_skill


def test_builtin_sounds_are_found(skill):
    assert len(skill.sounds) == 12
    assert all(Path(s).is_file() for s in skill.sounds)


def test_custom_sounds_dir_used_when_it_has_sounds(skill, tmp_path):
    (tmp_path / "mine.ogg").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("ignore me")
    skill._settings["sounds_dir"] = str(tmp_path)
    assert skill._load_sounds() == [str(tmp_path / "mine.ogg")]


def test_empty_custom_sounds_dir_falls_back_to_builtin(skill, tmp_path):
    skill._settings["sounds_dir"] = str(tmp_path)
    assert len(skill._load_sounds()) == 12


def test_fart_intent_plays_a_sound(skill):
    skill._settings["comment_chance"] = 0
    skill.handle_fart(MagicMock())
    skill.play_audio.assert_called_once()
    assert skill.play_audio.call_args[0][0] in skill.sounds
    skill.speak_dialog.assert_not_called()


def test_fart_comment_always_when_chance_is_one(skill):
    skill._settings["comment_chance"] = 1
    skill.handle_fart(MagicMock())
    skill.speak_dialog.assert_called_once()
    assert skill.speak_dialog.call_args[0][0] in fart_skill.COMMENT_FACES


def test_bad_comment_chance_setting_falls_back_to_default(skill):
    skill._settings["comment_chance"] = "lots"
    assert skill.comment_chance == fart_skill.DEFAULT_COMMENT_CHANCE


def test_no_sounds_says_so(skill):
    skill.sounds = []
    skill.handle_fart(MagicMock())
    skill.play_audio.assert_not_called()
    skill.speak_dialog.assert_called_once_with("no_sounds")


def faces(skill):
    """The names of the expressions sent, one list per message."""
    sent = [c[0][0] for c in skill._bus.emit.call_args_list]
    return [[step["name"] for step in m.data["steps"]] for m in sent
            if m.msg_type == fart_skill.FACE_MESSAGE]


def heard(*utterances):
    return Message("converse", {"utterances": list(utterances), "lang": "en-us"})


def answer(skill):
    return skill._bus.emit.call_args[0][0]


@pytest.fixture
def yucky(skill, monkeypatch):
    """The skill with English "yuck" words, read from the locale file."""
    words = (Path(fart_skill.__file__).parent / "locale/en-us/yuck.voc").read_text().splitlines()
    monkeypatch.setattr(type(skill), "lang", "en-us")
    skill.voc_list = lambda name, lang=None: words if name == "yuck" else []
    return skill


def test_fart_without_a_word_looks_innocent(skill):
    skill.fart(comment=False)
    assert faces(skill) == [["surprised", "look-left", "look-right", "look-up", "singing"]]


@pytest.mark.parametrize("dialog, face", [
    ("comment_sorry", "shy"), ("comment_proud", "proud"), ("comment_who", "skeptical")])
def test_the_face_fits_the_remark(skill, monkeypatch, dialog, face):
    monkeypatch.setattr(fart_skill.random, "choice",
                        lambda options: dialog if dialog in options else options[0])
    skill.fart(comment=True)
    skill.speak_dialog.assert_called_once_with(dialog)
    assert faces(skill)[0][-1] == face


def test_lies_the_first_time_and_confesses_the_second(skill):
    skill.fart(comment=False)
    skill._bus.reset_mock()
    skill.handle_accuse(MagicMock())
    skill.handle_accuse(MagicMock())
    assert [c[0][0] for c in skill.speak_dialog.call_args_list] == ["deny", "confess"]
    assert faces(skill) == [["shy", "look-right"], ["shy", "laughing"]]


def test_a_new_fart_is_a_new_lie(skill):
    for _ in range(2):
        skill.fart(comment=False)
        skill.handle_accuse(MagicMock())
    assert [c[0][0] for c in skill.speak_dialog.call_args_list] == ["deny", "deny"]


def test_confesses_at_once_when_lying_is_turned_off(skill):
    skill._settings["lie_first"] = False
    skill.fart(comment=False)
    skill.handle_accuse(MagicMock())
    skill.speak_dialog.assert_called_once_with("confess")


def test_accused_without_farting_denies(skill):
    skill.handle_accuse(MagicMock())
    skill.speak_dialog.assert_called_once_with("deny")
    assert faces(skill) == [["skeptical"]]


def test_accused_long_after_farting_denies(skill):
    skill.last_fart_ts = time.time() - 3600
    skill.handle_accuse(MagicMock())
    skill.handle_accuse(MagicMock())
    assert [c[0][0] for c in skill.speak_dialog.call_args_list] == ["deny", "deny"]


def test_the_smell_makes_it_dizzy_and_is_no_confession(skill):
    skill.fart(comment=False)
    skill._bus.reset_mock()
    skill.handle_smell(MagicMock())
    skill.speak_dialog.assert_called_once_with("smell")
    assert faces(skill) == [["dizzy"]]
    assert skill.has_denied is False


def test_a_smell_when_it_has_not_farted(skill):
    skill.handle_smell(MagicMock())
    skill.speak_dialog.assert_called_once_with("deny")


def test_yuck_just_after_a_fart(yucky):
    yucky.fart(comment=False)
    assert yucky.can_converse(heard("yuck"))
    assert yucky.converse(heard("Yuck!")) is True
    yucky.speak_dialog.assert_called_once_with("smell")


def test_yuck_about_the_food_is_left_alone(yucky):
    assert not yucky.can_converse(heard("yuck"))
    assert yucky.converse(heard("yuck")) is False
    yucky.last_fart_ts = time.time() - 3600
    assert not yucky.can_converse(heard("yuck"))


def test_other_things_said_after_a_fart_go_on_to_their_own_skill(yucky):
    yucky.fart(comment=False)
    assert not yucky.can_converse(heard("what time is it"))
    assert not yucky.can_converse(heard("read me the disgusting recipe"))


def test_stays_active_as_long_as_the_fart_is_remembered(skill):
    skill._settings["confess_window_sec"] = 180
    skill.fart(comment=False)
    skill.activate.assert_called_once_with(duration_minutes=3)


def test_random_farts_never_say_a_word(skill):
    skill._settings["comment_chance"] = 1
    skill.random_mode = True
    skill._handle_random_fart()
    skill.play_audio.assert_called_once()
    skill.speak_dialog.assert_not_called()


def test_control_panel_starts_and_stops_random_mode_quietly(skill):
    skill.handle_panel_random_start(Message("ovos.fart.random.start"))
    assert skill.random_mode and answer(skill).data == {}
    skill.handle_panel_status(Message("ovos.fart.status"))
    assert answer(skill).msg_type == "ovos.fart.status.response"
    assert answer(skill).data == {"random": True}
    skill.handle_panel_random_stop(Message("ovos.fart.random.stop"))
    assert not skill.random_mode
    skill.speak_dialog.assert_not_called()


def test_control_panel_fart(skill):
    skill.handle_panel_fart(Message("ovos.fart.now"))
    skill.play_audio.assert_called_once()
    assert answer(skill).data == {}
    skill.sounds = []
    skill.handle_panel_fart(Message("ovos.fart.now"))
    assert answer(skill).data == {"error": "fart.no_sounds"}


def test_changed_settings_load_the_new_sounds(skill, tmp_path):
    (tmp_path / "mine.ogg").write_bytes(b"x")
    skill._settings["sounds_dir"] = str(tmp_path)
    skill.on_settings_changed()
    assert skill.sounds == [str(tmp_path / "mine.ogg")]


def test_random_start_schedules_within_interval(skill):
    skill._settings.update(random_min_minutes=2, random_max_minutes=3)
    before = time.time()
    skill.handle_random_start(MagicMock())
    assert skill.random_mode
    skill.speak_dialog.assert_called_once_with("random_started")
    when = skill.schedule_event.call_args[0][1]
    assert before + 120 <= when <= time.time() + 180
    assert skill.schedule_event.call_args.kwargs["name"] == fart_skill.RANDOM_EVENT_NAME


def test_random_interval_min_greater_than_max_is_clamped(skill):
    skill._settings.update(random_min_minutes=10, random_max_minutes=2)
    assert skill.random_interval_seconds == (600, 600)


def test_random_start_twice_says_already_running(skill):
    skill.handle_random_start(MagicMock())
    skill.speak_dialog.reset_mock()
    skill.handle_random_start(MagicMock())
    skill.speak_dialog.assert_called_once_with("random_already_running")


def test_random_event_farts_and_reschedules(skill):
    skill.handle_random_start(MagicMock())
    skill.schedule_event.reset_mock()
    skill._handle_random_fart()
    skill.play_audio.assert_called_once()
    skill.schedule_event.assert_called_once()


def test_random_event_after_stop_does_nothing(skill):
    skill.handle_random_start(MagicMock())
    skill.handle_random_stop(MagicMock())
    skill.schedule_event.reset_mock()
    skill._handle_random_fart()
    skill.play_audio.assert_not_called()
    skill.schedule_event.assert_not_called()


def test_random_stop_when_running(skill):
    skill.handle_random_start(MagicMock())
    skill.speak_dialog.reset_mock()
    skill.handle_random_stop(MagicMock())
    assert not skill.random_mode
    skill.cancel_scheduled_event.assert_called_with(fart_skill.RANDOM_EVENT_NAME)
    skill.speak_dialog.assert_called_once_with("random_stopped")


def test_random_stop_when_not_running(skill):
    skill.handle_random_stop(MagicMock())
    skill.speak_dialog.assert_called_once_with("random_not_running")


def test_global_stop_only_claims_while_random_mode(skill):
    assert skill.can_stop(MagicMock()) is False
    skill.handle_random_start(MagicMock())
    assert skill.can_stop(MagicMock()) is True
    skill.stop()
    assert not skill.random_mode
    assert skill.can_stop(MagicMock()) is False
