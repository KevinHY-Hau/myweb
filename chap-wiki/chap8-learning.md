[[_TOC_]]

# Chapter 8: Orbit Beat (a rhythm game where the music is written by code, and any song you upload gets analysed for beats)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter8.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 49 KB, no libraries.
> **Prerequisite:** [Chapter 3](chap3-learning) (game loop and `dt`) and [Chapter 2](chap2-learning) (settings panel, sound). **Note:** the code in the delivered file is minified, so the snippets below use readable names. The logic is the same.

---

## 1. The big picture

### 1.1 What we built

A rhythm game. A shape with 4 to 8 sides sits in the middle of the screen. Around it, "dancing bars" move with the music (like the chart on a music player). Beats fly toward the shape, and you tap the matching **side** (keys `1`–`8`, or click/tap that side) at the right moment.

Two sources of music:

1. **Built-in songs** that are *composed and played by code* (drums, bass, lead). No audio files.
2. **Your own file** (mp3, m4a, wav, even WMA). The game listens to the whole song, detects the beats, and builds a level from it.

| Item | Detail |
|---|---|
| Page | `chapter8.html`, one file |
| Audio | Web Audio API: one `AudioContext`, gain nodes, an `AnalyserNode` |
| Built-in songs | 3 (`funk`, `rush`, `chill`), rendered to a sample buffer at start |
| Beat detection | FFT in plain JavaScript, spectral flux, adaptive threshold |
| Judging | Perfect 70 ms, Good 125 ms, OK 180 ms around the beat time |
| Drawing | One `<canvas>`, redrawn every frame |
| Difficulty | easy / normal / hard filter the notes by "level" and spacing |
| Score | Points x combo multiplier, energy bar, S/A/B/C/D/F rank |
| Save | Settings (`ch8.set.v3`) and best score per song+difficulty (`ch8.best.v1`) |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Compose songs in code** | No copyright, no big files, and we know exactly where every beat is | Music is simple. It takes code to write each instrument |
| **Render the song offline into one buffer** | Playback is then perfect and sample-accurate. No scheduling glitches | A short "Making the track…" wait |
| **Analyse uploaded audio ourselves** | No server, no library | A simple detector finds fewer "musical" beats than a human would |
| **Time from the audio clock, not `Date.now()`** | The audio hardware has its own clock; the game must follow *that* | Slightly more complex than counting frames (see 4.1) |
| **Notes belong to a side, side count grows 4→8** | Gets harder as the song builds | Notes near a change must be handled (see 5.3) |
| **Use the analyser for the dancing bars** | Free real-time spectrum from the browser | Only works while audio is playing |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  M[Menu] --> B{Source}
  B -- built-in --> R[renderSong: synthesise samples + list of beat events]
  B -- file --> D[decodeAudioData] --> W{WMA?}
  W -- yes --> FF[ffmpeg.wasm in worker -> WAV] --> D2[decode]
  W -- no --> AN
  D2 --> AN[analyseBuffer: FFT -> flux -> peaks -> events]
  R --> E[events: time, band, level]
  AN --> E
  E --> N[buildNotes: by difficulty, side count]
  N --> G[startGame: schedule audio at t0]
  G --> L[loop: update + draw]
  T[Key / tap side] --> J[tapSide: find nearest note, judge]
  L --> O[endGame: rank, save best]
:::

**The one idea to take away:** both music sources produce the same thing, a list of **events** `{t: seconds, b: band 0..7, lvl: 1..3}`. Everything after that (notes, judging, drawing) does not care where the events came from. That is a clean *interface* between two very different pieces of code.

---

## 3. Making music with code

### 3.1 Digital audio in one minute

Sound on a computer is a long list of numbers (**samples**): 44,100 per second here (`SR = 44100`). Each number is the speaker position, from -1 to +1. If you can write numbers, you can write sound.

`renderSong(name)` creates a `Float32Array` big enough for the whole song, and **adds** instruments into it:

```js
const add = (startSec, samples, volume) => {
  const start = Math.floor(startSec * SR);
  for (let i = 0; i < samples.length && start + i < total; i++) buf[start + i] += samples[i] * volume;
};
```

