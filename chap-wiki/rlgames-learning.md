[[_TOC_]]

# Work tool: Game Learner (reinforcement learning for board games), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key idea*, *what you can change* and *what to look for in the results*.
> **Idea:** after writing many chess and board games by hand, this tool learns a game by itself. It is given only the rules, plays itself thousands of times, and gets better. One program, many games.
> **This is a program you run, not a web page.** You run it on your own computer and send me the short report it writes.
> **Files:** `projects/rlgames/run.py` (commands), `rlg/games.py` (Tic-tac-toe, Connect 4, Othello 6x6, Flock), `rlg/net.py` (the network), `rlg/mcts.py` (the search), `rlg/train.py` (the loop), `rlg/baselines.py` (fixed opponents), `rlg/experiments.py` (strategy-book experiments), `rlg/selftest.py`, `README.md`.
> **Privacy:** it runs only on your machine and writes only into a `results` folder. It needs Python and NumPy, nothing else.

---

## 1. The whole thing in five ideas

- **Idea 1, every game looks the same to the learner.** A game is five things: the start position, the legal moves, what a move does (without changing the old position), whether it is over and who won, and a list of numbers that describes the board. Tic-tac-toe, Connect 4, Othello and Flock each fill in those five things, about 60 lines each. The learner never knows which game it is playing. Result is always from the point of view of *the player to move* (+1 win, 0 draw, -1 loss).
- **Idea 2, a network with two guesses.** It reads the board numbers and gives (a) a score for each move ("which moves look good?") and (b) one number from -1 to +1 ("who is winning?"). It is a tiny network (two layers) written in plain NumPy, with the learning step (backpropagation) written out by hand so it can be read.
- **Idea 3, think ahead with a tree search to beat your own guess.** Before each move the program tries moves in its head (Monte Carlo tree search): it follows moves the network likes, but also looks at moves it has barely tried. After some number of tries (simulations), the moves tried most often are better than the network's first guess.
- **Idea 4, learn from the search, not from humans.** The program plays itself. For every position it keeps: the board, what the search chose (the "better answer"), and who finally won. The network is trained to match both. A better network makes a better search, which makes better games. That loop is the whole method (the one DeepMind used for AlphaZero, much smaller).
- **Idea 5, measure against things that never change.** A learner that only plays itself can get better *at beating itself* and still be weak. So every few iterations it plays fixed opponents: a random player, a greedy 1-move player, a plain tree search with no learning, and (tic-tac-toe only) a perfect player. That is the honest scoreboard.

## 2. How the parts work

- **Games (`games.py`).** `step()` returns a *new* state, so the search can branch freely. Flock was checked against my JavaScript version of the game: 120 random games replayed move by move gave the same legal moves, winners and endings. **Symmetry:** a game lists its rotations and mirrors in one place (`syms`). Tic-tac-toe, Othello and **Flock** have all 8 (four turns, each with and without a mirror). **Connect 4 has only the left-right mirror (2)**, because gravity makes up different from sideways, so a 90-degree turn is a different game. Each position is stored once and shown to the network through a **random turn or mirror every time it is used for training**, so what it learns in one corner it knows in all of them. The self-test proves the claim by playing: for every symmetric view of random positions, the legal moves, the encoding, the result and the effect of every move must match. At play time `--tta` can ask the network about every view and average the answers.
- **Network (`net.py`).** `forward` → two hidden layers (ReLU) → move scores + win score (tanh). `train_step` computes the two losses (cross-entropy for moves, squared error for the win score), the gradients, and an Adam update. The self-test checks the backpropagation by asking the network to memorise a small batch.
- **Search (`mcts.py`).** Each node keeps, per legal move: prior from the network, visits, total value. It picks the move with the best `average value + C * prior * sqrt(total visits) / (1 + visits)`. A value found deep in the tree flips sign at every step back up, because my gain is your loss. At the root the program can mix in random noise so it tries new openings.
- **Loop (`train.py`).** Per iteration: play N self-play games (first moves sampled with some randomness, later moves the most-visited), train on a replay buffer of recent positions, and every few iterations run the scoreboard and save `model.npz`, `metrics.csv` and `report.md`.
- **Baselines (`baselines.py`).** *random*, *greedy* (take a win, avoid an immediate loss), *rollout* (tree search judged by random play-outs, no network), *perfect* (tic-tac-toe by exact minimax), and *instinct* (the network alone with no search).
- **Experiments (`experiments.py`).** Turns one ingredient off, trains again with the same seed and number of games, and compares. See part 3.

## 3. What the strategy books say, and what the program can test

I read 《孫子兵法》 and 《三十六計》 next to the code. They are about war and people, not about neural networks, so **these are analogies, not proofs**. The last column is my honest rating of how close each one is. The useful part is that for each saying there is a *question* the program can answer with numbers.

