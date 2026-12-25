"""Client (customer channel) profiles.

Every client has its own folder:
  clients/<id>/client.json    settings (topic, language, voice, style, upload)
  clients/<id>/history.json   stories already used (created automatically)
  clients/<id>/photos/        optional: the client's own pictures
  clients/<id>/music.mp3      optional: the client's own (licensed) music
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import FONT_CHOICES, PALETTES, ROOT, VOICES

CLIENTS_DIR = ROOT / "clients"
LANGS = ("ko", "ja", "en")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ID_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}")
VOICE_RE = re.compile(r"[a-z]{2}-[A-Z]{2}-\w+Neural")


class ClientError(ValueError):
    """A mistake in client.json, explained in plain Korean."""


@dataclass
class Client:
    id: str
    name: str
    enabled: bool = False
    days: list[str] = field(default_factory=lambda: list(DAYS))
    language: str = "ko"
    voice: str = ""                  # preset name or a full Edge voice name; empty = female voice
    content_type: str = "true_story"  # "true_story" or "info"
    topics: list[str] = field(default_factory=list)
    facts: list[str] = field(default_factory=list)
    instructions: str = ""
    avoid: list[str] = field(default_factory=list)
    call_to_action: str = ""
    font: str = "serif"
    title_color: str = "#FFECD9"
    hook_color: str = "#FFF4E8"
    subtitle_color: str = "#FFFFFF"
    brand_label: str = ""
    tones: list[str] = field(default_factory=lambda: list(PALETTES))
    music_mood: str = "random"
    privacy: str = "private"
    hashtags: list[str] = field(default_factory=list)
    description_footer: str = ""

    @property
    def folder(self) -> Path:
        return CLIENTS_DIR / self.id

    @property
    def history_path(self) -> Path:
        return self.folder / "history.json"

    @property
    def secret_key(self) -> str:
        return self.id.upper().replace("-", "_")

    @property
    def token_env(self) -> str:
        """Each client has its own token name, so a video can never go to another client's channel."""
        return f"YT_REFRESH_TOKEN_{self.secret_key}"

    @property
    def voice_name(self) -> str:
        return VOICES.get(self.voice or f"{self.language}-female", self.voice)

    @property
    def photos(self) -> Path | None:
        from .visuals import IMAGE_EXTS

        folder = self.folder / "photos"
        has_photo = folder.is_dir() and any(p.suffix.lower() in IMAGE_EXTS for p in folder.iterdir())
        return folder if has_photo else None

    @property
    def music(self) -> Path | None:
        track = self.folder / "music.mp3"
        return track if track.exists() else None


def _problems(c: Client) -> list[str]:
    out = []

    def one_of(key: str, allowed) -> None:
        if getattr(c, key) not in allowed:
            out.append(f"{key}: '{getattr(c, key)}' 은(는) 쓸 수 없습니다. 가능한 값: {', '.join(allowed)}")

    def all_of(key: str, allowed) -> None:
        bad = [v for v in getattr(c, key) if v not in allowed]
        if bad:
            out.append(f"{key}: {', '.join(bad)} 은(는) 쓸 수 없습니다. 가능한 값: {', '.join(allowed)}")
        if not getattr(c, key):
            out.append(f"{key}: 최소 1개는 넣어 주세요.")

    if not c.name.strip():
        out.append("name: 고객 이름을 넣어 주세요.")
    one_of("language", LANGS)
    one_of("content_type", ("true_story", "info"))
    one_of("font", FONT_CHOICES)
    one_of("music_mood", ("sad", "warm", "random"))
    one_of("privacy", ("private", "unlisted", "public"))
    all_of("days", DAYS)
    all_of("tones", PALETTES)
    if c.voice and c.voice not in VOICES and not VOICE_RE.fullmatch(c.voice):
        out.append(f"voice: '{c.voice}' 은(는) 없는 목소리입니다. 가능한 값: {', '.join(VOICES)}")
    elif c.voice and not c.voice.startswith(c.language + "-"):
        out.append(f"voice: '{c.voice}' 은(는) language '{c.language}' 와 언어가 다릅니다.")
    for key in ("title_color", "hook_color", "subtitle_color"):
        if not COLOR_RE.fullmatch(getattr(c, key)):
            out.append(f"{key}: '#FFCC00' 같은 색상 코드로 써 주세요.")
    if c.content_type == "info" and not c.topics:
        out.append("topics: content_type 이 info 이면 주제를 최소 1개 넣어 주세요.")
    return out


def load(client_id: str) -> Client:
    if not ID_RE.fullmatch(client_id):
        raise ClientError(f"고객 ID '{client_id}' 는 영어 소문자, 숫자, 하이픈(-)만 쓸 수 있습니다. 예: busan-cafe")
    path = CLIENTS_DIR / client_id / "client.json"
    if not path.exists():
        raise ClientError(f"'{client_id}' 고객이 없습니다. 등록된 고객: {', '.join(all_ids()) or '없음'}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ClientError(f"{client_id}/client.json {exc.lineno}번째 줄 근처에 쉼표나 따옴표 실수가 있습니다.") from exc
    if not isinstance(data, dict):
        raise ClientError(f"{client_id}/client.json 은 {{ }} 로 감싸야 합니다.")

    problems = []
    defaults = Client(id=client_id, name="")
    for key, value in data.items():
        if key == "id" or key not in Client.__dataclass_fields__:
            problems.append(f"{key}: 모르는 항목입니다 (오타인지 확인해 주세요).")
            continue
        expected = type(getattr(defaults, key))
        ok = type(value) is expected and (expected is not list or all(isinstance(v, str) for v in value))
        if not ok:
            kind = {str: '"글자"', bool: "true 또는 false", list: '["글자", "글자"]'}[expected]
            problems.append(f"{key}: {kind} 형식으로 써 주세요.")
    if not problems:
        client = Client(id=client_id, **{"name": "", **data})
        problems = _problems(client)
    if problems:
        raise ClientError(f"{client_id}/client.json 을 고쳐 주세요:\n" + "\n".join(f"  - {p}" for p in problems))
    return client


def all_ids() -> list[str]:
    """Folders starting with '_' (the template) are not clients."""
    return sorted(p.parent.name for p in CLIENTS_DIR.glob("*/client.json") if not p.parent.name.startswith("_"))


def create(client_id: str, name: str) -> Path:
    if not ID_RE.fullmatch(client_id):
        raise ClientError("고객 ID 는 영어 소문자, 숫자, 하이픈(-)만 쓸 수 있습니다. 예: busan-cafe")
    path = CLIENTS_DIR / client_id / "client.json"
    if path.exists():
        raise ClientError(f"'{client_id}' 고객이 이미 있습니다.")
    data = json.loads((CLIENTS_DIR / "_template" / "client.json").read_text(encoding="utf-8"))
    data["name"] = name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
