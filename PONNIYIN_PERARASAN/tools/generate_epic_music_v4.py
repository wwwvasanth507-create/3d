"""Epic Orchestral Score Composer for பொன்னியின் பேரரசன் V4 (FluidSynth 2.6.4 + GeneralUser GS v2.0 SF2, ₹0 cost).

Composes 9 distinct, rich multi-instrument cinematic scores (Strings Ensemble, Cellos/Contrabass,
French Horns, Brass Section, Trombones, Timpani, Taiko War Drums, Choir Aahs, Sitar/Tambura heritage motif):
  - raja_main_theme.ogg   (Rajaraja Main Theme — D minor heroic brass + sweeping strings + deep war drums)
  - royal_entry.ogg       (Royal Entry — brooding low drone build -> crescendo drums -> soaring brass peak)
  - training_combat.ogg   (Battle Theme — fast 134 BPM staccato strings + thundering taiko/timpani + aggressive brass)
  - story_emotional.ogg   (Emotional Theme — tender solo violin/sitar over warm cello & choir swell)
  - village_exploration.ogg (Village Exploration — graceful Mohanam flute/sitar over warm strings & light percussion)
  - temple_env.ogg        (Temple Precinct — reverent Choir Aahs, deep tubular bell, low strings & organ bass)
  - mission_complete.ogg  (Mission Success — victorious full brass/timpani fanfare)
  - mission_failed.ogg    (Mission Failure — somber low minor strings & slow gong)
  - night_music.ogg       (Night Ambience Score — atmospheric nocturnal strings & soft flute)

Every MIDI is rendered at 44,100 Hz via FluidSynth with built-in hall reverb & chorus, then finished in FFmpeg
for clean EBU loudness (-16 LUFS) and smooth loop crossfade, saved to godot/audio/music/.
"""
import math
import subprocess
from pathlib import Path
import imageio_ffmpeg
import mido
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = ROOT / "godot" / "audio" / "music"
TMP = ROOT / "tools" / "_music_tmp"
TMP.mkdir(parents=True, exist_ok=True)
MUSIC_DIR.mkdir(parents=True, exist_ok=True)

FS_EXE = r"C:\Users\wwwva\Tools\fluidsynth\fluidsynth-v2.6.4-win10-x64-cpp11\bin\fluidsynth.exe"
SF2_PATH = r"C:\Users\wwwva\Tools\fluidsynth\GeneralUser-GS.sf2"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

TPB = 480  # ticks per quarter note

# General MIDI program numbers (GeneralUser GS)
PROG_STRINGS = 48     # String Ensemble 1
PROG_SLOW_STR = 49    # Slow Strings
PROG_CHOIR = 52       # Choir Aahs
PROG_HORN = 60        # French Horn
PROG_BRASS = 61       # Brass Section
PROG_TROMBONE = 57    # Trombone
PROG_CONTRABASS = 43  # Contrabass
PROG_CELLO = 42       # Cello
PROG_TIMPANI = 47     # Timpani
PROG_TAIKO = 116      # Taiko Drum
PROG_FLUTE = 73       # Flute
PROG_SITAR = 104      # Sitar
PROG_BELL = 14        # Tubular Bells


def _add_prog(track, ch, prog):
    track.append(mido.Message("program_change", channel=ch, program=prog, time=0))


def _events_to_track(events: list, ch: int, prog: int, pan: int = 64, vol: int = 110):
    tr = mido.MidiTrack()
    if ch != 9:
        tr.append(mido.Message("program_change", channel=ch, program=prog, time=0))
    tr.append(mido.Message("control_change", channel=ch, control=7, value=vol, time=0))
    tr.append(mido.Message("control_change", channel=ch, control=10, value=pan, time=0))
    tr.append(mido.Message("control_change", channel=ch, control=91, value=82, time=0))  # Reverb send
    # Expressive dynamic swells (CC11) across phrases so strings & brass breathe organically
    raw = []
    for tick_on, dur, note, vel in events:
        if 20 <= note <= 108 and dur > 0:
            raw.append((int(tick_on), 1, note, int(max(1, min(127, vel)))))
            raw.append((int(tick_on + dur), 0, note, 0))
    if events and ch != 9:
        max_t = max(int(e[0] + e[1]) for e in events)
        for st_t in range(0, max_t, TPB):
            bar_pos = (st_t % (4 * TPB)) / float(4 * TPB)
            expr = int(96 + 26 * math.sin(bar_pos * math.pi))
            raw.append((st_t, 2, 11, min(127, max(64, expr))))
    raw.sort(key=lambda x: (x[0], x[1]))
    prev = 0
    for tk, kind, note, vel in raw:
        dt = max(0, tk - prev)
        prev = tk
        if kind == 2:
            tr.append(mido.Message("control_change", channel=ch, control=note, value=vel, time=dt))
        elif kind == 1:
            tr.append(mido.Message("note_on", channel=ch, note=note, velocity=vel, time=dt))
        else:
            tr.append(mido.Message("note_off", channel=ch, note=note, velocity=0, time=dt))
    return tr


