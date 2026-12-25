[[_TOC_]]

# Chapter 62: Haunted Maze (first-person horror)

> **Idea:** the Chapter 31 raycaster, turned into a horror game. A huge random mansion, 20 ghosts per stage, doors to open, haunted things to spot by clicking, sweets for lives.
> **Files:** `projects/ch62/sim.js` (all the rules, no drawing, tested in Node), `art.js` (every picture drawn by code), `game.js` (3D view, clicks, sounds), `tools/test_sim.js` (bot test).

---

## 1. How to play

- **Goal of a stage:** spot **9 paranormal things** (floating skull candle, bleeding portrait, doll, green hand, ghost orb) by **clicking** them within 7 steps. Then the **purple portal** unlocks. Walk into it.
- **Ghosts: always 20 per stage.** Bats 8, pumpkin monsters 6, skeleton monsters 6. The numbers never change (a ghost that is sent away comes back somewhere far).
- **Lives: 5 by default** (setting 3/5/7/9, max 9). Only **ghosts** take lives, and only if they touch you from **behind or the side**. You scream, the screen shakes and goes red.
- **Look at a ghost:** it almost freezes. If it touches you from the **front** it gives up and vanishes. Red edge and a warning appear when one is close behind.
- **Sweets:** 16 per stage. **3 sweets = 1 life.**
- **Doors:** about 30 per maze. **Click a door** (or press Space/F, or the USE button) when you are within 2 steps.
- **Ghost ambushes (no more ambushes):** now and then a ghost **comes out of a wall, a painting, a mirror, the floor or the ceiling**, always just round a corner (never in sight when it starts). It fades or climbs out for 1.6 seconds (floor: rises, ceiling: drops, walls: seeps out), a green mist marks the spot, then it hunts you. One of the 20 ghosts is moved there, so the count stays 20.
- **Click any close monster** (ghost, bat, pumpkin or skeleton, within 6 steps): the lantern sends it away and it reappears far off, so the counts stay 20/8/6/6. Recharge 5 seconds.
- **Other monsters (no life lost):** bats scare you (shake), pumpkins slow you for 2.5 s, skeletons steal one sweet.
- **Every stage is a new random maze**, about 3.4 times the area of the biggest Chapter 31 garden (71 x 51 cells, at least 1,900 open cells; the garden has about 900).

## 1b. Louis XVI house (added in version 2)

- **Rooms have a theme:** at least a **dining room** (long table with white cloth, gilded oval-back chairs, candelabra, crystal chandelier, sideboards, parquet floor), a **bedroom** (canopy bed with rose curtains, bedside commodes, armoire, dressing table with oval mirror, rose carpet) and a **salon** (settee, armchairs, round pedestal table, marble floor). Small rooms get one armchair. Boiserie wall panels in pale blue (dining, salon) or rose (bedroom), with gilt moulding.
- **Paintings** on about 30% of room walls and a few corridor walls: a lady, a gentleman and a child in powdered wigs (**their eyes follow you**), a pastoral landscape, a fruit-and-flowers still life, and a gilded mirror. The eye trick: each portrait has 5 pictures with the pupils at 5 positions, and the renderer picks one per screen column from where you stand relative to the portrait.
- **Not copies of famous paintings:** these are my own small drawings in an 18th-century style (I do not copy a specific artwork). The Louis XVI style is from memory of the period (tapered fluted legs, oval medallion chair backs, gilt, boiserie), not from a museum catalogue.
- **Furniture is solid:** big pieces fill their cell (monsters and the pathfinder treat it as blocked); small wall pieces are thin circles. The test proves every sweet, haunted thing and door is still reachable.

## 2. How the maze is made (sim.js `genMaze`)

- **Rooms first:** up to 26 rectangles on the odd grid with a wall between them.
- **Corridors:** a random depth-first maze through every other cell outside the rooms.
- **Joining:** every wall cell that has two different regions on opposite sides is a "connector". Shuffle them, open one whenever it joins two regions that are not yet joined (union-find). Connectors touching a room become a **door**. A few extra ones (3%) are opened too, so there are loops.
- **Result:** everything is reachable from the start, by construction. 40 seeds were checked by flood fill: 0 unreachable cells, at least 29 doors and 26 rooms each time.
- **Ghosts pass through closed doors** (so a ghost can come out of a door you have not opened); other monsters need the door open.

## 3. How the picture is made (same as Chapter 31, simpler)

- A ray per screen column, DDA across the grid; every wall is full height, so one hit per column. Floor and ceiling by row. Distance fog is very strong (darkness), and the lantern lights the middle columns most.
- Sprites are sorted far to near and hidden behind walls by the depth buffer. A ghost rising through the floor is clipped at floor level; ghosts from walls, paintings and mirrors fade in while sliding out; ghosts from the ceiling drop down.
- **Click picking:** every frame the screen rectangles of events and ghosts are kept; a click tests them (and the depth buffer, so you cannot click through a wall), else tests whether the wall under the click is a door.

## 4. How it was checked

- `tools/test_sim.js`: 40 random mazes (reachability, counts, 20 ghosts, far exit), same seed = same maze, ghost-from-behind costs a life, ghost-from-front does not, 3 sweets = life and cap at 9, ambush ghost appears out of sight from a wall/painting/mirror/floor/ceiling, and a **bot that plays 4 whole stages** (opens 58 doors, spots all 9 things, reaches the exit, counts never drift, nobody stuck in a wall).
- `ALL PASSED` also in a Playwright run of the real page: clicking an event, clicking a door, scream and life lost, stage clear, new random maze on stage 2, game over, new game back to 5 lives.

## 5. Honest limits

- Not tested on a real phone or by people. Balance (how many hits per stage) is from a bot that ignores ghosts, so a human who looks around will take fewer hits.
- Ghost speed grows a little each stage (cap 2.6, you run at 3.4); nothing else gets harder.
- The sounds are synthesised beeps and noise, not recorded screams.
