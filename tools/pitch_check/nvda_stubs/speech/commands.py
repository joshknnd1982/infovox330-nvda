"""NVDA's speech commands, reduced to what the driver uses. The prosody semantics match
NVDA 2026.3: newValue is the configured value plus the offset, unclamped."""
import config

synth = None  # set by the caller; stands in for synthDriverHandler.getSynth()


class SpeechCommand:
	pass


class SynthCommand(SpeechCommand):
	pass


class IndexCommand(SynthCommand):
	def __init__(self, index):
		self.index = index


class CharacterModeCommand(SynthCommand):
	def __init__(self, state):
		self.state = state


class BreakCommand(SynthCommand):
	def __init__(self, time=0):
		self.time = time


class SynthParamCommand(SynthCommand):
	isDefault = False


class BaseProsodyCommand(SynthParamCommand):
	settingName = None

	def __init__(self, offset=0, multiplier=1):
		self._offset = offset
		self._multiplier = multiplier
		self.isDefault = offset == 0 and multiplier == 1

	@property
	def defaultValue(self):
		return config.conf["speech"][synth.name][self.settingName]

	@property
	def newValue(self):
		if self._offset != 0:
			return self.defaultValue + self._offset
		if self._multiplier != 1:
			return int(self.defaultValue * self._multiplier)
		return self.defaultValue


class PitchCommand(BaseProsodyCommand):
	settingName = "pitch"


class VolumeCommand(BaseProsodyCommand):
	settingName = "volume"


class RateCommand(BaseProsodyCommand):
	settingName = "rate"
