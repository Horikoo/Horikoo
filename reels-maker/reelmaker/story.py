"""Step 1 - write the story script with Claude (or load one from a JSON file)."""

import json
from pathlib import Path

from .config import CHARS_PER_MINUTE, PALETTES

MODEL = "claude-opus-5-5"

TONES = list(PALETTES.keys())

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Short on-screen title, max ~16 characters"},
        "hook": {"type": "string", "description": "First spoken line (1 sentence) that makes viewers stay"},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "narration": {"type": "string"},
                    "image_keywords": {"type": "string", "description": "2-5 English words for a stock photo search"},
                    "tone": {"type": "string", "enum": TONES},
                },
                "required": ["narration", "image_keywords", "tone"],
                "additionalProperties": False,
            },
        },
        "ending": {"type": "string", "description": "Closing line + soft call to follow/save"},
        "caption": {"type": "string", "description": "Post caption for Instagram, 2-4 lines"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "sources": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Where the true story is documented (books, news outlets, museums, etc.)",
        },
    },
    "required": ["title", "hook", "scenes", "ending", "caption", "hashtags", "sources"],
    "additionalProperties": False,
}

LANG_NAMES = {"ko": "Korean", "ja": "Japanese", "en": "English"}

SYSTEM = """You write narration scripts for short vertical story videos (Instagram Reels, YouTube Shorts).
The style: slow, emotional, cinematic voice-over, like a late-night radio storyteller.

Rules for "true story" requests:
- Only use stories that are genuinely real AND widely documented (well-known news stories, historical
  events, published biographies). Never invent a story and call it true.
- Keep the core facts (names, places, years, what happened) accurate. You may add atmosphere and feeling,
  but do not invent specific facts, quotes, or numbers. If a detail is uncertain, leave it out.
- List where the story is documented in "sources".
- Avoid stories centred on graphic violence, suicide, or abuse of children; prefer love, loyalty,
  sacrifice, farewell, kindness of strangers, reunions.

Writing rules:
- Short sentences (each under ~45 characters in Korean/Japanese, ~18 words in English) so the subtitles fit.
- Every scene is 2-5 sentences. Each scene has an English stock-photo search phrase that matches the mood
  without showing identifiable real people's faces (e.g. "empty train station dusk", "old letter hands").
- Open with a hook that creates curiosity in the first 3 seconds. End with a line that lingers.
- No emojis or hashtags inside the narration."""


def target_chars(minutes: float, lang: str) -> int:
    return int(minutes * CHARS_PER_MINUTE.get(lang, 300))