Adding is how you "mix": two sounds at once = add their numbers.

### 3.2 The song description

Songs are **data**, not code:

```js
funk: { name: "Gold Funk", bpm: 122, swing: 0.1, root: 40,
  prog: [{o:0,q:"m7"}, {o:5,q:"dom"}, {o:0,q:"m7"}, {o:7,q:"dom"}],   // chord progression
  kick:  "x..x..x...x..x..",    // 16 steps = one bar of 16th notes
  snare: "....x.......x...",
  hat:   "x.x.x.x.x.x.x.o.",    // x = closed, o = open hat
  bass: [[0,0,2],[3,0,1], ...], // [step, semitone offset, length]
  sections: [[4,"kick hat bass"], [8,"kick snare hat bass lead"], ...] }
```

Read the `kick` string as a row of 16 boxes. An `x` means "hit here". This is a **step sequencer**, the same idea as a drum machine.

`sections` says: "play 4 bars with only kick, hat, bass; then 8 bars adding snare and lead...". So the song *builds*, like real music. A senior habit: **describe content as data, and keep one small engine that plays any data.** Adding a 4th song is one more object.

Useful numbers:

- Time of one 16th note: `r = 60 / bpm / 4` seconds.
- `swing`: every odd 16th note is pushed later by `swing * r`, giving a bouncy groove.
- Note frequency: `mtof(n) = 440 * 2^((n - 69) / 12)`. MIDI note 69 is A = 440 Hz; each semitone multiplies by the 12th root of 2.

### 3.3 The instruments

All instruments are tiny formulas.

**Kick drum** = a sine wave whose pitch falls fast, and whose volume fades:

```js
const f = 42 + 125 * Math.exp(-t / 0.03);       // pitch: 167 Hz sliding down to 42 Hz
phase += TAU * f / SR;
out[i] = Math.sin(phase) * Math.exp(-t * 9);     // volume decay
```

Always `phase +=`, not `sin(f*t)`. If the frequency changes, `sin(f*t)` clicks; accumulating the phase stays smooth.

**Snare / hi-hat** = noise (random numbers) shaped by an envelope. The hat is noise run through a **high-pass** (here: difference of differences) so only the fizzy top end remains, with a short or long decay for closed/open.

**Pitched notes** (`m(...)` in the code) = an oscillator (`saw`, `square`, `triangle`) through a **low-pass filter** whose cut-off sweeps down quickly (the classic "pluck"), multiplied by an attack/decay envelope:

```js
const cutoff = endHz + (startHz - endHz) * Math.exp(-t * 9);
const k = 1 - Math.exp(-TAU * cutoff / SR);       // one-pole filter coefficient
lp1 += k * (wave - lp1); lp2 += k * (lp1 - lp2);  // two poles = steeper
```

Chords are several saw waves detuned by a few cents (`x`) for width.

**Randomness must be repeatable.** `seeded(12345)` is a tiny random number generator (linear congruential generator: `x = x*1664525 + 1013904223`). Because the seed is fixed, "random" lead notes are the same every time. Without a seed, the song would change each load, and so would the level.

### 3.4 Recording the beats while composing

Every time the code places a kick, a snare, a bass note or a lead note, it ALSO pushes an event:

```js
events.push({ t: time, b: band, lvl: level });
```

- `t` = when (seconds).
- `b` = which band 0..7, a stand-in for "which side" later. Kick is band 0, bass 1/2, snare 3, stab 4, lead 5-7, hats 7.
- `lvl` = importance (1 strong, 3 weak).

So the game's notes are the **real instrument hits**. They always match what you hear, to the sample.

Finally, mix down: `tanh` soft-clip each sample (squashes loud peaks smoothly instead of harsh clipping), find the peak, normalise to 0.9, copy into a stereo `AudioBuffer`.

`renderSong` takes an `onProgress` callback and `await`s a `setTimeout(0)` after each section, so the page can update the progress bar. **Long loops should yield to the browser** or the page freezes.

---

## 4. Audio plumbing and timing

### 4.1 The audio graph

