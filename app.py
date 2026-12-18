#!/usr/bin/env python3
"""app.py: a local web page that turns a video file or a YouTube link into a Markdown file.

    python3 app.py                       # then open http://localhost:8765
    python3 app.py --port 9000 --work ~/v2md-app --describe-model gemma4:31b

The page takes an uploaded video or a YouTube link. Each job runs, one at a time:

    1. link only: yt-dlp fetches the picture (up to 720p, no sound) and the captions
    2. `v2md.py convert` writes video.md, frames/ and manifest.json (deterministic)
    3. captions made by YouTube's speech recognition are added to video.md in a labelled
       section of their own; captions the uploader provided go through v2md's --subs
    4. optional: `model_layer.py` adds model-written frame descriptions, also labelled

The result is video.md, and a ZIP with video.md and the frames it links to. Sections added
in steps 3 and 4 are outside v2md's bundle hash. The copy of the video is deleted when the
job ends.

The server listens on 127.0.0.1 only, has no login, and gives each job an unguessable
address. Do not expose it to a network. Only YouTube video links are fetched, and only
videos you have the right to download should be.

Needs what v2md.py needs (Python 3.10+, numpy, Pillow, ffmpeg and ffprobe); `yt-dlp` for
links; an Ollama server with a vision model for descriptions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import queue
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import unicodedata
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import model_layer

VERSION = "0.2.0"
ROOT = Path(__file__).resolve().parent
VIDEO_EXT = {".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".mpg", ".mpeg", ".ts", ".mts",
             ".m2ts", ".wmv", ".flv", ".ogv", ".3gp"}
FRAME_LIMITS = (20, 60, 150)
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
                 "youtube-nocookie.com", "www.youtube-nocookie.com"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
JOB_PATH = re.compile(r"/api/jobs/([A-Za-z0-9_-]{16})(?:/(.+))?")
FRAME_NAME = re.compile(r"frames/f\d{4,}_t\d{8,}\.(?:jpg|png)")
VTT_TIME = re.compile(r"(?:(\d+):)?(\d\d):(\d\d)\.(\d{3})\s*-->\s*(?:(\d+):)?(\d\d):(\d\d)\.(\d{3})")
CAPTIONS_START = "<!-- auto-captions:start -->"
CAPTIONS_END = "<!-- auto-captions:end -->"
CAPTION_SPAN_MS = 30_000        # automatic captions are joined into lines of up to this long
ENDED = {"done", "failed", "cancelled"}


class JobError(Exception):
    """A failure whose message is written for the person using the page."""


class Cancelled(Exception):
    pass


# ---------------------------------------------------------------- text helpers

def youtube_url(text: str) -> str:
    """The plain watch address of the one video a YouTube link points at. Rebuilding the
    address drops playlists and tracking, and nothing else typed reaches yt-dlp."""
    text = text.strip()
    if "://" not in text:
        text = "https://" + text
    try:
        u = urlsplit(text)
        host = (u.hostname or "").lower()
    except ValueError:
        raise JobError("That is not a link the app can read.") from None
    parts = [p for p in u.path.split("/") if p]
    if u.scheme not in ("http", "https") or host not in YOUTUBE_HOSTS | {"youtu.be"}:
        raise JobError("That is not a YouTube link. For other sites, save the video and "
                       "choose the file instead.")
    if host == "youtu.be":
        vid = parts[0] if parts else ""
    elif parts and parts[0] in ("shorts", "live", "embed", "v"):
        vid = parts[1] if len(parts) > 1 else ""
    else:
        vid = parse_qs(u.query).get("v", [""])[0]
    if not VIDEO_ID.fullmatch(vid):
        raise JobError("That YouTube link does not point at a single video. Open the video "
                       "and copy its own link.")
    return f"https://www.youtube.com/watch?v={vid}"


def safe_name(text: str, fallback: str = "video") -> str:
    """A title or file name made safe to use as a file name."""
    text = unicodedata.normalize("NFC", text)
    text = "".join(" " if c in '\\/:*?"<>|%`' or unicodedata.category(c)[0] == "C" else c
                   for c in text)
    text = re.sub(r"\s+", " ", text).strip(" .-")
    while len(text.encode()) > 150:
        text = text[:-1]
    return text.strip(" .-") or fallback


def parse_json3(text: str) -> list[tuple[int, int, str]]:
    """YouTube's json3 captions as (start_ms, end_ms, text)."""
    cues = []
    for ev in json.loads(text).get("events", []):
        body = re.sub(r"\s+", " ", "".join(s.get("utf8", "") for s in ev.get("segs") or [])).strip()
        if body:
            start = int(ev.get("tStartMs", 0))
            cues.append((start, start + int(ev.get("dDurationMs", 0)), body))
    return sorted(cues)


