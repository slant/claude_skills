# YouTube Transcripts

A [Claude Code](https://claude.com/claude-code) skill that pulls a
timestamped transcript from any public YouTube video and saves it as a
Google Doc — optionally added as a source to a paired Gemini Notebook
(formerly NotebookLM). No YouTube API key needed.

Say something like:
> "Get the transcript for this video: https://youtube.com/watch?v=..."
> "Save these three videos' captions to my Etsy notebook"

## Requirements

**Required:**
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) and Python 3
- Claude Code with the Google Drive MCP connector enabled (used to create
  the transcript Docs)
- The `claude-in-chrome` extension (used to drive NotebookLM/Gemini
  Notebook, which has no public API)

**Optional** — only needed for videos with no captions at all:
- `ffmpeg` and [`openai-whisper`](https://github.com/openai/whisper), for
  local transcription. The skill offers to install these on first use
  rather than requiring them up front.

If a required piece is missing, the skill will tell you what's missing and
how to install it rather than failing partway through.

## Install

Copy this directory into your skills folder:

```bash
git clone https://github.com/<your-fork>/youtube-transcripts.git ~/.claude/skills/youtube-transcripts
```

(`~/.agents/skills/` also works, if your runtime uses that cross-tool
alias instead.)

On first use, the skill copies `destinations.example.json` to
`destinations.json` and walks you through creating your first Drive
destination — no manual setup required. `destinations.json` is gitignored
since it fills up with your own Drive folder/notebook IDs.

## How it works

See [`SKILL.md`](./SKILL.md) for the full workflow, gotchas, and quick
reference — that's the file Claude actually reads.

## License

[MIT](./LICENSE)
