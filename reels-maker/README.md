# 🎬 자동 릴스 메이커 (Reels Maker)

주제 한 줄만 넣으면 **대본 → 내레이션 음성 → 배경 이미지 → 배경음악 → 자막**까지
전부 자동으로 만들어 주는 세로형(9:16) 스토리 영상 제작기입니다.

> 예: `"슬프고 아름다운 실화"` + `5분` → 5분짜리 감성 내레이션 영상 완성

---

## ✨ 무엇을 자동으로 해주나요?

| 단계 | 하는 일 | 사용하는 것 (무료/유료) |
|---|---|---|
| 1. 대본 | 실화 기반 스토리를 장면별로 작성, 캡션·해시태그·출처까지 | Claude API (유료, 영상 1개당 약 몇백 원 수준) |
| 2. 음성 | 문장마다 자연스러운 AI 내레이션 | Microsoft Edge 음성 (무료) |
| 3. 배경 | 장면 분위기에 맞는 사진 + 천천히 줌인/줌아웃 | 내 사진 / Pexels 무료 사진 / 자동 생성 배경 |
| 4. 음악 | 잔잔한 피아노 BGM 자동 작곡, 말할 때는 음악이 자동으로 작아짐 | 직접 생성 (저작권 걱정 없음) |
| 5. 영상 | 1080×1920 MP4, 자막·제목 삽입, 커버 이미지, 캡션 파일 | ffmpeg |

결과물 (`output/날짜_제목/` 폴더):
- `reel.mp4` – 완성 영상
- `reel_part1.mp4`, `reel_part2.mp4` … – `--split` 사용 시 나눠진 영상
- `cover.jpg` – 릴스 커버(썸네일)
- `caption.txt` – 바로 붙여넣는 게시글 문구 + 해시태그 + 출처
- `story.json` – 대본 (고쳐서 다시 만들 수 있음)

---

## 📱 방법 A — 휴대폰으로 사용하기 (GitHub Actions, 설치 필요 없음)