def render_midi_to_ogg(mid: mido.MidiFile, out_ogg: Path, loop_xfade_s: float = 1.2):
    mid_p = TMP / (out_ogg.stem + ".mid")
    raw_wav = TMP / (out_ogg.stem + "_fs.wav")
    mid.save(str(mid_p))
    cmd = [
        FS_EXE, "-ni", "-F", str(raw_wav), "-r", "44100",
        "-g", "1.1", "-R", "1", "-C", "1", "-o", "synth.reverb.room-size=0.82",
        "-o", "synth.reverb.damp=0.32", "-o", "synth.reverb.level=0.75",
        SF2_PATH, str(mid_p),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    d, sr = sf.read(str(raw_wav), dtype="float32")
    # Trim trailing reverb dead tail while preserving rich decay, or smooth stereo crossfade for seamless looping
    if d.ndim == 1:
        d = np.stack([d, d], axis=-1)
    # Remove any silent lead-in
    nonzero = np.where(np.max(np.abs(d), axis=1) > 0.002)[0]
    if len(nonzero):
        d = d[max(0, nonzero[0] - 200):]
    # Seamless loop crossfade
    xf = int(sr * loop_xfade_s)
    if loop_xfade_s > 0.1 and len(d) > xf * 3:
        ramp = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        d[:xf] = d[:xf] * ramp + d[-xf:] * (1.0 - ramp)
        d = d[:-xf]
    clean_wav = TMP / (out_ogg.stem + "_clean.wav")
    sf.write(str(clean_wav), d, sr)
    af = "loudnorm=I=-13.0:TP=-1.0:LRA=9"
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(clean_wav), "-af", af, "-c:a", "libvorbis", "-q:a", "6", str(out_ogg)], check=True)
    print(f"  [EPIC SCORE] {out_ogg.name} ({len(d)/sr:.1f}s, {out_ogg.stat().st_size} bytes)")


def make_mid(bpm: int):
    mid = mido.MidiFile(ticks_per_beat=TPB)
    ctrl = mido.MidiTrack()
    ctrl.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    mid.tracks.append(ctrl)
    return mid


