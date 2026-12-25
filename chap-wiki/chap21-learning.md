[[_TOC_]]

# Chapter 21: Hex Bastion (a tower defence game on a hexagon map, where the towers are Three Kingdoms generals)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **Status:** built and tested by a script ("bot") that plays whole games, plus a phone-size browser (tap, build, wave, hero, save, resume, endless). **Not yet tested on a real phone. Balance is approximate.**
> **Prerequisite:** [Chapter 12](chap12-learning) (portraits, story, factions), [Chapter 15](chap15-learning) (time-based loop), [Chapter 19](chap19-learning) (grids).
> **Files:** `projects/ch21/{meta.json, extra.json, body.html, game.css, faces.js, bios.js, lore.js, data.js, game.js}`, tool `tools/icon21.py`.

---

## 1. The big picture

- **Goal:** enemies walk a road from a spawn to your gate. Build towers on the other hexagons to stop them. Lose all lives = lose.
- **Five acts + endless**, each a famous scene from 三國演義: Bowang Slope 博望坡, Changban Bridge 長坂橋, Red Cliffs 赤壁·火燒連環船, Huarong Path 華容道, Fallen Phoenix Slope 落鳳坡 (a what-if ending).
- **Towers are generals (21):** each uses his Chapter 12 face (same 64×40 shape), Chapter 12 biography, and his weapon from the novel.
- **Commanders:** 3 per kingdom, with one active power each (separate people from the towers, so nobody appears twice).

### Why these choices

| Choice | Why |
|---|---|
| Hex grid, not squares | Every neighbour is the same distance. Looks better, and "adjacent buff" towers get 6 neighbours |
| One canvas, logical coordinates | Same trick as other chapters: draw at fixed size, CSS scales it |
| Data file separate from engine | Add a tower by adding one row in `data.js` |
| Seeded random everywhere | Same seed = same map and same waves, so tests are repeatable |
| Save only between waves | Saving mid-fight means saving every enemy and bullet. Too fragile |
| Towers are Chapter 12 generals | Faces and bios already exist; a weapon from the novel makes each one feel different |

```mermaid
flowchart TD
  M[Menu: faction, act, difficulty] --> S[Story overlay]
  S --> P[Planning: build / upgrade / sell]
  P -->|Start wave| W[Wave runs: spawn, move, shoot]
  W -->|all dead| P
  W -->|lives = 0| L[Defeat]
  P -->|last wave cleared| V[Victory + stars]
```

---

## 2. Hex maths (the part everyone fears)

- **Layout:** pointy-top hexes, "odd-r" rows (odd rows shifted half a tile right). Tile `i = row*COLS + col`.
- **Pixel position:** `x = OX + SPC*(c + .5*(r&1))`, `y = OY + 1.5*HS*r`, where `HS` = hex radius, `SPC = √3 × HS` = width.
- **Distance needs cube coordinates.** Convert `(c,r)` → `q = c - (r - (r&1))/2`, `(q, r, -q-r)`. Then distance = biggest of the three absolute differences. Offset coordinates make distance painful; cube makes it one line.
- **Neighbours** differ for even and odd rows, so there are two tables (`NB[0]`, `NB[1]`).
- **Tap → tile:** convert pixel to fractional cube, round each axis, then fix the axis with the biggest rounding error so `q+r+z = 0`. The same rounding draws straight lines between two tiles.

> Tip for a junior: draw the grid with row and column numbers first. Most hex bugs are "odd row vs even row" bugs.

---

## 3. Map generation (`genMap`)

1. Pick waypoints: start at top, zigzag left/right on rows ~0, 2-3, 5-6, 8-9, last row.
2. Walk a straight hex line between each pair of waypoints (cube lerp + rounding).
3. **Reject** the map if the road leaves the board, crosses itself, or is too short/long (22–46 tiles). Try again with `attempt+1` in the seed.
4. Remaining tiles: ~13% **blocked** (decor like trees, never beside the road), ~10% **hill** (build here for a range bonus), rest buildable.
5. Theme (`field`, `river`, `rift`) only changes colours and decor emojis.