```
BufferSource -> musicGain -> analyser -> master -> speakers
sfx oscillators -> sfxGain ----------------^
```

`getCtx()` creates the `AudioContext` lazily (browsers only allow audio after a user gesture) and builds this graph once. Music and effects have separate gain nodes so each can be switched off; `master` is the volume slider.

### 4.2 The clock

This is the most important idea of any rhythm game.

```js
function gameNow() { return A.ctx.currentTime - G.t0 - S.offset / 1000; }
```

- `audioContext.currentTime` is the hardware audio clock (seconds).
- `t0` is when the song started (we **schedule** `source.start(t0)` a little in the future, `t0 = now + approachTime + 0.35`).
- `offset` is a user setting (±250 ms) for speaker or Bluetooth delay.

Why not `performance.now()`? Because the game loop jitters (a frame may be late) but the audio plays perfectly steadily. Anchor everything to the audio clock and the notes cannot drift out of sync. The negative start (`now = -2`) gives you a lead-in before the first beat.

**Mistake to avoid:** moving notes by `x += speed * dt`. Over a 3-minute song these tiny errors add up and the notes slowly drift away from the music. Compute position **from the clock** every frame instead: `position = (note.t - now) / approachTime`.

### 4.3 Pause

`audioContext.suspend()` freezes the audio clock, so `gameNow()` freezes too. Resume continues exactly. No separate "paused time" bookkeeping needed. That is the benefit of one clock.

---

## 5. Notes and judging

### 5.1 From events to notes: `buildNotes`

```js
const levelMax = {easy:1, normal:2, hard:3}[diff];
const minGap   = {easy:.42, normal:.26, hard:.15}[diff];
for (const ev of events) {
  if (ev.lvl > levelMax) continue;          // too weak for this difficulty
  if (ev.t < 0.6 || ev.t > duration - 0.4) continue;  // not at the very start/end
  if (ev.t - last < minGap) continue;       // too close to the previous one
  keep.push(ev); last = ev.t;
}
```

Difficulty = **filtering** the same events. Easy keeps only the strongest beats, with big gaps. Hard keeps almost all. One level file, three difficulties.

### 5.2 Sides

```js
const sidesAt = (t, dur) => S.sides === "grow" ? Math.min(8, 4 + Math.floor(5 * clamp(t / dur, 0, .9999))) : +S.sides;
```

In "grow" mode the number of sides goes from 4 at the start to 8 at the end of the song. `floor(5 * progress)` gives 0..4, plus 4 = 4..8.

Each note remembers how many sides existed when it arrives (`n`) and which side it is on:

```js
s: Math.min(n - 1, Math.floor(ev.b * n / 8))     // band 0..7 -> side 0..n-1
```

So low sounds (kick) fall on low-numbered sides and high sounds on high ones. The game **feels** like it matches the music.

### 5.3 Shape changes

When the shape changes from 5 to 6 sides, sides move and notes in flight would be confusing. So `buildNotes` computes the 4 change times (`dur * u / 5`) and **skips notes that arrive just before a change**. A tiny calm gap during the transform. Designing around the awkward moment is better than programming complicated special cases.

### 5.4 Judging a tap: `tapSide(side)`

```js
for (let a = G.nextIdx; a < G.notes.length; a++) {
  const n = G.notes[a];
  if (n.t - now > WIN.ok) break;               // notes are sorted by time, so stop early
  if (n.st !== 0 || n.s !== side || n.n !== nSides) continue;   // already judged / other side
  const d = Math.abs(n.t - now);
  if (d < bestD) { bestD = d; best = n; }
}
if (!best || bestD > WIN.ok) -> "stray": combo = 0, energy -1.5
```

Idea: look at notes near "now" on the pressed side and take the **nearest in time**. Because the list is sorted, we scan from `nextIdx` (the first unresolved note) and stop as soon as notes are too far in the future.

Then the grade:

| Distance from beat | Result | Points | Energy | Combo |
|---|---|---|---|---|
| <= 70 ms | Perfect | 300 | +1.8 | +1 |
| <= 125 ms | Good | 150 | +0.8 | +1 |
| <= 180 ms | OK (shows EARLY/LATE) | 50 | -2 | reset |
| otherwise | stray tap | 0 | -1.5 | reset |