def parse_vtt(text: str, rolling: bool) -> list[tuple[int, int, str]]:
    """WebVTT captions as (start_ms, end_ms, text). With `rolling`, a line that repeats the
    one before is dropped: speech-recognition tracks show each line again as it scrolls."""
    def ms(h: str | None, m: str, s: str, f: str) -> int:
        return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int(f)
    cues, shown = [], None
    for block in re.split(r"\n\n+", text.replace("\r\n", "\n")):   # a lone space does not end a cue
        lines = block.split("\n")
        at = next((k for k, ln in enumerate(lines) if "-->" in ln), None)
        m = at is not None and VTT_TIME.search(lines[at])
        if not m:
            continue
        keep = []
        for ln in lines[at + 1:]:
            ln = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", ln))).strip()
            if ln and not (rolling and ln == shown):
                keep.append(ln)
                shown = ln
        if keep:
            g = m.groups()
            cues.append((ms(*g[:4]), ms(*g[4:]), " ".join(keep)))
    return sorted(cues)


def to_srt(cues: list[tuple[int, int, str]]) -> str:
    def stamp(ms: int) -> str:
        s, ms = divmod(ms, 1000)
        return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d},{ms:03d}"
    return "".join(f"{n}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n"
                   for n, (a, b, text) in enumerate(cues, 1))


def caption_section(cues: list[tuple[int, int, str]], rows: list[dict], lang: str,
                    fetched: str) -> str:
    """Speech-recognition captions as a labelled section, by stretch of the timeline."""
    clock, cell = model_layer.clock, model_layer.cell
    md = [CAPTIONS_START, "## Automatic captions (not deterministic)", "",
          f"Written by YouTube's speech recognition (`{lang}`; YouTube does not publish the "
          f"model or its version), fetched {fetched}. They can mishear words and names, and "
          "YouTube can change them. They are not covered by the bundle hash.", ""]
    last = len(rows) - 1
    for k, r in enumerate(rows):
        mine = [c for c in cues if (r["start_ms"] <= c[0] or k == 0)
                and (c[0] < r["end_ms"] or k == last)]
        if not mine:
            continue
        md += [f"**{r['label']}** ({clock(r['start_ms'])} to {clock(r['end_ms'])})", ""]
        line: list[str] = []
        at = mine[0][0]
        for start, _end, text in mine:
            if line and start - at >= CAPTION_SPAN_MS:
                md.append(f"- {clock(at)} {cell(' '.join(line))}")
                line, at = [], start
            line.append(text)
        md += [f"- {clock(at)} {cell(' '.join(line))}", ""]
    tokens = len("\n".join(md)) // 4
    md += [f"About {tokens:,} tokens of text added (rough, 4 characters per token).", CAPTIONS_END]
    return "\n".join(md)


