# Monster Tournament

A command-line playtesting simulator for a monster card game. Run single matches, player-vs-AI bouts, or full 8-fighter single-elimination tournaments with balance export.

---

## Requirements

Python 3.8+, no external libraries.

---

## Generating the printable rulebook

```bash
# Generate rules.html (fighter cards, item cards, rules, quick-reference tables)
python generate_html.py

# Use a custom config or output path
python generate_html.py --config my_config.json --output my_rules.html
```

Open `rules.html` in any browser and print. The layout is designed for standard letter/A4 paper — cards are sized to cut out and sleeve like trading cards. Use Print → Background graphics OFF for ink-friendly output.

---

## Running the game

```bash
# ── Gauntlet modes (2-player King of the Hill) ──────────────────────────────

# Single AI vs AI gauntlet, verbose output
python tournament.py --mode gauntlet

# Batch simulate 500 gauntlets and export balance stats
python tournament.py --mode gauntlet --runs 500 --export results.csv

# Interactive: you vs AI
python tournament.py --mode gauntlet-pve

# ── Classic 8-fighter single-elimination bracket ────────────────────────────

# Single verbose tournament
python tournament.py --mode aivai

# Batch simulate 500 tournaments and export balance stats
python tournament.py --mode aivai --runs 500 --export results.csv

# Player vs Player (hidden input via getpass)
python tournament.py --mode pvp

# Player vs AI (pick your fighter)
python tournament.py --mode pve

# ── Config experiments ───────────────────────────────────────────────────────

# Run with a tweaked config
python tournament.py --config my_config.json --runs 500 --export experiment.csv
```

---

## Gauntlet format

The gauntlet is the default 2-player mode. Each player draws a **hand of 3 fighters and 2 items** from the shared pool (no duplicates between players), then sends them in one at a time — King of the Hill style.

- The **winner stays on the field** with however many HP they have left.
- The **losing player** immediately fields their next fighter (full 10 HP).
- When fielding a new fighter you may assign one item from your remaining hand.
- The game ends when one player has **no fighters left**. The other player wins.

Fighters keep all permanent stat changes between battles (Werewolf stacks, Transform, Hex). Temporary effects (poison, mesmerize, passive disables) clear between battles.

---

## Fighters

All fighters start with **10 HP**.

| Fighter   | ATK | DEF | SPD | Passive | Special |
|-----------|-----|-----|-----|---------|---------|
| Godzilla  | 5   | 4   | 1   | Ignores opponent DEF ≤ 3 | **Atomic Breath** — 3 unblockable damage |
| Ninja     | 2   | 2   | 5   | Auto-dodges the first attack of the match | **Shadow Strike + Vanish** — deals (own SPD − opp SPD) unblockable damage (max 3), then can't be attacked this round |
| Vampire   | 3   | 3   | 3   | Heals 1 HP whenever it deals damage | **Mesmerize** — 2 damage (blood drain) + opponent skips next turn. Werewolf is immune. |
| Robot     | 4   | 4   | 2   | Immune to all control/debuff effects | **Overclock** — takes a second action this round (attacks again) |
| Wizard    | 2   | 2   | 3   | Copies the last special used against her | **Counterspell** — cancels opponent's special + deals 1 damage |
| Pirate    | 3   | 2   | 3   | Rolls d6 at match start — on 4+ gains +1 to all stats | **Cannonball** — coin flip for 4 damage or nothing |
| Werewolf  | 3   | 3   | 3   | Gains +1 ATK and +1 DEF each time it takes damage (untransformed only). Immune to Mesmerize. | **Transform** — stats permanently become ATK 5 / DEF 3 / SPD 5 |
| Kraken    | 3   | 4   | 1   | Opponent's SPD treated as 1. Gains +1 ATK if opponent ATK ≥ 4 at match start. | **Drag Under** — removes opponent's special for the match and reduces their ATK by 2 |
| Mummy     | 2   | 4   | 1   | Deals 1 curse damage to opponent at end of every round | **Ancient Curse** — disables opponent's passive for 3 rounds |
| Witch     | 2   | 3   | 2   | Places 2 traps at match start — each deals 1 damage when the opponent attacks | **Hex** — sets opponent ATK to 1, reduces opponent DEF by 1, and Witch gains +2 ATK permanently |

### Dice rolls (d6)

| Monster / Mechanic | When to roll | Result |
|--------------------|--------------|--------|
| **Pirate** — Passive | Roll at match start | 4–6: +1 all stats \| 1–3: no bonus |
| **Pirate** — Cannonball | Roll when special is used | 4–6: 4 dmg \| 1–3: miss |
| **Ghost** — Incorporeal | Roll each time Ghost is attacked physically | 4–6: miss \| 1–3: hit lands |
| **Leprechaun** — Lucky | Roll each time Leprechaun takes any hit | 1–2: dodge \| 3–6: hit lands |

---

### Notable counter relationships

- **Kraken** neutralises **Ninja** — Kraken's SPD passive caps Ninja's Shadow Strike to 1 damage
- **Werewolf** resists **Vampire** — immune to Mesmerize
- **Witch** counters **Godzilla** — Hex guts Godzilla's ATK and DEF
- **Kraken** and **Mummy** punish high-ATK fighters via Drag Under and passive curse

