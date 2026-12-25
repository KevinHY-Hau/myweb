[[_TOC_]]

# Game Arena: load a model, watch and play it, let it learn, download the result

> **How to read this:** part 1 is what the page does, part 2 how it runs Python in the browser, part 3 how learning from games works (and what I measured), part 4 safety, part 5 what to check.
> **Idea:** a work page (like SQL / SAS Flow). The learner I wrote for Chapters 59 to 61 runs inside the page, so you can use a trained model without a command line. The page also explains the code with flow charts and documents the thinking behind Flock (59) and Runes (60).
> **Files:** `projects/arena/body.html`, `game.css`, `game.js` (page, boards, play, flow charts, worker), `sample_data.js` (tiny tic-tac-toe sample), `meta.json`; next to the page: `rlgames.zip` (the code the page runs, also the download); `rlgames/rlg/web_api.py` (what the page calls).

---

## 1. What the page does

- **Your files:** choose `model.npz` and `games.jsonl` (written by `python run.py train`), or press "Try the sample". Files stay in the browser.
- **Watch games:** only the games in your file, up to 16 boards, 2 s a move at 1x, speeds 1/2x to 4x, pause all or one, and "Game numbers" (e.g. `100, 105-110`) to pick exact games.
- **Play the model:** you click; the model replies by tree search guided by its network (Quick 20, Normal 60, Deep 150 simulations). First or second player, hint, undo, pass (Othello). Games supported: tic-tac-toe, Connect 4 (and mini), Othello 6x6, Flock 5x5 and 6x6, Morris. Every finished game is kept for learning.
- **Learn and download:** learns from the file games and your games plus self-play, shows a before/after report, and lets you download the updated model, updated games, the report, or everything as a zip. "Play the updated model next" folds the new games into the file and makes the updated model current, so you can repeat.
- **How the code works:** five flow charts (learning loop, one move of tree search, the network and its loss, what the page does, how learning from games works), a table of every file, and a few real lines of code.
- **Ideas:** Chapter 59 (Flock) and Chapter 60 (Runes) only: rules, idea, what went wrong, what self-play fixed, honest limits, seven lessons.
- **Download rlgames package** is at the top of every tab.

## 2. How it runs

- Pyodide (Python and NumPy compiled to WebAssembly) is loaded from the jsDelivr CDN (pinned to 0.27.7) inside a Web Worker, so the screen never freezes. About 17 MB the first time.
- The worker fetches `rlgames.zip` (must sit next to the page), unpacks it and imports `rlg.web_api`. So the page runs the same code you can download. The page must be served over http(s); a file opened from disk cannot fetch the zip.
- Learning runs in small steps (one self-play game, one training block, one check game), so Stop works between steps.
- Speed in my tests (headless browser): tic-tac-toe learning run 2 to 5 s; Morris with 4 check games per opponent and no self-play about 60 s. Morris is slow in a browser; use `python run.py learn` for it.

## 3. Learning from games

- **Value target:** who won, from the view of the player to move (+1, 0, -1).
- **Move target:** if the mover went on to win, 40% weight on the move played and 60% on what the network already thought; a draw half as strongly; a loss keeps the network's own opinion. Moves by the `random` and `greedy` players (named in a game's player list) are never copied.
- Games you played count 3x by default. Then self-play games are added and the network trains with a small learning rate (3e-4), each position seen through a random symmetry.
- **Before and after:** the model plays random, greedy (and perfect for tic-tac-toe), and finally the model you gave it.
- **What I measured:** Connect 4, learning from the later 100 games of its own run, beat the original head to head about 0.7 to 0.9 (36 games, 4 tries), self-play alone about 0.55. A tiny Connect 4 mini model (4 iterations) did not improve (0.3 to 0.5). Copying winner moves at 0.8 weight was worse than 0.3 to 0.5, so the default is 0.4. These are small samples.
- **Limit:** a model learning from its own old games gets little new; the file helps most when it is large, recent, or made by a stronger player.

## 4. Safety

- No upload, no shared list, no server of mine. Files are read in the browser and processed there.
- A model file must load with `allow_pickle=False` (no code can hide in it), hold only float32 arrays, have sizes that fit one of the games, be under 40 MB and 3 million numbers, and contain only finite numbers.
- A games file must name one of the allowed games, be under 12 MB (3000 games, 400 moves each), and every move of every game is replayed through the real rules; games with an illegal move or a wrong winner are dropped.
- The page checks every record again before drawing it, and draws text as text.
- The page loads Pyodide from a public CDN. If you want it self-hosted, put the Pyodide files on your site and change the one address `PYODIDE` at the top of `game.js`.

## 5. Things to check

- Tested by a scripted browser with the real Python engine: sample load, rules check, boards, speeds, pause, play (clicks) in all five game families, hint, undo, learn, four downloads, re-loading the downloaded files, refusal of garbage or forged files, all five flow charts, no page errors.
- Not tested on a real phone, nor on Safari or Firefox (only headless Chromium). Check that tapping on a board is comfortable, and that the first Python download is acceptable.
- Morris and Flock models trained for a minute or two are weak; the page shows what they are, not what they could be.
- The learning result is noisy. Read the before/after table, and keep the original model (it is in the zip) if the new one is not clearly better.
