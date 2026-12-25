[[_TOC_]]

# Hello World: Developer Learning Wiki (Chapters 1 to 54)

> **What this is:** one deep-dive page per chapter of kevinhyhau.co.uk. Each page explains the code logic as a senior developer would to a very junior one.
> **How to use it:** read in order the first time. Later chapters reuse ideas from earlier ones, and each page lists its prerequisites.
> **Page format:** big picture and design choices, how the pieces fit, the real code section by section, common mistakes, exercises, glossary, ideas for later.

---

## Chapters

| # | Page | Game | Main ideas |
|---|---|---|---|
| 1 | [Chapter 1](chap1-learning) | Minesweeper + global leaderboard | Flat arrays, safe first click, queue-based opening, chording, global leaderboard |
| 2 | [Chapter 2](chap2-learning) | Snake Studio | Two clocks, direction queue, food table, enemy AI, 3D view |
| 3 | [Chapter 3](chap3-learning) | Breakout Studio | Sub-stepped physics, circle vs polygon, level generator |
| 4 | [Chapter 4](chap4-learning) | Stairs Down | Sub-steps, moving platforms, jump feel, endless shaft |
| 5 | [Chapter 5](chap5-learning) | Chess Puzzles | Chess engine, search, Web Worker |
| 6 | [Chapter 6](chap6-learning) | Box World (Sokoban) | Grids, undo, BFS auto-walk, dead squares |
| 7 | [Chapter 7](chap7-learning) | Lucky Cat Rooftop Run | Three.js, chunked tracks, jump buffering |
| 8 | [Chapter 8](chap8-learning) | Orbit Beat | Audio clock, FFT, beat detection |
| 9 | [Chapter 9](chap9-learning) | River & Palace (xiangqi) | Move tables, mate search, puzzle generator |
| 10 | [Chapter 10](chap10-learning) | Lights Out 24 | Linear algebra mod 3, minimum solutions |
| 11 | [Chapter 11](chap11-learning) | Sudoku | Bitmasks, human-technique solver, grading |
| 12 | [Chapter 12](chap12-learning) | Three Kingdoms Battle | Engine/UI split, seeded maps, AI scoring, phone taps, PWA |
| 13 | [Chapter 13](chap13-learning) | Alien Patrol | Light-gun shooter, state machines, hit zones, waves |
| 14 | [Chapter 14](chap14-learning) | 2048 | The shared kit, DOM animation, undo, save/resume |
| 15 | [Chapter 15](chap15-learning) | Chicken Cross Road | Seeded endless world, time-based hazards, rival AI, PWA |
| 16 | [Chapter 16](chap16-learning) | Killer Sudoku | Offline generator with uniqueness proof, cage-sum solver, symmetries, cage helper |
| 17 | [Chapter 17](chap17-learning) | Royal Regions | "Queens" puzzle: unique-solution generator with counterexample repair, 10 icons, colour palettes |
| 18 | [Chapter 18](chap18-learning) | Sun and Moon | "Tango" puzzle: human-style logic solver, greedy clue removal, 8 symbol pairs |
| 19 | [Chapter 19](chap19-learning) | Trail | "Zip" puzzle: shaped boards (masks), Hamiltonian path generator, walls, drag drawing |
| 20 | [Chapter 20](chap20-learning) | Patchwork | "Patches" puzzle: shaped boards, exact-cover generator, rectangles by dragging, hints |
| 21 | [Chapter 21](chap21-learning) | Hex Bastion | Tower defence: hex grid (cube maths), seeded map and waves, generals as towers (faces + bios from 12), scenes from 三國演義, bot-tested balance |
| 22 | [Chapter 22](chap22-learning) | Othello | Rules engine checked by move counts, negamax + alpha-beta, endgame solver, shared shell, Web Worker AI |
| 23 | [Chapter 23](chap23-learning) | Connect 4 | Falling discs, forced moves, transposition table with Zobrist keys, solver check |
| 24 | [Chapter 24](chap24-learning) | Connect 5 | Gomoku: scored 5-cell windows updated in 20 steps, threat detection, tap-twice on phones |
| 25 | [Chapter 25](chap25-learning) | Flying Pig | Flappy-style game: fixed-timestep physics, circle vs rectangle collision, reachable random gaps, daily seeded run |
| 26 | [Chapter 26](chap26-learning) | Klotski (華容道) | A guided tour of the core code: pieces and positions, the three rule functions, position keys, breadth-first solver, puzzle maker that searches from the finished board, drag and drawing |
| 27 | [Chapter 27](chap27-learning) | Jet Racer | A guided tour of the core code: road segments, projection to the screen, curves and hills, traffic AI, jump physics, jet and air drawing |
| 28 | [Chapter 28](chap28-learning) | Word Guess | A guided tour of the core code: 5 to 8 letters (one extra row per letter), two-pass letter scoring, board rebuilt from the guess list, daily word from a date seed, word list from my Excel sheet |
| 29 | [Chapter 29](chap29-learning) | Word Search | A guided tour of the core code: port of my Excel macro, overlap placement, uniqueness check, drag snapped to 8 directions |
| 30 | [Chapter 30](chap30-learning) | Countdown Numbers | A guided tour of the core code: a solver over all number subsets, solvable targets, step-by-step answer building, ring clock, scoring |
| 31 | [Chapter 31](chap31-learning) | Sausage Dog Walk | A guided tour of the core code: raycaster (a ray per column, floor rows, sprites with a depth buffer), garden maker, animal wandering and line of sight, peace rule, costumes drawn by code |
| 32 | [Chapter 32](chap32-learning) | Space Invaders | A guided tour of the core code: formation as one moving corner, one engine for Classic and New style, sub-stepped fast shots, weapons (tri-laser, bomb, homing, rocket) and drops, erodible bunkers |
| 33 | [Chapter 33](chap33-learning) | Colour Match | A guided tour of the core code: colour families in HSL, forcing exactly one match by RGB distance, difficulty that tightens with each find, the clock with a cap |
| 34 | [Chapter 34](chap34-learning) | Train Tracks | A guided tour of the core code: a route grown by bumps, a solver that proves one answer, an offline puzzle bank, board flips, drawing curved rails, the train riding the route |
| 35 | [Chapter 35](chap35-learning) | Pool | A guided tour of the core code: a fixed-step physics engine shared by game, computer player and puzzle finder, a shot recorder, spin, a search-based computer player, found-and-verified trick shots |
| 36 | [Chapter 36](chap36-learning) | Draughts | A guided tour of the core code: a board as a flat list, moves as paths, compulsory captures by depth-first search, checking the rules with perft counts, negamax with alpha-beta and iterative deepening |
| 37 | [Chapter 37](chap37-learning) | Jungle Chess 斗獸棋 | A guided tour of the core code: a board plus fixed terrain tables, one function for every capture rule, river jumps, make/unmake, negamax with alpha-beta and quiescence, checking rules with small made-up positions |
| 38 | [Chapter 38](chap38-learning) | Shogi 将棋 | A guided tour of the core code: a move packed into one integer, movement as data, hands and drops, pseudo-legal then legal moves, proving the rules with perft counts, negamax with alpha-beta, iterative deepening and quiescence |
| 39 | [Chapter 39](chap39-learning) | Banqi 暗棋 | A guided tour of the core code: hidden pieces as a second array, rank as data with one exception, the jumping cannon, colours decided by the first flip, and a search that scores unseen pieces as an average |
| 40 | [Chapter 40](chap40-learning) | 3D Rubik's Cube | A guided tour of the core code: a cube as a list of small cubes, a turn as a rotation of one layer, proving the turns with known cube facts (orders 6, 105, 1260), 3D drawing on a plain 2D canvas with perspective and the painter's algorithm, and reading a drag with the right-hand rule |
| 41 | [Chapter 41](chap41-learning) | Go 圍棋 | A guided tour of the core code: a board with a wall round it, groups and liberties by flood fill, ko and superko with Zobrist hashes, area scoring, guessing dead stones from random games, and Monte Carlo tree search with random playouts |
| 42 | [Chapter 42](chap42-learning) | Word Swirl | A guided tour of the core code: cutting a board into snakes with backtracking, laying one word along each snake, counting every way a word can be traced to make each word unique, and repairing a puzzle by swapping words |
| 43 | [Chapter 43](chap43-learning) | Chess Variants | A guided tour of the core code: a secret piece as a pawn plus a note, two kinds of move for one piece, a belief position for the computer, Chess960 starts, blind display rules and a position editor |
| 44 | [Chapter 44](chap44-learning) | Aeroplane Chess 飛行棋 | A guided tour of the core code: one number per plane, a move resolved into walk, jump and fly stops, a tiny turn state machine and a computer built from a score table with a danger term |
| 45 | [Chapter 45](chap45-learning) | 波子棋 Chinese Checkers | A guided tour of the core code: a hexagonal board from cube coordinates, long hops, chained hops by breadth-first search and a greedy computer |
| 46 | [Chapter 46](chap46-learning) | Backgammon (Tawla) | A guided tour of the core code: dice moves as single steps, the rule "use as many dice as you can" found by search, one engine for Backgammon, Plakoto and Fevga, and a computer that scores hit risk, points made and pips |
| 47 | [Chapter 47](chap47-learning) | Mancala (Kalah, Oware, Mangala) | A guided tour of the core code: one ring of 14 numbers for three games, the last seed deciding captures, a trace replayed by the screen and alpha-beta search where an extra turn doesn't flip the sign |
| 48 | [Chapter 48](chap48-learning) | Royal Game of Ur | A guided tour of the core code: a piece as one number on a path that crosses the rival's, dice as a probability table, expectimax with a transposition table and a score with lane-risk |
| 49 | [Chapter 49](chap49-learning) | Shatranj | A guided tour of the core code: the board as signed numbers, move tables for the leaping Alfil, legal moves by king safety, the bare king rule as a small state machine and alpha-beta search |
| 50 | [Chapter 50](chap50-learning) | Dama | A guided tour of the core code: a move as a whole turn, captures as a depth-first search that removes pieces at once, the majority rule as one filter, make and unmake, and searching through forced captures |
| 51 | [Chapter 51](chap51-learning) | Senet | A guided tour of the core code: a piece as one number on a track drawn as an S, a throw as a probability table, a short list of tests for every target house, swaps as two assignments and expectimax |
| 52 | [Chapter 52](chap52-learning) | Conquest | A guided tour of the core code: a real coastline bitmap cut into territories by nearest seed, neighbours from pixels, sorted-dice battles with exact odds, a painted-in-layers map with drawn soldiers and cannons, and a computer general made of a few scores |
| 53 | [Chapter 53](chap53-learning) | Food Court Empire | A guided tour of the core code: a food-business board as plain data, drawn icons and chess-piece tokens, rent from a table, a phase machine with debt and bankruptcy, and computer players made of a few rules |
| 54 | [Chapter 54](chap54-learning) | Outbreak | A guided tour of the core code: a city as two arrays, a house interior as a second map, zombies that follow a distance map, one update function that writes events, and a story told by events |
| 55 | [Chapter 55](chap55-learning) | Mahjong | A guided tour of the core code: a tile as a number, winning hands found by splitting, shanten for the computer players, scoring as a table of lines, a state machine for claims, and reactions as data plus events |
| 56 | [Chapter 56](chap56-learning) | Solitaire | A guided tour of the core code: cards as numbers, one move list that taps, drags, hints and the solver all share, a depth-first solver that remembers positions, and animation by comparing card positions before and after a move |
| 57 | [Chapter 57](chap57-learning) | Mahjong Puzzles | A guided tour of the core code: building a winning hand and then spoiling it, answers computed from the real scoring rules, counting unseen tiles to choose a throw, and make-test-retry puzzle generation, and a one-click English / Traditional / Simplified switch |
| 58 | [Chapter 58](chap58-learning) | Jet Strike | A guided tour of the core code: a world that flies at a still jet, 3D drawn with plain 2D triangles, fractal rock shapes, bullet paths tested as lines so nothing tunnels, and rocks that break into pieces |
| 59 | [Chapter 59](chap59-learning) | Flock | A new board game I invented (stones move as far as their flock is big, capture by sandwich), how self-play tuning fixed its rules, and a summary of what the other board-game chapters taught |
| 60 | [Chapter 60](chap60-learning) | Runes | A second invented board game, this time with dice: roll two, pick one, and the number casts a spell borrowed from chess, shogi, Othello, xiangqi, Senet or Ur; chance nodes in the search and what self-play taught about luck |
| 61 | [Chapter 61](chap61-learning) | Morris | Nine Men's Morris as a web page: place, slide and fly, mills remove stones; a JavaScript rules engine checked move by move against the Python engine of the Game Learner, alpha-beta search and a four-level ladder |
| 62 | [Chapter 62](chap62-learning) | Haunted Maze | First-person horror on the Chapter 31 raycaster: random mansion with rooms and doors, 20 ghosts per stage, click to spot paranormal things, ghosts coming out of walls, paintings, mirrors, floors and ceilings, sweets for lives; rules in a Node-tested engine |
| 65 | [Chapter 65](chap65-learning) | Pirate Cannons | Turn-based ship battle: ships as grids of blocks with hp and mass, damage as ½mv², a flood fill that drops anything cut off, floating by a binary search for upthrust = weight, a computer that aims by simulating shots; online lockstep with seeded random numbers, a fixed step and its own sin/cos/exp/atan so two phones get identical physics |
| 66 | [Chapter 66](chap66-learning) | Banner Plane | 3D flight over a random or your own city: quaternion flight physics with lift, drag, stall and wheels, an 'easy mode' autopilot, one merged mesh for thousands of buildings, a height grid for every crash test, triangles rasterised into it in time slices, a Verlet rope and banner, a hand-written zip reader |
| 67 | [Chapter 67](chap67-learning) | Downhill Pixels | Retro pixel skiing: an endless slope in seeded chunks, box collisions, jumps with spins, flips, grabs and a landing assist, look-ahead AI skiers and a crowd that takes photos, pixel art drawn by code for thousands of outfits, synthesised music |
| 68 | [Chapter 68](chap68-learning) | Furious Kingdoms 烈国 | 2D weapon fighter with 10 animal generals: a fixed 60-tick loop, hit-stop, moves and cancels as data, keyframed poses with two-bone IK, hit boxes derived from the poses, Verlet cloth and tassels, motion inputs, combo scaling, a mode-picking computer player |
| 69 | [Chapter 69](chap69-learning) | Brick Island | Block-building sandbox in toy bricks: a world in three byte arrays, a noise island, shapes from extrude and lathe, chunk meshes with hidden faces skipped and baked corner shading, axis-by-axis collision with step-up, a grid ray to aim, a workshop for your own pieces |
| 70 | [Chapter 70](chap70-learning) | Tafl | Viking chess in four rule sets (Brandubh to Copenhagen): rook moves, sandwich captures, shieldwall, exit fort and encirclement by flood fill; alpha-beta with Zobrist hashing, killer moves and a king-escape score; perft counts as a rules fingerprint |
| 71 | [Chapter 71](chap71-learning) | Football Chess 足球棋 | Zhang Chunsheng's 1986 football board game: xiangqi-style steps, kicks along clear lines, zones and a crowding rule; a beam search over a 4-move turn with a 'can they score back?' check; online penalties with sealed choices so nobody can peek |
| 72 | [Chapter 72](chap72-learning) | Magmaw, Giant in the City | Isometric sandbox: a seeded city from tile flags, cached building sprites sorted by x + y, an army that slows but never hurts, a reporter whose shock level drives her face and fainting, juice (chunks, glass, tilt, slow motion), and a size-weighted destroy meter |

