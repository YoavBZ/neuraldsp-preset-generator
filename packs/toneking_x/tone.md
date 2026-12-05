# Tone knowledge — Tone King Imperial MKII X

The instrument is the one in [`../toneking/tone.md`](../toneking/tone.md): read that for
the amp, the channels and the pedals. Recipe ids are the same, so anything it says about
`amp/rhythm-clean` or `dry/toneking` holds here. What differs is how values are written.

## Value convention

- Knobs are `rotation` controls, `0`–`100`, as the plugin displays them. The original
  pack writes the same knobs as `0.0`–`1.0`.
- Cab position and distance stay `fraction` controls, `0.0`–`1.0`.
- `metered` controls use the native unit in the manifest: dB, ms, Hz, BPM, semitones.
  Pan is −50..50 here (−1..1 in the original).
- Delay Sync replaces the original's two controls. Use `"Free"` for `delayTimeL`/`R`,
  `"DAW"` for the sync notes, `"Tap"` for a tap tempo.
- The channel is `ampParameters/ampChannel`, `"Rhythm"` or `"Lead"`.

## What does not carry over

- **Measurements were made on the original plugin, and on X they are unconfirmed.** The
  starting presets, drive curve and EQ basis were measured on the original. Rendered on
  both editions (2026-12-05, docs/masx-only-plan.md, Phase 2), the two dry baselines came
  out within 0.15 dB of the original on average across third-octave bands (0.15 dB Vintage
  Trem, 0.08 dB Squishy Lead, level matched), and at most 0.5 dB apart in any band, X lower
  at 80–125 Hz. That is small, but the declared bound was the original's own repeat (about
  0 dB), so the baselines' evidence is unconfirmed on X; say so. Every amp control on
  Vintage Trem and Squishy Lead holds the same value in both editions.
- **Output Gain has no fixed conversion.** X's value differs from the original's on all
  124 factory presets both editions hold: 4.8 dB higher on average, from 0.8 lower to
  13.8 higher (9.9 and 4.7 against 0 on the two baselines, which plays them 8.2 and
  3.5 dB louder than the original's files). The `output/*` recipes write the original's
  numbers, so `output/unity` on Vintage Trem is about 10 dB under the factory level. Level
  match by ear. The cab mic levels are on X's own scale already: X's mic level 0 is the
  original's −12, and the `cab/*` recipes carry that shift.
- **Chorus depth and rate look crossed in the factory presets, not in the plugin.** Each
  key moves the control of its own name in both plugins, yet those 124 presets hold X's
  rate at the original's depth and X's depth at the original's rate. On both editions the
  labels hold: on the original a 440 Hz tone at rate 90%, depth 20% wobbled at 6.7 Hz, and
  at rate 20%, depth 90% at 2.0 Hz (2026-11-05); on X, read per channel, rate 90% repeats
  about every 0.48 s and rate 20% about every 1.33 s (2026-12-05). So the `chorus/*`
  recipes, which follow the labels, stand; copying a chorus from an original preset by
  hand may need the swap.
- **The listening page renders this edition** (since 0.7.131), through knob edits on the
  plugin's own state, after 1.5 s of silence that is cut off: unwarmed, X opens with about
  27 ms of exact zeros, and the pre-roll was the one start that passed both checks.
  **`match` refuses it** until its signal paths are measured: generate and edit work.
- **The EQ's on/off is `eqParameters/sectionActive`.** X has no second EQ switch, so the
  original's `eqActive` has no counterpart.
