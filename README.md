# Cricket highlights (Claude Code skill)

A [Claude Code](https://claude.com/claude-code) skill that turns a CricHeroes match stream and scorecard into animated
highlight videos of your wickets, boundaries and catches: a fast vertical Instagram Reel (about 45 s) and a longer
widescreen YouTube edit (about 75 s), cut on the beat of free licensed music, with your team colours.
Optionally also AI-sharpened versions.

Also: a **whole-team match reel**, a **season reel** from several matches, a **no-music version** cut to the beat of a trending song you
name (you add the song inside Instagram or YouTube, which hold its licence), a **YouTube thumbnail** and **Reel cover**, and a small
**WhatsApp** copy for the team group. Fifteen free tracks to pick from.

**TV looks**: `neon` (default), `night`, `clean` or `classic`, with ready-made colour sets or your own. The score bar shows the team badge, balls
faced, this over ball by ball, runs needed and strike rate, all read from the stream's own score bar.

**Commentary and crowd (optional)**: seven original AI commentators, made from written descriptions (not copies of real people), and crowd sounds.
Also a **full-match video** for YouTube with toss, teams, innings break and result cards.

Just tell Claude something like *"make highlights of my bowling from this match"* and give it the YouTube stream link and the
CricHeroes scorecard link. The first time, it asks for your name, shirt, team and colours and saves them in `profile.json`.

- `SKILL.md`: the guide Claude follows
- `LEARNINGS.md`: what each match taught us (Claude adds to it)
- `examples/`: finished edits (names replaced) to copy from: a bowler, a batter, a batter with a catch
- `scripts/`: score bar reading, shot finding, rendering, sharpening, checks

## Install (Windows only)
1. Install the tools: Python 3.11+, `ffmpeg` (on PATH), Node.js, Git, then
   `pip install -U "yt-dlp[default]" opencv-python numpy Pillow`
2. Get the skill into your Claude Code skills folder:
   ```
   git clone https://github.com/andychris/cricket-highlights-skill "%USERPROFILE%\.claude\skills\cricket-highlights"
   ```
3. Download the music and crowd sounds (free [Mixkit](https://mixkit.co/license/#musicFree) tracks; the files are not kept in this repo):
   `python "%USERPROFILE%\.claude\skills\cricket-highlights\scripts\get_music.py"`
4. Restart Claude Code. It reads scorecards through Chrome, so install [Claude in Chrome](https://claude.com/chrome) too.

Update later with `git pull` in that folder.

### Optional
- **AI sharpening**: an NVIDIA GPU, `torch` with CUDA, and the two model files named at the top of `scripts/sharpen.py`
  in `%USERPROFILE%\.cache\realesrgan`. Without it you get the two standard videos.
- **Commentary voices**: `python scripts/commentary.py setup` (free, offline, about 15 GB; an NVIDIA GPU with 8 GB). On a smaller PC
  `commentary.py setup kokoro` (350 MB) and `"voice": "am_fenrir"`. Say in the video description that the commentary is an AI voice.
- **Copy to an Android phone**: `adb` on PATH and USB debugging on; set `"phone_copy": true` in `profile.json`.
- **Upload to YouTube from Claude**: create a Google Cloud project, enable *YouTube Data API v3*, make an OAuth client of type
  *Desktop app*, save its JSON as `%USERPROFILE%\.cricket-highlights\client_secret.json`, `pip install google-api-python-client google-auth-oauthlib`,
  then ask Claude to sign in. Videos always go up as private. Without it, upload by hand.

## Please note
- The match footage belongs to the stream owners: ask before reposting.
- The music is free for social media and YouTube under the Mixkit licence; do not register it with a rights service.
- Claude cannot hear the audio, so listen to each video once before posting.

## Instagram (optional)

Posts a finished Reel to your Instagram straight from Claude, only when you say yes to that Reel. It goes public at once.
One-time setup (about 15 minutes, all free):
1. Make your Instagram a professional account (Settings > Account type and tools > Switch to professional account > Creator).
2. Sign in at developers.facebook.com with the Facebook account linked to it and register as a developer.
3. Create an app with the use case "Manage messaging & content on Instagram"; in its permissions add `instagram_business_basic` and
   `instagram_business_content_publish`.
4. Create a free business portfolio (business.facebook.com) and connect it to the app (API setup with Unified login).
5. App roles > Add People > Instagram Tester > your Instagram username; accept the invite at instagram.com/accounts/manage_access > Tester Invites.
6. API setup with Unified login: Create new configuration (the template is fine), then Generate token next to your account and Copy it.
7. `python scripts/ig_token.py <your Instagram account id>` (the number under your username there) saves it without showing it.
8. `python scripts/instagram.py check` shows the account name and posts nothing.
