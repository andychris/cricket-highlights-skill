---
name: cricket-highlights
description: Make animated cricket highlight videos (vertical Instagram Reel + widescreen YouTube edit) of the user's or a team-mate's wickets, boundaries or catches from a YouTube match stream or local footage plus a CricHeroes scorecard. Use when the user shares a match video or scorecard and wants highlights, reels, shorts or clips.
---

# Cricket highlights

**Deliver both options**: standard and AI-sharpened, each for Instagram and YouTube, so four videos from one edit; the user picks which
to post. No NVIDIA GPU (see README): deliver the two standard ones only (`finish.py ... --only ig,yt`).

Work from text, not pictures: the scripts read the score bar, guess the shots, build the edit and finish the job.
Look only at the few images named below. Open `LEARNINGS.md` when something goes wrong or for bowling/fielding edits; add to it
after every match, briefly.

Needs Windows (score reading uses the Windows text reader, the fonts are Windows fonts). Setup: README.md.

## Who to look for: profile.json
The user's details live in `profile.json` next to this file (not in git). If it is missing, ask once for: name as on CricHeroes,
short name and shirt for the graphics, team, how they bowl/bat, team colours (RGB, or a photo of the kit), the folder for finished
videos, whether to copy to an Android phone, and save it like `profile.example.json`. Use its colours, team and names in match.json.
Team-mates and other teams: check the scorecard. Two players can have similar names: match the full CricHeroes name.

