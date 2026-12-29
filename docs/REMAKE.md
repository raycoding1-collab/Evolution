# Evolution: handover from version 1 to the remake

Version 1 is `evolution.mp4` (46.4 s, 1113 frames, 24 fps, 1920x804). Its owner's verdict: it could be much more
hyper-realistic and smoother; the caveman, the astronaut's throw, the transitions and overall quality are the weak points.
This file is what was learned making it. "Seen" = visible in the frames. "Lead" = not verified.

## 1. What is wrong with version 1 (seen)

### Caveman - `docs/v1_review/caveman.jpg` (film frames 30 50 62 / 80 94 98 / 106 114 122 / 128 133 138 / 143 148 153)
- **Reads as a mannequin.** Skin has one uniform leather-like bump all over the face, too coarse, no pores/wrinkles/oil
  variation. No visible lips, ears or age. The face never moves: only the eyes and head turn.
- **Hair is a wig.** Enormous volume, thick strands, a hard edge where hair meets forehead, eyebrows like pen strokes,
  beard like a doormat. Needs a real hairline with thin baby hairs, clumping, finer strands, less volume.
- **Costume reads as a strapless fur dress.** Needs hide with weight, thickness, folds, stitching.
- **Throw is not a throw.** Both arms go up like a dance pose; the wind-up is almost frozen for about 10 frames
  (122-133); no step, no visible weight shift, feet hidden by grass. At release the hand is already down in
  follow-through while the rock hangs above the head (148), so it looks unconnected to the hand.
- **Continuity.** The rock is near-black in his hand and light grey once in flight, with another shape.

### Astronaut - `docs/v1_review/astronaut_throw.jpg` (930 945 955 965 / 972 976 980 984 / 988 992 996 1000 / 1004 1008 1012 1016)
- It is the caveman's key-pose animation replayed on another body, so every fault repeats.
- Dark rock in a dark glove: **you cannot see what he is holding or throwing**. He never picks it up on screen either.
- Holds the wind-up nearly still from 976 to 992, then the torso spins until **his back and backpack face the
  camera**, hiding the release. The rock appears above the helmet when the hand is already low in front (1008).
- No suit stiffness, no weight, no low-gravity feel, no dust.
- Backdrop: planet and rings look like a transparent sticker, the cloud bank has concentric-ring artefacts, the ship is generic.

### Transitions - `docs/v1_review/transitions.jpg` (one row each: 268-286, 342-360, 398-416, 484-502, 628-646, 706-724)
- **The same effect nine times**: an orange molten ring with sparks sweeps along the object.
- **The worlds cross-dissolve behind it**, so there is a visible double exposure (castle over pyramids, factory windows
  over ship masts, skyscrapers over clouds) with hard-edged rectangles. This is the main reason it feels unsmooth.
- Shapes inflate like balloons mid-morph instead of being re-made.

### Whole film - `docs/v1_review/whole_film.jpg`
- Every object is the same size, centred, side-on, at the same distance. A bullet is as big as a rocket. No scale,
  no change of shot size, and the hero barely moves in frame, so it feels like a turntable in front of a moving backdrop.
- Vehicles are simple hand-coded shapes with flat paint: biplanes and jet look like toys, skyscrapers are window grids.
- The bullet shows the crisp rectangle of a studio light.
- Rendered at 1280x536 with only 6 samples (10 for the people shots), denoised and enlarged: fine detail is smeared.
- Motion blur shutter was 0.36 of a frame (film standard is 0.5), with a very fast background: strobing, not smoothness.

## 2. Why it happened
1. The characters were the hardest part and were built from code around a base mesh with hand-typed key poses. No amount
   of polish on top fixed that. They need a proper character and **captured human motion**.
2. The whole film was built before the hardest shot was proven good.
3. Most checks were on still frames. Timing, weight and transitions were judged too late.
4. CPU only (4 cores, 15 GB, no GPU): the final alone took about 8 hours at low resolution and samples, so quality was cut to fit.

## 3. Recommended order for the remake
1. **Plan first**: shot list, storyboard, shot sizes and lenses, where each transition hides, and for each shot which
   asset, which motion source and what it costs to render.