| Saying | Plain meaning | Where it shows up in the code | The question the program answers | Fit |
|---|---|---|---|---|
| 知彼知己，百戰不殆 (孫子, 謀攻) | Know the enemy and yourself and you will not be in danger in a hundred battles | Fixed opponents and the scoreboard; "vs previous" is knowing yourself | Is the learner really better, or only better against itself? | Strong |
| 勝兵先勝而後求戰 (孫子, 軍形) | Winning armies win first (in the plan), then fight | The win score of the network: judging a position before searching it | How strong is "instinct" with no search at all? (`instinct vs random`, and the "thinking time" table) | Strong |
| 多算勝，少算不勝 (孫子, 始計) | More calculation wins, little calculation does not | Number of simulations per move | Same network, 0, 5, 20, 80 simulations: how much does thinking help? (experiments table) | Strong |
| 奇正相生 (孫子, 兵勢) | Direct and surprising moves make each other, without end | Network prior = the "main line" (正). Root noise and first-move randomness = trying the unexpected (奇) | Train without the noise (`no_noise`): does it get stuck repeating itself? | Medium |
| 兵無常勢，水無常形 (孫子, 虛實) | War has no fixed shape, like water | No opening book; the learner finds its own openings | `opening variety` column. Does it try many first moves, or collapse into one? (`no_temperature`) | Medium |
| 無中生有 (三十六計, 7) | Make something out of nothing | Starts from random weights and only the rules, no human games | Does it beat greedy and rollout after a few hundred games? | Strong |
| 聲東擊西 (三十六計, 6) | Feint east, strike west | Random noise on the root moves | Same as `no_noise`. Weak fit: the noise fools *the learner's own search* into exploring, not the opponent | Loose |
| 關門捉賊 (三十六計, 22) | Shut the door to catch the thief | Flock: you also win when the other side has **no legal move** | In Flock, how many self-play games end by `blocked`? (report line "how the self-play games ended") | Medium (Flock only) |
| 兵貴勝，不貴久 (孫子, 作戰) | War values quick victory over long campaigns | `--minutes`: fixed time budget; simulations cost time | Is it better to play more games with less thinking, or fewer games with more thinking? (`few_sims`) | Loose |
| 拋磚引玉 (三十六計, 17) | Throw a brick to get jade (give a little to gain more) | Nothing in the code looks for it | Something to *watch for* in Othello replays (the known idea of taking few discs early to keep mobility). I have not measured it | Loose, not tested |
| 舉一反三 (論語, not a military book) | Learn one corner, understand three | Rotation and mirror views of every position, and `--tta` at play time | `no_augment`: does it learn more slowly when it sees every view as new? (first answer in part 5) | Strong (the idea is exactly this) |

Sayings I looked at and left out because I could not tie them to anything honestly measurable: 圍魏救趙, 上屋抽梯, 欲擒故縱, 反客為主. A saying only goes in the table if the program can test it.

## 4. How to run it (the short version)

```
pip install numpy
python run.py selftest                    # about 10 seconds, should end with ALL GOOD
python run.py train tictactoe             # about 1 minute
python run.py train connect4mini          # about 5 to 10 minutes
python run.py train connect4 --minutes 20
python run.py experiments tictactoe       # about 10 minutes: the strategy-book table
```
- After each run paste the file it names (`results/<game>/report.md`, or `results/experiments_<game>.md`).
- Start small. Tic-tac-toe should reach "never loses to the perfect player" within a minute or two; that is the sanity check that everything works on your machine.
- Good second runs: `experiments connect4mini --iters 30`, then `train othello6 --minutes 30`, then Flock.

## 5. Results

These are **my short test runs in the cloud (2 CPU cores)**, not your runs. They show the program works and what the numbers look like, nothing more.

**Tic-tac-toe, default settings, 2.2 minutes, 2,000 self-play games, 30 test games per cell**

| After games | vs random | vs perfect player (score, games lost out of 30) | instinct vs random (no search) |
|---|---|---|---|
| 200 | 0.93 | 0.48, lost 1 | 0.95 |
| 600 | 0.97 | 0.50, lost 0 | 0.90 |
| 1,000 | 0.93 | 0.40, lost 6 | 0.92 |
| 1,400 | 0.95 | 0.50, lost 0 | 0.92 |
| 2,000 | 0.98 | 0.50, lost 0 | 0.90 |

- **What it shows:** it drew every game against the perfect player at the end (best possible), but it **wobbled**: at 1,000 games it lost 6 of 30. Learning is not a smooth line. The first default (30 simulations, 60 iterations) still lost 3 to 4 games out of 20 at the end, so I raised the settings (60 simulations, 100 iterations, more training steps) until the last 4 checks all had 0 losses.
- **Honest limit:** "0 losses in 30 games" is not proof it is perfect. Tic-tac-toe has few positions; a longer run with more test games would show whether it really never loses.

