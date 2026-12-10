"""Measure the Infovox 330 driver's pitch behaviour outside NVDA.

Runs the add-on's real 32-bit driver (synthDrivers32/infovox330.py) against the real engine,
with small stand-ins for the NVDA modules it imports, and measures the pitch of the speech
it produces.

check (default)
    For each voice, compare speech at the configured pitch with the same speech after an
    NVDA-style capital letter (pitch raised for the letter, then restored). They should
    match. Issue #1 was the restored pitch coming out about 9 percent low on the male
    voices. Exits 1 if any voice is off by more than --tolerance percent.

calibrate
    Sweep ITTSAttributes::PitchSet and the inline \\Pit=\\ tag across the engine's range
    and print, for each PitchSet value, the tag value that sounds the same. The output is
    the _PITCH_TAG_EQUIVALENTS table in the driver.

Needs 32-bit Python 3.11 or later, because the engine is a 32-bit DLL, with comtypes and
numpy installed:

    py -3.14-32 -m venv .venv32
    .venv32\\Scripts\\python -m pip install comtypes numpy
    .venv32\\Scripts\\python tools\\pitch_check\\pitch_check.py
    .venv32\\Scripts\\python tools\\pitch_check\\pitch_check.py calibrate --voices Larry,Lucy,Ingmar

The engine writes _infovox_host.log beside the driver, which .gitignore already covers.
"""

import argparse
import os
import struct
import sys
import threading
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEXT = "mama lima nina mona lena"  # mostly voiced in every language, so pitch tracks well
CAP_PITCH_CHANGE = 30  # NVDA's default "capital pitch change percentage"


def load_driver(driverDir):
	if struct.calcsize("P") != 4:
		sys.exit("This needs 32-bit Python: the Infovox engine is a 32-bit DLL.")
	sys.dont_write_bytecode = True
	sys.path.insert(0, os.path.join(HERE, "nvda_stubs"))
	sys.path.insert(1, os.path.abspath(driverDir))
	import infovox330

	return infovox330


class Rig:
	"""One driver instance, speaking into the recording nvwave stand-in."""

	def __init__(self, drv):
		import nvwave
		import config
		import speech.commands
		import synthDriverHandler

		self.nvwave = nvwave
		self.config = config
		self.drv = drv
		self._done = threading.Event()
		synthDriverHandler.synthDoneSpeaking.register(lambda synth: self._done.set())
		self.synth = drv.SynthDriver()
		speech.commands.synth = self.synth
		self.voices = self.synth._getAvailableVoices()

	def selectVoice(self, voiceName):
		"""Switch voice the way NVDA does on first use: the pitch it starts at becomes the
		configured pitch."""
		matches = [k for k, v in self.voices.items() if v.displayName.startswith(voiceName + " ")]
		if not matches:
			names = ", ".join(v.displayName.split(" ")[0] for v in self.voices.values())
			sys.exit(f"No voice called {voiceName!r}. Voices: {names}")
		self.synth.voice = matches[0]
		self.voiceName = self.voices[matches[0]].displayName
		self.pitchPercent = self.synth.pitch
		self.config.conf["speech"]["infovox330"]["pitch"] = self.pitchPercent
		self.speak([TEXT])  # the first utterance after selecting a voice runs long

	def _drain(self, quiet=0.3):
		last = -1
		while True:
			with self.nvwave.lock:
				n = len(self.nvwave.captured)
			if n == last:
				return
			last = n
			time.sleep(quiet)

	def _record(self, send, timeout=15):
		self._drain()
		with self.nvwave.lock:
			self.nvwave.captured.clear()
		self._done.clear()
		send()
		self._done.wait(timeout)
		self._drain(0.2)
		with self.nvwave.lock:
			return bytes(self.nvwave.captured), self.nvwave.format[1]

	def speak(self, sequence):
		"""Speak an NVDA speech sequence through the driver, return (pcm, sampleRate)."""
		from speech.commands import IndexCommand

		return self._record(lambda: self.synth.speak(list(sequence) + [IndexCommand(9999)]))

	def speakTagged(self, text):
		"""Send already-tagged text straight to the engine, bypassing the driver."""
		drv, synth = self.drv, self.synth

		def send():
			synth._finalIndex = 9999
			synth._bookmarkLists.append(deque([9999]))
			synth._ttsCentral.TextData(
				drv.VOICECHARSET.CHARSET_TEXT,
				drv.TTSDATAFLAG_TAGGED,
				drv.TextSDATA(text + "\\mrk=9999\\\\PAU=1\\"),
				synth._bufSinkPtr,
				drv.ITTSBufNotifySink._iid_,
			)

		return self._record(send)

	def terminate(self):
		self.synth.terminate()


