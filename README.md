# Saltwire

A five-minute first-person shooter that runs in a browser, on a computer or a phone. A rain-soaked shipping yard at night, two weapons, one enemy that takes cover, flanks and reacts to hits.

**Controls:** WASD move, mouse look, left button fire, right button aim, R reload, 1 / 2 or wheel switch weapon, Shift sprint, C crouch, Space jump, E use, Esc pause.

**Run it locally:** `npm start`, then open http://localhost:8080. It needs a local server because it uses ES modules. There is no build step and nothing to install beyond Node.

**Controller (PS5, PS4, Xbox):** connect it by cable or Bluetooth, open the game and press any button. Sticks move and look, R2 fire, L2 aim, Square reload (hold to use), Triangle switch, L3 sprint, Circle crouch, Cross jump, Options pause. Works on computers, iPads and phones.

**On a phone or iPad:** open the link and turn it sideways. Left thumb moves (push further to sprint), right thumb looks, buttons do the rest. Phones get lighter graphics and gentle aim help. On an iPhone, use Share, then Add to Home Screen, to play full screen.

**Frame rate:** Graphics is on Auto by default and lowers resolution, then detail, to hold 60 fps. Turn on "Show frame rate" in the pause menu to check. If it struggles, make sure the browser is using your graphics card (hardware acceleration on).

Everything here is original: models (Blender scripts in `tools/blender`), textures and sound (generated in `tools/blender` and `tools/audio`), names and story. Three.js is MIT licensed, see `vendor/THREE-LICENSE`.

- `docs/CONTRACT.md` how the modules fit together
- `docs/RENDER.md` rendering, light baking and cost
- `tools/playthrough.mjs` a scripted player that finishes the mission