**Connect 4 mini (5 by 5 board, four in a row), 5.2 minutes, about 2,000 self-play games, 10 to 20 test games per cell**

| After games | vs greedy | vs rollout (plain search) | instinct vs random | vs previous copy |
|---|---|---|---|---|
| 240 | 0.80 | 0.60 | 0.65 | 1.00 |
| 960 | 0.80 | 0.25 | 0.90 | 0.50 |
| 1,440 | 0.90 | 0.50 | 0.75 | 0.75 |
| 1,960 | 0.85 | 0.45 | 0.88 | 0.50 |

- **What it shows:** *instinct* (no search) rose from 0.65 to about 0.88 against random, so the network did learn something. *vs greedy* stayed around 0.8 to 0.9 from the start, because the search alone is already strong. *vs rollout* jumped between 0.25 and 0.70 with only 10 games per cell, so **I cannot say from this run that it beat the plain search**. A longer run with more test games is what your run should tell us.
- **Strategy-book experiments:** only a 15-iteration smoke test on Tic-tac-toe so far. The differences between rows were smaller than the noise, so I have **no result to report yet**. That is for your run.

**Does symmetry help? (Tic-tac-toe, 30 iterations, 2 seeds, 40 test games per cell)**

| Seed | with symmetry: vs perfect player | without symmetry: vs perfect player |
|---|---|---|
| 0 | 0.50 (always drew) | 0.38 (lost some) |
| 1 | 0.48 | 0.40 |

- **What it shows:** with the same number of games, the learner that sees rotated and mirrored views was safer against the perfect player in both seeds. The other columns (vs random, greedy, rollout) were not clearly different. That is **a hint, not proof**: two seeds, one small game, 30 iterations. Flock, Othello and Connect 4 have not been compared yet; that is a good run for you (`experiments othello6 --which baseline,no_augment`).

**Timing (one iteration of self-play plus training, no testing):** Tic-tac-toe about 1 second, Connect 4 mini about 5 seconds, Connect 4 about 8 seconds, Othello 6 by 6 about 12 seconds, Flock 5 by 5 about 30 seconds. Testing against the plain search takes longer than learning, so a default run is roughly: Tic-tac-toe 2 to 3 minutes, Connect 4 mini 10, Connect 4 15 to 20, Othello 20, Flock 5 about 50 to 60 minutes. Use `--minutes N` to cap it.

## 6. Things to check and honest limits

- **Tested here:** the self-test (rules of every game, the symmetric views are proven by play, 8 or 2 views keep the policy valid, the backpropagation can memorise a batch, the search spreads its simulations over the legal moves, the perfect player never loses). Flock matched my JavaScript game on 120 random games. Short training runs on Tic-tac-toe and Connect 4 mini worked (part 5).
- **Not tested:** long runs of Othello, Flock and the full Connect 4 (only 1 to 2 iterations to measure timing). Your runs are the real test. **Not run on your computer.**
- **Early scores are mostly the search.** Even an untrained network plus 80 simulations beats a greedy player in Connect 4. Learning shows up as *instinct vs random*, *vs rollout* and *vs previous* going up, so look at those.
- **Noise:** each score is 10 to 40 games. Repeat with `--seed 1`, `--seed 2` before believing a gap under about 0.15.
- **Small on purpose:** a tiny network and few simulations, so it learns small games in minutes. It will not beat a good hand-written engine and will not touch full chess.
- **Not included yet:** games with dice (Runes, backgammon, Ur) need a "chance" step in the search; hidden information (banqi) and the economy games need different methods. The Game interface is built so dice could be added as a later chapter.
- **Next steps if it works:** a PyTorch version for speed (same interface, bigger network), more games ported (Runes with dice, Ur, mancala), and a small web page where you play against the network you trained.

## Speed (added later)

- Profile of a Morris self-play game: the network is only about 19% of the time; the rest is Python search and game rules, so a GPU would help little (and is not used).
- `--workers N` plays self-play games and check matches on several CPU cores. Test on a 2-core cloud machine: 2 iterations of Morris took 53 s with 1 worker and 29 s with 2. Expect a bigger gain on 8 cores, but I have not run it on your PC.
- Polars would not help: there is almost no table work.

## Game Arena (work page, added later)

- See [Game Arena](arena-learning). It runs this package in the browser: choose a model and a games file, watch the games, play the model, let it learn, download the updated files.
- `python run.py learn GAME --model m.npz --games g.jsonl` does the same learning on your computer (`rlg/web_api.py`). Moves by the weak fixed players are never copied; winners' moves are copied at 40% weight; before and after scores are measured.
- `python run.py export ...` still writes a plain file of games for your own use.

