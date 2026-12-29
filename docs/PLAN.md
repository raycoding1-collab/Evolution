# Evolution, the remake: plan

Status: in progress. **The owner decided: everything in Blender, $0, no AI-generated footage or images, and the final render split into
20 parts that run at the same time on GitHub.** The four proof shots come first.

## The idea in one line
A man at dawn throws a stone at the Moon. The throw takes 300,000 years to arrive.

He now has a reason to throw, and the film has an ending: the last throw comes from somebody who made it out there,
thrown back towards a small blue dot. It is the same stone in both hands: **pale, palm-sized, one dark band around it**,
so it reads against skin, grass, a dark glove and dark ground.

About 75 seconds, 24 frames a second, wide cinema shape (2.39:1), finished at 1920 wide or more.

## Shot list

| # | Time | Shot | Camera | How it leaves the shot |
|---|---|---|---|---|
| 1 | 0:00 | Dawn, river stones. Dirty fingers close around the pale stone and lift it | Macro, still | Cut |
| 2 | 0:06 | The caveman's face. Cold breath, tired eyes. He looks up at the Moon | Close-up, 85 mm, slow push in | Cut on the look |
| 3 | 0:11 | Three steps, plant, throw. Face, hand and stone all visible at release | Three-quarter front, 35 mm, feet in frame | Camera whips to follow the stone |
| 4 | 0:16 | The stone tumbles over grassland, a herd below | Chase, close behind | **A tree trunk** crosses the lens |
| 5 | 0:20 | A spear. Standing stones, the first fields, a pyramid being built | Low, beside it, grass brushing the lens | **Chariot dust** swallows it |
| 6 | 0:25 | An arrow, one of hundreds, over a castle siege | From above, looking down on armies | **Cannon smoke**, lit orange from inside |
| 7 | 0:30 | A cannonball crosses between warships | We leave the smoke right behind it; it sits exactly where the arrow was | It **punches through a sail**, canvas fills the frame |
| 8 | 0:35 | A bullet in extreme slow motion; a steam train and a factory behind | Macro, very shallow focus | **Steam** from the engine |
| 9 | 0:41 | A 1940s fighter bursts out of the white, rolls past us | Aerial wide, long lens | **Cloud bank** |
| 10 | 0:46 | A jet over a modern city at dusk | Chase from the wing | Its own **vapour cone** at the speed of sound |
| 11 | 0:50 | A moon rocket leaves the pad. Huge. Ice falls off it | From the ground, looking up | **Exhaust** fills the frame |
| 12 | 0:55 | Orbit. A stage falls away, a station, city lights below | Slow, silent, wide | **Sunrise glare** over the Earth's edge |
| 13 | 0:59 | A starship passes a ringed planet, and keeps passing: real size at last | Still camera, it crosses for the whole shot | **Landing dust** |
| 14 | 1:03 | The dust clears. A gloved hand picks a pale banded stone off dark ground | Macro, same framing as shot 1 | Cut |
| 15 | 1:06 | The astronaut's face through the visor, a small blue dot reflected in it | Close-up, same framing as shot 2 | Cut on the look |
| 16 | 1:09 | The throw. Stiff suit, slow and heavy, dust hanging off the boots | Three-quarter front, same framing as shot 3 | The stone leaves frame, still rising |
| 17 | 1:13 | The stone alone, turning, stars behind. Title | Still | Black |

Shots 14-16 repeat 1-3 on purpose: same framing, different world.

## Fixes for what went wrong
- **Transitions.** Every change is hidden behind something physical that covers the whole frame, and it is a different thing
  each time. The two worlds are never on screen together. No glowing ring, no dissolve.
- **Scale.** Macro, wide, chase, from above, from below. The bullet fills the frame, the rocket does not fit in it.
- **The throws.** Built on captured human motion, not hand-typed poses. The stone stays in the hand until the release frame, then
  leaves in the direction the hand was moving. The astronaut gets his own performance, not a copy of the caveman's.
- **Smoothness.** Film-standard motion blur, slower backgrounds near the lens, every shot judged in motion and frame by frame.

## Order of work
1. Storyboard: one picture per shot.
2. **Four proof shots at finished quality, in motion:** the caveman's face (2), his throw (3), the astronaut's throw (16),
   and arrow to cannonball through smoke (6 to 7). The same change in version 1 was one of its weakest, so it is a fair comparison.
3. The owner sees them and says yes or no. **Nothing else is built before that.**
4. Whole film as a rough moving version with sound, to fix timing.
5. Final shots, sound, colour, check every frame, deliver.

## How it gets rendered for free
- The repository is public, so GitHub's standard machines cost nothing, and a free account runs 20 jobs at once.
- Each of the 20 parts renders its own share of the frames and saves as it goes, so a stopped part continues where it left off.
- Measured on GitHub's machines (4 cores, 15 GB) at 1920 wide, 64 samples plus denoising: 264 frames took 3 h 15 min on 20 machines and 175 took
  2 h 30 min, so about 75 frames an hour. The roughly 1,360 frames still missing need about 18 hours, in runs of at most 6 hours per job.
- Finished frames come back on the branch `claude/evolution-frames`, to which every run adds its shots.

## Where the proof shots stand
All five are rendered and assembled into a 20 second test video with sound (29 December). The rest waits for the owner's yes.

| Shot | Files | State |
|---|---|---|
| 2 face | `film/shot02.py` | Finished, 108 frames. Pale specks by the mouth where the sun hits the beard: to fix before the final |
| 3 throw | `film/shot03.py` | Finished, 67 frames |
| 6 arrow, castle siege | `film/siege.py`, `film/shot06.py` | Finished, 92 frames, used up to 87 |
| 6 to 7 gun smoke | `film/smoke_sim.py`, `film/blast.py` | A real smoke simulation; the arrow becomes a dark shape in the glow, the ball appears in the same place |
| 7 cannonball, sea battle | `film/sea.py`, `film/shot07.py` | Finished, 84 frames. No sailors on deck yet |
| 16 astronaut's throw | `film/astronaut.py`, `film/moonworld.py`, `film/shot16.py` | Finished, frames 8 to 95 |
| Sound for the proof reel | `film/sound.py`, `film/proof_reel.py` | Made from noise and tones; levels measured, never heard by the maker |

## Checked so far
- Two captured baseball pitches (CMU clips 124_01 and 124_02) and many pick-up clips exist, already converted, on Hugging Face
  (`codepawl/cmu-mocap-glb`). Played back on our own body: a real throw, hand speed peaking at 13 m/s, release around frame 15 of 31.
  Credit needed: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- People are built with MPFB (free Blender add-on); its body and face shapes are CC0. Build script: `film/make_caveman_body.py`.
