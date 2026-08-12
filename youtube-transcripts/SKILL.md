---
name: youtube-transcripts
description: Use when the user wants a transcript from one or more YouTube videos, wants it saved to a Drive folder and optionally added as a NotebookLM (Gemini Notebook) source, or asks to pull captions/subtitles from a video URL. Symptoms include "get the transcript for this video", "save these YouTube videos' captions", "add this video to my notebook".
---

# YouTube Transcripts

## Overview

Pulls a timestamped transcript from any public YouTube video via `yt-dlp`
and saves it as a Google Doc in a **destination** the user picks each run.
A destination is a Drive folder, optionally paired with a Gemini Notebook
(formerly NotebookLM) that new Docs get added to as a source. No YouTube
API key needed.

## When to use

- User gives one or more YouTube URLs and wants the transcript/captions.
- User wants transcripts saved to Drive and/or added to a notebook.
- Video has no captions at all — fall back to local Whisper transcription
  (see below), offered, not assumed.

## Requirements

**Required — check before starting any run:**
- `yt-dlp` on `PATH` (`command -v yt-dlp`) and Python 3, for fetching/cleaning captions.
- The Google Drive MCP tools (`mcp__claude_ai_Google_Drive__*`) — every transcript is saved as a Doc.
- The `claude-in-chrome` tools — used for all NotebookLM/Gemini Notebook steps.

**Optional — only needed if a video has no captions at all:**
- `ffmpeg` and `whisper` (`openai-whisper`), for the local transcription fallback below.

If a **required** piece is missing, stop before doing any work and tell the
user plainly, in a sentence or two, what's missing and how to get it —
don't attempt a workaround or run the workflow partway. Examples:
- yt-dlp missing: "This needs `yt-dlp`, which isn't installed. Install it
  with `brew install yt-dlp` (or `pipx install yt-dlp`) and try again."
- Drive/chrome tools unavailable: "This skill needs the Google Drive
  connector and the claude-in-chrome extension enabled — one of those isn't
  available in this session, so I can't save the transcript. Check your
  connector/extension settings and try again."

## Destination registry

`destinations.json` (this skill's directory, gitignored — it holds
account-specific Drive folder/notebook IDs) tracks known destinations.
Drive and NotebookLM have no native way to tag "this is a skill folder" or
link a folder to a notebook, so this file is the source of truth:

```json
{
  "parentFolder": { "id": "...", "name": "YouTube Transcripts" },
  "destinations": [
    { "name": "...", "folderId": "...",
      "notebook": { "id": "...", "name": "...", "url": "..." } }
  ]
}
```

**First run:** if `destinations.json` doesn't exist yet, copy
`destinations.example.json` (same directory) to `destinations.json` before
continuing — it starts with `"parentFolder": null` and an empty
`destinations` list.