**처음 한 번만 설정:**
1. GitHub 저장소 → **Settings → Secrets and variables → Actions → New repository secret**
2. `ANTHROPIC_API_KEY` 추가 (https://console.anthropic.com 에서 발급, 블로그 자동화에 쓰던 키와 같은 것 사용 가능)
3. (선택) `PEXELS_API_KEY` 추가 — https://www.pexels.com/api/ 에서 무료 발급. 넣으면 실제 사진 배경을 사용합니다.

**영상 만들 때마다:**
1. 저장소 → **Actions** 탭 → **Make story reel** → **Run workflow**
2. 주제, 길이(분), 언어, 목소리 입력 → 초록색 **Run workflow** 버튼
3. 10~20분 후 완료되면 실행 기록 맨 아래 **Artifacts** 에서 zip 다운로드 → 영상 확인

> 자동으로 주 2회 영상을 만들고 싶다면 `.github/workflows/make-reel.yml` 의 `schedule` 부분 주석(#)을 지우세요.

---

## 💻 방법 B — 내 컴퓨터에서 사용하기

```bash
# 1) 준비 (처음 한 번)
#    - Python 3.10 이상, ffmpeg 설치 (Mac: brew install ffmpeg / Windows: winget install ffmpeg)
cd reels-maker
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # Windows PowerShell: $env:ANTHROPIC_API_KEY="sk-ant-..."
export PEXELS_API_KEY=...                # 선택

# 2) 영상 만들기
python make_reel.py --topic "슬프고 아름다운 실화" --minutes 5
```

### 자주 쓰는 예시

```bash
# API 키 없이 샘플 대본(충견 하치코 실화)으로 바로 만들어 보기
python make_reel.py --story samples/hachiko_ko.json

# 남자 목소리, 조금 더 느리게
python make_reel.py --topic "전쟁 속에서 지켜낸 사랑 실화" --voice ko-male --rate -15%

# 일본어 영상
python make_reel.py --topic "悲しくて美しい実話" --lang ja --voice ja-female

# 내 사진 + 내 음악으로
python make_reel.py --topic "돌고래가 사람을 구한 실화" --images ./my_photos --music ./bgm.mp3

# 5분 영상 + 릴스용 90초 파트로도 자르기
python make_reel.py --topic "감동적인 가족 실화" --minutes 5 --split 90

# 대본(story.json)을 직접 고친 뒤 다시 만들기
python make_reel.py --story output/20261031_1800_제목/story.json

# 소리 없이 화면만 빠르게 미리보기 (인터넷 없이도 가능)
python make_reel.py --story samples/hachiko_ko.json --tts none
```

### 전체 옵션

| 옵션 | 설명 | 기본값 |
|---|---|---|
| `--topic` | 이야기 주제 (Claude가 대본 작성) | – |
| `--story` | 이미 있는 대본 JSON 사용 | – |
| `--minutes` | 목표 길이(분) | 5 |
| `--lang` | `ko` / `ja` / `en` | ko |
| `--voice` | `ko-female`, `ko-male`, `ja-female`, `ja-male`, `en-female`, `en-male` | 언어별 여성 |
| `--rate` | 말하기 속도 (`-15%` 느리게, `+5%` 빠르게) | -8% |
| `--images` | 내 사진 폴더 (파일 이름 순서대로 사용) | – |
| `--music` | 내 배경음악 파일 | 자동 작곡 |
| `--music-mood` | `sad` (슬픈) / `warm` (따뜻한) | sad |
| `--music-volume` | 배경음악 크기 0~1 | 0.22 |
| `--split` | N초 단위로 파트 나누기 (0 = 안 나눔) | 0 |
| `--tts` | `edge` (실제 음성) / `none` (무음 미리보기) | edge |

---

## ⚠️ 꼭 알아두세요

1. **영상 길이 제한** — 인스타그램 릴스는 업로드 길이 제한이 있습니다(현재 최대 약 3분, 정책은 수시로 바뀜).
   5분 영상은 **유튜브 / 페이스북 일반 영상**에 올리고, 릴스·쇼츠에는 `--split 90` 으로 나눈 파트를
   "1편, 2편…" 시리즈로 올리는 방법을 추천합니다. (시리즈는 팔로우 유도에도 효과적입니다.)
2. **"실화"의 정확성** — Claude에게 "널리 기록된 진짜 이야기만, 사실을 지어내지 말 것"을 지시하고
   `caption.txt` 에 출처를 함께 적도록 했습니다. 그래도 AI는 실수할 수 있으니, **올리기 전에 출처를 한 번 확인**해 주세요.
3. **저작권** — 배경음악은 프로그램이 직접 만든 것이라 안전합니다. Pexels 사진도 상업적 이용이 무료입니다.
   직접 음악을 넣을 때는 사용 허가가 있는 음원만 쓰세요.
4. **AI 음성 표시** — 인스타그램/유튜브는 AI 생성 콘텐츠 표시(라벨)를 권장합니다. 업로드할 때 "AI 정보" 옵션을 켜 두면 안전합니다.

---

## ⏱ 유튜브 쇼츠 자동 업로드 (15초 감동 실화, 하루 2개)

`make_short.py` + `.github/workflows/daily-shorts.yml` 이 **매일 11:47, 18:47 (한국 시간)** 에
15초짜리 감동 실화 쇼츠를 1개씩 만들어 유튜브에 자동으로 올립니다.

- 대본: Claude가 실제로 기록된 실화만 골라 15초 분량(훅 1문장 + 3장면 + 마무리)으로 작성
- 같은 이야기 반복 방지: 올린 이야기는 `shorts_history.json` 에 자동 기록
- 이야기 종류 자동 순환: 동물의 충성, 낯선 사람의 친절, 가족의 희생, 재회, 구조 영웅 등 12가지
- 설명란: 캡션 + 출처 + "AI 내레이션" 안내 + 해시태그 자동 작성, 유튜브 "AI 생성 콘텐츠" 표시도 자동으로 켬
- 업로드하지 않을 때도 영상은 Actions 실행 기록의 **Artifacts** 에서 7일간 다운로드 가능

### 처음 한 번만 하는 설정 (약 20~30분)

**1) Google Cloud 에서 유튜브 API 켜기**
1. https://console.cloud.google.com 접속 → 상단에서 **새 프로젝트** 만들기 (이름 예: `shorts-bot`)
2. **API 및 서비스 → 라이브러리** → `YouTube Data API v3` 검색 → **사용**
3. **API 및 서비스 → OAuth 동의 화면** → User Type **외부** → 앱 이름/이메일만 넣고 저장
   → **테스트 사용자**에 내 Google 계정 추가
4. ⚠️ 같은 화면에서 **앱 게시 (In production)** 버튼을 눌러 주세요.
   "테스트" 상태로 두면 연결이 **7일마다 끊겨서** 자동 업로드가 멈춥니다.
   (개인용이라 "확인되지 않은 앱" 경고가 떠도 괜찮습니다.)
5. **사용자 인증 정보 → 사용자 인증 정보 만들기 → OAuth 클라이언트 ID → 애플리케이션 유형: 데스크톱 앱**
   → 만든 뒤 **JSON 다운로드** → 파일 이름을 `client_secret.json` 으로 변경

**2) 내 컴퓨터에서 채널 연결 (딱 한 번)**
```bash
pip install google-auth-oauthlib
python get_youtube_token.py client_secret.json
```
브라우저가 열리면 **쇼츠를 올릴 채널의 구글 계정**으로 로그인 → "확인되지 않은 앱" → 고급 → 이동 → 허용.
화면에 3개의 값이 출력됩니다. (`client_secret.json` 과 출력된 값은 절대 저장소에 올리지 마세요.)

