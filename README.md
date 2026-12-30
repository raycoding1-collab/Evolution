# Evolution

A man at dawn throws a stone at the Moon. The throw takes 300,000 years to arrive.

**The film, `evolution_remake.mp4`, is added here as soon as its last pictures are in** (1 min 18 s, 1920x1080 with a 2.39:1 picture, 24 fps, with sound)

The stone becomes a spear, an arrow, a cannonball, a bullet, a fighter plane, a jet, a Moon rocket, an orbital stage and a
starship, each flying through its own age, until somebody on another world picks up a pale banded stone and throws it back
towards a small blue dot.

Everything in the picture is modelled, animated and path-traced in Blender 4.5 (Cycles) from the code in `film/`. There is no
AI-generated imagery and no stock footage. The people are built on a free body mesh and move with captured human motion. Every
sound is made from noise and tones in `film/sound.py` and `film/score.py`.

| file in `film/` | what it does |
|---|---|
| `edit.py` | the cut list: order, length and blend of every shot. Picture and sound both read it |
| `shot01.py` … `shot17.py` | one file per shot |
| `human.py`, `caveman_look.py`, `paint_head.py`, `costume.py`, `throw_motion.py`, `pick.py` | the caveman: body, skin, hair, furs, performance |
| `astronaut.py`, `astro_motion.py` | the astronaut: suit, gloves, visor, performance |
| `stone.py` | the stone that both of them throw |
| `savanna.py`, `beasts.py`, `ancient.py`, `siege.py`, `sea.py`, `industry.py`, `aircraft.py`, `city.py`, `space.py`, `moonworld.py` | the worlds |
| `smoke_sim.py`, `blast.py`, `clouds.py` | smoke, fire and cloud |
| `build_all.sh`, `render.py`, `part.py`, `farm.json` | builds the shots and renders them on 20 GitHub machines at once (`.github/workflows/render.yml`) |
| `assemble.py`, `deliver.sh` | dissolves, grade, grain, title, credits, final mp4 |

Finished frames are on the branch `claude/evolution-frames`. The plan and the shot list are in [docs/PLAN.md](docs/PLAN.md).

To build the film again from finished frames:

```
python3 film/score.py sound.wav
CRF=12 python3 film/assemble.py framesdir sound.wav master.mp4 1920
bash film/deliver.sh master.mp4 evolution_remake.mp4 94   # one file under 100 MB
```

## Credits
- The data used in this project was obtained from [mocap.cs.cmu.edu](http://mocap.cs.cmu.edu). The database was created with funding from NSF EIA-0196217.
- Body, face shapes and base skins: MakeHuman / MPFB (CC0)

## Version 1
The first version of the film is still here: [evolution.mp4](evolution.mp4) (46 s), made by the code in `src/`. Its credits:
- Skies, surfaces, rocks, plants and ships: [Poly Haven](https://polyhaven.com) (CC0)
- Earth at night, 8K: [Solar System Scope](https://www.solarsystemscope.com/textures/), via Wikimedia Commons ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), recoloured
- Body mesh: Blender Studio *Human Base Meshes* (CC0)
- Earth day, night, cloud and elevation maps: NASA, via the `three-globe` npm package (MIT)
