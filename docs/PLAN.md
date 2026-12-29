# Evolution, the remake: plan

Status: draft, waiting for the owner's answers on AI footage and budget. Nothing is built yet.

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
| 7 | 0:30 | A cannonball crosses between warships | Wide and still, it comes at us and passes the lens | It **punches through a sail**, canvas fills the frame |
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

## Ways to make it, and what they cost
Prices were looked up on 29 December 2026. *(official)* = the seller's own page. *(search)* = seen in search results only, to be
confirmed before anything is bought. Totals are estimates.

| | People | Rest | Cost of the four proofs | Whole film |
|---|---|---|---|---|
| **A. AI video, guided by 3D** (recommended) | Closest to filmed people | Closest to filmed | about $30 | about $120 including proofs |
| **B. AI for people, 3D for the rest** | As A | Good 3D | about $30 | about $130-180 |
| **C. 3D only, rented graphics card** | Better than version 1, still likely to look computer-made up close | Good 3D | about $15-30 | about $60-130 |
| **D. 3D only, this machine** | As C, but noisy and low resolution | Close to version 1 | $0 | $0 |

How the numbers were reached:
- **AI video.** Kling 4.5: $0.066 a second for drafts at 480p, $0.246 a second at 1080p *(search)*. Assumes 8 drafts and 3 finals per
  second kept. Seedance 2.6 is the main rival at about $0.20-0.62 a second *(search)*; both get tried on the proofs.
- **Rented card.** RTX PRO 6000 at $2.75 an hour through Hugging Face, prepaid *(official)*. About 1,800 frames at an estimated 30-60 seconds
  each is 15-30 hours, plus half again for tests.
- **This machine.** Version 1 took about 8 hours for 1,113 frames at 6 samples. The same film at 1920 wide with 256 samples works out
  at roughly 40 minutes a frame, about 50 days of non-stop rendering. That is why D means low quality.
- **Low-cost AI.** LTX-2.5, an open model, runs on Hugging Face's shared cards: 5 free minutes a day, or 40 with a PRO subscription
  *(official)*. Reviews rate it below Kling and Seedance for human movement.
- **Ruled out for now:** running MiniMax H3 ourselves. Its licence excludes the EU, UK, USA and South Korea.

## Checked so far
- Two captured baseball pitches (CMU clips 124_01 and 124_02) and many pick-up clips exist, already converted, on Hugging Face
  (`codepawl/cmu-mocap-glb`). **Not yet played back**: Hugging Face's file server is a separate address that this workspace blocks.
  Credit needed: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- The connected Hugging Face account can run rented machines, but is on the free plan and needs credit first.
- AI prices marked *(search)* still need confirming at the seller.
