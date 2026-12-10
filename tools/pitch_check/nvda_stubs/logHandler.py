import logging


class _Log(logging.Logger):
	def debugWarning(self, *args, **kwargs):
		# The driver logs expected engine quirks (such as over-release) at this level.
		self.debug(*args, **kwargs)


log = _Log("infovox330")
log.addHandler(logging.StreamHandler())
log.setLevel(logging.WARNING)