## Steps (S = this skill's `scripts/`)
1. **Facts.** The scorecard page only renders in a browser: open `/scorecard` in Chrome for figures and result (ask the page for just the
   player's row and the result with javascript, not the whole page text). The ball list (`/commentary`) is only needed if step 2 leaves doubts.
2. **Score as text.** `S/prep.py low <url> low.mp4` once per match (3 min), `S/score.py read low.mp4` (40 s), then
   `S/score.py bat low.mp4 <name>` or `bowl low.mp4 <name>`: over, score before>after, time. Totals must equal the scorecard.
   "look closer" = a single was scored in the same update: split it by hand. A no-ball keeps the old over number (7.3 is really 7.4).
   An over shown as `?` could not be read: take it from the ball list (`/commentary`) and correct it in match.json.
   One `read` serves every player of the match.
3. **Match folder.** New working folder in the scratchpad (finish.py keeps a slim copy next to the videos) with `examples/template.json` as `match.json`; fill it only with scorecard facts, pick the music.

**Batter**
4. `S/score.py clips low.mp4 <name> <dir>`, `S/prep.py grab <dir>`, `S/prep.py shots <dir>`; view `src/shots.png` (6 balls a picture): one frame per
   guess, four guesses a ball, with source coordinates on the edges. Pick the frame with bat on ball. None right:
   `S/prep.py sheet <dir> <clip> <from> <to> 4` around bar time minus 18 s (that is second 18 of the clip).
5. `S/prep.py hits <dir> b01=18.02,1080,230 ...` (moment, batter's waist x,y; for a six add the umpire's x,y), then `S/prep.py frames <dir>`.
   No timeline.py needed: `batter.py` makes both edits on the beat. For extra moments (a catch, wickets) write a `timeline.py` that uses its
   helpers (`cold opening spot b rep ending`) and `shot()`; see `examples/batter-and-catch`.

**Bowler or fielder**
4. Set `clips` in match.json from the wicket times (`video_at` = time minus 45, `length` 60), `grab`, then `sheet` at 10 fps around the release.
   Only people standing or walking = the ball is before the clip (the bar can be up to 80 s late at a wicket): take 45 off its `video_at`,
   delete its two files in `src/`, `grab` again. The stream can skip: if the ball itself is missing, say so, and leave that wicket out or
   show the run-up and the celebration without a replay.
   Set `start`/`dur`, `frames`.
5. Copy `timeline.py` from `examples/bowler-2-for-3` (all on the beat) and change the moments.
   `shot(clip, from, to, camera_keys, speed, ov=[(overlay, start, dur)], hit=[...])`; camera keys are (source second, centre x, centre y, crop width).

**Whole team** (when the user asks for the team's match highlights, not one player)
4. `S/score.py match low.mp4`: every boundary and wicket of both innings, numbered, with the out batter (the last wicket of an innings
   shows `?`: take it from the scorecard). Compare the totals with the scorecard. Pick about 8 moments (about 50 s on Instagram): the team's
   best boundaries spread over the batters, sixes and milestones, and its wickets, most of all the key ones.
   match.json: `"team_reel": true`, `player` = team name, `figures` = the team's total, `figures_line` (opponents' score, result), `rows` = three
   top performers, `headline` / `subline` / `teams` / `event` / `cold` for the title and cold open.
5. `S/score.py pick low.mp4 <dir> 3,9,20,...`, then `grab`, `shots` (wickets get guesses too; late bar: see Bowler step 4), `hits` (a wicket: the moment of the ball
   and where the batter stands), `frames`. Check each ball: `who` short and right (e.g. `NAME #10`), wicket `card` [batter, how out from
   the scorecard, score], `team` as text with the team name when bowling (`AWAY XI 38/5`). No timeline.py needed: `batter.py` builds it.

**Season or compilation** (best moments from several matches)
4. Every finished match leaves a slim copy of its edit in `<videos folder>/_edit/<Name_figures>` (clips, sound, match.json; made by
   `finish.py`). `S/season.py <dir> <edit> <edit> ...` takes every moment with a hit (batting and team edits); for a bowling edit name its
   moments: `<edit>:w1=25.8,1000,380,wicket:w2=...` (hit as in its timeline.py). Each moment shows its match (`team`, e.g. `v AWAY XI  |  1 NOV`).
5. Fill in what it lists (title, cold open, end card rows, wicket cards, labels it could not find), pick music long enough for the
   YouTube edit (`from` + about 85 s), then `prep.py frames`, stills, finish. Short title words: long ones shrink.

**Both**
6. **Stills.** `S/render.py <dir> ig 1,4,8,...` and `yt`, about 10 times, one look each: the player, the ball and the words must be clear and true.
6b. **Thumbnail and cover.** `S/thumb.py <dir> <clip> <second> <x> <y> [width]` with the best moment (a celebration or appeal facing the
   camera, player in source pixels; width 900-1000 = close). One look at `out/thumb_yt.jpg` and `out/cover_ig.jpg`: the player clear of the
   text. `finish.py` saves them as `<Name_figures>_YOUTUBE_THUMBNAIL.jpg` / `_INSTAGRAM_COVER.jpg`; `youtube.py` sets the thumbnail (needs a
   verified channel), the cover the user picks in Instagram (Edit cover > Add from camera roll).
7. **Finish.** In the background: `S/finish.py <dir> <Name_figures> "<output_folder>/<Teams> <date>"` (from profile.json), `--phone` if `phone_copy``.
   Sharpens, renders all four, checks size, sound, black and silence, saves without overwriting, adds `<Name_figures>_WHATSAPP.mp4`
   (720p, under 15 MB, from the Reel: tell the user to send it with HD on) and the thumbnail and cover, and copies to the phone if the user asked for that and it is connected
   (check the phone is free first). Look once at `out/check.png`. If the phone was away, run it again: it only copies.
   One job at a time: memory. Tell the user the sharpening gain is modest and 4K is enlarged from the 1080p stream.

8. **Descriptions, every time** . Next to the videos save `<Name_figures>_DESCRIPTIONS.txt`, same headings as
   `examples/bowler-2-for-3/DESCRIPTIONS.txt`: Instagram caption; YouTube title (100 characters at most) and description; Short title and
   description. Only scorecard facts; credit the stream owner, link the full match and scorecard, name the music. Give the user the texts in chat too.
9. **YouTube, optional, only when the user asks for that video.** If they set it up (README), `S/youtube.py <folder> <Name_figures> short` and
   `video` upload as PRIVATE with the texts from that file. Not signed in: `youtube.py signin` in the background; the user signs in.
9b. **Instagram, optional, only with the user's clear yes for that Reel.** If they set it up (README), `S/instagram.py check` (account and
   posts left; posts nothing), then `S/instagram.py <folder> <Name_figures> --post`. The Reel is PUBLIC at once (no private option). It cannot
   add Instagram music or the cover: for a trending song or a chosen cover the user posts from the app.
   Not set up: they upload by hand. Making it public is the user's decision, each time.

## No-music video: only when the user asks and names a song
For a trending song the user adds in Instagram or YouTube (both apps hold the licence; never download the song or put it in the file).
Make ONLY this one vertical video: no music versions, no YouTube widescreen, no sharpened copies. Same file for the Reel and the Short.
1. Steps 1-6 as usual (a match already edited: reuse its folder).
2. Look the song up on the web: tempo (BPM) and where the part the user wants starts (chorus, hook or drop, as m:ss). Sources often
   disagree: take the most cited, say which, and ask for the part if they did not say. Into match.json:
   `"song": {"title": ..., "artist": ..., "bpm": ..., "start_in_app": "0:41"}`.
3. Length: aim for at most 60 s (YouTube Shorts songs are mostly capped at 60 s, Instagram about 90 s). The edit is counted in beats, so a
   slow song makes it long: under about 110 BPM put double the tempo in `bpm` (cuts on every half-beat, still on the beat).
4. `S/finish.py <dir> <Name_figures> "<folder>" --only ig_nomusic` -> `<Name_figures>_REEL_AND_SHORT_NO_MUSIC.mp4`, with bat, crowd and
   whooshes only (spotlight freezes are quiet). Every cut is on the song's beat counted from the start of the video.
5. Tell the user: in the app pick the song, set its start to `start_in_app`, and nudge it if the cuts feel early or late (the tempo is
   from the web, and the beat may not sit exactly on that second). Turn the original sound down to taste. Descriptions: as step 8 but name no music.

## House style
- Two different edits: Instagram 9:16 about 45 s, fast; YouTube 16:9 about 75 s, longer run-ups,
  full celebrations, more replays, match context.
- 1-2-3 cold open -> title -> per wicket: live ball, freeze-frame spotlight (first only), WICKET!
  burst with counter, batter card, slow-mo replay -> end card with figures and result.
- Team colours from profile.json (`team`, `accent`, `dark`), bold condensed slanted type.
- Music: see the next section. Never copyrighted music. Credit the stream owner on the end card.

## Music
Pick the track yourself for every new match, without asking: one that suits the highlight and its rhythm, and not the
same one as last time. Tell the user which one you used. `music/tracks.json` lists the tracks we have, with tempo, first
beat, what each suits, and the licence. The mp3 files are not in git (the licence is for use in videos, not for passing the
tracks on): `scripts/get_music.py` downloads the listed ones.
- To add variety, take new ones from Mixkit (free licence, social media and YouTube allowed, no credit needed). Read the
  licence page again first, download only from mixkit.co, measure the tempo and energy (`scripts/beat.py <mp3>`), and
  add it to tracks.json. Nothing from other sites unless their licence clearly allows Instagram and YouTube.
- In match.json: `"music": {"file": ..., "from": second, "bpm": ...}`. `batter.py` does the rest; in your own
  timeline.py set `BT=60/CFG['music']['bpm']`, make every shot a whole number of beats, with impacts (`hit`) on a beat. Choose `from` = drop minus the cold open, on a
  beat, so the drop lands on the title. The track must be longer than `from` + the video.
- `render.py <dir> ig --audio` remakes only out/ig.wav, to try another track in seconds.
- Without `music` in match.json the renderer makes its own beat (140 bpm).

## Rules
- Never post without the user's clear yes. Remind them to check the stream owner is happy with reposting.
- Say what could not be verified: Claude cannot hear the audio, so the user must listen once.
- Say so if a moment happened off camera.