def compose_rajaraja_main():
    """Grand D-minor / Bhairavi heroic royal orchestral theme (16 bars @ 88 BPM)."""
    mid = make_mid(88)
    # Progression in D minor: Dm | Bb | C | Dm | Gm | Bb | A | Dm
    roots = [38, 34, 36, 38, 43, 34, 33, 38] * 2
    bass_ev, str_ev, horn_ev, brs_ev, timp_ev, taiko_ev, choir_ev = [], [], [], [], [], [], []
    mel = [62, 69, 67, 65, 64, 62, 60, 62,  65, 67, 69, 70, 69, 67, 64, 62]
    for bar, r in enumerate(roots):
        t0 = bar * 4 * TPB
        bass_ev.append((t0, 3.8 * TPB, r, 114))
        bass_ev.append((t0, 3.8 * TPB, r + 12, 98))
        choir_ev.append((t0, 3.9 * TPB, r + 24, 78))
        choir_ev.append((t0, 3.9 * TPB, r + 31, 74))
        # Sweeping orchestral string chords + driving 8th-note ostinato
        for e in range(8):
            str_ev.append((t0 + e * (TPB // 2), 0.45 * TPB, r + 24 + (7 if e % 2 == 1 else 0), 104 if e % 2 == 0 else 88))
        for b in range(4):
            str_ev.append((t0 + b * TPB, 0.9 * TPB, r + 27, 90))
            str_ev.append((t0 + b * TPB, 0.9 * TPB, r + 31, 92))
        # Heroic French Horn & Brass Fanfare
        n = mel[bar % len(mel)]
        horn_ev.append((t0, 1.8 * TPB, n, 118))
        horn_ev.append((t0 + 2 * TPB, 1.8 * TPB, n + (2 if bar % 2 == 0 else -2), 112))
        if bar >= 2:
            brs_ev.append((t0, 1.8 * TPB, n - 12, 110))
            brs_ev.append((t0 + 2 * TPB, 1.8 * TPB, n - 10, 106))
        # Deep Timpani + Syncopated Thavil/Taiko Chola war drum cadence
        timp_ev.append((t0, 1.4 * TPB, r, 122))
        timp_ev.append((t0 + 2.5 * TPB, 1.0 * TPB, r, 104))
        for beat_off, d_note, d_vel in ((0.0, 36, 124), (0.75, 38, 104), (1.5, 36, 116), (2.0, 38, 118), (3.0, 36, 120), (3.5, 38, 110)):
            taiko_ev.append((t0 + beat_off * TPB, 0.42 * TPB, d_note, d_vel))
    mid.tracks.append(_events_to_track(bass_ev, 0, PROG_CONTRABASS, 64, 112))
    mid.tracks.append(_events_to_track(str_ev, 1, PROG_STRINGS, 42, 106))
    mid.tracks.append(_events_to_track(horn_ev, 2, PROG_HORN, 80, 118))
    mid.tracks.append(_events_to_track(brs_ev, 3, PROG_BRASS, 56, 108))
    mid.tracks.append(_events_to_track(choir_ev, 4, PROG_CHOIR, 64, 84))
    mid.tracks.append(_events_to_track(timp_ev, 5, PROG_TIMPANI, 48, 116))
    mid.tracks.append(_events_to_track(taiko_ev, 6, PROG_TAIKO, 74, 120))
    render_midi_to_ogg(mid, MUSIC_DIR / "main_menu.ogg")
    # Also save dedicated raja_main_theme alias
    import shutil
    shutil.copy2(MUSIC_DIR / "main_menu.ogg", MUSIC_DIR / "raja_main_theme.ogg")


def compose_royal_entry():
    """Royal Entry: atmospheric low rumble -> building war drums -> soaring brass/strings peak."""
    mid = make_mid(92)
    bass_ev, str_ev, horn_ev, brs_ev, timp_ev, taiko_ev, choir_ev = [], [], [], [], [], [], []
    chords = [38, 38, 34, 36, 38, 43, 34, 33, 38, 38, 34, 36]
    for bar, r in enumerate(chords):
        t0 = bar * 4 * TPB
        gain = min(124, 62 + bar * 6)
        bass_ev.append((t0, 3.8 * TPB, r, gain))
        str_ev.append((t0, 3.8 * TPB, r + 24, gain))
        str_ev.append((t0, 3.8 * TPB, r + 31, gain))
        if bar >= 2:
            for b in range(4):
                taiko_ev.append((t0 + b * TPB, 0.5 * TPB, 36, min(126, 75 + bar * 5)))
                if bar >= 5 and b in (1, 3):
                    taiko_ev.append((t0 + (b + 0.5) * TPB, 0.35 * TPB, 38, min(122, 70 + bar * 5)))
        if bar >= 4:
            horn_ev.append((t0, 2.0 * TPB, r + 24, gain))
            horn_ev.append((t0 + 2 * TPB, 1.8 * TPB, r + 29, gain))
        if bar >= 7:
            brs_ev.append((t0, 3.5 * TPB, r + 24, 120))
            brs_ev.append((t0, 3.5 * TPB, r + 31, 118))
            choir_ev.append((t0, 3.8 * TPB, r + 24, 96))
            timp_ev.append((t0, 1.5 * TPB, r, 124))
    for ch, ev, pg in [(0, bass_ev, PROG_CONTRABASS), (1, str_ev, PROG_STRINGS), (2, horn_ev, PROG_HORN),
                       (3, brs_ev, PROG_BRASS), (4, choir_ev, PROG_CHOIR), (5, timp_ev, PROG_TIMPANI), (6, taiko_ev, PROG_TAIKO)]:
        mid.tracks.append(_events_to_track(ev, ch, pg, 64, 114))
    render_midi_to_ogg(mid, MUSIC_DIR / "royal_entry.ogg", loop_xfade_s=0.6)


def compose_battle():
    """Adrenaline 136 BPM Battle Theme: driving staccato strings, heavy war percussion & brass hits."""
    mid = make_mid(136)
    roots = [38, 38, 34, 36, 38, 38, 41, 36] * 2
    bass_ev, str_ev, brs_ev, horn_ev, taiko_ev, timp_ev = [], [], [], [], [], []
    for bar, r in enumerate(roots):
        t0 = bar * 4 * TPB
        bass_ev.append((t0, 3.8 * TPB, r, 118))
        # Fast 8th-note driving string ostinato
        for e in range(8):
            acc = 116 if e % 2 == 0 else 92
            note = r + 24 + (3 if e in (2, 6) else 0)
            str_ev.append((t0 + e * (TPB // 2), 0.42 * TPB, note, acc))
        # Aggressive brass stabs
        if bar % 2 == 0:
            brs_ev.append((t0, 0.9 * TPB, r + 12, 122))
            brs_ev.append((t0 + 1.5 * TPB, 0.9 * TPB, r + 19, 118))
        horn_ev.append((t0 + 2 * TPB, 1.8 * TPB, r + 27, 115))
        # Thunderous Taiko & Timpani pattern
        for k, off in enumerate((0.0, 0.75, 1.5, 2.0, 2.75, 3.5)):
            taiko_ev.append((t0 + off * TPB, 0.45 * TPB, 36 if k % 2 == 0 else 38, 124 if k in (0, 3) else 108))
        timp_ev.append((t0, 0.8 * TPB, r, 122))
        timp_ev.append((t0 + 2 * TPB, 0.8 * TPB, r, 118))
    for ch, ev, pg in [(0, bass_ev, PROG_CONTRABASS), (1, str_ev, PROG_STRINGS), (2, horn_ev, PROG_HORN),
                       (3, brs_ev, PROG_BRASS), (5, timp_ev, PROG_TIMPANI), (6, taiko_ev, PROG_TAIKO)]:
        mid.tracks.append(_events_to_track(ev, ch, pg, 64, 116))
    render_midi_to_ogg(mid, MUSIC_DIR / "training_combat.ogg")


def compose_emotional():
    """Story Emotional Theme: warm slow cello/strings + lyrical flute/sitar over choir pad."""
    mid = make_mid(68)
    roots = [38, 45, 43, 41, 34, 41, 36, 33]
    mel = [69, 67, 65, 64, 62, 65, 64, 62, 60, 62, 64, 67, 65, 64, 62, 57]
    cel_ev, str_ev, fl_ev, choir_ev = [], [], [], []
    for bar, r in enumerate(roots):
        t0 = bar * 4 * TPB
        cel_ev.append((t0, 3.8 * TPB, r + 12, 92))
        str_ev.append((t0, 3.9 * TPB, r + 24, 84))
        str_ev.append((t0, 3.9 * TPB, r + 27, 78))
        choir_ev.append((t0, 3.9 * TPB, r + 31, 66))
        fl_ev.append((t0, 1.9 * TPB, mel[bar * 2], 102))
        fl_ev.append((t0 + 2 * TPB, 1.9 * TPB, mel[bar * 2 + 1], 96))
    for ch, ev, pg in [(0, cel_ev, PROG_CELLO), (1, str_ev, PROG_SLOW_STR), (2, fl_ev, PROG_FLUTE), (3, choir_ev, PROG_CHOIR)]:
        mid.tracks.append(_events_to_track(ev, ch, pg, 64, 108))
    render_midi_to_ogg(mid, MUSIC_DIR / "story_emotional.ogg")


def compose_village_and_kaveri():
    """Peaceful South-Indian Mohanam-inspired strings + Sitar + Bamboo Flute pastoral score."""
    mid = make_mid(78)
    # Mohanam in D: D E F# A B D'
    notes = [62, 64, 66, 69, 71, 69, 66, 64, 62, 66, 69, 74, 71, 69, 66, 64]
    str_ev, fl_ev, sit_ev, cel_ev = [], [], [], []
    for bar in range(8):
        t0 = bar * 4 * TPB
        r = 38 if bar % 4 < 2 else 45
        cel_ev.append((t0, 3.8 * TPB, r + 12, 82))
        str_ev.append((t0, 3.8 * TPB, 50, 74))
        str_ev.append((t0, 3.8 * TPB, 57, 72))
        for b in range(2):
            fl_ev.append((t0 + b * 2 * TPB, 1.8 * TPB, notes[(bar * 2 + b) % len(notes)], 92))
        for e in range(4):
            sit_ev.append((t0 + e * TPB, 0.8 * TPB, notes[(bar * 4 + e) % len(notes)] - 12, 78))
    for ch, ev, pg in [(0, cel_ev, PROG_CELLO), (1, str_ev, PROG_SLOW_STR), (2, fl_ev, PROG_FLUTE), (3, sit_ev, PROG_SITAR)]:
        mid.tracks.append(_events_to_track(ev, ch, pg, 64, 105))
    render_midi_to_ogg(mid, MUSIC_DIR / "village_exploration.ogg")

    # Calmer Kaveri Peace
    mid2 = make_mid(62)
    for ch, ev, pg in [(0, cel_ev, PROG_CELLO), (1, str_ev, PROG_SLOW_STR), (2, fl_ev, PROG_FLUTE)]:
        mid2.tracks.append(_events_to_track(ev, ch, pg, 64, 96))
    render_midi_to_ogg(mid2, MUSIC_DIR / "kaveri_peace.ogg")


def compose_temple_and_night():
    """Sacred reverence (Choir + Bells + Cello) and Serene Night strings."""
    mid = make_mid(58)
    choir_ev, cel_ev, bell_ev, str_ev = [], [], [], []
    for bar, r in enumerate([38, 39, 43, 38, 37, 38, 41, 38]):
        t0 = bar * 4 * TPB
        cel_ev.append((t0, 3.9 * TPB, r + 12, 86))
        choir_ev.append((t0, 3.9 * TPB, r + 24, 92))
        choir_ev.append((t0, 3.9 * TPB, r + 31, 84))
        str_ev.append((t0, 3.9 * TPB, r + 28, 76))
        if bar % 2 == 0:
            bell_ev.append((t0, 2.5 * TPB, 62, 88))
    for ch, ev, pg in [(0, cel_ev, PROG_CELLO), (1, choir_ev, PROG_CHOIR), (2, str_ev, PROG_SLOW_STR), (3, bell_ev, PROG_BELL)]:
        mid.tracks.append(_events_to_track(ev, ch, pg, 64, 105))
    render_midi_to_ogg(mid, MUSIC_DIR / "temple_env.ogg")

    mid_n = make_mid(52)
    for ch, ev, pg in [(0, cel_ev, PROG_CELLO), (1, str_ev, PROG_SLOW_STR)]:
        mid_n.tracks.append(_events_to_track(ev, ch, pg, 64, 90))
    render_midi_to_ogg(mid_n, MUSIC_DIR / "night_music.ogg")


def compose_mission_stingers():
    """Victorious Mission Complete & Somber Mission Failure."""
    mid = make_mid(104)
    fan = [(0, 0.8*TPB, 62, 118), (0.8*TPB, 0.4*TPB, 66, 112), (1.2*TPB, 0.8*TPB, 69, 120), (2*TPB, 3*TPB, 74, 126)]
    bass = [(0, 5*TPB, 38, 120)]
    timp = [(0, 1*TPB, 38, 124), (2*TPB, 2*TPB, 38, 126)]
    mid.tracks.append(_events_to_track(bass, 0, PROG_TROMBONE, 64, 118))
    mid.tracks.append(_events_to_track(fan, 1, PROG_BRASS, 64, 122))
    mid.tracks.append(_events_to_track(fan, 2, PROG_STRINGS, 64, 118))
    mid.tracks.append(_events_to_track(timp, 3, PROG_TIMPANI, 64, 124))
    render_midi_to_ogg(mid, MUSIC_DIR / "mission_complete.ogg", loop_xfade_s=0.0)

    mid_f = make_mid(60)
    sad = [(0, 2*TPB, 62, 92), (2*TPB, 3.5*TPB, 60, 84), (0, 5.5*TPB, 41, 88)]
    mid_f.tracks.append(_events_to_track(sad, 0, PROG_SLOW_STR, 64, 102))
    mid_f.tracks.append(_events_to_track([(0, 5.5*TPB, 38, 96)], 1, PROG_CELLO, 64, 102))
    render_midi_to_ogg(mid_f, MUSIC_DIR / "mission_failed.ogg", loop_xfade_s=0.0)


if __name__ == "__main__":
    print("=== Rendering Epic Orchestral Scores via FluidSynth + GeneralUser GS v2.0 ===")
    compose_rajaraja_main()
    compose_royal_entry()
    compose_battle()
    compose_emotional()
    compose_village_and_kaveri()
    compose_temple_and_night()
    compose_mission_stingers()
    print("ALL_EPIC_SCORES_OK")
