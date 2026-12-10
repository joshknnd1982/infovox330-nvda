A bug-fix release. **If you use NVDA's capital pitch change, you want this one.**

## The voice no longer changes pitch after a capital letter

When NVDA reads a capital letter, it raises the pitch for that letter and then puts it back.
With Infovox 330 it did not put it back to where it was. On the male voices the speech
afterwards was lower than normal, typically by about 9 percent and by as much as 16. On the
female voices it was slightly higher instead. It stayed that way until you next changed the
pitch or the voice. This was reported in
[issue #1](https://github.com/joshknnd1982/infovox330-nvda/issues/1).

Every voice is fixed. The voice now returns to the pitch it had before the capital.
The capital itself is also raised by the amount set in NVDA, where before it overshot
slightly. Measured on all sixteen voices, speech after a capital is within 2.4 percent of
speech before it, and within 1 percent on all but two. Differences that small are below what
the ear picks out in running speech.

### What was wrong

The Infovox engine accepts pitch two ways. NVDA's pitch slider uses the engine's pitch
setting directly. The capital-letter pitch change goes as an instruction embedded in the
text, and the engine reads that instruction on a different scale. The two agree only around
the middle of the range. Most voices start below that, where the embedded instruction lands
too low. The add-on now converts the number before sending it, using a
table measured from the engine. The voices agree on that table to within about one unit, so
the fix does not depend on which voice you use.

If NVDA's capital pitch change is set to 0, or you have it announce or beep for capitals
instead, you never met this bug, and nothing changes for you.

## Everything else

- The pitch setting is now reported from what the add-on last set, rather than read back
  from the engine. After the fix above, reading it back would have nudged your saved pitch
  slightly higher over time.
- A build-script fix: if the driver had been run from the source tree, the engine's log
  file was copied into the add-on. Only people building the add-on themselves were
  affected.
- New developer tool, `tools/pitch_check`, which measures the pitch of the speech the
  driver produces outside NVDA. It checks for this bug, and can regenerate the conversion
  table.

## What you get

Unchanged: sixteen voices across eleven languages — Poul (Danish), Rik (Dutch), Larry and
Lucy (American English), Roger (British English), Matti (Finnish), Pierre (French), Gerhard
and Helga (German), Snorri (Icelandic), Roberto (Italian), Trygve and Vegard (Norwegian),
Juan (Spanish), and AnnMarie and Ingmar (Swedish).

## Requirements

NVDA 2026.1 or later, on 64-bit Windows. Nothing else — no Infovox installation, no
administrator rights, no SAPI 4 runtime.

## Download size

**The add-on is about 160 MB.** Nearly all of that is voice data. If you are on a metered or
slow connection, plan for it.

## Installing or upgrading

Download `infovox330.nvda-addon` from the Assets section below and open it. NVDA will ask to
confirm, install it, and offer to restart — say yes. Upgrading from 1.0.0 or 1.0.1 works the
same way; NVDA replaces the installed copy and keeps your voice and settings.

Installation takes a moment while NVDA unpacks 160 MB. It has not hung.

Full instructions, and what to do when something goes wrong, are in
[docs/INSTALLING.md](https://github.com/joshknnd1982/infovox330-nvda/blob/main/docs/INSTALLING.md).

## Verifying your download

A `.sha256` file is attached alongside the add-on:

```powershell
Get-FileHash infovox330.nvda-addon -Algorithm SHA256
```

Compare the result with the contents of `infovox330.nvda-addon.sha256`.

## Notes

The Infovox engine and its voice data remain the property of their rights holders and are not
covered by this project's licence. See
[NOTICE.md](https://github.com/joshknnd1982/infovox330-nvda/blob/main/NOTICE.md).