Air units ignore the road and fly in a straight line from spawn to gate (`airLen`).

---

## 4. Towers = generals (`data.js` + `towerStep`)

Each tower row has `nm` (key into `FACES` and `BIOS`), `team` (0 Wei, 1 Shu, 2 Wu, 3 other), the weapon name (`wz` Chinese, `we` English), and a `kind` that decides behaviour. `ico` is only the small weapon badge on the face.

| General | Weapon (三國演義) | Kind |
|---|---|---|
| Huang Zhong 黃忠, Taishi Ci 太史慈 | 寶雕弓, bow | shot (can hit flyers) |
| Xu Zhu 許褚, Dian Wei 典韋, Sun Jian 孫堅 | 大刀, 雙鐵戟, 古錠刀 | pulse: hits all 6 neighbours |
| Xiahou Dun 夏侯惇, Zhao Yun 趙雲, Ma Chao 馬超, Guan Yu 關羽 | 槍, 龍膽亮銀槍, 虎頭湛金槍, 青龍偃月刀 | line: pierces several enemies |
| Zhang Fei 張飛, Lu Bu 呂布 | 丈八蛇矛 (stun), 方天畫戟 (wide, breaks armour) | pulse |
| Gan Ning 甘寧 | 鐵鏈 as a meteor hammer 流星鎚 | splash + stun |
| Cao Cao 曹操 | 青釭劍 | banner: buffs the 6 touching towers |
| Pang Tong 龐統, Lu Xun 陸遜, Jia Xu 賈詡 | chain scheme, fire on camps, chilling plot | chain lightning, fire zone, slow aura |
| Jiang Wei, Zhou Yu, Guo Jia, Sima Yi, Zhuge Liang | **advisors with futuristic weapons**: gatling, rockets, homing missiles, wolf-gaze laser, feather-fan force field | gun, missile, homing, beam, orbit |

- **Same kingdom as you = ★ +10% damage** (`TEAM_BONUS`, `sameTeam()` in `tstat`).
- **Map picture:** a round, smoothed face on a hex coin, a team-coloured ring, and a small weapon badge. `face(name)` decodes once and keeps a canvas in `FCV`, which `drawImage` reuses every frame.
- **Shop and info panel:** same face, weapon name, stats, and a 📖 Bio box (English / 繁體 follow the language setting).
- Upgrades: 3 levels. Sell: 70% back. Target modes: first / last / strongest / weakest / closest. Flyers need a tower with `air`.

### Damage formula

`damage *= 20 / (20 + armor × (1 - pierceArmor))`

- Armor never makes damage zero, it just shrinks it (diminishing returns).
- Elemental/magic and "pierce" towers ignore part of armor.
- Enemies can also have shields, resistances, heal (shaman), or apply stun/slow.

---

## 5. Waves and balance (`makeWave`)

- **Budget:** `10 + 8n + 0.6n²` points. Each enemy type costs `pts`. Wave picks random types from the allowed pool until the budget is spent.
- **Seeded** by `seed*31 + n*17`, so the "Next wave" preview is exactly what will come.
- **HP scaling:** acts `1 + .36(n-1)`; endless `1 + .25(n-1)` then ×1.07 per wave after 15.
- **Difficulty:** Easy hp×0.8, Normal ×1, Hard ×1.2 (and fewer lives, less gold).
- **Bosses** on set waves (Zhang Jiao, fleet, titan) with half budget of escorts.

### How I balanced it
I wrote a bot that builds sensibly and plays full games. First version won with thousands of gold unspent, so I raised the budget formula, HP scaling and Act 3 starting gold. Result (bot only, after the general rewrite): Act 1 easy, Acts 2–5 normal wins with some leaks, Hard loses from Act 3 on. Later acts have bigger `hpMul` (2.7, 3.3, 4.0, 1.6). **A human may find it different.**

---

## 6. Commanders, story, portraits

