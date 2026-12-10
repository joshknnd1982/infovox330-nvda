# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.2] - 2026-12-10

### Fixed

- **The voice changed pitch after every capital letter**
  ([#1](https://github.com/joshknnd1982/infovox330-nvda/issues/1)). NVDA raises the pitch
  for a capital and then restores it, and the restored pitch was wrong. Measured at each
  voice's default pitch, all thirteen male voices came out 3 to 16 percent lower than before
  the capital, typically about 9. Lucy, Helga and AnnMarie came out 3 to 6 percent higher.
  Either way the voice stayed there until the pitch was set again. The cause is in the
  engine: Infovox 330 reads the inline `\Pit=` tag on a different scale from
  `ITTSAttributes::PitchSet`, and the two agree only around a value of 140. NVDA's pitch
  slider goes through `PitchSet`, but the capital raise and restore go through tags, and the
  driver passed the numbers through unconverted. The engine also keeps a tag's pitch for all
  later speech, so the mismatch outlasted the sentence it was in. The driver now converts
  each pitch to the tag value that sounds the same. On all sixteen voices, speech after a
  capital now measures within 2.4 percent of speech before it, and within 1 percent on all
  but two. The capital itself is now raised by the amount NVDA asks for; before, it
  overshot on most voices. Rate and volume tags were measured too and need no conversion.
- The driver reported the pitch setting by reading it back from the engine. Once a pitch tag
  has played, the engine reports the tag's number. With the conversion above, that number is
  no longer on the slider's scale, so NVDA would have saved a slightly different pitch each
  time and the voice would have crept upward. The driver now reports the pitch it last set.
- `build_addon.ps1` copied `_infovox_host.log` into the add-on if the driver had been run
  from the source tree. The build now leaves it out, as it already did for `__pycache__`.

### Added

- `tools/pitch_check/pitch_check.py`, which runs the real driver against the real engine
  outside NVDA and measures the pitch of the speech it produces. By default it checks for
  the capital-letter pitch drift above and exits non-zero if it finds it. `calibrate` mode
  regenerates the pitch conversion table.

## [1.0.1] - 2026-08-07

Housekeeping and documentation. No change to speech output: the only code removed was
unreachable, so the driver behaves identically to 1.0.0.

### Added

- Repository structure for public distribution: documentation set, GPL v2 license text,
  third-party rights notice, continuous-integration checks, and a `.gitignore` covering
  proprietary engine and voice material. Note that the engine binaries and voice databases
  were subsequently committed anyway and the `.gitignore` rules do not apply retroactively
  to tracked files; `NOTICE.md` documents what is present and supersedes any earlier
  statement that the repository held source alone.
- `tools/build_addon.ps1` rewritten to build from the repository tree with user-supplied
  engine and voice folders, rather than from a prepacked kit archive. Takes `-Engine`,
  `-Voices` and `-OutFile` parameters, validates its inputs before doing any work, and
  reports progress during the long voice copy.
- `tools/publish_release.ps1` tags a version, creates the GitHub release and uploads the
  built add-on as a release asset with a SHA-256 checksum file. Refuses to publish an
  archive that is corrupt, missing voice data, missing `manifest.ini` at its root, versioned
  differently from the tag, or built from source other than what is committed. Safe to
  re-run after a failed upload.
- `docs/release-notes-1.0.0.md`, picked up automatically by the publish script.
- **Known limitations** section in `README.md`, covering two things users are likely to
  report as bugs. Audio ducking is unavailable while Infovox 330 is selected, because
  NVDA 2026.1 suspends ducking for every driver hosted in the 32-bit synth host — a
  proxied driver produces audio in its own process, so NVDA cannot duck background audio
  without ducking its own speech. NVDA's own SAPI 4 driver behaves the same way. Separately,
  NVDA's `useWASAPIForSAPI4` advanced setting has no effect here, since this driver always
  requires the WASAPI sink.
- `docs/INSTALLING.md` now states explicitly that the Microsoft SAPI 4 runtime is not
  required. The engine imports no part of it, and the add-on reaches the engine through
  `DllGetClassObject` rather than through COM, so `spchapi.exe` never needs to be run.
- `build.cmd` and `publish.cmd` in the repository root, thin wrappers around the scripts in
  `tools\`. The direct invocation was long enough to be a reliable source of typos, and both
  wrappers pin the interpreter to `powershell` so the PowerShell 7 confusion below cannot
  recur.

### Removed

- **`SynthDriverMMAudio` and `_mmDeviceEndpointIdToWaveOutId`**, inherited from NVDA's
  `sapi4.py` and unreachable since the first build: the driver selects the WASAPI sink
  unconditionally, so nothing ever constructed them. Beyond being dead weight, they were
  the only code in the add-on that called `CoCreateInstance` on a SAPI 4 CLSID, which
  would have introduced a genuine dependency on the SAPI 4 runtime and broken the
  add-on's self-containment had anything ever reached them. Their now-unused imports
  (`CoCreateInstance`, `CLSID_MMAudioDest`, `IAudioMultiMediaDevice`, `winBindings.winmm`,
  `MMSYSERR_NOERROR`, `DriverMessage`, `c_wchar`, `create_string_buffer`, `HANDLE`) went
  with them, along with two imports that were already unused, `winreg` and
  `CLSID_TTSEnumerator`. 145 lines net.

### Fixed

- **Archives built under Windows PowerShell 5.1 used backslash path separators.**
  `ZipFile.CreateFromDirectory` writes the platform separator into entry names, producing
  paths like `synthDrivers32\infovox_host.dll`; the ZIP specification requires forward
  slashes, and spec-following readers cannot locate those entries. The packager now adds
  entries individually with normalised names, and verifies the finished archive before
  reporting success. `publish_release.ps1` accepts either separator so older archives still
  validate, but warns when it sees backslashes.
- **The build failed at the packaging step under Windows PowerShell 5.1** with `Unable to
  find type [System.IO.Compression.ZipArchiveMode]`. The script loaded
  `System.IO.Compression.FileSystem`, which supplies `ZipFile` and `ZipFileExtensions`, but
  `ZipArchive`, `ZipArchiveMode` and `CompressionLevel` live in `System.IO.Compression`,
  a separate assembly. .NET Core resolves both implicitly, so the omission was invisible
  under PowerShell 7 and only surfaced on the interpreter that actually ships with Windows.
  Both assemblies are now loaded, in `publish_release.ps1` as well as a precaution. The
  failure came after the 193 MB voice copy, so it cost a full build to discover each time.
- `build_addon.ps1` now finds the three engine DLLs across several candidate directories
  rather than requiring all of them in one folder. On machines where Infovox was unpacked
  rather than installed, `cryput.dll` commonly sits a level above the other two, which made
  the build fail over a file that was present all along.

### Changed

- **The CI proprietary-material guard now checks the inventory rather than forbidding it.**
  The old guard failed whenever engine or voice files were tracked, which has been the case
  since they were committed — so it failed on every push, and a check that always fails is a
  check nobody reads. It now compares the tracked set against
  `.github/proprietary-inventory.txt` and fails only when the set changes without
  `NOTICE.md` being updated to match. Committing a built `.nvda-addon` remains a hard error,
  as does exceeding GitHub's 100 MB file limit.
- Fixed a latent bug in that guard while rewriting it: patterns such as `Ivx330nt.dll` were
  passed to `git ls-files` without a wildcard, and a git pathspec with no wildcard anchors at
  the repository root. Those four engine-binary patterns therefore matched nothing, and the
  guard had never once checked for the engine DLLs it was written to catch.
- `README.md` and `docs/INSTALLING.md` no longer describe the repository as holding source
  code alone, which stopped being true when the engine and voice data were committed. Both
  now point at `NOTICE.md` for the full position.
- **`docs/RELEASING.md` and both script headers told you to run the build with `pwsh`**,
  which is PowerShell 7 and is not present on a default Windows install. Neither script uses
  any PowerShell 7 syntax, and the packager was explicitly fixed for Windows PowerShell 5.1,
  so the instruction was wrong rather than the requirement. They now say `powershell`.
- `docs/RELEASING.md` also passed `-Engine "..\Ivx330" -Voices "..\Voices Ivx330"` to the
  build, paths from the original working-folder layout that no longer exist. The script has
  defaulted to the in-tree copies since the engine and voice data were committed, so the
  documented command failed on a clean checkout. `build_addon.ps1`'s own header described
  those obsolete defaults too, contradicting its code.
- Add-on manifest now states 11 languages rather than 12, which is the correct count; the
  previous figure double-counted American and British English while listing English once.
- Manifest `url` now points at the project repository. Both this and the language count were
  recorded as done in the 1.0.0 development notes but had never actually been applied to
  `manifest.ini`; they are applied now.
- `lastTestedNVDAVersion` raised to 2026.1.1. `minimumNVDAVersion` stays at 2026.1.0, which
  is the first release providing `_bridge.clients.synthDriverHost32`.

## [1.0.0] - 2026-08-06

First working build.

### Added

- NVDA synthesizer driver for the Infovox 330 diphone engine, supporting all 16 voices
  across 11 languages.
- Registry-free engine initialisation via `infovox_host.dll`, which hooks the engine's
  import address table and serves a synthetic registry built from `VoiceDescriptions.txt`.
  The add-on makes no changes to the Windows registry and requires no administrator rights.
- 64-bit proxy driver built on NVDA's bundled 32-bit synthesizer host, allowing the 32-bit
  SAPI 4 engine to be driven from 64-bit NVDA.
- Vendored SAPI 4 COM interface definitions so the driver does not depend on NVDA internals
  remaining stable.