**3) GitHub 에 비밀값 등록**
저장소 → **Settings → Secrets and variables → Actions → Secrets → New repository secret**

| 이름 | 값 |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API 키 (이미 등록했다면 그대로) |
| `YT_CLIENT_ID` | 2번에서 출력된 값 |
| `YT_CLIENT_SECRET` | 2번에서 출력된 값 |
| `YT_REFRESH_TOKEN` | 2번에서 출력된 값 |
| `PEXELS_API_KEY` | (선택) 실제 사진 배경 |

(선택) **Variables** 탭에서 바꿀 수 있는 설정:
`YT_PRIVACY` = `public` / `unlisted` / `private` (기본 public),
`SHORTS_LANG` = `ko` / `ja` / `en`, `SHORTS_VOICE` = `ko-male` 등

**4) 테스트**
Actions → **Daily YouTube Shorts** → **Run workflow** (upload 에 `no` 를 넣으면 영상만 만들어 확인 가능)

### ⚠️ 꼭 알아두세요 (쇼츠 자동화)
1. **처음엔 "비공개"로만 올라갈 수 있습니다.** 구글은 새로 만든(검수 전) API 프로젝트로 올린 영상을
   자동으로 비공개 처리합니다. 공개로 올리려면 Google 의 "YouTube API Services 감사(Audit)" 신청서를
   제출해 승인받아야 합니다 (무료, 보통 몇 주). 승인 전에는 YouTube Studio 에서 직접 공개로 바꾸면 됩니다.
2. **하루 할당량**: 기본 10,000 포인트, 업로드 1회 약 1,600 포인트 → 하루 2개는 충분합니다.
3. **실화 확인**: AI는 실수할 수 있습니다. 설명란의 출처를 가끔 확인해 주세요.
4. **수익화 정책**: 유튜브는 "반복적·대량 생산 콘텐츠"를 수익화에서 제외할 수 있습니다.
   가끔 직접 찍은 영상이나 내 목소리 버전을 섞으면 채널 평가에 도움이 됩니다.
5. 예약 실행(schedule)은 **기본 브랜치(main)** 에 이 파일이 있어야 동작합니다.

```bash
# 내 컴퓨터에서 직접 1개 만들기 (업로드 없이)
python make_short.py --no-upload
# API 키 없이 샘플로 테스트
python make_short.py --story samples/short_hachiko_ko.json --no-upload
```

## 👥 고객 맞춤형 쇼츠 (에이전시용)

고객마다 `clients/고객ID/` 폴더를 하나씩 만들면, 주제·언어·목소리·색상·업로드 채널이 전부 따로 움직입니다.
위의 "내 채널" 자동화(`daily-shorts.yml`)와는 완전히 별개입니다.

> ⚠️ **이 저장소가 공개(Public)이면** 고객 이름, 설정, 제작 기록, Artifacts 영상을 누구나 볼 수 있습니다.
> 실제 고객을 등록하기 전에 **Settings → General → Danger Zone → Change visibility → Private** 으로 바꾸세요.
> (비공개 저장소는 GitHub Actions 무료 사용 시간에 월 한도가 있습니다.)

### 새 고객 추가하기
1. `clients/_template/client.json` 내용을 복사해서 `clients/고객ID/client.json` 으로 새 파일을 만듭니다.
   - 고객 ID 는 영어 소문자·숫자·하이픈만: `busan-cafe`
   - 컴퓨터에서는 `python manage_clients.py add busan-cafe "부산 카페"` 한 줄로 됩니다.