- **Commanders** (not towers): Shu = Liu Bei (heal), Wei Yan (raid), Xu Shu (slow all). Wei = Zhang Liao (strike), Xu Huang (frenzy), Xun Yu (gold). Wu = Sun Ce (strike), Sun Quan (heal), Lu Su (slow all).
- **Passives:** Shu towers cost 8% less; Wei +20% kill gold; Wu energy towers +20%.
- **Story = scenes, not a game plot.** Each act has an intro, optional mid-battle line, and outro. Lines are `[speaker, English, 繁體]`; the speaker is a name in `FACES`, so the portrait shows automatically.
- **Scripted events** (4th item of an event): `'burn'` sets the road on fire (Bowang Slope, Red Cliffs fire ships), `'roar'` stuns everyone (Zhang Fei on Changban Bridge), `'wind'` is the east wind (+40% fire). Act 4 has **mud** (`mud: 0.12`, enemies 12% slower).
- **Eras:** Acts 1–2 ancient towers, Acts 3–4 add the scheme towers, Act 5 adds the futuristic advisors. Endless uses how many acts you cleared (`endlessEra`).

### Why the faces looked wrong at first
The pack stores 64×40 pixels, but the original art is **tall: 128×141**. My first version showed them at 8:5 (wide). Chapter 12's recipe fixes it: blur the pixels, stretch to 128:141, enlarge, soften, sharpen a little (`face()` and `blur3()`). Then CSS crops it into a circle (`border-radius:50%; object-fit:cover; object-position:50% 22%`), and the map uses `ctx.arc` + `clip()` + `drawImage` with a square source.

### Chronicle section (bottom of the page)
`lore.js` holds the 5 war write-ups (EN, 繁, 简, 日, 한: history first, then what the novel added). `bios.js` now carries all 5 languages of each general. `renderLore()` builds the list when you open the box, and loads the faces one by one (25 ms apart) so the page never freezes.

### Portraits and bios from Chapter 12
Chapter 12 stores 219 faces as one pack (960 bytes each) and 71 generals with bios. `tools` script `ext.js` copies only the 30 faces and bios Hex Bastion uses into `faces.js` and `bios.js` (about 55 KB), keeping the file small.

---

## 7. UI notes

- Menu and story are `position:fixed; inset:0` overlays (inside the board they got clipped).
- Tower shop is a grid of buttons; unaffordable ones get class `poor` and update as gold changes.
- Selecting a built tower shows upgrade / sell / target mode.
- Speed ×1/×2/×3, pause overlay, auto-start option.

---

## 8. Mistakes I made

| Mistake | Fix |
|---|---|
| Canvas was 314×157 and blurry | `KIT.canvas` measured size before CSS aspect-ratio was set. Set `cv.style.aspectRatio` first |
| Story overlay cut off | Made menu/story fixed full-screen |
| Game far too easy | Bot found it. Raised wave budget, HP scale, act gold |
| Hard mode a cliff | HP multiplier 1.3 → 1.2 |
| Killing my own server in tests | `pkill -f pattern` matched my own command. Use exact PIDs |

---

## 9. Exercises

1. Add a 22nd tower: Huang Gai 黃蓋 (needs his face in `faces.js` and bio in `bios.js`). Only edit `data.js` otherwise.
2. Add a new enemy that flies and is fast. Where must you set `era`?
3. Make hills give +25% range. Find where tiles of type `hill` are read.
4. Add a 4th map theme "snow" with new colours and decor.
5. Save mid-wave. What extra data do you need? Why did I avoid it?

---

## 10. Glossary

| Word | Meaning |
|---|---|
| Cube coordinates | 3 numbers (q, r, z) that add to 0; make hex maths simple |
| Odd-r | Offset layout where odd rows shift right |
| Era | Unlock tier of towers/enemies |
| Pierce armor | Ignore part of enemy armor |
| Wave budget | Points to spend on enemies in a wave |
| Bot | Script that plays the game to test balance |

## 11. Ideas for later
- Fog of war, two roads, tower synergies, daily seeded challenge, sound per tower, replace pixel portraits with your own art.
