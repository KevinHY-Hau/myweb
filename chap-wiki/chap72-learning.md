[[_TOC_]]

# Chapter 72: Magmaw, Giant in the City

> **Idea:** a sandbox with no lives and no losing. You are a giant lava creature in a random city. Walk through buildings, stomp, swipe, grab cars, trains and tanks, catch jets, and throw things at the army. Missiles only slow you down. A TV reporter in the corner reacts with growing panic, and **faints** if you wreck too much too fast. A meter shows how much of the city is destroyed.
> **Files:** `src/game.js` (city maker, giant, army, traffic, reporter, drawing), `src/body.html`, `src/extra.css`, and the shared kit. `build.py` joins them into `chap72/index.html`, with a service-worker version made from a hash of the page.
> **Before this:** Chapter 54 (a city as tile arrays), Chapter 3 (sprite cache), the juice section of the Chapters 1–14 page.
> **Note on the character:** the request was for a famous film monster. That character is protected, so Magmaw is an original design: a lava-rock giant with glowing cracks and four colour skins (Lava, Glacier, Jungle, Neon).

---

## 1. How to play

- **Tap a spot** to walk there, or use the arrow keys.
- **Buttons:**
  - 🦶 **Stomp**: a shock ring that wrecks everything close.
  - 💥 **Swing**: hits in front of you.
  - ✋ **Grab**: picks up the nearest car, train, tank or tree, or catches a jet in reach.
  - 🎯 **Throw**: aims at the nearest tank or jet, or at where you tap.
  - 📣 **Roar**: cars flee, jets swerve.
- **Walking through buildings** damages them and slows you a little. Trees, cars and pylons under your feet are crushed.
- **The army:** light and heavy tanks, rocket trucks, smoke-shell trucks, fighters, helicopters and bombers. Their missiles make you **stagger** (slower for a moment). Smoke shells leave fog that slows you a little more. Nothing hurts you.
- **Options:** city size, army (calm / normal / swarm), day or night, giant skin, and 🤖 Auto roam, where the giant walks, grabs, throws and stomps by itself. Touch the controls and you take over; it carries on 6 seconds after you stop.

## 2. How the city is made

- **Seeded:** `newCity(seed)` uses a seeded random generator, so the same seed always builds the same city.
- **Tiles with flags.** `T` is one byte per tile with bit flags: road, rail, park, lot, plaza, water, pylon. `BM` says which building (if any) covers a tile.
- **Layout:**
  - roads every 7 tiles plus a ring road, so blocks are 6 × 6;
  - two railway lines through the middle of block rows;
  - some blocks become parks with a pond and trees.
- **Buildings by distance from the centre:** towers downtown, offices round them, shops, then houses at the edge. A power station and pylon lines feed groups of buildings.
- **Room to breathe:** most buildings leave a one-tile gap beside or in front of them (paving, lawn or a tree), and downtown towers are mostly 2 × 2. Without the gaps the city read as one solid wall.
- **City sizes** are 31, 38 or 45 tiles. Each is chosen so the ring road lands on the 7-tile grid (`N − 2` is a road line), so there is never a double road at the edge.

## 3. How it is drawn (isometric 2D)

- **One formula** turns a world point into the screen: `screenX = (x − y) × 32`, `screenY = (x + y) × 16 − z × 24`, then camera and zoom. `toWorld` is the reverse, for taps.
- **The ground is painted once** into a big canvas (roads, rails, parks, water), then stamped each frame. Night has its own copy.
- **Each building is a cached sprite**, keyed by building, damage state (whole, cracked, rubble) and lit or dark. It is drawn once, then reused every frame.
- **Back-to-front sorting:** everything that stands up goes in one list, sorted by `x + y`, so nearer things cover further ones.
- **The ghost giant:** a tall tower in front could hide the giant completely. After everything is drawn, the giant is drawn again at 30% opacity, so you always see where you are.