---

## Ideas that keep coming back (examples I know are covered)

| Idea | Look at |
|---|---|
| Engine separate from UI | 5 (chess), 9 (xiangqi), 12 (battle) |
| Seeded random (replays, daily puzzles) | 10, 11, 12, 15 |
| Stale-callback guard for async work | 5, 12 |
| Undo with snapshots or move records | 6, 11, 14 |
| Dijkstra / BFS / flood fill on a grid | 6, 12, 15 |
| Cached painting (draw once, stamp many times) | 7, 13, 15 |
| Phone input: pointer events, swipe, ghost clicks | 12, 13, 14, 15 |
| Installing a page as an app (PWA) | 12, 14, 15 |
| Solver that counts answers up to 2 (proof of one answer) | 16, 17, 18, 19, 20 |
| Boards as a mask (any shape, not just squares) | 19, 20 |
| Drag drawing with pointer events | 19, 20 |
| Hex grids (cube coordinates) | 21 |
| Minimax / negamax with alpha-beta | 5, 9, 22, 23, 24 |
| Rules engine shared by page, Web Worker and Node tests | 22, 23, 24 |
| State rebuilt from a move list (undo, save, resume) | 22, 23, 24 |
| Bot that plays the game to test balance | 12, 21, 25 |
| Build a puzzle backwards so it is solvable; A* search | 26 |
| Fake 3D by projecting flat road strips; jump height vs obstacle height | 27 |
| Read code text into a graph (tokenizer, inputs and outputs); layered flow chart; search and jump | Work tool |
| Fixed time step and seeded daily runs | 25 |
| Two-pass scoring for repeated letters; state rebuilt from a guess list | 28 |
| Placing words in a grid (overlap if letters match); snap a drag to 8 directions | 29 |
| Brute-force solver over every subset (bitmask); build the answer as steps | 30 |
| Raycasting: one ray per column, low walls you can see over, floor casting, sprites with a depth buffer; third-person camera; line of sight | 31 |
| Moving a formation by one corner; fast shots in sub-steps; homing steering; erodible bunkers | 32 |
| Colour families (HSL), forcing a unique match with RGB distance, difficulty from a counter | 33 |
| Growing a random route with bumps; a counting solver with pruning; an offline puzzle bank; drawing curved rails; moving a train along a path | 34 |
| Fixed-step ball physics; recording a shot to judge rules; a computer player that tries many shots; searching for trick shots that are checked to work | 35 |
| Moves as paths and compulsory captures; checking rules against published move counts (perft); minimax / negamax with alpha-beta pruning and iterative deepening | 36 |
| Terrain tables next to a flat board; one function for all capture rules; jumping over the river; quiescence search; unit-checking game rules with made-up positions | 37 |
| Packing a move into one integer; movement written as data; drops from a hand; legal vs pseudo-legal moves; perft counts as a proof; check extensions in a search | 38 |
| Hidden information in a game; averaging over unseen pieces; rank tables with an exception; a capture that jumps | 39 |
| 3D on a 2D canvas (rotation, perspective, painter's algorithm); rotating positions and directions with integer swaps; right-hand rule to turn a drag into a turn; proving code with known puzzle facts | 40 |
| Flood fill for groups; Zobrist hashing to spot repeated positions; Monte Carlo tree search (UCT) with random playouts; guessing ownership by averaging random games | 41 |
| Backtracking to cut a grid into paths; checking uniqueness by counting solutions; repair loops instead of retrying from scratch; one input path for drag and tap | 42 |
| Reusing a checked engine under a variants layer; hidden information as a note beside the real state; two move lists for one piece; showing less than the game knows (blind display rules) | 43 |
| One number per piece that encodes where it is and what it may do; resolving a move into a list of stops; dice and a turn state machine; a score table with a danger term | 44 |
| Hexagonal grids with cube coordinates; scanning along a direction; breadth-first search for chained moves with the path remembered; greedy play with a one-move lookahead | 45 |
| Dice split into single-die steps; "use as many dice as you can" found by a memoised search; one engine with three rule sets (hit, pin, block); scoring risk as the chance of being hit | 46 |
| Alpha-beta where an extra turn keeps the same player to move; a trace of timed operations replayed by the screen; one array and three rule branches | 47 |
| Expectimax: averaging over dice chances, a transposition table keyed by a sorted position; one number per piece on a path that crosses the rival's | 48 |
| Alpha-beta search, move ordering, quiet-position search; end rules (mate, stalemate, bare king) as a state machine | 49 |
| A move as a whole multi-jump turn; depth-first capture chains; filtering to the longest; searching through forced captures | 50 |
| Swapping instead of capturing; a short list of tests per target square; extra throws that keep the same player to move | 51 |
| Projecting longitude and latitude to pixels; a run-length coastline bitmap; cutting a region into territories by nearest seed; neighbours from pixels and straits; exact probabilities by looping over every dice outcome; win chance by memoised recursion; painting a map once in layers; a computer player as a few weighted scores | 52 |
| A board as an array of objects; rent from a lookup table; debt as its own phase so bankruptcy is a clean state; a computer player as a few rules | 53 |
| A city as tile arrays; a breadth-first distance map that a whole swarm follows; rules that never draw and report what happened as events; a horde as a spawn budget | 54 |
| Blocks with hp and mass; damage as kinetic energy with a leftover speed; flood fill to drop loose parts; buoyancy by binary search; aiming by simulating shots; lockstep online play (seeded random, fixed step, own maths functions, snapshots) | 65 |
| Quaternions for orientation; lift, drag and stall from angle of attack; spring-damper wheels; a small autopilot; one merged mesh; a 2D height grid for 3D collisions; rasterising triangles into it in time slices; Verlet rope; reading a zip by hand | 66 |
| An endless world in seeded chunks; nearby-only queries; a landing assist; look-ahead steering for AI; state machines for falling; pixel art drawn by code from palettes; whole-number scaling | 67 |
| Fixed 60-tick loop with an accumulator; hit-stop; moves as data with cancel classes; keyframe poses with two-bone IK; hit boxes derived from animation; Verlet cloth; motion-input buffers; damage scaling | 68 |
| A voxel world as typed arrays; fractal noise with an island mask; extrude and lathe builders; chunk meshes, hidden-face culling, baked ambient occlusion; axis-by-axis collision with step-up; DDA ray picking; saving a seed plus edits | 69 |
| Rule sets as data on one engine; neighbour and ray tables built once; make/unmake without copying; fort and encirclement by flood fill; Zobrist hashing; killer moves; perft as a fingerprint | 70 |
| Moves and kicks as one integer; zone rules as one function; beam search over a multi-move turn; a safety check on the opponent's reply; sealing simultaneous choices on the server | 71 |
| Isometric projection and its reverse for taps; cached sprites per state; back-to-front sorting; a mood level driving a face; juice (shudder, chunks, tilt, flash, slow motion); a size-weighted progress meter | 72 |
| A referee server that reuses the page's rules; moves echoed to both players in order; replay from a move list; server-side dice; per-player views of secrets; sealed simultaneous choices; reconnect with a seat secret | Online |

---

## Things to verify before you rely on them

- Facts about publishing (Apple developer fee, selling in China, payment fees) were discussed in conversation but are **not** in these pages as advice. Check current official sources.
- Chapters 7 to 31 are delivered as minified files. Snippets use readable variable names; the logic is the same.
- Chapter 13 uses a few sound samples from a commercial game (the page footer says so). Replace them before any public or paid release.
- Phone behaviour in Chapter 12 (tap fix) and the installable apps now work on a real iPhone. Known issue: the Chapter 12 board feels small on a phone screen.
- Chapter 32 (Space Invaders) was tested by a bot in a browser for both styles, not on a real phone. Check the on-screen buttons, dragging and the tiny aliens (use the 50% setting if too small) first.
- Chapter 33 (Colour Match) was tested by a bot, not on a real phone. Colours look different on different screens, so check the harder rounds on your own phone.
- Chapter 34 (Train Tracks) was tested by a bot (random puzzles at all sizes solved through the game, one by clicks), not on a real phone. Check dragging on the 10x10 grid first. The puzzle bank is limited (about 30 puzzles for the smaller grids), so you will see repeats.
- Chapter 35 (Pool) was tested by a bot (all trick shots solved through the game, 8-ball turns against the computer), not on a real phone. Check aiming by drag and the spin dot first. Some trick shots have a very small aim window.
- Chapter 36 (Draughts) was tested by a bot (full games on every size and rule set, clicks, undo) and the rules match published move counts, but it was not tested on a real phone. Check tapping on the 12x12 board first. The international "take the most pieces" rule is not included.
- Chapter 37 (Jungle Chess) was tested by a bot (full games against the computer, clicks, undo, jumps, den win) and each special rule has a check, but it was not tested on a real phone. The 50-move draw is a house rule.
- Chapter 38 (Shogi) was tested by a bot (games on both sides, promotion, drop, checkmate) and the move generator matches the published move counts to depth 5, but it was not tested on a real phone. The computer is a casual opponent. Repetition is a plain draw and the impasse rule is not included.
- Chapter 39 (Banqi) was tested by a bot (games in both rule sets and seats, flip, select, move, capture, undo, phone width) and the rules have their own checks, but it was not tested on a real phone. The computer is a casual opponent, Mainland rules and chain captures are not included, and the 40-moves-each draw is a house rule.
- Chapter 40 (3D cube) was tested by a bot (engine facts, drag and key turns, scramble, undo, auto-solve, a full win, three sizes, phone width) but not on a real phone. Check that dragging on the cube does not scroll the page. Solve only replays your own moves backwards, and faces are depth-sorted by their centres so rare small flickers are possible.
- Chapter 41 (Go) was tested by a bot (rule pictures, 100 random games, the search beating a random player, moves and computer replies on all five sizes, scoring, marking, handicap, touch tap) but not on a real phone. The computer is reasonable on 9×9, casual on 13×13 and weak on 19×19, and its dead-stone guess can be wrong.
- Chapter 42 (Word Swirl) was tested by a bot (480 generated puzzles checked, a full solve by dragging, tap, hint, reveal, daily, all sizes, phone width) but not on a real phone. Check that dragging across the board does not scroll the page. The 3 and 4 letter word lists are my own picks, please review `good.js`.
- Chapter 43 (Chess Variants) was tested by a bot (engine move counts, Chess960 starts, every secret-piece rule, the computer using its own secret piece, hide-all flash and peek, the editor, 2-player, phone width) but not on a real phone. Check dragging pieces and the editor taps first. The computer sees the whole board when you play blind, and castling is off in the Chess960 start.
- Chapter 44 (Aeroplane Chess) was tested by a bot (every rule has a check, 400 computer-only games, a take-off and a choice of planes, a shortcut flight with a capture, the win screen, phone width) but not on a real phone. Check tapping planes in a crowded hangar. This is the common version of the rules; families differ, so tell me which rules you play and I will change them.
- Chapter 45 (Chinese Checkers) was tested by a bot (board counts, long and short hops, chains, computer-only games for 2, 3, 4 and 6 players, a full game through the screen, undo, the rotating board, phone width) but not on a real phone. Check tapping the small rings. The computer is greedy, not strong.
- Chapter 46 (Backgammon) was tested by a bot (opening set-ups and pip counts, blocked points, hits, the bar, the use-both-dice and larger-die rules, bearing off, gammon and backgammon scoring, the cube, Plakoto pins and the mother rule, Fevga blocks and the six-in-a-row rule, computer-only games in all three variants, tapping, undo, the cube cards, phone width) but not on a real phone. Check tapping tall stacks first. The computer is a casual player (Normal beats a random mover every time, but it is not a bot-grade engine), its cube advice is a rule of thumb, and Hard is only slightly stronger than Normal. Plakoto and Fevga rules differ between houses (the mother rule and the Fevga prime rule here are the common ones).
- Chapter 47 (Mancala) was tested by a bot (every rule of Kalah, Oware and Mangala with hand-built positions, computer-only games, a full game in each variant through the screen, undo, pass and play, phone width) but not on a real phone. Check tapping the small pits first. House rules differ (the Mangala end of game and single stone, Oware's endless-game stop at 400 moves). The Hard computer thinks for up to a second.
- Chapter 48 (Royal Game of Ur) was tested by a bot (the dice table, every rule with hand-built positions, computer-only games, strength checks, a full game with 7 and with 5 pieces through the screen, rosettes, capture, safe rosette, bearing off, pass and play, phone width) but not on a real phone. Check tapping the waiting pieces first. The rules are Finkel's modern reconstruction; the computer is decent, not strong.
- Chapter 49 (Shatranj) was tested by a bot (move counts, every piece, pins, checks, mate, stalemate in both settings, bare king and counter-bare draw, computer-only games, strength checks, tap play, undo, pass and play, flip, phone width) but not on a real phone. Sources disagree on stalemate and some bare king details, so the stalemate rule is a setting. The computer is casual, not strong.
- Chapter 50 (Dama) was tested by a bot (move counts, men and kings, majority rule, king loops, crowning, blocked and wiped-out losses, computer-only games, strength checks, tap and chain input, undo, pass and play, flip, phone width) but not on a real phone. Sources differ on small endgame points, so some choices are mine and are written on the page. The computer is casual, not strong.
- Chapter 51 (Senet) was tested by a bot (the roll table, every rule with hand-built positions, computer-only games, strength checks, throw, swap, water, bearing off, computer start, protection switch, pass and play, phone width) but not on a real phone. Nobody knows the real ancient rules; this is Kendall’s reconstruction and the page says where sources differ. Hard is only slightly stronger than Normal.
- Chapter 52 (Conquest, Europe 1914) was tested by a bot (map checks, the exact dice odds, setup for 2 to 6 players, placing several armies at once, reinforcements, battles with fixed dice, elimination, fortify, short game, computer-only games, strength checks, and the screen at phone width: armies per tap, placing, blitz, move-in slider, zoom, a whole game) but not on a real phone. The map is small on a phone, so use Zoom in; tap a territory to read about it. The map uses today's borders grouped into the powers of 1914, so it is only roughly historical. Hard is no stronger than Normal. No cards. Risk is a trademark, so the rules text, names and pictures are my own.
- Chapter 53 (Food Court Empire) was tested by a bot (board, every rent case, jail, cards, even building, mortgages, debt and bankruptcy, round limit, computer-only games, strength checks, and the screen: roll, buy, build, mortgage, a whole game, phone width) but not on a real phone. No auctions or trades. The game is mostly dice, so Hard is only about as good as Normal. Monopoly is a trademark, so the board, names and rules text are my own.
- Chapter 56 (Solitaire) was tested by a bot (the deal, every move and its score, the solver with each answer replayed to a win, winnable-deal search, random play-throughs, auto-finish) and by a scripted browser playthrough (tap, mouse drag, hint, undo, a whole game and the win screen), but not on a real phone. Check dragging with a finger first.
- Chapter 59 (Flock) was tested by a bot (about 90,000 checks on every rule, undo on 320 random games, the search, and duels) and a scripted browser run of whole games in every mode, but not on a real phone. The game is new, so the computer levels were tuned by self-play, not by human players.
- Chapter 60 (Runes) was tested by a bot (about 22,000 checks on dice, every spell, the Throne hold rule, undo on 300 random games and the search) and a scripted browser run of whole games, but not on a real phone. It is a new game, so the computer levels were tuned by self-play, not by human players. Dice make upsets: a deeper computer beat a shallower one about 3 games in 4, not every game.
- Chapter 61 (Morris) uses the standard rules (flying at 3 stones, mills remove a stone, draw by 3 repeats or 200 moves). Its rules engine matches the Python engine on 121,831 checked positions, and a scripted browser run played real taps for every phase, but it was not tested on a real phone or by human players. The computer is a plain alpha-beta search with a hand-made score, not a perfect player (the game is a draw with perfect play); the level ladder rests on 8-12 games per row.
- Chapter 62 (Haunted Maze) was checked by a bot that plays 4 whole stages in Node and by scripted clicks in a browser, but not on a real phone or by human players. The difficulty (how often ghosts hit you) is a guess, the sounds are synthesised, and "double the size" is about 3.4 times the area of the biggest Chapter 31 garden.
- Chapter 65 (Pirate Cannons) was tested by 40 computer-vs-computer battles and by two browsers playing a whole online battle (36 move-by-move comparisons, identical), but not on a real phone, and not with two different browsers (for example Safari against Chrome) online. Online, the result and shell counts are reported by the players' phones, so it is for friends, not ranked play.
- Chapter 66 (Banner Plane) has its flight model checked in Node (top speed 117 kt at default power, clean take-offs in both modes), but it was not tested on a real phone. The flight model is simplified (no engine torque), and the giant city is heavy for phones.
- Chapter 67 (Downhill Pixels) was checked by 30 bot runs and a bot race, but not on a real phone or by human players. The bot avoids obstacles perfectly, so real difficulty needs a feel test.
- Chapter 68 (Furious Kingdoms) was checked by 90 computer-vs-computer matches (every pairing, both sides), but not by human players or on a real phone. Win counts ranged from 5 to 13 of 18, so balance needs human testing.
- Chapter 69 (Brick Island) was loaded in a headless browser with no errors, but it was not tested on a real phone. Check the tap and long-press timing first.
- Chapter 70 (Tafl) has perft counts for all four rule sets and self-play checks (Normal beat Easy 15 times in 16), but it was not tested on a real phone. Tafl rules differ between clubs; the 200-move quiet limit is a house rule.
- Chapter 71 (Football Chess) has 19 rule checks, 200 random-move games with no rule errors, and a two-phone online test through a penalty shoot-out, but it was not tested on a real phone. Football chess has few published sources, so some rule details may differ from other versions.
- Chapter 72 (Magmaw) was checked by scripted browser runs at desktop and phone sizes, not on a real phone. Check the frame rate on a big city at night first.
- Chapter 58 (Jet Strike) was tested by a bot (about 1.7 million checks: no bullet tunnelling, splitting, collisions, difficulty, pickups, bombs, drones, the boss, sectors, boost, and 36 full bot runs) and a scripted browser run, but not on a real phone. The bot plays perfectly, so real play may feel harder: the numbers may need tuning.
- Chapter 57 (Mahjong Puzzles) was tested by a bot (3,600 checks on generated puzzles against brute force for both rule sets and all levels) and by a scripted browser run of all four puzzle kinds, but not on a real phone. Check that the tiles are big enough to read.
- Chapter 55 (Mahjong) was tested by a bot (winning shapes, shanten, about 60 scoring cases for Hong Kong and Taiwan rules, claims, kongs, robbing a kong, payments, dealer turns, whole computer-only games) and by scripted browser playthroughs of a whole Hong Kong game and a whole Taiwan game, but not on a real phone. House rules differ between tables; seven pairs, nine gates and several winners on one discard are left out. The animals play sensibly, not like experts.
- Chapter 54 (Outbreak) was tested by a bot (all three cities, loot, survivors, the safe house, weapons, bosses, bleeding, whole-city runs) and by a scripted browser playthrough of all three cities, but not on a real phone. Check the stick and fire button with two thumbs. It saves only at the start of a city, and the balance is a best guess.
- Chapter 31 (Sausage Dog Walk) was tested by a bot that walked every bone on all three garden sizes, by screenshots and by a phone-size browser, not on a real phone. Check the on-screen buttons, finger turning and speed first (use Low detail if it is slow).
- Chapter 30 (Countdown Numbers) was tested by a bot in a phone-size browser, not on a real phone. Check tapping the tiles and the clock first.
- Chapters 28 and 29 (Word Guess, Word Search) were tested by scripts and a mouse-driven bot in a phone-size browser, not on a real phone. Check typing on the on-screen keys and finger dragging first.
- Work tool Game Arena was tested by a scripted headless Chromium with the real Python engine (all five game families played by clicks, learning, downloads, refused bad files), not on a real phone, Safari or Firefox. Its learning step is noisy: read the before/after table and keep the old model if the new one is not clearly better.
- Work tool SQL / SAS Flow is a first prototype tested on small samples only. Try it on your real SAS and SQL files first and tell me which patterns it misses.
- Chapter 27 (Jet Racer) was tested by a bot driving all three levels and by phone-size screenshots, not on a real phone. Check the on-screen buttons and tap-to-jump with fingers first.
- Chapter 26 (Klotski) was tested by scripts and mouse drags in a phone-size browser, not on a real phone. Check dragging with a finger first.
- Chapter 25 (Flying Pig) was tested by a bot and a phone-size browser, not on a real phone. Check that taps feel responsive and the pig is not too heavy.
- Chapters 22 to 24 (Othello, Connect 4, Connect 5) were tested by scripts and a phone-size browser, not on a real phone. Check Connect 5 on 19×19 with your finger first.
- Chapter 21 (Hex Bastion) is untested on a real phone, and its balance is bot-tested only. Its portraits are retro art from a commercial game (same caveat as Chapters 12 and 13): replace before any public release.
- Chapters 17 to 20 were tested with a computer browser at phone size (taps, mouse drags), not yet on a real phone. Chapters 19 and 20 rely on **finger dragging**, so test those first.


## Shared systems (used by many chapters)

| Page | Name | What you learn |
|---|---|---|
| [2 players, online](online-learning) | Play with a friend (25 games) | A server that referees with each chapter's own rules, one table per Durable Object, moves as integers and the state as a move list, seats that survive reloads, optional engine hooks for dice, secrets, private views, simultaneous choices and computer seats, safe chat in any language, lockstep for physics games |

## Work tools (not part of the game chapters)

| Page | Name | What you learn |
|---|---|---|
| [SQL / SAS Flow](sqlflow-learning) | SQL / SAS Flow (prototype) | Reading SAS and plain SQL into tables and links, layered flow chart, search and jump, movable boxes |
| [Game Learner](rlgames-learning) | Game Learner (reinforcement learning) | A program you run yourself: one learner (network plus tree search plus self-play) for Tic-tac-toe, Connect 4, Othello and Flock, fixed opponents as a scoreboard, and 孫子兵法 / 三十六計 sayings turned into experiments |
| [Game Lab](gamelab-learning) | Game Lab (measure a game and find how to win it) | A program you run yourself: feed it any game (Nine Men's Morris and Nim are the first two) and it measures health, skill versus luck, openings and what predicts winning, tests the strategy it found, and checks the usual advice against the data |
| [Game Arena](arena-learning) | Game Arena (load a model, watch, play, learn, download) | Python running in the browser (Pyodide), loading and checking a model and games file, playing a model by tree search, learning from games with before/after measures, flow charts of the code, the thinking behind Flock and Runes |
