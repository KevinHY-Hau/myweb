[[_TOC_]]

# Work tool: Game Lab (measure any game, find how to win it), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key idea*, *what you can change* and *what to look for in the report*.
> **Idea:** after writing about 25 board games and inventing three of my own, I turned the manual work (play it thousands of times, count draws, check who is ahead, ask what matters) into one program. Give it a game; it writes a report on whether the game is healthy, how much is skill and how much luck, which openings matter, what predicts winning, and whether the strategy it found actually wins.
> **This is a program you run, not a web page.** It is part of the `rlgames` project (the learner from the last work chapter). You run it and send me the report.
> **Files:** `projects/rlgames/rlg/lab.py` (the Lab), `rlg/games.py` (5 games including Nine Men's Morris, and `features()` for each), `rlg/user_games.py` (where your own games go; Nim is the worked example), `rlg/baselines.py` (the opponents), `run.py lab ...`.
> **Privacy:** runs only on your machine; writes `results/lab_<game>.md`. Python and NumPy only.

---

## 1. The whole thing in five ideas

- **Idea 1, a game is a plug-in.** The Lab works with anything written to the `Game` interface (start, legal moves, what a move does, who won, a list of numbers for the board). Nine Men's Morris and Nim were added without changing the Lab.
- **Idea 2, measure with players of different strength.** A random player, a greedy player (take a win, avoid an immediate loss), a weak search and a strong search. If the stronger one wins, skill matters; if everything is level, luck, draws or a too-weak yardstick are the cause. This is the *skill ladder*.
- **Idea 3, look at the numbers a designer cares about.** Choices per turn, game length, draws, first-player edge, how many positions have a win in one move (sharp or quiet), how many truly different openings exist (turns and mirrors counted as the same).
- **Idea 4, find what predicts winning, then test it.** Every game lists named *features* (pieces, mobility, mills, centre...). The Lab fits a simple linear model of the result on them, turns the model into a player (win if you can, never allow an immediate loss, else pick the move the model likes), and **plays it against the others**. A strategy that does not win is not a strategy. Then round 2: that player plays itself, and the fit is repeated with the new, more decisive games.
- **Idea 5, check the folk advice.** For each family of game ("connect", "surround", "mill / placement"...) the Lab keeps a few sayings (control the centre, block the opponent...) and says whether the data agrees, disagrees, or shows nothing.

## 2. How to feed in a game

1. **Write a class** in `rlg/user_games.py` (copy `Nim`, about 40 lines). The file lists what you must give (`initial`, `legal`, `step`, `encode`, sizes) and what is optional but important: `features()`, `describe()`, `syms`, `family`.
2. **Or tell me the rules** and I write the class. The Lab then prints the rules back (section 1 of the report) so you can check I understood them, and the self-test plays the game and checks it follows its own rules.
3. **A short rules file** for grid games is *not built*. It would be worth building only if you add many similar games.

**The `features()` function is where your own insight goes.** The Lab can only discover strategies written in the features it is given. Proof: the same Nim game, run twice. With the feature "the pile sizes XOR to zero" the discovered strategy won **30 out of 30** against random, greedy and the weak search. With that feature left out (`nim_blind`) it scored 0.63, 0.43 and 0.40, i.e. no better than the weak players. So when a report says "nothing found", the first question is "did I list the right features?".

## 3. What is in the report

1. **Rules as the program has them** (check these).
2. **Health check:** choices per turn, length, draws, first-player edge, tactics density, skill ladder.
3. **Openings:** how many genuinely different first moves exist (by symmetry) and the first-player score after each.
4. **What predicts winning:** whole game, first 40 % and last 40 %, with an honest "explains X % on unseen positions". Features that only count how many moves have been played (a clock, for example piece counts in Connect 4) are dropped automatically, because they are not strategy.
4b. **Does the discovered strategy win?** against random, greedy, weak search, and round 2 against round 1.
4c. **Findings after round 2.**
5. **Does the usual advice agree?**
6. **Suggestions** written by simple rules (too many draws, first-player edge, skill gap small...). These are prompts to think, not facts.

## 4. How to run it

```
python run.py selftest                       # all games, including Nim, must say ALL GOOD
python run.py lab morris --quick             # about 1 minute
python run.py lab morris                     # about 4 minutes
python run.py lab morris --variants "pieces=6,9 flying=on,off"   # compare four rule sets
python run.py lab nim                        # the solved game: watch it find the strategy
```
Paste the file it names (`results/lab_<game>.md`) to me.

### Watching the games (added later)

- Every game the Lab and `train` play is saved with a number. `python run.py replay morris --list` lists them, `python run.py replay morris 100` shows game 100 move by move with the board (Morris also prints a point-number map), `--all` prints it at once.
- Labels say what each game was (random vs random, skill ladder row, round 1 or 2 strategy test, training iteration N). Your own game needs `render(s)` and optionally `action_text(a)`.
- Check: replay re-plays the moves through the rules and warns if the result differs from the log.

## 5. Results (my test runs in the cloud, not yours)

- **Tic-tac-toe, quick run:** the opening table matched known theory: corner and centre openings scored 1.00 for the first player, an edge opening 0.17. Only 8 to 14 games each, so it is a sanity check, not a proof.
- **Connect 4 mini (5 by 5), quick run:** it found "control the centre" (agrees with the usual advice) and "keep your pieces linked" (agrees). The discovered strategy scored 0.86 against random, 0.79 against greedy and 0.93 against the weak search. 14 games per row.
- **A mistake the Lab nearly made, found by looking at the report:** in Connect 4 it first said "your pieces hurt you, the opponent's pieces help you". That was an artefact: both counts only measure how late in the game it is. The Lab now drops "clock" features automatically.
- **Nim:** as described in part 2 (30 out of 30 with the secret feature, about 0.4 to 0.6 without).
- **Nine Men's Morris, full run (3 to 4 minutes):** 
  - **Health:** 4 genuinely different first moves out of 24 (corner or middle of a side, on the outer and inner squares or on the middle square). Search players drew **95 %** of games (most hit the 200-move limit), the first player scored 0.47, and the random-play-out search could not tell a strong player from a weak one (0.50, 20 draws out of 20). The Lab flagged all of this: the game as I coded it is drawish for weak players, and my yardstick is too weak for it.
  - **Round 1 found almost nothing** (explains 3 % of results; 97 % of the positions were drawn). The round-1 player even lost 14 of 30 games to a random player.
  - **Round 2 did find something:** the strategy player's own games were only 50 % drawn, and the fit then said **keep more pieces than the opponent** (strength 0.30) and, less strongly, pieces still to place matter (0.13). Round 2 beat round 1 in 20 of 30 games (10 draws) and beat the weak search in **27 of 30** (3 draws). So the program built a working, if simple, strategy: *win and keep material*.
  - **What it did not find:** the usual advice to block the opponent and keep your own pieces mobile showed *no clear effect*, and mills only mattered through the pieces they win. I do **not** conclude that blocking is useless in Morris. The data came from drawn-out games by weak players, and "no clear effect" means "not seen here", not "not true".
  - **Full run took 3.3 minutes; 30 games per row in the strategy tests.**

## 6. Things to check and honest limits

- **It measures, it does not understand.** A wrong rule in the class gives a confident but wrong report. Read section 1 of every report.
- **Strategies come from weak players** (8 to 40 tries per move) in short games, so they describe how a game is won at that level, not how experts win.
- **Random play-outs can mislead.** In Morris most games end at the move limit, so a random play-out says "draw" almost every time. The Lab says so in its suggestions. A better measuring stick (the learner from the last chapter trained on that game, or a hand-written engine) would make the ladder more informative; hooking the learner in as the "strong" player is a good next step.
- **Small samples.** Each table shows how many games it rests on. With 8 to 40 games, gaps under 0.15 are noise; run again with `--seed 1`.
- **Dice and hidden information are not supported yet** (same limit as the learner).
- **Not run on your computer.** My timing: Tic-tac-toe under a second, Connect 4 mini a few seconds, Othello 6 by 6 about 7 seconds, Flock 5 by 5 about 50 seconds, Morris 1 minute (quick) or 3 to 4 minutes (full).
- **Next steps if it is useful:** train the learner on the game first and use it as the strong player; add more games (Runes with a dice step, Ur, mancala); a rules-file reader for grid games; a coach mode that marks your own mistakes in a game you played.