## 4. The giant, the army and the traffic

- **Actions are timed:** each one (stomp 0.75 s, swipe 0.6 s, grab 0.55 s …) has a moment when the effect happens. The animation and the damage line up.
- **`areaDamage(x, y, r, dmg)`** hurts every building, pylon, tree, car and tank in a circle. A stomp is one big circle; walking is small circles at each footstep.
- **Traffic** moves tile by tile along roads, choosing a turn at each crossing. Cars flee from the giant; tanks choose the turn that gets closer, then stop in range and fire.
- **Jets** fly passes at the giant and fire on the way, then turn for another pass.
- **Thrown things** fly on an arc; they wreck what they land on, and can knock a tank over or a jet out of the sky.
- **Power:** pylons are linked in chains from the power station. Break one pylon and its whole chain goes dead: at night, every building on it goes dark.

## 5. The reporter (a small state machine with feelings)

- **A "shock" number goes up** with every wreck (more for towers) and slowly drains away. Four levels (calm, worried, scared, panicking) change her face: eyebrows, eyes, mouth, sweat, paleness, shaking.
- **Lines are chosen by event and level,** with `{city}`, `{name}` and `{thing}` filled in. A short cooldown stops her talking over herself.
- **Shock over 100 = she faints.** The TV shows a "technical difficulties" card. After 8 seconds she is back, a little calmer.
- **Destroy milestones:** at 25%, 50%, 75%, 90% and 100% she announces the damage.

## 6. Making destruction feel good ("juice")

All of these are cheap, and together they make a hit feel heavy:

- **On every hit:** the building shudders for 0.2 s, and wall chunks in its own colours fly off.
- **When it cracks:** a crunch sound, a small screen shake, a spray of bits.
- **When it falls:**
  - chunks that bounce once on the ground, and glass that glints as it falls;
  - a dust ring on the ground, and a fireball for tall buildings;
  - a floating "+2.1%" label.
- **Towers and the power station:**
  - they tip over as they sink (the old sprite is rotated around its base while clipped at ground level);
  - extra delayed blasts go off up and down the building;
  - a short white flash, a low rumble, and **0.25 s of slow motion** (the game clock runs at 35%).
- **Restraint matters.** Smoke and fog are kept light (smoke alpha fades with the square of its age), so the city stays readable. An earlier version had so much smoke that players could not see what they were breaking.

## 7. The destroy meter

- **Weighted by size:** `damage = Σ min(max, max − hp)` over buildings, divided by the sum of every building's `max`. A tower counts for much more than a house, and a half-broken building counts half.
- It is computed 4 times a second, not every frame (it loops over every building).
- **Milestones** at 10, 25, 50, 75, 90 and 100% show a banner. If one hit jumps past two milestones, the bigger one is shown.

## 8. Common mistakes

- **Drawing every building from scratch each frame.** Hundreds of polygons with windows: slow on phones. Cache sprites and only redraw when the state changes.
- **Sorting by screen y instead of `x + y`.** Tall things then cover things that are in front of them.
- **Letting particles pile up.** Every spawn checks a cap (900 for smoke and fire, 1,100 for chunks).
- **Too much of a good effect.** Thick smoke and big shakes feel great once and tiring after a minute.

## 9. Exercises

1. Add a "photo" button that saves the canvas as an image with the destroy % stamped on it.
2. Make firemen trucks drive to burning buildings and put the fire out (slowly).
3. Add a timed mode: "destroy 50% in 2 minutes", with the best time saved.

## 10. Honest limits

- Checked by scripted browser runs at desktop and phone sizes: walking, stomps, collapses, fog, milestones to 100%, and a new city. No errors were seen. **Not tested on a real phone:** check the frame rate on a big city at night.
- There is no score to beat and no save. That is on purpose; the meter is the only number.
- The reporter's voice (optional) uses the device's built-in speech, so it sounds different on every phone.
