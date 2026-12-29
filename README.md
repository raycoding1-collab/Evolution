# Evolution

A caveman throws a rock. It never lands. **[Watch the film](evolution.mp4)** (46 s, 1920x804, 24 fps, with sound)

One continuous flight in which the rock is reshaped in mid-air into a spear, an arrow, a cannonball, a bullet,
a fighter plane, a rocket, a jet, a moon rocket and a starship, while the technology of each age streams past
behind it, until somebody on another world picks up a rock.

Everything moves in real 3D and is path-traced in Blender Cycles from code. The outdoor skies are photographs; ground,
stone, brick, boulders, plants and the warships are photo-scans; clouds, gun smoke and fire are simulated. There is no
AI-generated imagery and no stock footage. Frames are rendered at 1280x536 and finished at 1920x804.
The score and every sound effect are synthesised in `src/sound.py`.

| file | what it does |
|---|---|
| `src/timeline.py` | when each object morphs, the camera move, the era boundaries |
| `src/heroes.py` | the ten projectiles and the morph (shape keys + a molten front driven in the shader) |
| `src/worlds.py`, `src/worlds2.py` | the seven eras |
| `src/scans.py` | photographed skies with matching haze, scanned surfaces and models, cloud cards |
| `src/bake_clouds.py` | cloud and smoke simulation: light marched through a density volume |
| `src/bake_fire.py`, `src/fire_img.py` | fire simulation, turned into a looping flame element |
| `src/fetch_assets.py` | downloads the photographed and scanned assets |
| `src/people.py` | the caveman and the astronaut: one skeleton, one performance |
| `src/bookends.py` | opening and closing shots |
| `src/film.py` | renders the flight |
| `src/comp.py` | dissolves, bloom, AgX grading, grain, title |
| `src/sound.py` | score and effects |
| `src/build.sh` | runs all of it |

## Credits
- Skies, surfaces, rocks, plants and ships: [Poly Haven](https://polyhaven.com) (CC0)
- Earth at night, 8K: [Solar System Scope](https://www.solarsystemscope.com/textures/), via Wikimedia Commons ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), recoloured
- Body mesh: Blender Studio *Human Base Meshes* (CC0)
- Earth day, night, cloud and elevation maps: NASA, via the `three-globe` npm package (MIT)