def pick_captions(meta: dict) -> tuple[str, str] | None:
    """(kind, language) of the captions to fetch: the uploader's own ("provided") before
    YouTube's speech recognition ("automatic"); in each the video's language, then
    English, then, for the uploader's, whatever there is."""
    spoken = meta.get("language") or ""
    own = [k for k in (meta.get("subtitles") or {}) if k != "live_chat"]
    auto = list(meta.get("automatic_captions") or {})

    def find(langs: list[str], want: str) -> str | None:
        if not want:
            return None
        base = want.split("-")[0]
        return next((k for k in langs if k == want), None) or next(
            (k for k in langs if k.split("-")[0] == base), None)

    lang = find(own, spoken) or find(own, "en") or (own[0] if own else None)
    if lang:
        return "provided", lang
    # "xx-orig" is recognised speech; the other entries are machine translations of it. A
    # dubbed video has one "-orig" for each dub, in no useful order.
    heard = [k for k in auto if k.endswith("-orig")]
    lang = (find(heard, spoken) or (heard[0] if len(heard) == 1 else None) or find(auto, spoken)
            or find(heard, "en") or (heard[0] if heard else None) or find(auto, "en"))
    return ("automatic", lang) if lang else None


# ---------------------------------------------------------------- jobs

class Job:
    def __init__(self, folder: Path, kind: str, title: str, options: dict, url: str | None = None):
        self.id = folder.name
        self.folder = folder
        self.url = url
        self.video: Path | None = None
        self.options = options
        self.proc: subprocess.Popen | None = None
        self.cancelled = False
        self.status = {"id": self.id, "kind": kind, "title": title, "state": "queued",
                       "progress": None, "detail": "", "warnings": [], "error": None,
                       "created": time.time(), "started": None, "ended": None, "result": None}

    def set(self, **kw) -> None:
        self.status.update(kw)

    def save(self) -> None:
        part = self.folder / "job.json.part"    # swapped in whole: a stop mid-write leaves the old one
        part.write_text(json.dumps(self.status, indent=1) + "\n", encoding="utf-8")
        os.replace(part, self.folder / "job.json")

    def stop(self) -> None:
        self.cancelled = True
        p = self.proc
        if p and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    def call(self, cmd: list[str], on_line=None, stdout: Path | None = None,
             timeout: float = 6 * 3600) -> tuple[int, list[str]]:
        """Run a program, passing each line it prints to on_line. Returns its exit code and
        last lines. With `stdout`, that stream goes to the file instead."""
        if self.cancelled:
            raise Cancelled
        sink = open(stdout, "wb") if stdout else None
        tail: list[str] = []
        try:
            p = self.proc = subprocess.Popen(
                cmd, stdin=subprocess.DEVNULL, stdout=sink or subprocess.PIPE,
                stderr=subprocess.PIPE if sink else subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", start_new_session=True)
            if self.cancelled:          # stop() may have run before proc was set
                self.stop()
            timer = threading.Timer(timeout, lambda: os.killpg(p.pid, signal.SIGKILL))
            timer.start()
            try:
                for line in (p.stderr if sink else p.stdout):
                    line = line.rstrip()
                    tail = (tail + [line])[-40:]
                    if on_line:
                        on_line(line)
                code = p.wait()
            finally:
                timer.cancel()
        finally:
            if sink:
                sink.close()
            self.proc = None
        if self.cancelled:
            raise Cancelled
        return code, tail


class App:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.jobs_dir = Path(args.work).expanduser() / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.jobs: dict[str, Job] = {}
        self.waiting: queue.Queue[Job] = queue.Queue()
        self.current: Job | None = None
        self.leaving = False            # set when the app is told to stop
        threading.Thread(target=self.work, daemon=True).start()

    # ---- what this machine can do

    def config(self) -> dict:
        try:
            tags = model_layer.api(self.args.ollama, "/api/tags", timeout=3).get("models", [])
            can_describe = any(m.get("name") == self.args.describe_model for m in tags)
        except (RuntimeError, OSError, ValueError):
            can_describe = False
        return {"version": VERSION, "links": bool(shutil.which("yt-dlp")),
                "convert": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
                "describe": can_describe, "describe_model": self.args.describe_model,
                "frame_limits": FRAME_LIMITS, "extensions": sorted(VIDEO_EXT),
                "max_upload_bytes": int(self.args.max_upload_gb * 1e9),
                "max_hours": self.args.max_hours}

    # ---- queue

    def new_job(self, kind: str, title: str, options: dict, url: str | None = None) -> Job:
        folder = self.jobs_dir / secrets.token_urlsafe(12)
        folder.mkdir(mode=0o700)
        job = Job(folder, kind, title, options, url)
        self.jobs[job.id] = job
        return job

    def submit(self, job: Job) -> None:
        job.save()
        self.waiting.put(job)

    def status(self, job_id: str) -> dict | None:
        job = self.jobs.get(job_id)
        if job:
            s = dict(job.status)
            if s["state"] == "queued":
                s["ahead"] = sum(1 for j in list(self.jobs.values()) if j is not job and (
                    j is self.current or j.status["state"] == "queued"
                    and j.status["created"] < s["created"]))
            s["now"] = time.time()
            return s
        path = self.jobs_dir / job_id / "job.json"
        try:
            s = json.loads(path.read_text(encoding="utf-8"))
            ended = s["state"] in ENDED
        except (OSError, ValueError, KeyError, TypeError):      # no record, or not a readable one
            return None
        if not ended:
            s.update(state="failed", error="The app was restarted before this finished. "
                     "Start the conversion again.")
        return s

    def work(self) -> None:
        while True:
            job = self.waiting.get()
            self.current = job
            try:
                if job.cancelled:
                    raise Cancelled
                job.set(started=time.time())
                self.process(job)
                job.set(state="done", progress=None, detail="")
            except Cancelled:
                job.set(state="cancelled", progress=None, detail="")
            except JobError as e:
                job.set(state="failed", progress=None, error=str(e))
            except Exception as e:      # a bug in one job must not stop the queue
                print(f"job {job.id}: {type(e).__name__}: {e}", file=sys.stderr)
                job.set(state="failed", progress=None,
                        error=f"The app hit an unexpected problem ({type(e).__name__}: {e}).")
            finally:
                job.set(ended=time.time())
                shutil.rmtree(job.folder / "source", ignore_errors=True)
                if job.status["state"] != "done":
                    shutil.rmtree(job.folder / "out", ignore_errors=True)
                job.save()
                self.current = None

    # ---- the steps

    def process(self, job: Job) -> None:
        out = job.folder / "out"
        out.mkdir()
        source, subs, auto = None, None, None
        if job.url:
            source, subs, auto = self.fetch(job)
        manifest = self.convert(job, out, subs)
        md_path = out / "video.md"
        md = md_path.read_text(encoding="utf-8")
        if source:
            md = md.replace("\n- Duration:", "\n" + source["line"] + "\n- Duration:", 1)
            if subs:
                shutil.copy(subs, out / subs.name)
            if auto:
                section = caption_section(auto, manifest["frames"],
                                          source["captions_language"].removesuffix("-orig"),
                                          source["fetched"])
                md = md.replace("\n## Frames\n", "\n" + section + "\n\n## Frames\n", 1)
            md_path.write_text(md, encoding="utf-8")
            record = {k: v for k, v in source.items() if k != "line"}
            (out / "source.json").write_text(json.dumps(record, indent=1, ensure_ascii=False)
                                             + "\n", encoding="utf-8")
        described = job.options["describe"] and self.describe(job, out, len(manifest["frames"]))
        self.finish(job, out, manifest, source, bool(subs), described)

    def fetch(self, job: Job) -> tuple[dict, Path | None, list | None]:
        """Download the picture and captions of a YouTube video. Returns a record of the
        source, the uploader's captions as an .srt, and the automatic captions as cues."""
        src = job.folder / "source"
        src.mkdir(exist_ok=True)
        base = ["yt-dlp", "--ignore-config", "--no-playlist", "--no-warnings",
                "--socket-timeout", "30"]
        job.set(state="fetching", detail="Reading the video's page")
        info = src / "info.json"
        code, tail = job.call([*base, "-J", "--", job.url], stdout=info, timeout=180)
        if code:
            raise JobError(self.ytdlp_error(tail))
        meta = json.loads(info.read_text(encoding="utf-8"))
        title = meta.get("title") or meta["id"]
        job.set(title=title)
        if meta.get("live_status") in ("is_live", "is_upcoming"):
            raise JobError("This is a live stream that has not ended. Try again once "
                           "YouTube has the recording.")
        seconds = meta.get("duration") or 0
        if seconds > self.args.max_hours * 3600:
            raise JobError(f"This video is {seconds / 3600:.1f} hours long; the app takes up "
                           f"to {self.args.max_hours:g}.")

        job.set(detail="Downloading the picture", progress=0.0)

        def progress(line: str) -> None:
            m = re.match(r"PROGRESS\s+([\d.]+)%", line)
            if m:
                job.set(progress=min(float(m.group(1)) / 100, 1.0))
        # The kept frames are at most 640 pixels on the long side, so 720p is ample.
        code, tail = job.call(
            [*base, "--load-info-json", str(info), "-f", "bv/b", "-S", "res:720,vcodec:h264",
             "-o", str(src / "video.%(ext)s"), "--newline", "--progress",
             "--progress-template", "download:PROGRESS %(progress._percent_str)s",
             "--print", "after_move:FORMAT %(format_id)s"], on_line=progress)
        got = [p for p in src.glob("video.*") if p.suffix != ".part"]
        if code or not got:
            raise JobError(self.ytdlp_error(tail))
        job.video = got[0].rename(src / (safe_name(title) + got[0].suffix))
        fmt = next((ln.split(" ", 1)[1] for ln in tail if ln.startswith("FORMAT ")), None)

        job.set(detail="Fetching captions", progress=None)
        subs = auto = None
        choice = pick_captions(meta)
        if choice:
            kind, lang = choice
            code, tail = job.call(
                [*base, "--load-info-json", str(info), "--skip-download",
                 "--write-subs" if kind == "provided" else "--write-auto-subs",
                 "--sub-langs", re.escape(lang), "--sub-format", "json3/vtt",
                 "-o", str(src / "captions")], timeout=180)
            cues = []
            for p in src.glob("captions.*"):
                text = p.read_text(encoding="utf-8")
                if p.suffix == ".json3":
                    cues = parse_json3(text)
                elif p.suffix == ".vtt":
                    cues = parse_vtt(text, rolling=kind == "automatic")
            if not cues:
                job.status["warnings"].append("YouTube lists captions for this video, but they "
                                              "could not be fetched. The file has none.")
                choice = None
            elif kind == "provided":
                subs = src / f"youtube-captions.{lang}.srt"
                subs.write_text(to_srt(cues), encoding="utf-8")
            else:
                auto = cues
        version = subprocess.run(["yt-dlp", "--version"], capture_output=True,
                                 text=True).stdout.strip()
        fetched = dt.date.today().isoformat()
        channel = meta.get("channel") or meta.get("uploader") or "unknown channel"
        day = meta.get("upload_date") or ""
        uploaded = f", uploaded {day[:4]}-{day[4:6]}-{day[6:]}" if len(day) == 8 else ""
        label, by = (re.sub(r"([\[\]\\`*_<>])", r"\\\1", re.sub(r"\s+", " ", t)).strip()
                     for t in (title, channel))
        said = {"provided": "provided with the video", "automatic":
                "YouTube's speech recognition, in a section of their own"}
        line = (f"- Source: [{label}]({job.url}) by {by}{uploaded}; fetched {fetched} with "
                f"yt-dlp {version}; captions: "
                + (f"{said[choice[0]]} (`{choice[1].removesuffix('-orig')}`)" if choice else "none"))
        return {"line": line, "url": job.url, "title": title, "channel": channel,
                "upload_date": day or None, "license": meta.get("license"),
                "duration_s": seconds, "format_id": fmt, "fetched": fetched,
                "yt_dlp": version, "captions": choice[0] if choice else None,
                "captions_language": choice[1] if choice else None}, subs, auto

    @staticmethod
    def ytdlp_error(tail: list[str]) -> str:
        said = next((ln for ln in reversed(tail) if ln.startswith("ERROR:")), "")
        said = re.sub(r"^ERROR:\s*(\[[^\]]+\]\s*)?([A-Za-z0-9_-]{11}:\s*)?", "", said)
        said = re.split(r"\s+(?:Use --|See  ?https|Please report)", said)[0].strip()
        return ("YouTube did not give the app this video"
                + (f": {said.rstrip('.')}." if said else ".")
                + " If you have the video as a file, choose the file instead.")

    def convert(self, job: Job, out: Path, subs: Path | None) -> dict:
        job.set(state="converting", progress=None, detail="Choosing frames and writing the timeline")
        cmd = [sys.executable, str(ROOT / "v2md.py"), "convert", str(job.video), "-o", str(out),
               "--max-frames", str(job.options["max_frames"]), "--image-format", "jpg",
               "--threads", str(min(8, os.cpu_count() or 1))]
        code, tail = job.call(cmd + (["--subs", str(subs)] if subs else []))
        if code:
            text = "\n".join(tail)
            if "no video stream" in text or "no frames decoded" in text:
                raise JobError("There is no moving picture in this file that the app can read.")
            if "Invalid data found" in text or "moov atom not found" in text:
                raise JobError("This file is damaged, incomplete, or not a video.")
            raise JobError("The converter stopped: " + (tail[-1] if tail else f"exit code {code}"))
        return json.loads((out / "manifest.json").read_text(encoding="utf-8"))

    def describe(self, job: Job, out: Path, frames: int) -> bool:
        model = self.args.describe_model
        job.set(state="describing", progress=0.0, detail=f"Describing {frames} frames with {model}")

        def progress(line: str) -> None:
            m = re.match(r"\[(\d+)/(\d+)\]", line)
            if m:
                job.set(progress=int(m.group(1)) / int(m.group(2)),
                        detail=f"Described {m.group(1)} of {m.group(2)} frames with {model}")
        try:
            code, tail = job.call([sys.executable, str(ROOT / "model_layer.py"), str(out), "--model",
                                   model, "--host", self.args.ollama, "--summary"], on_line=progress)
        except Cancelled:               # at this step the file is complete without them
            job.cancelled = False
            job.status["warnings"].append(
                "The app was closed while it was describing the frames, so the file does not "
                "have the descriptions." if self.leaving else
                "You skipped the frame descriptions, so the file does not have them.")
            return False
        if code:
            print(f"job {job.id}: descriptions failed: {tail[-1:]}", file=sys.stderr)
            job.status["warnings"].append(f"The frame descriptions failed ({model} stopped), so "
                                          "the file does not have them. The rest is complete.")
        return code == 0

    def finish(self, job: Job, out: Path, manifest: dict, source: dict | None, own_subs: bool,
               described: bool) -> None:
        name = safe_name(Path(manifest["source"]["name"]).stem)
        md = (out / "video.md").read_text(encoding="utf-8")
        with zipfile.ZipFile(job.folder / "bundle.zip", "w") as z:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    kind = zipfile.ZIP_STORED if p.suffix in (".jpg", ".png") else zipfile.ZIP_DEFLATED
                    z.write(p, f"{name}/{p.relative_to(out)}", kind)
        est = manifest.get("token_estimate") or {}
        subs = (source or {}).get("captions") or (
            "in the file" if manifest["subtitles"].startswith("embedded") else None)
        job.set(result={
            "name": name, "frames": [{"file": r["file"], "ms": r["frame_ms"], "start_ms":
                                      r["start_ms"], "end_ms": r["end_ms"], "label": r["label"],
                                      "motion": r["motion"]} for r in manifest["frames"]],
            "size": manifest["output_size"], "duration_ms": manifest["frames"][-1]["end_ms"],
            "subtitles": subs, "described": bool(described),
            "md_bytes": len(md.encode()), "md_tokens_rough": len(md) // 4,
            "frame_tokens": est.get("image_tokens_if_all_opened"),
            "zip_bytes": (job.folder / "bundle.zip").stat().st_size,
            "bundle": manifest["bundle_sha256"][:16]})


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    app: App
    protocol_version = "HTTP/1.1"
    server_version = f"v2md-app/{VERSION}"
    timeout = 120

    def log_message(self, *_args) -> None:      # links and file names stay out of the log
        pass

    def send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        for k, v in {"Content-Type": ctype, "Content-Length": str(len(body)),
                     "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                     **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def reply(self, obj, code: int = 200) -> None:
        self.send(code, json.dumps(obj).encode(), "application/json")

    def refuse(self, code: int, text: str) -> None:
        self.close_connection = True            # the request body may be unread
        self.send(code, json.dumps({"error": text}).encode(), "application/json",
                  {"Connection": "close"})

    def send_path(self, path: Path, ctype: str, download: str | None = None) -> None:
        extra = {}
        if download:
            plain = download.encode("ascii", "replace").decode().replace("?", "_").replace('"', "_")
            extra["Content-Disposition"] = (f'attachment; filename="{plain}"; '
                                            f"filename*=UTF-8''{quote(download)}")
        with open(path, "rb") as f:
            self.send_response(200)
            for k, v in {"Content-Type": ctype, "Content-Length": str(os.fstat(f.fileno()).st_size),
                         "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                         **extra}.items():
                self.send_header(k, v)
            self.end_headers()
            shutil.copyfileobj(f, self.wfile, 1 << 20)

    def trusted(self) -> bool:
        """Only a page opened from this machine: the Host check stops another site's name
        being pointed at this address, the header stops another site's page posting here."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        if host not in ("localhost", "127.0.0.1"):
            return False
        return self.command == "GET" or self.headers.get("X-V2MD") == "1"

    def do_GET(self) -> None:
        if not self.trusted():
            return self.refuse(403, "Open the app at http://localhost.")
        path = urlsplit(self.path).path
        if path == "/":
            return self.send(200, (ROOT / "app.html").read_bytes(), "text/html; charset=utf-8", {
                "Content-Security-Policy": "default-src 'none'; img-src 'self'; connect-src 'self'; "
                "style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; "
                "form-action 'none'; frame-ancestors 'none'"})
        if path == "/api/config":
            return self.reply(self.app.config())
        if path == "/api/busy":         # the desktop window asks this before it closes
            return self.reply({"active": sum(1 for j in list(self.app.jobs.values())
                                             if j.status["state"] not in ENDED)})
        m = JOB_PATH.fullmatch(path)
        status = self.app.status(m.group(1)) if m else None
        if not status:
            return self.refuse(404, "There is no such conversion on this machine.")
        want, folder = m.group(2), self.app.jobs_dir / m.group(1)
        if want is None:
            return self.reply(status)
        if status["state"] == "done":
            name = status["result"]["name"]
            if want == "video.md":
                return self.send_path(folder / "out" / "video.md", "text/markdown; charset=utf-8",
                                      name + ".md")
            if want == "bundle.zip":
                return self.send_path(folder / "bundle.zip", "application/zip", name + ".zip")
            if FRAME_NAME.fullmatch(want) and (folder / "out" / want).is_file():
                kind = "image/png" if want.endswith("png") else "image/jpeg"
                return self.send_path(folder / "out" / want, kind)
        return self.refuse(404, "That file is not there.")

    def do_POST(self) -> None:
        if not self.trusted():
            return self.refuse(403, "Open the app at http://localhost.")
        u = urlsplit(self.path)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.refuse(411, "The request has no length.")
        try:
            if u.path == "/api/link":
                if length > 10_000:
                    return self.refuse(413, "That link is too long.")
                try:
                    body = json.loads(self.rfile.read(length))
                    link, options = str(body["url"]), self.options(body)
                except (ValueError, KeyError, TypeError, AttributeError):
                    return self.refuse(400, "The request could not be read.")
                if not shutil.which("yt-dlp"):
                    raise JobError("This machine has no yt-dlp, so the app cannot fetch links. "
                                   "Choose a file instead.")
                url = youtube_url(link)
                job = self.app.new_job("link", url, options, url)
                self.app.submit(job)
                return self.reply({"id": job.id}, 201)
            if u.path == "/api/upload":
                return self.upload(length, {k: v[0] for k, v in parse_qs(u.query).items()})
            m = JOB_PATH.fullmatch(u.path)
            if m and m.group(2) == "cancel" and m.group(1) in self.app.jobs:
                self.rfile.read(min(length, 10_000))
                job = self.app.jobs[m.group(1)]
                if job.status["state"] not in ENDED:
                    job.stop()
                    if job is not self.app.current:
                        job.set(state="cancelled")
                return self.reply({"ok": True})
        except JobError as e:
            return self.refuse(400, str(e))
        return self.refuse(404, "There is nothing at this address.")

    @staticmethod
    def options(given: dict) -> dict:
        frames = int(given.get("max_frames", 60))
        if frames not in FRAME_LIMITS:
            raise JobError("The frame limit must be 20, 60 or 150.")
        return {"max_frames": frames, "describe": str(given.get("describe", "")) in ("1", "True", "true")}

    def upload(self, length: int, query: dict) -> None:
        name = Path(query.get("name", "").replace("\\", "/")).name
        ext = Path(name).suffix.lower()
        if ext not in VIDEO_EXT:
            raise JobError("That file type is not a video the app takes. It takes "
                           + ", ".join(sorted(e[1:] for e in VIDEO_EXT)) + ".")
        if length <= 0:
            raise JobError("That file is empty.")
        if length > self.app.args.max_upload_gb * 1e9:
            return self.refuse(413, f"That file is over {self.app.args.max_upload_gb:g} GB.")
        if shutil.disk_usage(self.app.jobs_dir).free < length + 5 * 10**9:
            return self.refuse(507, "There is not enough free disk space for that file.")
        try:
            options = self.options(query)
        except ValueError:
            return self.refuse(400, "The request could not be read.")
        job = self.app.new_job("file", name, options)
        src = job.folder / "source"
        src.mkdir()
        job.video = src / (safe_name(Path(name).stem) + ext)
        left = length
        try:
            with open(job.video, "wb") as f:
                while left:
                    chunk = self.rfile.read(min(left, 1 << 20))
                    if not chunk:
                        raise ConnectionError
                    f.write(chunk)
                    left -= len(chunk)
        except OSError:                          # the browser went away, or the disk filled
            del self.app.jobs[job.id]
            shutil.rmtree(job.folder, ignore_errors=True)
            self.close_connection = True
            return
        self.app.submit(job)
        self.reply({"id": job.id}, 201)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Local web page: video file or YouTube link to Markdown")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--work", default="~/v2md-app", help="folder for jobs (default ~/v2md-app)")
    ap.add_argument("--describe-model", default="mistral-small3.2:24b",
                    help="Ollama vision model for frame descriptions (default mistral-small3.2:24b)")
    ap.add_argument("--ollama", default="http://localhost:11434", help="Ollama server")
    ap.add_argument("--max-hours", type=float, default=4, help="longest YouTube video (default 4)")
    ap.add_argument("--max-upload-gb", type=float, default=8, help="largest upload (default 8)")
    args = ap.parse_args(argv)
    app = Handler.app = App(args)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.daemon_threads = True

    def leave(*_sig) -> None:
        """Stop every unfinished job and give the worker up to five seconds to clear up
        after them, so that no copy of a video outlives the app."""
        def unfinished() -> list[Job]:
            return [j for j in list(app.jobs.values()) if j.status["state"] not in ENDED]
        app.leaving = True
        try:
            server.socket.close()               # the port is free for the next start at once
        except OSError:
            pass
        for job in unfinished():
            job.stop()
        limit = time.monotonic() + 5
        while (unfinished() or app.current) and time.monotonic() < limit:
            time.sleep(0.05)
        for job in unfinished():                # one that would not stop in time
            shutil.rmtree(job.folder / "source", ignore_errors=True)
        os._exit(0)
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, leave)
    missing = [t for t in ("ffmpeg", "ffprobe", "yt-dlp") if not shutil.which(t)]
    if missing:
        print("not found on PATH: " + ", ".join(missing), file=sys.stderr)
    print(f"v2md app {VERSION}: open http://localhost:{args.port}  (Ctrl-C stops it)", flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
