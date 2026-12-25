[[_TOC_]]

# Chapter 71: Football Chess 足球棋

> **Idea:** a football board game invented by Zhang Chunsheng (Chinese patent 86201996, 1986). 11 pieces a side on a big grid of lines, like xiangqi. Players move like chess pieces, the ball is kicked in straight lines, and a turn is **up to 4 moves by 4 different players**. Golden goal or a full match, with a penalty shoot-out if level.
> **Files:** `src/fb.js` (every rule and the computer, no drawing, runs in Node), `src/ui.js` (pitch drawing, taps, animation, sounds), `src/body.html`, `src/kit.html`, `build.py` (joins them into `chap71/index.html`), `test/t_rules.js` and friends. Online: `worker/src/games/ch71.js`, plus one new server hook, `seal`.
> **Before this:** Chapter 9 (xiangqi moves: horse legs, elephant eyes), Chapter 59 (one integer per move), the online chapters (server checks every move).

---

## 1. How to play

- **The pitch:** 21 × 33 crossing points. Red defends the bottom goal and Green the top. Each goal mouth is 3 points wide.
- **A turn:** move up to **4 different players**, then the turn passes. You must move at least one before you may end the turn.
- **How a player moves** (any of these):
  - straight 1 to 4 points (1 to 6 up or down a **wing lane**);
  - one step diagonally (like the xiangqi advisor);
  - two steps diagonally, if the middle point is empty (like the elephant);
  - an L-shape, if the "leg" point is empty (like the xiangqi horse).
- **Kicking:** step onto the ball and kick it in one of 8 straight lines, as far as the line is clear (up to 8 points up or down a wing lane). A line that reaches the goal mouth is a **goal**.
- **Headers:** inside the other side's small box, the ball can also fly 3-and-1 (the "目" diagonal), over players.
- **Zones:**
  - the keeper never leaves his small box;
  - nobody walks into the other keeper's box without the ball;
  - defenders keep out of the other big box;
  - midfielders keep out of both small boxes;
  - forwards never drop back past their own midfield line.
- **No crowding:** at most 3 of your own players on the 8 points round the ball.
- **Modes:** golden goal (first goal wins; penalties after 40 or 60 turns), or a match (two halves of 20 or 30 turns; penalties if level).
- **Penalty shoot-out:** both choose at the same time.
  - The shooter picks a taker: a defender shoots straight, a midfielder left, a forward right. Each kind may only take so many kicks in five (4 defenders, 3 midfielders, 3 forwards).
  - The keeper dives left, straight or right. It is a goal unless he guessed the way.

## 2. How the rules are built

- **A point is one number:** `p = y × 21 + x`. Goal mouths get special numbers (700+ at the bottom, 710+ at the top), so "is this a goal?" is just `t >= 700`.
- **A move is one number:**
  - `1` = end the turn;
  - otherwise `(player + 1) × 10⁶ + to × 1000 + (ball target + 1, or 0 if no kick)`.
  - A walk and a kick are the same kind of move; a kick just has a ball target.
- **Players are two arrays,** `px[22]` and `py[22]`. A fresh "who stands where" grid (`fbOcc`) is built when needed, rather than kept in sync by hand.
- **Three small functions do the rules:**
  - `fbZoneOK(i, x, y, kick)`: may this player stand here? The zone table above, as code.
  - `fbSteps(S, i, occ)`: every point a player can step to, with blocked horse legs and elephant eyes.
  - `fbBallTargets(S, b, kicker, occ)`: every point the ball can be kicked to, including goals and headers.
- **`fbLegal` puts them together.** For each player not yet moved this turn, and each step:
  - a walk is allowed if the crowding rule still holds afterwards;
  - a kick adds one move per ball target (crowding is checked where the ball lands).
  - It tests by changing the occupancy grid, checking, and putting it back. No copying.
- **The clock** (`fbClock`) counts turns: half time (everybody back to the starting points), full time, golden-goal limit, then penalties.

## 3. The computer player: beam search over a 4-move turn

A turn is up to 4 moves, so a full search explodes quickly (394 legal first moves at kick-off, up to about 560 in play). The computer uses a **beam search**:

- **Step 1:** try every legal move, score each resulting position, keep the best **B** (3 on Easy, 6 on Normal, 10 on Hard).
- **Steps 2 to 4:** expand only those B, keep the best B again.
- **A goal:** if any plan scores, take it at once (except on Easy). An own goal is never kept.
- **The score** (`fbEval`):
  - the ball further up the pitch;
  - a big penalty if the other side can reach the ball next turn;
  - your own goal mouth kept covered (clear lines from the goal points count against you).
- **Safety check** (Normal and Hard): for the best 25 or 60 plans, `fbCanScore` asks "could they score next turn from here?" within a small budget, and marks down plans that allow it.
- **Noise:** a little randomness on each score, so the computer does not play the same game every time.
- **Checks:**
  - `t_rules.js`: 19 rule checks, all passing. They cover keeper box, goal mouth, every zone, horse and elephant blocks, wing lanes, shots, a keeper blocking, headers, crowding, the 4-move turn, golden goal, and taker limits.
  - `t1.js`: 200 random-move games, no rule errors. Random play almost never scores (6 goals in 200 games), so most go to penalties. That shows the shoot-out and the clock work.
  - `t2.js`: Normal against a random player: 6 wins out of 6.

## 4. Online: a shoot-out where nobody can peek

- Ordinary moves are checked by the server with the same rules.
- **The problem:** in a shoot-out both players choose at the same time. If the server forwarded the first choice as it is, the second phone could read it (it is just a number in a message) and dive the right way every time.
- **The fix: a sealed choice.** The server has one new optional hook, `seal(state, move, side)`. It runs after the legality check, before the move is stored and sent:
  - the page sends `10 + side × 3 + choice`;
  - the server stores and forwards `30 + side × 3 + ((choice + key) % 3)`;
  - `key` comes from the room's secret seed, which never leaves the server.
- The other phone sees only "they have chosen". Once both have chosen, the server reveals both picks.
- **Why it is safe:** for any choice, the sealed number is equally likely to be 0, 1 or 2, so it tells you nothing (a test checks the spread).
- **Reloads still work:** the server sends the list of finished kicks, so a reload mid-shoot-out shows the same result.
- `test_browser_football.js`: two phones play a whole golden-goal game to penalties. It covers real taps, a reload mid-game and mid-shoot-out, sealed choices, chat, rematch with swapped colours, host-only options, and leaving.

## 5. Common mistakes

- **Checking crowding before the move instead of after.** The rule is about where everybody stands once the move is made.
- **Letting the same player move twice in one turn.** A bit mask (`S.moved`) remembers who has moved.
- **Sending a simultaneous choice in the clear.** Any "both choose at once" game online needs a referee that hides the first choice.

## 6. Exercises

1. Show the 3 points round the ball that would break the crowding rule, in red, while a player is selected.
2. Give the computer a "formation" score (defenders behind the ball) and measure with `t2.js` whether it wins more.
3. Add an offside rule as an option, and decide what "in line with the second-last defender" means on a grid.

## 7. Honest limits

- The rules follow the rules sheet supplied for this chapter. Football chess has few published sources, so some details may differ from other versions.
- The computer is a casual opponent: it plans one turn ahead and checks one reply.
- Not tested on a real phone. Check that tapping a point on the 21 × 33 pitch is easy: there is no zoom.
