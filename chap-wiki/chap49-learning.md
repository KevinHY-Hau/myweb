[[_TOC_]]

# Chapter 49: Shatranj, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** Shatranj is medieval Arab chess. Same board, but a one-step diagonal Ferz, an Alfil that leaps exactly two squares diagonally, no castling, no pawn double step, pawns promote only to a Ferz, and you can win by checkmate, by stalemating the other side, or by taking every enemy piece (the bare king rule). The computer uses **alpha-beta search** with a capture-only extension.
> **Files:** `projects/ch49/shatranj.js` (board, moves, rules, search, no drawing), `game.js` (drawing, tap and drag, game flow), `tools/rulecheck.js` (rule checks, move counts, computer-only games), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon49.py`.

---

## 1. The five ideas

- **Idea 1, the board is 64 small numbers.** `Int8Array(64)`, `+1..+6` for White and `-1..-6` for Black (pawn, knight, alfil, rook, ferz, king). The sign is the colour, so "is this my piece" is `b[sq] * side > 0` and the same code serves both sides.
- **Idea 2, moves come from lookup tables.** Knight, king, ferz and alfil targets for every square are worked out once at start-up (`T_KN`, `T_KG`, `T_FZ`, `T_AL`), so the Alfil leap is just a list of squares and jumping over pieces needs no special case. Only the rook slides, along four precomputed rays. A move is one integer (from, to, captured piece, promotion flag).
- **Idea 3, legal means "does not leave my king attacked".** Generate all moves, play each on the board, ask `attacked(king square)`, undo. One function, `attacked`, answers check, pins, stalemate and mate.
- **Idea 4, the end rules are a small state machine.** Checkmate; stalemate (the stalemated side loses, or a draw if the setting says so); and the **bare king** rule: when a capture leaves the enemy with only a king, the state remembers `baredBy`. The bared side gets exactly one reply, and if it takes your last piece it is a draw, otherwise you win. Repetition and 120 quiet plies are draws.
- **Idea 5, alpha-beta with a few tricks.** Negamax with alpha-beta, captures tried first (most valuable victim, least valuable attacker), a check extension, and a quiet-position search that only looks at captures so it does not misjudge a half-finished exchange. Easy plays one ply plus random noise, Normal searches 3 plies, Hard deepens until 1.5 seconds are up. The score is material (Ferz 200, Alfil 150, Knight 350, Rook 650), pawn advance, centre squares and king walks in the end game.

## 2. The screen

- Tap a piece and then a square, or drag it. Dots show legal moves (a red ring marks a capture). Tapping a piece also tells you in one line what that piece does, which helps because the Ferz and Alfil are new.
- Undo, Hint (the Hard computer's choice), Flip, a move list, play as White, Black or random, and pass and play for two people. Stalemate rule, board colours and letter pieces are settings.

## 3. Things to check

- Tested by a bot: the start position has 16 moves and the move counts 256, 4176 and 68122 for 2, 3 and 4 plies; each piece's moves, the Alfil jumping over pieces, no castling, no double step, promotion to a Ferz, pins, checks by every piece type, checkmate, stalemate (loss and draw), the bare king win, the counter-bare draw, the protected-piece case, 120-ply draw, computer-only games at every level, Normal beats Easy and Hard is at least as good as Normal, and the whole screen at phone width.
- Sources disagree on stalemate and on some bare king details, so both are settings or are explained on screen. These are the common modern reconstruction (as in xboard and Pychess).
- The computer is decent but not strong; it has no opening knowledge and no memory of earlier positions, so it can walk into a repetition draw.

- **Piece centring (fix):** pieces are drawn as text symbols inside a disc, and phones, Windows and Android use different fonts whose symbols have different side space, so on one phone the pieces sat off-centre in their discs. The page now measures each symbol's visible shape and centres that (`inkCenter` in `game.js`, same fix as Chapter 43). Checked on desktop Chromium only (pieces centred in their discs); I could not reproduce the phone font, so check it on your phone.