2. **Decide how to make it, with the owner, before building.** Two questions are theirs:
   - *Compute*: stay on free CPU, or use a rented/free GPU (costs money or needs their login).
   - *AI video/image generation*: version 1 used none. Early on the owner declined one AI image-generator call without
     giving a reason, and was never asked whether AI footage is welcome. Ask, do not assume either way.
3. **Prove the hardest shots first**: caveman close-up, caveman throw, astronaut throw, one transition. Finished quality,
   a few seconds, in motion. Show them and get a yes before building the rest.
4. Full-length low-quality moving animatic with sound; fix timing there.
5. Then assets, lighting, final render, grade.

### Ideas worth testing
- **Throw**: captured baseball/javelin-type throw, cleaned up; step, hip lead, shoulder, elbow, wrist; rock parented
  to the hand until the exact release frame, then a ballistic path starting at the hand's velocity. Camera placed so
  hand, rock and face are all visible at release (three-quarter front). Same rock model, colour and scale in every shot.
- **Astronaut**: show him finding and picking the rock up; light rock against dark glove or the reverse; stiff suit,
  slow heavy motion, dust.
- **Transitions**: build each world into the next in one 3D space, and hide every change behind something physical and
  different each time (passing a tree trunk, a dust cloud, gun smoke, a tunnel, a cloud bank, sun glare). No 2D cross-dissolves.
- **Camera**: vary it: macro on the bullet, wide on the rocket, chase, fly-by, over-the-shoulder.
- **Smoothness**: 0.5 shutter, slower background close to camera, few bright things passing near the lens. Consider 48/60 fps
  only after a side-by-side test, since it can look like TV rather than cinema.
- **Finish**: at least native 1920 wide, many more samples, real lens and film-grain treatment.

## 4. What worked, keep it
- Photographed skies with haze sampled from the same photo; scanned ground, rocks, brick, warships (`src/scans.py`,
  `src/fetch_assets.py` downloads everything from Poly Haven, CC0).
- Simulated clouds/smoke (`src/bake_clouds.py`) and fire (`src/bake_fire.py` then `src/fire_img.py`).
- Film-style grade in `src/comp.py`; Earth from orbit with real city lights (Solar System Scope map, CC BY 4.0, credit needed).
- Checks: `tools/flick_all.py` (brightness jumps per scene), `tools/valid.py` (damaged frames), `tools/quick.py` + `tools/sheet.py`
  (contact sheets of consecutive frames). The flicker check found real faults that single stills had hidden.

## 5. Practical facts
- Machine: a fresh container has none of the downloads or renders from version 1, only this repository. Blender was
  4.5.18 LTS from download.blender.org (5.x is listed there as well); ffmpeg, numpy and scipy were present.
- A background command stops after 2 hours: make renders resumable (skip finished frames, write to a temp name, then rename).
  Two Blender renders at once was the safe limit for 15 GB; four heavy bakes ran out of memory.
- Poly Haven and Hugging Face were allowed on this environment's network by the owner. Hosts **refused** when last tried:
  mocap.cs.cmu.edu, extensions.blender.org, ambientcg.com, static.makehumancommunity.org, studio.blender.org, fab.com.
- `sound.py` peaks about 1 dB too hot; version 1 lowers it by 2.5 dB when encoding. Nobody making it could listen to it.
- GitHub refuses files over 100 MB; `evolution.mp4` is 84 MB.

### Leads, none verified for quality or licence
- Motion: CMU motion capture copies on Hugging Face (`dnaveenr/cmu_mocap`, `codepawl/cmu-mocap-glb`, `rxr1/cmu-mocap-glb`,
  all tagged "license: other", so read the terms). Whether they contain a usable throw was not checked.
- People: MakeHuman/MPFB for Blender; scanned heads; Sketchfab (downloads need the owner's API token).
- `download.blender.org/demo/asset-bundles/` has human base meshes (used in version 1) and `ellie-pose-library`.
- GPU: modal.com, kaggle.com and sheepit-renderfarm.com are reachable; Hugging Face Jobs is available through the connector.