def generate_story(topic: str, minutes: float, lang: str = "ko") -> dict:
    import anthropic

    client = anthropic.Anthropic()
    chars = target_chars(minutes, lang)
    unit = "words" if lang == "en" else "characters"
    if lang == "en":
        chars = int(minutes * 140)  # words per minute
    scene_count = max(4, round(minutes * 3))

    prompt = (
        f"Topic / request: {topic}\n\n"
        f"Language of all narration, title, caption: {LANG_NAMES.get(lang, lang)}\n"
        f"Target video length: {minutes} minutes of narration, so the hook + all scenes + ending together "
        f"should be about {chars} {unit} long (this matters - do not write much shorter).\n"
        f"Use about {scene_count} scenes.\n"
        f"Hashtags: 8-15, without the # sign, mixing {LANG_NAMES.get(lang, lang)} and English."
    )

    print(f"  Asking Claude ({MODEL}) for a ~{minutes} min script...")
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=64000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
        # If Claude's safety filter declines, the API automatically retries on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        response = stream.get_final_message()

    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this topic. Try wording it differently.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("The script was cut off (too long). Try a shorter --minutes value.")

    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def load_story(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_story(story: dict) -> dict:
    for key in ("title", "hook", "scenes", "ending"):
        if key not in story:
            raise ValueError(f"Story JSON is missing '{key}'")
    for scene in story["scenes"]:
        scene.setdefault("image_keywords", "cinematic moody landscape")
        if scene.get("tone") not in PALETTES:
            scene["tone"] = "dusk"
    story.setdefault("caption", story["title"])
    story.setdefault("hashtags", [])
    story.setdefault("sources", [])
    return story


# ------------------------------------------------------------------ 15-second YouTube Shorts
# Different kinds of true stories, rotated so the channel doesn't feel repetitive.
SHORT_CATEGORIES = [
    "a loyal animal (dog, cat, horse, dolphin, bird...) and the people it loved",
    "a stranger's unexpected kindness that changed someone's life",
    "a parent's or grandparent's sacrifice for their child",
    "a long-lost family reunion after many years",
    "an ordinary person who saved lives (rescue, firefighter, nurse, passer-by)",
    "an athlete's moment of sportsmanship or comeback",
    "a teacher and a student",
    "love that lasted a lifetime (old couples, promises kept)",
    "a child's act of kindness that moved a whole town or country",
    "humanity and compassion during war or disaster",
    "a doctor, scientist or inventor who helped people without seeking money or fame",
    "a famous person's little-known kind act (only if well documented)",
]

SHORT_SYSTEM = SYSTEM + """

THIS IS A 15-SECOND YOUTUBE SHORT. Extreme brevity:
- hook: exactly 1 short sentence that grabs attention in the first 2 seconds.
- scenes: exactly 3 scenes, each exactly 1 short sentence.
- ending: 1 short sentence that gives the emotional payoff (the twist / the touching truth).
- The whole narration (hook + scenes + ending) must be about {chars} {unit} in total. Never longer.
- title: max 14 characters, curiosity-driven (it is shown on screen the whole time).
- youtube_title: max 60 characters, emotional, makes people tap. Do not add #shorts (added automatically).
- story_id: a short English identifier of the real story, e.g. "Hachiko the Akita, Shibuya 1925".
- Pick a DIFFERENT real story from every story_id listed as already used.
- hook_en, narration_en (per scene), ending_en: natural English translations shown as a second subtitle
  line. Translate sentence by sentence (same number of sentences, same order), short and simple."""

SHORT_SCHEMA = json.loads(json.dumps(SCHEMA))
SHORT_SCHEMA["properties"]["story_id"] = {"type": "string"}
SHORT_SCHEMA["properties"]["youtube_title"] = {"type": "string"}
SHORT_SCHEMA["required"] += ["story_id", "youtube_title", "hook_en", "ending_en"]
SHORT_SCHEMA["properties"]["hook_en"] = {"type": "string"}
SHORT_SCHEMA["properties"]["ending_en"] = {"type": "string"}
_scene = SHORT_SCHEMA["properties"]["scenes"]["items"]
_scene["properties"]["narration_en"] = {"type": "string"}
_scene["required"].append("narration_en")

# total narration length for 15 seconds (speech ~12s + short pauses + music tail)
SHORT_CHARS = {"ko": 75, "ja": 85, "en": 38}


def _ask_claude(system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": schema}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        response = stream.get_final_message()
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this request. Try again or change the category.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("The script was cut off.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def generate_short(lang: str, used_ids: list[str], category: str, topic: str = "") -> dict:
    unit = "words" if lang == "en" else "characters (including spaces)"
    chars = SHORT_CHARS.get(lang, 62)
    used = "\n".join(f"- {u}" for u in used_ids[-400:]) or "(none yet)"
    prompt = (
        f"Write one 15-second touching TRUE story Short.\n"
        f"Story type for today: {topic or category}\n"
        f"Language of narration, title, youtube_title, caption: {LANG_NAMES.get(lang, lang)}\n"
        f"Hashtags: 5-8, without the # sign, mixing {LANG_NAMES.get(lang, lang)} and English.\n\n"
        f"Stories already used on this channel (do NOT repeat any of them):\n{used}"
    )
    print(f"  Asking Claude ({MODEL}) for a 15-second story: {topic or category}")
    return _ask_claude(SHORT_SYSTEM.format(chars=chars, unit=unit), prompt, SHORT_SCHEMA, 16000)


# ------------------------------------------------------------------ 15-second encouraging quote Shorts
# Who the quote is for: people going through something hard. Rotated so every day speaks to someone new.
QUOTE_CATEGORIES = [
    "someone who failed and feels like giving up",
    "someone exhausted from working hard every day for their family",
    "someone who lost their job or whose business is struggling",
    "someone grieving the loss of a loved one",
    "someone feeling lonely or left out",
    "someone fighting an illness or injury",
    "someone starting over late in life",
    "someone with debt or money worries",
    "someone whose effort nobody seems to notice",
    "someone afraid of the future",
    "someone who keeps comparing themselves to others",
    "someone getting back up after a big fall",
]

QUOTE_SYSTEM = """You write 15-second YouTube Shorts that give strength to people who are going through a hard time.
Each Short is built around ONE real quote by a real, well-known person.

Accuracy rules (very important):
- Use only quotes whose wording AND attribution are well documented (a book, speech, letter or recorded interview
  you can name). Never use a quote that is commonly misattributed or whose origin is disputed
  (e.g. many quotes credited to Einstein, Churchill, Buddha, Marilyn Monroe online are not theirs).
  If unsure, choose a different quote.
- Translate the quote faithfully. Do not change its meaning.
- In "sources", write the original-language quote in quotation marks, the person, and where it comes from
  (e.g. 'Helen Keller, "Optimism" (1903): "Although the world is full of suffering, it is full also of the overcoming of it."').

Tone (most important): the viewer should feel moved, a lump in the throat, and then lifted up with new strength.
- Speak to the viewer like someone who truly understands their pain: warm, gentle, never preachy or cheesy.
- Pick a quote whose story behind it is moving (the person suffered and overcame), so the words carry weight.
- Scene 3 + ending tie the quote back to the viewer's own day and end on quiet strength and hope,
  e.g. "오늘을 버틴 당신은, 이미 그 이겨냄의 일부입니다." Make the last line the one people want to save.

Structure (extreme brevity, it must fit 15 seconds):
- hook: 1 short sentence introducing who said it, with one detail that makes it hit harder
  (e.g. "보지도 듣지도 못했던 헬렌 켈러가 말했다.").
- scenes: exactly 3 scenes, each exactly 1 short sentence. Scenes 1-2 carry the quote itself (split in two).
  Scene 3 turns to the viewer warmly ("오늘을 버틴 당신은,").
- ending: 1 short sentence that is moving and gives strength. Never preachy, never fake promises.
- The whole narration (hook + scenes + ending) must be about {chars} {unit} in total. Never longer.
- title: max 14 characters, e.g. "오늘의 명언" or a short phrase from the quote.
- youtube_title: max 60 characters, speaks to someone struggling, makes them tap. No #shorts.
- story_id: "Quote: <person> - <first words of the quote in English>".
- Pick a DIFFERENT quote from every story_id listed as already used (another quote by the same person is fine).
- image_keywords: calm, hopeful stock-photo scenes (sunrise, road, rain on window, hands), no faces of real people.
- caption: 2-3 warm lines for the YouTube description.
- hook_en, narration_en (per scene), ending_en: natural English, sentence by sentence (same number of sentences,
  same order). For the quote itself use the person's ORIGINAL English wording when the quote is in English.
- Avoid politics, religion-specific preaching, and anything about suicide or self-harm.
- Short sentences, no emojis or hashtags in the narration."""


def generate_quote_short(lang: str, used_ids: list[str], category: str, topic: str = "") -> dict:
    unit = "words" if lang == "en" else "characters (including spaces)"
    chars = SHORT_CHARS.get(lang, 62)
    used = "\n".join(f"- {u}" for u in used_ids[-400:]) or "(none yet)"
    prompt = (
        f"Write one 15-second encouraging quote Short.\n"
        f"Who it is for today: {topic or category}\n"
        f"Language of narration, title, youtube_title, caption: {LANG_NAMES.get(lang, lang)}\n"
        f"Hashtags: 5-8, without the # sign, mixing {LANG_NAMES.get(lang, lang)} and English.\n\n"
        f"Quotes already used on this channel (do NOT repeat any of them):\n{used}"
    )
    print(f"  Asking Claude ({MODEL}) for an encouraging quote: {topic or category}")
    return _ask_claude(QUOTE_SYSTEM.format(chars=chars, unit=unit), prompt, SHORT_SCHEMA, 16000)
