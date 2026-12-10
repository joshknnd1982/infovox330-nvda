class _ExtensionPoint:
	def __init__(self):
		self._handlers = []

	def register(self, handler):
		self._handlers.append(handler)

	def notify(self, **kwargs):
		for handler in list(self._handlers):
			handler(**kwargs)


synthIndexReached = _ExtensionPoint()
synthDoneSpeaking = _ExtensionPoint()


def isDebugForSynthDriver():
	return False


class VoiceInfo:
	def __init__(self, id, displayName, language=None):
		self.id = id
		self.displayName = displayName
		self.language = language


class _Setting:
	def __init__(self, id):
		self.id = id


class SynthDriver:
	"""The parts of NVDA's SynthDriver the Infovox driver relies on, including the
	_get_x/_set_x property dispatch that AutoPropertyObject provides in NVDA."""

	supportedSettings = []

	@classmethod
	def VoiceSetting(cls):
		return _Setting("voice")

	@classmethod
	def RateSetting(cls):
		return _Setting("rate")

	@classmethod
	def PitchSetting(cls):
		return _Setting("pitch")

	@classmethod
	def VolumeSetting(cls):
		return _Setting("volume")

	def isSupported(self, name):
		return any(s.id == name for s in self.supportedSettings)

	@classmethod
	def _paramToPercent(cls, current, min, max):
		return round(float(current - min) / (max - min) * 100)

	@classmethod
	def _percentToParam(cls, percent, min, max):
		return round(float(percent) / 100 * (max - min) + min)

	def __setattr__(self, name, value):
		setter = getattr(type(self), "_set_" + name, None)
		if setter and not name.startswith("_"):
			setter(self, value)
		else:
			object.__setattr__(self, name, value)

	def __getattr__(self, name):
		getter = getattr(type(self), "_get_" + name, None)
		if getter and not name.startswith("_"):
			return getter(self)
		raise AttributeError(name)