`notebook` is omitted entirely for folder-only destinations. Every new
destination folder is created under `parentFolder`. **If `parentFolder` is
`null`,** create it first: ask the user for a name (default "YouTube
Transcripts"), create that Drive folder at the root via
`mcp__claude_ai_Google_Drive__create_file`, and write its `{id, name}` into
`parentFolder` before creating any destination folders under it.

## Workflow

**1. Collect video URL(s)** from the invocation — one or more.

**2. Present destinations for a single choice** covering the whole batch
(all videos in this run go to the same place). Read `destinations.json`
and use `AskUserQuestion` with one option per entry (label the notebook
pairing in the description, e.g. "→ notebook: YouTube Content Creation" or
"folder only"), plus a final option **"Create a new destination"**.

**3. If "Create a new destination" was chosen:**
1. Ask the new folder's name.
2. Ask whether to also create a paired notebook (yes/no), and its name if yes.
3. Create the Drive folder: `mcp__claude_ai_Google_Drive__create_file` with
   `mimeType: application/vnd.google-apps.folder`, `parentId` = the
   registry's `parentFolder.id`.
4. If a notebook was requested, create it (browser automation — no API):
   - Navigate to `https://notebook.google.com`.
   - Click **+ Create notebook** (top right).
   - Click the "Untitled notebook" title text, select all of it
     (`cmd+a` on macOS, `ctrl+a` on Windows/Linux), type the new name,
     press `Tab` to confirm the rename.
   - Record the notebook's id from the URL
     (`notebook.google.com/notebook/<id>`).
5. Append the new `{name, folderId, notebook?}` entry to
   `destinations.json`.

**4. For each video URL, fetch and clean the transcript:**

```bash
yt-dlp --skip-download --write-sub --write-auto-sub --sub-lang en \
  --sub-format vtt -o "%(id)s.%(ext)s" "<video_url>"
python3 clean_vtt.py <id>.en.vtt   # -> [mm:ss] timestamped lines
yt-dlp --skip-download --print "%(title)s" --print "%(channel)s" \
  --print "%(webpage_url)s" "<video_url>"
```

If no `.vtt` file appears, no English captions exist — see **No captions
available** below.

**5. Build each Doc's content** — title, canonical URL, channel, blank
line, then the timestamped transcript — and create it via
`mcp__claude_ai_Google_Drive__create_file`:
- `title`: `Transcript - <video title>`
- `textContent`: assembled content; `contentMimeType`: `text/plain`
  (auto-converts to a native Google Doc)
- `parentId`: the chosen destination's `folderId`

**6. If the destination has a `notebook`,** add every Doc created in this
run as a source (browser automation):
1. Navigate to the notebook's URL. If "You need access" appears, see
   Gotchas (wrong Google account / wrong Chrome profile).
2. Click **+ Add sources** → **Drive**.
3. Select the new Doc(s) (they'll be under "Today") — the picker supports
   multi-select, so batch all of this run's Docs into one pass when possible.
4. Click **Insert** if an insert/confirm bar appears; some picker
   interactions auto-insert on click without one — check the Sources panel
   count to confirm either way.

## No captions available

If step 4 produces no `.vtt` file at all, tell the user no transcript
exists and **offer** — don't assume — a local Whisper fallback. First
check whether the tools are already there (`command -v ffmpeg`,
`command -v whisper`):
- **Both present:** offer to run the fallback directly.
- **Either missing:** say transcription is possible but needs a one-time
  local install first, and ask before running it — don't run `pipx
  install` unprompted.

```bash
# one-time setup if not installed
pipx install openai-whisper   # needs ffmpeg (brew install ffmpeg)

# download audio only
yt-dlp -x --audio-format mp3 -o "%(id)s.%(ext)s" "<video_url>"

# transcribe directly to VTT — output has no word-timestamp tags,
# so clean_vtt.py takes the "manual caption" code path automatically.
# whisper replaces the input's extension, so audio.mp3 -> audio.vtt
whisper <id>.mp3 --model base --output_format vtt --output_dir .
python3 clean_vtt.py <id>.vtt
```

`base` model is a reasonable speed/accuracy default; use `small` or
`medium` for longer or noisier audio. This is slow (roughly real-time or
slower on CPU) — set expectations with the user before running it on a
long video.

## Gotchas

| Issue | Why | Fix |
|---|---|---|
| Auto-generated captions repeat/duplicate text | YouTube's auto-captions are "rolling" — each cue re-shows the prior line plus a growing new fragment, with word-level `<00:00:19.039><c>` timestamp tags | `clean_vtt.py` detects those tags and diffs each cue against the last to keep only new text. Manual captions never have these tags — script joins their (simple word-wrapped) lines instead |
| Raw `&gt;`, `&amp;`, etc. show up in the transcript | VTT text can contain HTML entities (seen in real auto-captions, e.g. `&gt;&gt;` for speaker-change markers) | `clean_vtt.py` runs `html.unescape()` after stripping tags — already fixed, don't drop this step |
| `--write-sub --write-auto-sub` together | Passing both prefers real manual captions and only falls back to auto-generated if no manual captions exist — always pass both | — |
| "You need access" on the notebook/Drive URL, and clicking the account in the avatar switcher does nothing or gets denied | The target Google account may live in a **separate Chrome profile/window**, not just a second account within the current profile's avatar switcher | Use `mcp__claude-in-chrome__list_connected_browsers` + `switch_browser` (or `select_browser`) to connect to the other Chrome window first, *then* retry the URL. Try the in-page avatar switcher first since it's faster when it works |
| NotebookLM renamed | Product is now "Gemini Notebook" at `notebook.google.com` — same product, muscle memory from "NotebookLM" URLs still redirects | Use `notebook.google.com`, not `notebooklm.google.com` |
| Drive Doc `fileSize` shows a tiny/odd number right after creation | Google Docs report page count, not byte size, in some responses | Not a bug — verify content with `download_file_content` if in doubt, not `fileSize` |
| Whisper's VTT timestamps crash the parser | Whisper omits the hours field under an hour (`MM:SS.mmm`), while YouTube always uses `HH:MM:SS.mmm` | `clean_vtt.py`'s `parse_ts` handles both — already fixed, just don't reintroduce a 3-part-only split |
| `pipx install` runs long / times out in one shot | Whisper + torch is a large download | Run it with a background-capable tool call rather than a short fixed timeout |
| Destination folder/notebook renamed or moved since last run | `destinations.json` caches names for display but IDs are what matter | Drive folder/file IDs survive renames and moves — only worry if a `folderId`/`notebook.id` is deleted outright (creation calls will fail; recreate the entry) |

## Quick reference

| Task | Command/Tool |
|---|---|
| Fetch captions | `yt-dlp --skip-download --write-sub --write-auto-sub --sub-lang en --sub-format vtt -o "%(id)s.%(ext)s" <url>` |
| Clean to timestamped text | `python3 clean_vtt.py <file>.vtt` |
| Video metadata | `yt-dlp --skip-download --print "%(title)s" --print "%(channel)s" --print "%(webpage_url)s" <url>` |
| Create Doc | `mcp__claude_ai_Google_Drive__create_file` (`textContent` + `text/plain` → auto-converts) |
| Create new destination folder | `mcp__claude_ai_Google_Drive__create_file` with `mimeType: application/vnd.google-apps.folder`, `parentId` = registry's `parentFolder.id` |
| Create new notebook | Browser: `notebook.google.com` → **+ Create notebook** → click title → select-all (`cmd+a`/`ctrl+a`) → type name → `Tab` |
| Add to notebook | Browser: notebook URL → **+ Add sources** → **Drive** → select → Insert |
| No-captions fallback | `pipx install openai-whisper`, `yt-dlp -x --audio-format mp3`, `whisper <file> --output_format vtt` |
