# Evolution

A caveman throws a rock. It never lands.

One continuous flight in which the rock is reshaped in mid-air into a spear, an arrow, a cannonball, a bullet,
a fighter plane, a rocket, a jet, a moon rocket and a starship, while the technology of each age streams past
behind it, until somebody on another world picks up a rock.

Everything on screen is real 3D, path-traced in Blender Cycles from code. There is no AI-generated imagery and no stock footage.
The score and every sound effect are synthesised in `src/sound.py`.

| file | what it does |
|---|---|
| `src/timeline.py` | when each object morphs, the camera move, the era boundaries |
| `src/heroes.py` | the ten projectiles and the morph (shape keys + a molten front driven in the shader) |
| `src/worlds.py`, `src/worlds2.py` | the seven eras |
| `src/people.py` | the caveman and the astronaut: one skeleton, one performance |
| `src/bookends.py` | opening and closing shots |
| `src/film.py` | renders the flight |
| `src/comp.py` | dissolves, bloom, AgX grading, grain, title |
| `src/sound.py` | score and effects |
| `src/build.sh` | runs all of it |

## Credits
- Body mesh: Blender Studio *Human Base Meshes* (CC0)
- Earth day, night, cloud and elevation maps: NASA, via the `three-globe` npm package (MIT)