---

## Combat rules

Each round both fighters **simultaneously** choose one of: **Attack**, **Defend**, **Special**, or **Item**.

**SPD (Speed)** controls two things: when both players choose Attack on the same round, the fighter with higher ATK wins the clash — but if ATK is tied, the faster fighter (higher SPD) wins instead. SPD also determines who acts first when both players use a Special or Item on the same round. Ninja's Shadow Strike turns the SPD gap itself into damage.

| Matchup | Outcome |
|---------|---------|
| Attack vs Defend | Attacker deals 0 damage (blocked) |
| Attack vs Attack | Higher ATK wins; deals ATK − opponent DEF (min 1). If ATK is tied, higher SPD wins. |
| Attack vs Special | Special resolves first, then attack connects unless the special prevented it |
| Defend vs Defend | Nothing happens |
| Defend vs Special | Special resolves normally |
| Special vs Special | Both resolve in SPD order. Counterspell can cancel the opponent's special. |
| Any vs Item | Item resolves in SPD order alongside the other action |

---

## Items

Each fighter draws one random item at match start (filtered to items they're allowed to use). Items are used once then consumed. Some fighters get **bonus effects** when using certain items.

| Item | Effect | Can't Use | Bonus For |
|------|--------|-----------|-----------|
| Iron Sword | 2 unblockable damage | Giants, Robot | Ninja (+3 dmg) |
| Magic Amulet | Absorbs the next hit taken | Robot | Magic users (also reflects 1 dmg back) |
| Health Potion | Heal 4 HP | Vampire, Mummy, Robot | Werewolf (heal 6) |
| Poison Dagger | Poison opponent: 1 dmg/round × 3 rounds | Giants, Robot | Ninja, Witch (2 dmg/round) |
| Cannon | 3 unblockable damage | Ninja, Wizard, Witch | Pirate (4 dmg) |
| Dark Crystal | Disable opponent passive 3 rounds | *(Robot resists)* | Undead (+1 damage) |
| Rage Tonic | +2 ATK permanently | Robot, Wizard, Witch, Vampire | Brutes — Godzilla, Werewolf, Kraken (+3 ATK) |
| Speed Boots | +2 SPD permanently | Giants, Robot | Ninja (+3 SPD) |

**Tags used for item rules:** `giant`, `brute`, `magic_user`, `undead`, `beast`, `agile`, `mechanical`, `human`

---

## Configuration

All fighter stats and item values live in **`config.json`** — no code changes needed to tweak balance.

### Changing fighter stats

```json
"fighters": [
  { "name": "Godzilla", "atk": 5, "def": 4, "spd": 1, "tags": ["giant", "brute"] }
]
```

Edit `atk`, `def`, `spd` directly. Tags control which items a fighter can and cannot use.

### Changing item values

```json
{
  "name": "Iron Sword",
  "category": "weapon",
  "cant_use": ["giant", "Robot"],
  "bonus_for": ["Ninja"],
  "base_damage": 2,
  "bonus_damage": 3
}
```

- **`cant_use`** — list of fighter names or tag names that cannot use this item
- **`bonus_for`** — list of fighter names or tag names that get the bonus effect
- Numeric fields (damage, heal, duration, etc.) are read directly at runtime

To run an experiment with a different config:

```bash
cp config.json config_experiment.json
# edit config_experiment.json
python tournament.py --config config_experiment.json --runs 500 --export experiment_results.csv
```

---

## Reading the results CSV

| Column | Description |
|--------|-------------|
| `fighter` | Fighter name |
| `tournament_wins` | Number of tournaments won |
| `tournament_win_pct` | % of tournaments won |
| `match_wins` / `match_losses` | Individual match record |
| `match_win_pct` | Head-to-head win rate across all matches |
| `avg_hp_remaining` | Average HP left when winning (higher = more dominant wins) |
| `avg_rounds_per_match` | Average match length (lower = faster/more decisive) |

A well-balanced roster has tournament win rates clustered between roughly 5–20% with no fighter dominating above 40%.

The gauntlet CSV adds extra columns:

| Column | Description |
|--------|-------------|
| `times_drafted` | How often this fighter appeared in a hand |
| `team_win_pct` | % of gauntlets won by teams that included this fighter |
| `last_stand_pct` | % of gauntlets where this fighter was the final survivor |

---

## Printable Rules — Monster Tournament: Gauntlet

*Cut out and keep at the table.*

---

### What you need

- Monster Cards and Item Cards (one per fighter/item)
- 10 HP tokens per fighter — coins, a d10, or tally marks
- **1–2 six-sided dice (d6)** — needed for Pirate, Ghost, and Leprechaun abilities
- Something to hide your choices each round (a cupped hand or a screen)

---

### Setup

1. Shuffle the Monster Cards. Deal **3 to each player** face-down. Don't reveal your hand yet.
2. Shuffle the Item Cards. Deal **2 to each player** face-down.
3. Each player looks at their own cards privately.

---

### Starting the gauntlet

1. Both players secretly choose which of their 3 monsters to send first.
2. Reveal simultaneously.
3. Each player may now assign **one Item Card** from their hand to their active monster, face-down. (Or pass — saving items for later is a valid strategy.)
4. Reveal items. Place 10 HP tokens on each active monster.

---

### Each round

Both players secretly choose one action, then reveal at the same time:

| Action | What it does |
|--------|--------------|
| **Attack** | Clash with your opponent |
| **Defend** | Block — an incoming Attack deals 0 damage this round |
| **Special** | Trigger your monster's special ability |
| **Item** | Use the item you assigned (one-time use, then it's gone) |

**Resolving the round:**

| Matchup | Result |
|---------|--------|
| Attack vs Defend | Attacker deals 0 damage |
| Attack vs Attack | Higher ATK wins and deals ATK − opponent DEF (min 1). Tie in ATK? Higher SPD wins instead. |
| Attack vs Special | Special resolves first; attack lands unless the special prevented it |
| Special vs Special | Both resolve — faster fighter (higher SPD) goes first |
| Defend vs Special | Special resolves normally |
| Item | Resolves in SPD order alongside the other action |

---

### Between battles

When a monster's HP hits 0, that battle ends.

- **The winner stays on the field** — keep their HP tokens exactly as they are.
- **The loser is eliminated.** Their player sends in the next monster from their hand:
  - Place 10 HP tokens on the new monster.
  - You may assign one Item Card from your remaining hand to the new monster.
- The winner's monster may also clear any *temporary* effects (poison, mesmerize, passive disables) — these don't carry between battles. *Permanent* changes (stat boosts from Transform, Hex, Rage Tonic, Werewolf stacks) stay.

---

### Winning

The gauntlet ends when one player has **no monsters left**. The opponent wins.

**Tiebreaker:** If both players' last monsters are knocked out in the same round, the player whose final monster had more HP before the killing blow wins. Still tied? Replay that battle with fresh monsters.

---

### Quick monster reference

| Monster | ATK | DEF | SPD | Special | Passive |
|---------|-----|-----|-----|---------|---------|
| Godzilla | 5 | 4 | 1 | Atomic Breath: 3 unblockable dmg | Ignores DEF ≤ 3 |
| Ninja | 2 | 2 | 5 | Shadow Strike + Vanish: SPD-gap unblockable dmg, then untargetable this round | Auto-dodges first attack |
| Vampire | 3 | 3 | 3 | Mesmerize: 2 dmg + opponent skips next turn | Heals 1 HP on dealing damage |
| Robot | 4 | 4 | 2 | Overclock: attacks twice this round | Immune to control/debuff effects |
| Wizard | 2 | 2 | 3 | Counterspell: cancel opponent's special + 1 dmg | Copies last special used against her |
| Pirate | 3 | 2 | 3 | Cannonball: flip a coin — heads = 4 dmg, tails = nothing | Rolls d6 at match start: 4+ gives +1 all stats |
| Werewolf | 3 | 3 | 3 | Transform: stats permanently become ATK 5 / DEF 3 / SPD 5 | Gains +1 ATK and +1 DEF each time it takes damage. Immune to Mesmerize. |
| Kraken | 3 | 4 | 1 | Drag Under: removes opponent's special + ATK –2 | Opponent's SPD treated as 1. +1 ATK if opponent ATK ≥ 4 at match start. |
| Mummy | 2 | 4 | 1 | Ancient Curse: disables opponent passive 3 rounds | Deals 1 curse damage to opponent at end of every round |
| Witch | 2 | 3 | 2 | Hex: sets opponent ATK to 1, reduces opponent DEF by 1, Witch gains +2 ATK permanently | Places 2 traps at match start — each deals 1 damage when the opponent attacks |

---

### Quick item reference

| Item | Effect | Can't use | Bonus for |
|------|--------|-----------|-----------|
| Iron Sword | 2 unblockable dmg | Giants, Robot | Ninja (3 dmg instead) |
| Magic Amulet | Absorbs next hit | Robot | Magic users (also reflects 1 dmg back) |
| Health Potion | Heal 4 HP | Vampire, Mummy, Robot | Werewolf (heals 6) |
| Poison Dagger | Poison: 1 dmg/round × 3 rounds | Giants, Robot | Ninja, Witch (2 dmg/round) |
| Cannon | 3 unblockable dmg | Ninja, Wizard, Witch | Pirate (4 dmg) |
| Dark Crystal | Disable opponent passive 3 rounds | — (Robot resists) | Undead (+1 bonus dmg) |
| Rage Tonic | +2 ATK permanently | Robot, Wizard, Witch, Vampire | Brutes: Godzilla, Werewolf, Kraken (+3 ATK) |
| Speed Boots | +2 SPD permanently | Giants, Robot | Ninja (+3 SPD) |

**Monster tags:** Giant = Godzilla, Kraken · Brute = Godzilla, Werewolf, Kraken · Magic User = Vampire, Wizard, Witch · Undead = Vampire, Mummy, Witch · Mechanical = Robot · Agile = Ninja · Beast = Werewolf, Kraken · Human = Pirate
