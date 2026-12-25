[[_TOC_]]

# Chapter 34: Train Tracks, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a rail-laying logic puzzle (row and column counts, a fixed entry and exit, some pieces pre-placed). The puzzle maker, solver, drawings, train and all code are my own.
> **Files:** `projects/ch34/game.js` (rules, drawing, train), `puz.js` (the puzzle bank), `tools/gen.js` (maker and solver), `tools/genbank.js`, `tools/mkbank.py`, `body.html`, `game.css`, `meta.json`, `tools/icon34.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, a puzzle is a route plus a few clues.** The maker draws a random winding route from the entry to the exit. The clues are the number of route squares in every row and column, plus some squares whose rail piece is shown (a *mask*: 4 bits, one per side, two of them set).
- **Idea 2, grow the route with bumps.** `TT_path` starts with a plain route, then repeatedly picks two neighbouring route squares and pushes them sideways into free space (inserting two new squares). Many bumps make a long winding route.
- **Idea 3, a solver proves the answer is unique.** `TT_solve` walks a route from the entry square by square (depth-first), keeping row and column counts, and counts complete routes (stops at 2). Cheap checks cut dead branches: a line that can no longer reach its count, or an exit that can no longer be reached. The maker adds revealed pieces one by one until the solver says "exactly 1".
- **Idea 4, the bank.** Making a 10x10 puzzle takes seconds to minutes, too slow in a browser. So `genbank.js` makes them offline and `mkbank.py` writes `puz.js` (`TTBANK["8-normal"] = [...]`). A puzzle is stored tiny: entry column, the route as moves (`URDL`), and the revealed squares.
- **Idea 5, one puzzle looks like eight.** On load `k = 0..7` flips the rows, flips the columns and/or turns the board (`tfCell`, `tfDir`). The entry and exit can then be on any side.
- **Idea 6, the game finds the route for you.** You only mark squares track or no track. A track square draws as a proper piece when it has exactly two possible neighbours (`pieceOf`, using `canLink`, which also respects pre-placed pieces). When every row and column count matches, `findRoute` searches for **one line from the entry through every track square to the exit**. If it finds one, you win. So any valid answer counts, not only mine.

## 2. Drawing a rail piece

- A piece joins two sides. `centre()` gives points along its centre line: a straight line, or a quarter circle of radius half a square around the shared corner. Two rails are drawn as the centre line pushed left and right (`normals`), and sleepers are short lines across it at even steps.
- The same sampling builds the **train's path**: all route squares joined end to end, plus a long straight run outside the board at each end.

## 3. The train

- On a win, `startTrain` builds the path (list of points and the distance along it). Each frame the head moves by `speed * dt`. Every car sits a fixed distance behind the head (`posAt(s)`), and its angle comes from two points a little ahead and behind it, so it follows curves.
- Four cars (red engine, three coloured carriages), puffs of smoke, a chuff-chuff sound each time it moves a bit more than a square, and a whistle at the start. When the last car leaves the board the "Track complete" card appears (with Watch again).

## 4. Tools around it

- **Tap does:** Track or No track. Drag paints. Right-click or Shift is No track. **Undo** keeps a copy of the board before each gesture. **Hint** fixes one square from my route (preferring a wrong one). **Check** flashes squares that disagree with my route. Both use the stored route, which is valid because the maker proved it unique.
- **Rows and columns** turn green when right, red when too many. Faint ✖ show in the empty squares of finished lines (setting).
- **Daily:** the date picks the puzzle and the flip.

## 5. Things to check

- Tested by a bot: it solved 8 random puzzles at every size and level through the hook, and one by real clicks; the train ran and the card appeared. **Not tested on a real phone**; check dragging and tapping small 10x10 squares first.
- The number of puzzles is limited by the bank (about 30 for 6x6 and 8x8, fewer for 10x10 and hard). The 8 flips make them feel different, but you will meet repeats. More can be made with `genbank.js` (10x10 hard takes minutes each).

## 6. A bug fixed after release: the train that never moved

- **Symptom:** after finishing a 10x10 the train did not start.
- **Cause:** the shared game loop (`KIT.loop`) pauses itself when the browser tab is hidden (switching app, locking the screen), but it **never un-paused** when you came back. Drawing and tapping still worked, but the game clock and the train (which move inside the loop's update) stayed frozen.
- **Fix:** in `js/30_loop.js`, coming back to the tab now sets `L.paused = false` (games keep their own pause screen). This also affected the other chapters built on the kit's loop (21 to 27, 31, 32, 33), so they were rebuilt.