`points = base * (1 + min(combo, 100) / 25)`: a 100 combo gives 5x. Capped, so the score cannot run away.

A note not hit by `now - t > 180 ms` becomes a **miss** (`missNote`): combo to zero, energy loss by difficulty (6/9/12), shake. If energy hits 0, game over, unless "No-fail" practice is on.

`nextIdx` advances past old, judged notes (`> 0.3 s` past), so the loop never rescans the whole song.

### 5.5 Rank

```js
accuracy = (perfect + good*0.7 + ok*0.3) / totalNotes
rank = failed ? "F" : acc >= .95 ? "S" : acc >= .88 ? "A" : acc >= .75 ? "B" : acc >= .6 ? "C" : "D"
```

The best score key is `songId + "|" + difficulty`, so Easy and Hard have separate records. A failed run never saves a best.

---

## 6. Beat detection for your own songs

This is the hard part. Goal: given any audio, return the same `{t, b, lvl}` events.

### 6.1 Decode

`audioContext.decodeAudioData(arrayBuffer)` turns mp3/m4a/wav into samples. Browsers can't decode WMA, so for `.wma` we download **ffmpeg.wasm** (a video/audio converter compiled to WebAssembly, ~32 MB, first time only) and run it inside a Web Worker to convert to WAV, then decode. Songs over 12 minutes are rejected (memory and time).

### 6.2 Short-time FFT

Plan: cut the song into short windows (1024 samples, stepping by 512). For each window, work out **how loud each frequency is**. That needs the Fourier transform. We wrote our own FFT (`makeFFT(1024)`):

- Pre-compute a bit-reversal table and sine/cosine tables once.
- Return a function that does the in-place radix-2 transform on two arrays (real and imaginary).

Before the FFT each window is multiplied by a **Hann window** `0.5 - 0.5*cos(TAU*i/(N-1))`. It fades the window edges to zero, so the cut doesn't create fake frequencies ("spectral leakage").

### 6.3 Eight bands

Frequencies are grouped into 8 bands (30-110 Hz, 110-260, 260-520, ..., 8-16 kHz). For each band, add up the energy (`re² + im²`) of its FFT bins, average, and compress with `log(1 + x)` because ears hear loudness in a logarithmic way.

Result: a table `energy[frame][band]`.

### 6.4 Spectral flux = "what changed"

A beat is a **sudden increase** in energy. So for each frame and band:

```js
flux[f][b] = Math.max(0, energy[f][b] - energy[f-1][b]) * weight[b]
total[f]   = sum over bands of flux
```

`max(0, ...)` keeps only increases (a note starting, not ending). `weight` boosts high bands a little (they have less energy so would be ignored).

### 6.5 Peak picking with an adaptive threshold

A "peak" = a frame where `total` is:

1. above the **local average** by a margin: `total[f] >= avg * 1.5 + 0.35`, where the average is over ±0.4 seconds (computed fast with a **running sum** array `q` instead of re-adding),
2. the **maximum** in a ±3 frame neighbourhood (so one beat gives one peak, not 5),
3. at least 70 ms after the last peak.

Using a *local* average is the key. A fixed threshold would pick nothing in a quiet intro and everything in a loud chorus. A moving average adapts to the song.

Which band? The band with the highest flux around that frame becomes `b`. Time = frame start + a bit of window centre: `(f*512 + 1024*0.35) / sampleRate`.

### 6.6 Levels from strength

All peaks are sorted by strength. Top 30% get `lvl 1` (strong), the next 30% `lvl 2`, the rest `lvl 3`. Strong beats stay on Easy, weaker ones only appear on harder levels. If fewer than 8 beats are found, we say "could not find enough beats".

The loop yields every 600 frames (`await setTimeout`) with a progress callback so the UI stays alive during a 4-minute song.

---

## 7. Drawing and the dancing bars

### 7.1 Live spectrum

Every frame `update(dt)` asks the analyser for 1024 frequency values:

```js
A.analyser.getByteFrequencyData(arr);
```

