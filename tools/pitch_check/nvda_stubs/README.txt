Minimal stand-ins for the NVDA modules the 32-bit driver imports, just enough to run
synthDrivers32/infovox330.py outside NVDA. nvwave records audio instead of playing it, and
speech.commands reproduces NVDA's BaseProsodyCommand semantics (an offset added to the
configured value; no offset means "return to the configured value").
