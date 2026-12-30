"""Where a rebuilt guitar (the carrier) sits in time against the separated guitar (the stem) it was made from. The one
place that holds the readings, their numbers and what they refuse; `board_build.carrier_checks`,
`board_dyn.carrier_check` and `product_rebuild.do_carrier` take a reading by name (`placement=`; None: PHASE).

- **PHASE**, the default: the product's, and every new board run's. The delay at the peak of the two waves' phase-only
  cross-correlation (GCC-PHAT) over BAND. The rebuild net gives its guitar early by the plugin's latency
  (`direc_check.LAG`, -52 samples), so that a render of it lands on the stem at the search's lag 0: that lead is where
  the carrier should sit. Refused: no clear peak (under FLOOR: another guitar, noise, a carrier that drifts), or a peak
  more than LIMIT samples from the lead.
- **ENVELOPE**, only when asked for: the boards' reading until 2026-12-30 (`scratch_codec.envelope_lag_ms`, refused
  beyond `board.PLACEMENT_MS`). A run sealed under it passes it, so that its songs replay as sealed: the same decision
  and the same carrier.json, byte for byte (such a record names no reading). Never for a new run: the product refused
  7 of 84 built songs by it, all 7 wrongly.

Why the envelope reading went wrong (flow audit 2026-12-30, R-1 and its independent check): its 1-ms level curve is too
fast to be a level curve and follows the single swings of the wave. Drive alone does not mislead it; drive followed by a
low cut does, because the filter changes which swing is the loud one, and the best match then sits a swing or more away
(-4 to +12 ms on the 7 songs, whose carriers were within 7 samples of the true guitar). Slower curves scatter more. The
phase says when the waves arrive, whatever their level and colour.

The numbers (83 built songs unless said):
- FLOOR: right carriers read 16.8 to 25.0, other guitars 6.1 at most (7,485 pairs). Chosen on one half of the players,
  sessions or recordings it comes out at 9.2 to 10.9 and reads the other half without an error. Raising it costs right
  guitars: on 565 other stems with a room mic, an effect or a wide preset, 12 refuses 84 where 9 refuses 42.
- LIMIT: right carriers sit -22 to +2 samples from the lead. It must stay under the lead itself: the stem not rebuilt,
  and the backing (its faint rest in the stem is a clear match), both sit at lag 0, 52 samples off.

Not seen here: missing notes (the activity check refuses those) and a stretch of 0.1% or less. Standard library at
import.
"""

from __future__ import annotations

import math

PHASE, ENVELOPE = "phase", "envelope"
READINGS = (PHASE, ENVELOPE)
SR = 48000
BAND = (80.0, 2000.0)       # Hz: where a guitar's notes are
SEARCH = 4800               # samples (100 ms) each way: where the peak is looked for and its height measured against
FLOOR = 9.0                 # the least height of a clear peak, over the curve's rms
LIMIT = 48                  # samples (1 ms) from the lead, each way
FIELDS = ("reading", "delay_samples", "peak_height")    # what PHASE adds to a check record (ENVELOPE adds nothing)
NOT_MEASURED = "its place against the separated guitar was not measured"


def phase_delay(stem, carrier):
    """The delay of `carrier` against `stem` at the peak of their phase-only cross-correlation; the peak's sign is
    ignored (an amp may invert). -> (samples, negative when the carrier is early; the peak's height over the curve's
    rms, 0 for silence)."""
    import numpy as np

    a, b = stem, carrier
    m = 1 << (len(a) + len(b) - 1).bit_length()
    x = np.fft.rfft(b, m) * np.conj(np.fft.rfft(a, m))
    f = np.fft.rfftfreq(m, 1 / SR)
    c = np.fft.irfft(np.where((f >= BAND[0]) & (f <= BAND[1]), x / (np.abs(x) + 1e-20), 0), m)
    c = np.abs(np.concatenate([c[-SEARCH:], c[:SEARCH + 1]]))
    i = int(np.argmax(c))
    return i - SEARCH, float(c[i] / (np.sqrt(np.mean(c ** 2)) + 1e-20))


def read(stem, carrier, reading=None):
    """The carrier's place by `reading` (None: PHASE), as the fields of a check record (equal-length mono arrays at 48 kHz).
    `placement_ms`: how far it sits from where it should (positive: late), None without a clear peak. PHASE also names
    itself and keeps the raw delay and the peak's height."""
    import numpy as np

    stem, carrier = np.asarray(stem, np.float64), np.asarray(carrier, np.float64)
    if reading == ENVELOPE:
        from learn import scratch_codec as SC

        return {"placement_ms": float(SC.envelope_lag_ms(stem, carrier))}
    if reading not in (None, PHASE):
        raise SystemExit(f"no placement reading {reading!r}: {READINGS}")
    from learn.direc_check import LAG

    delay, height = phase_delay(stem, carrier)
    return {"placement_ms": (delay - LAG) * 1000 / SR if height >= FLOOR else None, "reading": PHASE,
            "delay_samples": delay, "peak_height": height}


def refusal(rec):
    """(Pure.) Why a check record read by PHASE is refused for its place, in plain words, or None."""
    from learn.direc_check import LAG

    if rec.get("reading") != PHASE:
        raise SystemExit(f"not a {PHASE!r} record: {rec.get('reading')!r}")
    height, delay = rec.get("peak_height"), rec.get("delay_samples")
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (height, delay)):
        return NOT_MEASURED
    if height < FLOOR:
        return (f"the rebuilt guitar does not match the separated one at any delay (the best match stands {height:.1f} "
                f"times over the rest, a clear one at least {FLOOR:g})")
    off = delay - LAG
    if abs(off) > LIMIT:
        return (f"the rebuilt guitar sits {abs(off) * 1000 / SR:.1f} ms too {'late' if off > 0 else 'early'} against "
                f"the separated one (at most {LIMIT * 1000 / SR:g} ms)")
    return None


def fields(check):
    """What PHASE added to a check record, for a record that keeps chosen keys: {} for ENVELOPE's."""
    return {k: check[k] for k in FIELDS if k in check}


def reading_of(carrier_json):
    """(Pure.) The reading a stored carrier.json was checked with, for a run that must reproduce it: ENVELOPE where none
    is named (every record made before PHASE; None: no record)."""
    return ((carrier_json or {}).get("check") or {}).get("reading", ENVELOPE)
