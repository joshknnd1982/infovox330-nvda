"""Records the audio the driver would play, and reports every chunk as played at once."""
import threading

WAVE_FORMAT_PCM = 1
captured = bytearray()
lock = threading.Lock()
format = None  # (channels, samplesPerSec, bitsPerSample) once the engine has set it


class WavePlayer:
	def __init__(self, channels, samplesPerSec, bitsPerSample, outputDevice=None, **kwargs):
		global format
		format = (channels, samplesPerSec, bitsPerSample)

	def setVolume(self, **kwargs):
		pass

	def feed(self, data, size=None, onDone=None):
		if data:
			with lock:
				captured.extend(data)
		if onDone:
			onDone()

	def pause(self, switch):
		pass

	def stop(self):
		pass

	def idle(self):
		pass
