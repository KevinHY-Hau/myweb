[[_TOC_]]

# Chapter 53: Food Court Empire, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a property-trading board game in the Monopoly family, on an **original** board of food businesses ("Tidehaven High Street"; Monopoly is a trademark). Roll, move, buy shops, charge rent, add shops and a flagship once you own a whole trade, and bankrupt the computers. 8 trades (Bakery, Sweet & Cool, Coffee & Tea, Fast Food, Takeaway Kitchen, Seafood, Curry & Noodles, Fine Dining) with 3 shops each; 4 takeaways replace the stations and 2 suppliers replace the utilities. The **board is plain data**, the rent is a table, and **debt** is its own phase so bankruptcy is a clean state, not a special case.
> **Files:** `projects/ch53/tycoon.js` (board, cards, rules, computer players, no drawing), `icons.js` (30 hand-drawn food icons and 5 shaded chess-piece tokens), `game.js` (drawing, taps, dice and token animation, the computers' step-by-step turns), `tools/rulecheck.js` (64 checks plus computer-only games), `body.html` (written rules), `game.css`, `meta.json`, `tools/icon53.py`.

---

## 1. The five ideas

- **Idea 1, the board is an array of 40 objects.** Each square says what it is (`prop`, `transit`, `util`, `tax`, `card`, ...), its name, price and colour group. The drawing, the tap info and the rules all read the same array. Add a square or change a price in one place and everything follows.
- **Idea 2, the state is a few arrays.** `owner[40]`, `houses[40]` (5 means a hotel) and `mort[40]`, plus the players (cash, position, jail) and a **phase**: `roll`, `buy`, `end`, `debt` or `over`. Each rule function (`tcRoll`, `tcBuy`, `tcEndTurn`, ...) first checks the phase, so a button pressed at the wrong time does nothing.
- **Idea 3, rent is a table.** Street rent is `base × TC_MULT[houses]` (`[1,5,14,40,75,115]`), doubled for a whole group with no houses. Ferries pay 25 doubled for each extra ferry you own; utilities pay 4 or 10 times the dice. `tcRent` is one small function, so the rule check can test every case.
- **Idea 4, debt is a phase.** When you cannot pay, the game moves to `debt` and waits. You sell houses and mortgage streets (the same buttons as normal) until your cash covers it, then `tcSettleDebt` pays. If you cannot, `tcDeclareBankrupt` hands everything to the creditor (or back to the bank). The game never has a half-paid state.
- **Idea 5, a computer player is a few rules.** *Buy:* yes if it keeps a cash buffer (bigger buffer on Easy), with a bonus when the street completes a group or blocks yours. *Build:* spend the spare cash on the group with the highest rent for the money. *Jail:* use a card, or pay early when many streets are still unsold, otherwise roll. *Debt:* sell houses first, then mortgage the cheapest streets.

## 2. The screen

- **Your turn:** Roll (space or Enter works too); the buttons now sit in the middle of the board, and the log below is a fixed box that scrolls. In the Lockup you can also pay $50 or use a card. Land on an unowned street and choose Buy or Pass. Then build or manage if you like, and End turn.
- **Manage shops:** a list of your places with Add shop, Sell, Mortgage and Pay off buttons. Building is even: you cannot put a second house on one street until the others in the group have one. In debt it shows how much you still need.
- **Tap any square** on the board to read its price and rents. Coloured bars show owners, little storefronts are shops, the big red-roofed building is a flagship, a gold outline is a complete trade, and a red CLOSED sign means mortgaged. Tokens are chess pieces (pawn, rook, bishop, queen) that hop square by square.
- Players 2 to 5 (blue, red, green, gold, purple; the fifth token is a chess king). Each seat can be switched between a person (pass the device around, a hot-seat game) and a computer; the code just asks `isHum(seat)` instead of assuming seat 0 is you. Computers Easy, Normal or Hard, short game (25 rounds, richest wins) or full (150 rounds), speed, hint, sound.

## 3. Things to check

- Tested by a bot: board shape (40 squares, 24 shops in 8 trades, 4 takeaways, 2 suppliers), rent for every case, passing Payday, taxes, the three-doubles rule, jail (pay, card, doubles, the third failed roll), cards, even building and selling, mortgage and pay-off cost, debt and bankruptcy to the bank and to a player, the round limit, 18 computer-only games that all finish (about 84 rounds on average). Normal beats Easy about 27 of 40. Hard against Normal is about even (21 of 40). The whole screen was driven in a browser at phone width: roll, buy, build, mortgage, a full game to the end, no errors.
- There are **no auctions and no trades**, to keep it simple. That makes the game a bit harsher on a player who cannot afford a street.
- Dice decide a lot, so even the best computer only wins a little more often than a casual one. That is honest: Hard is about as good as Normal.
