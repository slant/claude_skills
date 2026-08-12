#!/usr/bin/env python3
import html
import re
import sys


def fmt_ts(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def parse_ts(ts):
    # YouTube uses HH:MM:SS.mmm; whisper's VTT output omits the hours
    # field under an hour (MM:SS.mmm) - handle both.
    parts = ts.split(":")
    if len(parts) == 3:
        h, m, s = parts
    else:
        h = 0
        m, s = parts
    return int(h) * 3600 + int(m) * 60 + float(s)


def clean_vtt(path):
    with open(path, encoding="utf-8") as f:
        content = f.read()

    # auto-generated "rolling" captions carry word-level timestamp tags like
    # <00:00:19.039><c> word</c>; manual/uploaded captions never do. That
    # tag is the reliable signal for which layout we're parsing, since both
    # layouts otherwise look like ordinary multi-line cues.
    is_rolling = bool(re.search(r"<\d{2}:\d{2}:\d{2}\.\d{3}>", content))

    blocks = re.split(r"\n\n+", content)
    last_line = None
    output = []  # list of (start_seconds, text)

    for block in blocks:
        lines = block.splitlines()
        timing = next((l for l in lines if "-->" in l), None)
        if timing is None:
            continue
        start_ts = timing.split("-->")[0].strip()
        start_seconds = parse_ts(start_ts)

        text_lines = [
            l for l in lines
            if l.strip()
            and "-->" not in l
            and not l.startswith("WEBVTT")
            and not l.startswith("Kind:")
            and not l.startswith("Language:")
        ]
        text_lines = [re.sub(r"<[^>]+>", "", l).strip() for l in text_lines]
        text_lines = [html.unescape(l) for l in text_lines]
        text_lines = [l for l in text_lines if l]
        if not text_lines:
            continue

        if is_rolling:
            candidate = text_lines[-1]
            if candidate == last_line:
                continue
            if last_line and candidate.startswith(last_line):
                new_part = candidate[len(last_line):].strip()
                if new_part:
                    output.append((start_seconds, new_part))
            else:
                output.append((start_seconds, candidate))
            last_line = candidate
        else:
            candidate = " ".join(text_lines)
            if candidate == last_line:
                continue
            output.append((start_seconds, candidate))
            last_line = candidate

    return output


if __name__ == "__main__":
    for start_seconds, text in clean_vtt(sys.argv[1]):
        print(f"[{fmt_ts(start_seconds)}] {text}")