2. 아래 표를 보고 내용을 고칩니다. (`clients/example-cafe` 예시 참고)
3. **Actions → Client Shorts → Run workflow** → 고객 ID 입력 → 영상만 먼저 만들어 확인합니다.
4. 고객 채널을 연결합니다: `get_youtube_token.py` 를 실행해 **고객 채널의 구글 계정**으로 허용
   → 나온 `YT_REFRESH_TOKEN` 값을 GitHub 비밀값 **`YT_REFRESH_TOKEN_고객ID`** 로 저장
   (대문자, 하이픈은 밑줄로: `busan-cafe` → `YT_REFRESH_TOKEN_BUSAN_CAFE`)
   - `YT_CLIENT_ID`, `YT_CLIENT_SECRET` 은 내 것을 같이 씁니다.
   - 이 값이 없으면 영상만 만들고 올리지 않습니다. 다른 채널로 잘못 올라가는 일은 없습니다.
5. 마음에 들면 `"enabled": true` 로 바꿉니다. 정한 요일 아침 8시 23분쯤(한국 시간) 자동으로 만들어 올립니다.

### client.json 항목

| 항목 | 뜻 | 값 |
|---|---|---|
| `name` | 고객 이름 | 자유 |
| `enabled` | 자동 제작 켜기 | `true` / `false` |
| `days` | 만드는 요일 | `mon` `tue` `wed` `thu` `fri` `sat` `sun` |
| `language` | 언어 | `ko` / `ja` / `en` |
| `voice` | 목소리 | `ko-female`, `ko-male`, `ja-female` … |
| `content_type` | 영상 종류 | `true_story` (감동 실화) / `info` (유용한 정보·팁) |
| `topics` | 주제 목록, 순서대로 돌아가며 사용 | 자유 (`info` 는 필수) |
| `facts` | 고객 업체에 대한 **확인된 사실** | AI 는 여기 없는 가격·주소·후기를 지어내지 않도록 지시받습니다 |
| `instructions` | 말투, 분위기 | 자유 |
| `avoid` | 말하면 안 되는 것 | 자유 |
| `call_to_action` | 마지막 문장에 넣을 안내 | 자유 |
| `font` | 글씨체 | `serif` (명조) / `sans` (고딕) |
| `title_color`, `hook_color`, `subtitle_color` | 글자 색 | `#FFD166` 형식 |
| `brand_label` | 화면 위에 작게 넣을 채널 이름 | 자유, 비우면 표시 안 함 |
| `tones` | 배경 분위기 | `dawn` `dusk` `night` `rain` `warm` `cold` `memory` `hope` |
| `music_mood` | 음악 | `sad` / `warm` / `random` |
| `privacy` | 업로드 상태 | `private` (고객 확인 후 공개, 기본) / `unlisted` / `public` |
| `hashtags` | 항상 넣을 해시태그 | `#` 없이 |
| `description_footer` | 설명란 끝에 항상 넣을 문구 | 자유 |

선택: `clients/고객ID/photos/` 에 고객 사진, `clients/고객ID/music.mp3` 에 사용 허가를 받은 음악을 넣으면 그것을 씁니다.

`python manage_clients.py check` 는 잘못 쓴 항목을 한국어로 알려 줍니다.

**참고:** 업로드 1회에 약 1,600 포인트를 쓰므로, 기본 한도(하루 10,000)로는 내 채널 2개를 포함해 하루 약 6개까지입니다.

## 🛠 구조 (개발자용)

```
reels-maker/
├── make_reel.py          # 실행 파일 (전체 흐름)
├── make_short.py         # 15초 쇼츠 1개 제작 + 유튜브 업로드
├── get_youtube_token.py  # 유튜브 채널 연결 (처음 한 번)
├── manage_clients.py     # 고객 목록 / 검사 / 추가
├── clients/              # 고객별 설정과 제작 기록
├── tests/                # python -m unittest discover -s tests
├── shorts_history.json   # 이미 올린 이야기 목록 (중복 방지)
├── reelmaker/
│   ├── story.py          # 1. Claude 대본 생성
│   ├── voice.py          # 2. 문장별 TTS
│   ├── visuals.py        # 3. 배경 이미지
│   ├── music.py          # 4. BGM 작곡 / 루프
│   ├── youtube.py        # 6. 유튜브 업로드
│   ├── render.py         # 5. 타임라인 · 자막(ASS) · 줌 효과 · 합성
│   └── config.py         # 화면 크기, 폰트, 목소리, 색감 설정
└── samples/hachiko_ko.json
```