def f0_track(pcm, rate):
	"""Per-frame fundamental frequency in Hz (NaN where unvoiced), by normalised
	autocorrelation with parabolic peak interpolation."""
	import numpy as np

	x = np.frombuffer(pcm[: len(pcm) // 2 * 2], dtype="<i2").astype(float)
	frame, hop = int(rate * 0.03), int(rate * 0.005)
	lo, hi = int(rate / 450), int(rate / 45)
	out = []
	for s in range(0, len(x) - frame - hi, hop):
		seg = x[s : s + frame] - x[s : s + frame].mean()
		energy = np.dot(seg, seg)
		if energy / frame < 2e5:
			out.append(np.nan)
			continue
		ac = np.correlate(x[s : s + frame + hi] - x[s : s + frame].mean(), seg, mode="valid")[: hi + 1]
		ac = ac / energy
		k = lo + int(np.argmax(ac[lo:hi]))
		if ac[k] < 0.7 or k + 1 > hi:
			out.append(np.nan)
			continue
		a, b, c = ac[k - 1], ac[k], ac[k + 1]
		out.append(rate / (k + 0.5 * (a - c) / (a - 2 * b + c)))
	return np.array(out)


def median_f0(pcm, rate):
	"""Median F0 over voiced frames. The median shrugs off the octave errors that
	autocorrelation makes on a few frames, which a mean does not."""
	import numpy as np

	track = f0_track(pcm, rate)
	voiced = track[~np.isnan(track)]
	return float(np.median(voiced)) if len(voiced) >= 10 else float("nan")


def check(drv, voices, repeats, tolerance):
	from speech.commands import CharacterModeCommand, PitchCommand
	import numpy as np

	capital = [
		PitchCommand(offset=CAP_PITCH_CHANGE),
		CharacterModeCommand(True),
		"A",
		CharacterModeCommand(False),
		PitchCommand(),
	]
	failed = False
	rig = Rig(drv)
	for name in voices:
		rig.selectVoice(name)
		normal, after = [], []
		for _ in range(repeats):
			rig.synth.pitch = rig.pitchPercent  # back to the API-set pitch
			normal.append(median_f0(*rig.speak([TEXT])))
			rig.speak(capital)
			after.append(median_f0(*rig.speak([TEXT])))
		reported = rig.synth.pitch
		n, a = float(np.median(normal)), float(np.median(after))
		diff = 100 * (a / n - 1)
		bad = abs(diff) > tolerance or reported != rig.pitchPercent
		failed |= bad
		print(
			f"{'FAIL' if bad else 'ok  '} {rig.voiceName:<38} pitch {rig.pitchPercent:3d}%: "
			f"normal {n:6.1f} Hz, after a capital {a:6.1f} Hz ({diff:+.1f}%), "
			f"pitch setting reads back {reported}%",
			flush=True,
		)
	rig.terminate()
	return 1 if failed else 0


def calibrate(drv, voices):
	import numpy as np

	equivalents = {}
	rig = Rig(drv)
	for name in voices:
		rig.selectVoice(name)
		lo, hi = rig.synth._minPitch, rig.synth._maxPitch
		setF0 = {}
		for v in range(lo, hi + 1, 10):
			rig.synth._ttsAttrs.PitchSet(v)
			setF0[v] = median_f0(*rig.speakTagged(TEXT))
		tags, tagF0 = [], []
		for t in range(lo, hi + 1, 2):
			rig.synth._ttsAttrs.PitchSet(rig.synth._defaultPitch)
			f = median_f0(*rig.speakTagged(f"\\Pit={t}\\{TEXT}"))
			if not np.isnan(f):
				tags.append(t)
				tagF0.append(f)
		# Monotone in log F0, so the tag giving a PitchSet value's F0 can be interpolated.
		logF0 = np.maximum.accumulate(np.log2(tagF0))
		print(f"{rig.voiceName}:", flush=True)
		for v, f in setF0.items():
			if np.isnan(f) or not logF0[0] <= np.log2(f) <= logF0[-1]:
				print(f"  PitchSet({v:3d}) {f:6.1f} Hz: no tag in range")
				continue
			t = float(np.interp(np.log2(f), logF0, tags))
			equivalents.setdefault(v, []).append(t)
			print(f"  PitchSet({v:3d}) {f:6.1f} Hz = \\Pit={t:5.1f}\\")
	rig.terminate()
	print("\nAveraged over all voices; spread is the largest disagreement between voices.")
	print("_PITCH_TAG_EQUIVALENTS = (")
	for v, ts in sorted(equivalents.items()):
		print(f"\t({v}, {np.mean(ts):.1f}),  # spread {max(ts) - min(ts):.1f}")
	print(")")
	return 0


def main():
	global TEXT
	parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
	parser.add_argument("mode", nargs="?", choices=("check", "calibrate"), default="check")
	parser.add_argument(
		"--driver",
		default=os.path.join(REPO, "addon", "infovox330", "synthDrivers32"),
		help="the synthDrivers32 folder to test (default: the one in this repository)",
	)
	parser.add_argument(
		"--voices",
		default="Larry,Lucy,Ingmar,AnnMarie",
		help="comma-separated voice names (default: %(default)s)",
	)
	parser.add_argument("--repeats", type=int, default=3, help="renders per measurement (check)")
	parser.add_argument("--text", default=TEXT, help="what to speak (default: %(default)r)")
	parser.add_argument(
		"--tolerance",
		type=float,
		default=3.0,
		help="largest acceptable pitch difference in percent (check; default %(default)s)",
	)
	args = parser.parse_args()
	TEXT = args.text
	drv = load_driver(args.driver)
	voices = [v.strip() for v in args.voices.split(",") if v.strip()]
	if args.mode == "calibrate":
		return calibrate(drv, voices)
	return check(drv, voices, args.repeats, args.tolerance)


if __name__ == "__main__":
	sys.exit(main())
