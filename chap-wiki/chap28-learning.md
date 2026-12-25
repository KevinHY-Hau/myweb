[[_TOC_]]

# Chapter 28: Word Guess, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** the classic "guess the hidden word, get green / yellow / grey clues" puzzle. The word list is column A of my own Excel word-search workbook (typos removed). Code is my own.
> **Files:** `projects/ch28/game.js`, `words.js` (the word list), `body.html`, `game.css`, `meta.json`, `tools/icon28.py`, `pwa/`.

---

## 1. The whole thing in four ideas

- **Idea 1, one scoring function.** `score(guess, answer)` returns `g` / `y` / `n` for each letter. Everything else (tiles, keyboard colours, share text) reads its result.
- **Idea 2, two passes handle repeated letters.** Pass 1 marks exact matches green and "uses them up". Pass 2 marks a letter yellow only if an unused copy is left in the answer.
- **Idea 3, the board is rebuilt from the guess list.** The game state is just `{ans, guesses[], cur}`. Redraw = loop over guesses. That makes saving, resuming and the daily lock easy.
- **Idea 4, daily word = date seed.** `KIT.rng.dailySeed('wordguess' + len)` gives everyone the same number today, which picks the same word.

## 2. Part A: the word list (`words.js`)

- **6, 7 and 8 letters** come from the sheet `words` in the workbook (180, 228 and 227 words). Typos such as *awsome*, *excelent*, *supurb* were removed first.
- **5 letters:** the sheet has none, so I added `WORDS5` (about 1,400 common answers, no plurals, names or slang) and `VALID5` (about 6,800 words that are accepted as guesses). Both come from a frequency list checked against an English word list.
- **No triple letters in answers:** `BYLEN` drops any answer where one letter appears 3 or more times (banana, breeze). That leaves 1,408 / 176 / 223 / 210 answers for 5 / 6 / 7 / 8 letters. Guesses are not restricted.
- **Tries = letters + 1:** 5 letters gets 6 rows, 8 letters gets 9. In the code it is `tries: len + 1`.
- **Change it:** add or remove words in the one long string. Keep them lowercase letters only.
- **Careful:** the answer is picked from the list, but a guess can be any letters unless *Only accept words from the list* is on. For 6 to 8 letters the list is small, so strict mode rejects many real words; for 5 letters it is a big list.

## 3. Part B: scoring (`score`)

```js
for i: if guess[i] === ans[i] → 'g'   else  left[ans[i]]++
for i: if not 'g' and left[guess[i]] > 0 → 'y', left[...]--
```
- **Test it:** `score('aabbcc','abcabc')` gives `gyyyyg`.
- **Careful:** doing it in one pass gives wrong yellows for double letters.

## 4. Part C: board and keyboard

- Tiles are plain `div`s in a CSS grid (`repeat(var(--n), minmax(0,1fr))`), so 6, 7 and 8 letters all fit a phone. `minmax(0,..)` is what stops the 8-letter row overflowing.
- The flip is a CSS animation with a delay per tile.
- Each key remembers its best colour (`g` beats `y` beats `n`).

## 5. Part D: saving and stats

- `st.game` holds the unfinished game, so a refresh resumes it. `st.stats[len]` keeps played, won, streak and a guess histogram per length.
- **Daily** results are stored by `len:date`, so you cannot replay today's word.
- **Hint:** reveals one not-yet-green position once per word.

## 6. Try it yourself

- Make the colour-blind palette your default (`cb: true`).
- Add 9 letter words: add a button in `mkBtns` and the `BYLEN(9)` list already works (the sheet has 200).