The bars (`sides * 10`) cover frequencies from 40 Hz upward, **logarithmically** spaced (`40 * 350^(i/N)`), because music is logarithmic in pitch. Each bar takes the max of its bins, then `pow(value, 1.5)` makes quiet bars smaller, with a slight boost for high bars (they are naturally quieter).

Smoothing: bars rise fast (`t * 40`) and fall slowly (`t * 7`), like a real level meter. `bars[i] += (target - bars[i]) * rate`. This is the **exponential smoothing** from Chapter 7.

When the song is not playing (menu), a gentle sine animation keeps bars alive.

The "energy" of each side is the average of its 10 bars. `kickE` follows the low bars and makes the shape pulse on the kick.

### 7.2 The canvas

`draw()` paints, in order: background, grid rings, dancing bars on each side, the polygon and its fill, incoming notes, particles, judgement text, HUD. Geometry helper:

```js
const P = (origin, dirA, a, dirB, b) => [origin[0] + dirA[0]*a + dirB[0]*b, origin[1] + dirA[1]*a + dirB[1]*b];
```

A shape with `n` sides has corner angles `-PI/2 + k*TAU/n + rot`. Everything (note position, taps, particles) uses polar maths around the centre.

### 7.3 Which side did I click?

`sideAt(clientX, clientY)` converts the pointer into the canvas coordinate system (canvas is square, `W x W`), computes the angle from the centre with `atan2`, subtracts the rotation, and divides by `TAU/n` to get the side index. Taps in the dead centre count as no side.

### 7.4 Quality settings

Like Chapter 7: `low/medium/high` limit device pixel ratio, glow shadows and particle counts. Phones use `low`.

---

## 8. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Moving notes with accumulated `dt` | Drifts out of sync | Position computed from audio clock (4.2) |
| Judging from frame time, not tap time | Input latency treated as error | Judge at the event time with offset setting |
| Fixed threshold for beats | Misses quiet songs, floods loud ones | Local moving average (6.5) |
| No Hann window | Fake frequencies, noisy flux | Window applied (6.2) |
| One long loop that never yields | Tab freezes while analysing | `await setTimeout` every N frames |
| Random song without seed | Level changes every load | `seeded()` (3.3) |
| Starting audio before a gesture | Silent on iOS | `getCtx()` called inside the Play click |
| Re-scanning all notes each tap | Slow on long songs | `nextIdx` pointer + early `break` |
| Hard-clipping a mix | Crackle | `tanh` soft clip + normalise |

---

## 9. Exercises

1. **Easy:** Change `WIN.perfect` from 0.07 to 0.05. How does it feel?
2. **Easy:** Add a 4th difficulty `"insane"` (gap 0.1, level 3).
3. **Medium:** Write a new song object: change the `kick` pattern and the chords, and listen.
4. **Medium:** Show a small timeline at the bottom of the menu with dots at each event time.
5. **Medium:** Add a "calibrate" button: play 8 clicks, ask the user to tap along, and set `offset` to the average error.
6. **Hard:** Use the detected tempo (autocorrelation of the flux) to snap beats to a grid.
7. **Hard:** Separate bass from lead notes in the detector using band `b` and make them different note shapes.

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **Sample / sample rate** | One number of sound / how many per second (44,100) |
| **BPM** | Beats per minute |
| **Step sequencer** | A row of steps that are on or off to make a rhythm |
| **Envelope** | How a sound's volume changes over time (attack, decay) |
| **Low-pass filter** | Lets low frequencies through, cuts highs |
| **FFT** | Fast Fourier Transform: finds how much of each frequency is in a signal |
| **Hann window** | A fade-in/fade-out shape applied before an FFT |
| **Spectral flux** | How much the spectrum increased since the last frame |
| **Onset** | The start of a note or beat |
| **AudioContext clock** | The hardware-timed clock that audio uses |
| **Combo** | Number of good hits in a row |

---

## 11. Ideas for later

- Hold notes and sliding notes.
- Share a "seed + song name" so friends play the same chart.
- A beat-map editor to fix wrong beats by hand and save the chart.
- Online leaderboard per built-in song (Chapter 1 pattern).
