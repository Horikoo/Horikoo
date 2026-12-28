#!/usr/bin/env python3
"""
Make ONE 15-second touching true-story YouTube Short and (optionally) upload it.

  # make + upload (needs ANTHROPIC_API_KEY and the YT_* secrets)
  python make_short.py

  # make only, no upload (check the video first)
  python make_short.py --no-upload

  # test without any API key, using a ready-made 15-second script
  python make_short.py --story samples/short_hachiko_ko.json --no-upload

  # make a Short for one client channel (settings in clients/<id>/client.json)
  python make_short.py --client example-cafe --no-upload

Every story used is remembered in shorts_history.json (clients: clients/<id>/history.json)
so a channel never repeats a story.
"""

import argparse
import json
import random
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from make_reel import slug
from reelmaker import clients, music, render, story as story_mod, visuals, voice, youtube
from reelmaker.config import OUTPUT_DIR, ROOT, VOICES

HISTORY = ROOT / "shorts_history.json"
MAX_SECONDS = 17.0   # aim for ~15s; if the voice runs long we speed it up a little
RATES = ["+0%", "+10%", "+20%", "+28%"]
AI_NOTE = {
    "ko": "※ 실제 있었던 이야기를 바탕으로 AI 내레이션으로 제작했습니다.",
    "ja": "※ 実話をもとに、AIナレーションで制作しています。",
    "en": "※ Based on a true story, narrated with an AI voice.",
}


AI_NOTE_INFO = {
    "ko": "※ AI 내레이션으로 제작했습니다.",
    "ja": "※ AIナレーションで制作しています。",
    "en": "※ Narrated with an AI voice.",
}


def load_history(path: Path) -> list[dict]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def main() -> int:
    p = argparse.ArgumentParser(description="Make a 15-second true-story YouTube Short.")
    p.add_argument("--story", type=Path, help="Use an existing short story JSON instead of asking Claude")
    p.add_argument("--topic", default="", help="Optional: force a story type (otherwise rotates automatically)")
    p.add_argument("--client", default="", help="Client id: use the settings in clients/<id>/client.json")
    p.add_argument("--lang", default=None, choices=["ko", "ja", "en"], help="Default: ko")
    p.add_argument("--voice", default=None, help=f"Voice preset ({', '.join(VOICES)})")
    p.add_argument("--privacy", default=None, choices=["public", "unlisted", "private"], help="Default: public")
    p.add_argument("--no-upload", action="store_true", help="Only make the video")
    p.add_argument("--tts", default="edge", choices=["edge", "none"])
    p.add_argument("--out", type=Path, default=OUTPUT_DIR)
    args = p.parse_args()

    client = None
    if args.client:
        if args.lang or args.voice or args.privacy:
            p.error("--client uses its own language, voice and privacy (edit client.json instead)")
        try:
            client = clients.load(args.client)
        except clients.ClientError as exc:
            print(exc, file=sys.stderr)
            return 1
        lang, voice_name, privacy = client.language, client.voice_name, client.privacy
        history_path, token_env = client.history_path, client.token_env
        out_dir = args.out / client.id
        print(f"Client: {client.name} ({client.id})")
    else:
        lang, privacy = args.lang or "ko", args.privacy or "public"
        voice_name = VOICES.get(args.voice or f"{lang}-female", args.voice)
        history_path, token_env, out_dir = HISTORY, "YT_REFRESH_TOKEN", args.out
    history = load_history(history_path)
    style = render.client_style(client) if client else render.Style()
    render.use_short_pace()

    print("1/6  Story script")
    if args.story:
        data = story_mod.load_story(args.story)
    elif client:
        topics = client.topics or story_mod.SHORT_CATEGORIES
        data = story_mod.generate_client_short(client, [h["story_id"] for h in history],
                                               args.topic or topics[len(history) % len(topics)])
    else:
        category = story_mod.SHORT_CATEGORIES[len(history) % len(story_mod.SHORT_CATEGORIES)]
        data = story_mod.generate_short(lang, [h["story_id"] for h in history], category, args.topic)
    data = story_mod.validate_story(data)
    if client:
        story_mod.limit_tones(data, client.tones)
    data.setdefault("story_id", data["title"])
    data.setdefault("youtube_title", data["title"])
    if any(h["story_id"].lower() == data["story_id"].lower() for h in history) and not args.story:
        print(f"  Warning: '{data['story_id']}' was used before.")
    print(f"  Story: {data['story_id']}\n  Title: {data['youtube_title']}")

    folder = out_dir / f"{datetime.now():%Y%m%d_%H%M}_{slug(data['title'])}"
    work = folder / "_work"
    work.mkdir(parents=True, exist_ok=True)
    (folder / "story.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print("2/6  Narration")
    for rate in RATES:
        lines = voice.synthesize(data, work / "voice", voice_name, lang, rate=rate, engine=args.tts)
        starts, scene_starts, total = render.build_timeline(lines, len(data["scenes"]))
        print(f"  Speed {rate}: {total:.1f} seconds")
        if total <= MAX_SECONDS or args.tts == "none":
            break

    print("3/6  Backgrounds")
    bgs = visuals.make_backgrounds(data, work / "bg", client.photos if client else None,
                                   offset=len(history) * len(data["scenes"]))

    print("4/6  Music")
    narration = render.mix_narration(lines, starts, total, work / "narration.wav")
    if client and client.music:
        bgm = music.loop_track(client.music, total, work / "music.wav")
    else:
        mood = client.music_mood if client and client.music_mood != "random" else random.choice(["sad", "warm"])
        bgm = music.compose(total, work / "music.wav", mood=mood, seed=random.randint(1, 10_000))

    print("5/6  Video")
    subs = render.write_ass(data, lines, starts, total, work / "subs.ass", lang, style)
    final = render.render_video(bgs, scene_starts, total, narration, bgm, subs, work,
                                folder / "short.mp4", music_volume=0.25)

    tags = [re.sub(r"\s+", "", t.lstrip("#")) for t in (client.hashtags if client else []) + data.get("hashtags", [])]
    tags = list(dict.fromkeys(t for t in tags if t))
    hashtag_line = " ".join(f"#{t}" for t in ["shorts"] + tags)
    description = f"{data['caption']}\n\n"
    if data.get("sources"):
        description += "📚 출처 / Sources:\n" + "\n".join(f"- {s}" for s in data["sources"]) + "\n\n"
    if client and client.description_footer:
        description += f"{client.description_footer}\n\n"
    ai_note = AI_NOTE_INFO if client and client.content_type == "info" else AI_NOTE
    description += f"{ai_note.get(lang, ai_note['en'])}\n\n{hashtag_line}\n"
    title = f"{data['youtube_title']} #shorts"
    (folder / "youtube.txt").write_text(f"{title}\n\n{description}", encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"  {final}  ({total:.1f}s)")

    print("6/6  YouTube upload")
    url = ""
    if args.no_upload:
        print("  Skipped (--no-upload).")
    elif not youtube.credentials_available(token_env):
        print(f"  Skipped: YT_CLIENT_ID / YT_CLIENT_SECRET / {token_env} are not set.")
    else:
        url = youtube.upload(final, title, description, ["shorts"] + tags, lang, privacy, token_env)
        print(f"  Uploaded: {url}")

    if not args.story:
        history.append({
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "story_id": data["story_id"],
            "title": data["youtube_title"],
            "url": url,
            "sources": data.get("sources", []),
        })
        history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("\nDone!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
