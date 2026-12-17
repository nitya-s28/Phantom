"""Sound effects, synthesised in code (no audio files needed).

If no audio device exists, or anything goes wrong while building the sounds, the
Audio object simply becomes silent - the game never crashes because of sound."""
import array
import math
import random

import pygame


# ----------------------------------------------------------------------------
# tiny synthesiser: every function returns a list of floats in -1..1
# ----------------------------------------------------------------------------
def _wave(kind, phase):
    if kind == "sine":
        return math.sin(phase)
    frac = (phase / (2 * math.pi)) % 1.0
    if kind == "tri":
        return 4 * abs(frac - 0.5) - 1
    if kind == "saw":
        return 2 * frac - 1
    return 1.0 if frac < 0.5 else -1.0            # square


def _tone(rate, f0, dur, vol=0.5, decay=5.0, wave="sine", f1=None, tremolo=0.0, attack=0.004):
    n, out, phase = int(rate * dur), [], 0.0
    for i in range(n):
        t = i / rate
        f = f0 if f1 is None else f0 + (f1 - f0) * (i / n)
        phase += 2 * math.pi * f / rate
        env = min(1.0, t / attack) * math.exp(-decay * t)
        trem = 1.0 - tremolo + tremolo * math.sin(2 * math.pi * 11 * t)
        out.append(_wave(wave, phase) * vol * env * trem)
    return out


def _noise(rate, dur, vol=0.5, decay=8.0, smooth=0.0, seed=1):
    rng, n, y, out = random.Random(seed), int(rate * dur), 0.0, []
    for i in range(n):
        y += (rng.uniform(-1, 1) - y) * (1.0 - smooth)        # one-pole low-pass
        out.append(y * vol * math.exp(-decay * i / rate))
    return out


def _mix(rate, parts, length):
    out = [0.0] * int(rate * length)
    for offset, buf in parts:
        start = int(rate * offset)
        for i, s in enumerate(buf):
            if start + i < len(out):
                out[start + i] += s
    return out


class Audio:
    # base volume of each sound (0..1)
    VOLUMES = {"pickup": 0.7, "unlock": 0.8, "caught": 0.9, "win": 0.8, "heart": 0.9,
               "wake": 0.7, "step1": 0.35, "step2": 0.35, "click": 0.5, "drone": 0.22}

    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        self._ambient_wanted = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            info = pygame.mixer.get_init()
            if info is None or abs(info[1]) != 16:
                return
            self.rate, _, self.channels = info
            self._build()
            self.enabled = True
        except Exception:         # sound is optional: never let it break the game
            self.enabled = False

    # -- building -----------------------------------------------------------------
    def _snd(self, buf):
        pcm = array.array("h", (int(max(-1.0, min(1.0, s)) * 30000) for s in buf))
        if self.channels > 1:                              # duplicate mono -> N channels
            pcm = array.array("h", (v for v in pcm for _ in range(self.channels)))
        return pygame.mixer.Sound(buffer=pcm.tobytes())

    def _build(self):
        r = self.rate
        S = self.sounds
        # card pickup: bright rising arpeggio
        S["pickup"] = self._snd(_mix(r, [(0.00, _tone(r, 660, 0.25, 0.4, 9, "tri")),
                                         (0.07, _tone(r, 880, 0.25, 0.4, 9, "tri")),
                                         (0.14, _tone(r, 1320, 0.35, 0.4, 7, "tri")),
                                         (0.14, _tone(r, 1760, 0.30, 0.15, 9))], 0.6))
        # exit unlocked: rising sweep + warm chord + low boom
        S["unlock"] = self._snd(_mix(r, [(0.0, _tone(r, 180, 0.6, 0.25, 2.0, "saw", f1=720)),
                                         (0.45, _tone(r, 440, 1.1, 0.25, 3.0, "tri")),
                                         (0.45, _tone(r, 554, 1.1, 0.25, 3.0, "tri")),
                                         (0.45, _tone(r, 659, 1.1, 0.25, 3.0, "tri")),
                                         (0.0, _tone(r, 50, 0.8, 0.5, 4.0))], 1.6))
        # caught: noise burst + falling growl
        S["caught"] = self._snd(_mix(r, [(0.0, _noise(r, 0.5, 0.7, 7.0, 0.3)),
                                         (0.0, _tone(r, 320, 1.2, 0.5, 2.5, "saw", f1=35)),
                                         (0.0, _tone(r, 70, 1.2, 0.6, 2.0))], 1.3))
        # victory fanfare
        S["win"] = self._snd(_mix(r, [(0.00, _tone(r, 523, 0.5, 0.35, 4, "tri")),
                                      (0.14, _tone(r, 659, 0.5, 0.35, 4, "tri")),
                                      (0.28, _tone(r, 784, 0.5, 0.35, 4, "tri")),
                                      (0.42, _tone(r, 1047, 1.2, 0.35, 2.5, "tri")),
                                      (0.42, _tone(r, 523, 1.2, 0.25, 2.5, "sine"))], 1.8))
        # heartbeat: lub-dub
        def thump(f, vol):
            return [a + b for a, b in zip(_tone(r, f, 0.18, vol, 22),
                                          _tone(r, f * 2.1, 0.18, vol * 0.35, 30))]
        S["heart"] = self._snd(_mix(r, [(0.0, thump(75, 0.9)), (0.21, thump(65, 0.65))], 0.5))
        # Phantom wakes up: low rattling growl
        S["wake"] = self._snd(_mix(r, [(0.0, _tone(r, 120, 1.4, 0.45, 1.6, "saw", f1=45, tremolo=0.5)),
                                       (0.0, _noise(r, 1.0, 0.25, 3.0, 0.7))], 1.5))
        # footsteps (two variants) and UI click
        S["step1"] = self._snd(_noise(r, 0.07, 0.8, 45, 0.75, seed=3))
        S["step2"] = self._snd(_noise(r, 0.07, 0.8, 45, 0.82, seed=4))
        S["click"] = self._snd(_tone(r, 820, 0.08, 0.5, 35, "square"))
        # ambient drone: whole cycles per 4 s so the loop is seamless
        n = int(r * 4)
        drone = [0.5 * math.sin(2 * math.pi * 55 * i / r) + 0.35 * math.sin(2 * math.pi * 82.5 * i / r)
                 + 0.15 * math.sin(2 * math.pi * 110.25 * i / r) for i in range(n)]
        drone = [s * (0.7 + 0.3 * math.sin(2 * math.pi * 0.5 * i / r)) for i, s in enumerate(drone)]
        S["drone"] = self._snd(drone)

    # -- playback -----------------------------------------------------------------
    def play(self, name, volume=1.0):
        if self.enabled and not self.muted and name in self.sounds:
            snd = self.sounds[name]
            snd.set_volume(min(1.0, self.VOLUMES.get(name, 0.5) * volume))
            snd.play()

    def start_ambient(self):
        self._ambient_wanted = True
        if self.enabled and not self.muted:
            snd = self.sounds["drone"]
            snd.set_volume(self.VOLUMES["drone"])
            snd.stop()
            snd.play(loops=-1)

    def stop_ambient(self):
        self._ambient_wanted = False
        if self.enabled:
            self.sounds["drone"].fadeout(600)

    def pause(self):
        if self.enabled:
            pygame.mixer.pause()

    def resume(self):
        if self.enabled:
            pygame.mixer.unpause()

    def toggle_mute(self):
        self.muted = not self.muted
        if not self.enabled:
            return
        if self.muted:
            pygame.mixer.stop()
        elif self._ambient_wanted:
            self.start_ambient()
