# Learnings (newest first)
Add a few lines after every match: what went wrong, what worked.

## TV looks, score-bar facts, own commentators
- `score.py facts` only uses a value when consecutive score bars differ by one legal ball; the rest is left out. Checked on one innings: 24 of 24 right.
- A voice described as "extremely excited" came out shrill (340 Hz). Describe the low register first, the excitement second, make several takes.
- Do not copy a real commentator's voice: courts protect it and YouTube removes copies. Make original voices.
- The voice engine and a 4K render together can run a laptop out of memory: one after the other.

## No-music video, more tracks, thumbnails, WhatsApp, team and season reels
- Song tempos on the web disagree (one ballad: 100 BPM on chord sites, 80 for a remix): say which figure was used. A slow song makes the
  beat-counted edit long (100 BPM: 67 s instead of 45): double the tempo under about 110 BPM.
- Two tempo methods (spectrum and autocorrelation) agreed on 12 Mixkit tracks; one was dropped because they did not (120 vs 180).
  Mixkit has almost no Indian music: "India" (Arulo, EDM with a desi feel) is the one with energy.
- A loud track peaked at +0.4 dB after loudnorm: render.py ends with a limiter; AAC adds up to 1.5 dB of peak, so it is set to -3 dB.
- Score bar at a wicket: the out batter's name is gone already; take both names from the reading before, and the out one is whoever
  is missing on the next reading. The last wicket of an innings has no next batter: take it from the scorecard.
- The Instagram grid shows the middle 3:4 of a cover (y 240-1680 of 1920): keep the cover's text inside it.
- A 105 s track with its drop at 30 s is too short for an 85 s YouTube season edit: finish.py flagged silence at the end.

## YouTube uploads
- YouTube stopped a channel after about 10 uploads in one day (`uploadLimitExceeded`; the user's own uploads count too). Wait a day and run
  `youtube.py` again: it skips what is already up.
- Look at the channel's list first: the user may have posted the same video already.
- Making many public: YouTube Studio > Content, tick them, Edit > Visibility. The list moves down after the first tick, so take a new screenshot.

## Score bar as text, automatic batting edit, one finish command
- Tested on three matches: `score.py` found 39 of 40 boundaries exactly and flagged the other, and all 5 wickets. Digit shapes are learnt from
  each match, because Windows OCR skips short text like "4 (3)".
- Sound alone does not find the shot (2 of 5 in 27 s clips); sound x movement x the usual delay does (34 of 37 in four guesses, 29 first).
- The score bar changes 16-22 s after bat on ball, 32 s after a no-ball.

## Batting edits and a catch (examples/batter-boundaries, examples/batter-and-catch)
- `examples/batter-boundaries/timeline.py` is the reusable batter edit for licensed music: fill in table `D` (over,
  contact, x, y, score, runs), then call spot / b / rep. Everything is counted in beats of the track.
- Spotlight: freeze when the bowler is NOT in front of the batter (4 beats before contact worked, 2 did not), and
  lift the ring to the batter's feet (`feet`).
- For a six, pan to the umpire: he signalled about 5 s after contact.
- Cold open words must match the picture (show the catch under "AND A CATCH").
- A no-ball four: the umpire's signals delay the FOUR graphic, so the shot is about 25 s before it, not 10.

## Bowling edit (examples/bowler-2-for-3)
- Use real licensed music; Claude picks the track. The generated beat is only a fallback.
- An lbw wicket can reach the score bar 30 s after the ball: if `strips` shows only people walking, look earlier.
- Memory (23 GB laptop): six 4K workers ran it out of memory and the job was killed, so `--sharp` uses three. Never start
  a second render or sharpening beside a 4K render; queue it.
- Best cold-open pictures for a bowler are the appeals, facing the camera.

## Long innings, several players from one stream
- Deliver both versions every time: standard and sharpened. `render.py --sharp` does it.
- Batting edit: cold open with 3 big numbers -> title -> first boundary with spotlight -> every boundary with the live
  score -> slow-mo for sixes and milestones -> celebration -> end card. Find each bat contact on close-up strips.
- On Instagram put cuts on the beat. A big number over a celebration must sit below the players.
- CricHeroes "END OF OVER" player scores can lag; the ball list and the stream bar are right. "24.0" there means 23.6.
- CricHeroes adverts float over the innings dropdown: click only its arrow at the far right, never by element ref.
- Another innings of the same stream reuses the low-res copy, so extra players are quick to add.
- Sharpening runs at about 2.5-3 frames/s, so keep `start`/`dur` in match.json tight.

## First match: stream download, crop, sound
- yt-dlp said "video not available" until updated: `python -m pip install -U "yt-dlp[default]"`, and it
  needs `--js-runtimes node`.
- Formats 137 and 270 (both 1080p) decode to identical pictures; 270's higher listed bitrate is no gain.
- The camera is fixed and wide, so players are small. A 9:16 crop is about 520 px wide (2x enlargement),
  replays 360 px (3x). That softness comes from the source; the original recording would be the real fix.
- Use only the top 936 rows: below is the score bar. The stream's own WICKET/FOUR graphic appears
  10-20 s after the ball; cut before it.
- Bowler end changes: from one end the bowler's back/number shows, from the other the face.
- Put labels at the bottom left; at the top they covered umpires and celebrations.
- Optical flow slow motion (0.4-0.5x) looks smooth from 30 fps footage.
- Audio level differs a lot between overs; the renderer evens it out per shot.
- AI sharpening (`scripts/sharpen.py`, Real-ESRGAN general v3, 75% blend): modest gain - cleaner edges,
  natural faces, no extra flicker; about 2 frames/s on an RTX 5070 laptop. Makes 2x frames in sr/.
- Phone copies go to /sdcard/Movies/Cricket (shows as a Gallery album); use PowerShell for adb paths.
