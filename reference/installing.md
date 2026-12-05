# Getting a preset into the plugin

A written `.xml` file is not the deliverable — **hearing it is**. Always finish
the job by putting the preset where the plugin will find it, then telling the
user exactly what to click.

## Find the user preset folder

Don't hard-code a path. Locate it, because it varies by plugin name and version:

```bash
# macOS — check BOTH. The installer's location is the system-wide one, and on a
# normal install the per-user directory does not exist at all.
ls -d /Library/Audio/Presets/Neural\ DSP/*/User 2>/dev/null
ls -d ~/Library/Audio/Presets/Neural\ DSP/*/User 2>/dev/null

# Windows (from Git Bash / WSL)
ls -d "$USERPROFILE"/Documents/Neural\ DSP/*/User 2>/dev/null

# Linux (plugin runs under Wine, or a bridged host)
ls -d ~/Documents/Neural\ DSP/*/User 2>/dev/null
```

Pick the directory whose plugin name matches the pack you generated for:
`Morgan Amps Suite X` for pack `morgan`, `Tone King Imperial MKII X` for pack
`toneking_x`. If nothing matches, ask the user where their presets live rather than
guessing — and if they tell you, note it so you don't have to ask again.

**The X editions only.** Since 0.7.131 these tools write for Morgan Amps Suite X
and Tone King Imperial MKII X, the plugins the user keeps: take starting presets from
the X folder and write to that X folder's `User/` only. A folder of an older edition
of either plugin may still be there; leave it alone. A file made from an X preset
keeps X's layout (the `morgan` pack reads Morgan X's presets; Tone King X's have their
own pack, `toneking_x`). One preset made from a Tone King X template was opened in the
plugin (2026-11-06): it loaded with no error and what the screen showed matched, with
Rhythm Volume and delay mix judged by knob position only. A preset saved by the
original Tone King is read (`show.py` says its pack is retired) but not written: ask
the user to open it in Tone King X, save it there, and work on that file.

`/Library/…` is owned by root but the Neural DSP installer leaves these folders
world-writable, so writing there needs no `sudo`. If a write is refused, say so
and ask — do not reach for `sudo`.

The presets that ship with the plugin sit next to `User/` in the same place:
`Artists/`, `Neural DSP/`, `Default.xml`, and on some plugins a `Factory/`
(Tone King has one; Morgan does not). They are useful as templates and as format
examples, but they are Neural DSP's content — never copy one into this repo.

## Write there directly

Once you know the folder, point `--out` at it instead of copying afterwards:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/apply_spec.py" \
  --template TEMPLATE.xml --spec /tmp/spec.json --strip-irs \
  --out /Library/Audio/Presets/Neural\ DSP/Morgan\ Amps\ Suite\ X/User/"Hotel California Lead.xml"
```

That is the generate flow, which makes the result portable. An edit or a match
keeps the template's IRs: leave `--strip-irs` off unless the user asks for
portability (the edit skill says why).

The file name is what shows up in the plugin's preset browser, so name it the
way the user would look for it. The preset's internal `name` field (set from
the spec) and the file name should match.

**Names the X editions accept.** Morgan Amps Suite X and Tone King Imperial MKII X
take a preset name of 4 to 35 characters: letters, digits, spaces and
`# % ( ) ~ ' - ^ _ $ ! { } @ &`. Any other name raises an "Invalid Preset Name(s)"
dialog when the plugin starts, and the preset is not used (checked 2026-12-05). The
writers keep to it: `apply_spec.py` and `model_preset.py` store the nearest accepted
name (accents dropped, other characters made `-`, cut to 35, padded with `_` to 4)
and, for a file going into a preset folder, write it under that name too, and say
so. Pick a name that already fits, and tell the user the one written.

## Confirm before overwriting

`apply_spec.py` refuses to overwrite an existing `--out` without `--force`.
That guard matters most here: the user preset folder is the one place where a
silent overwrite destroys work they care about. If the name is taken, ask
whether to replace it or pick another name.

## Close the loop

End with the two things the user actually needs:

> Wrote **Hotel California Lead** to your Morgan Amps Suite X user presets.
> Open the plugin → preset browser → **User** → *Hotel California Lead*.
> If it's already open, hit the browser's refresh or reopen the plugin.

If the plugin was running while you wrote the file, it may need a rescan before
the preset appears. Say so — otherwise the user concludes it didn't work.
