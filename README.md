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

The roster currently has **31 monsters**. `config.json` is the source of truth — these are the current stats.

| Monster | ATK | DEF | SPD | Passive | Special |
|---------|-----|-----|-----|---------|---------|
| Ninja | 2 | 2 | 5 | Auto-dodges the first attack of the match | Shadow Strike + Vanish: SPD-gap unblockable dmg, then untargetable this round |
| Vampire | 3 | 3 | 3 | Heals 1 HP whenever it deals damage | Mesmerize: 2 dmg + opponent skips next turn. Werewolf is immune. |
| Robot | 4 | 4 | 2 | Immune to all control/debuff effects | Overclock: takes a second action this round |
| Wizard | 2 | 2 | 3 | Copies the last special used against her | Counterspell: cancels opponent special + 2 dmg |
| Pirate | 3 | 2 | 3 | Roll d6 at match start — 4-6: gains +1 to all stats; 1-3: no bonus | Cannonball: roll d6 — 4-6: 4 dmg; 1-3: miss |
| Werewolf | 3 | 3 | 3 | Gains +1 ATK and +1 DEF each time it takes damage (untransformed only). Immune to Mesmerize. | Transform: stats permanently become ATK 5 / DEF 3 / SPD 5. Heals 3 HP. |
| Kraken | 3 | 4 | 1 | Opponent SPD treated as 1. +1 ATK if opponent ATK ≥ 4 at match start. | Drag Under: removes opponent special + ATK -2 |
| Mummy | 2 | 4 | 1 | Deals 1 curse dmg to opponent at end of every round | Ancient Curse: disables opponent passive 3 rounds |
| Witch | 2 | 3 | 2 | Places 2 traps at match start — each deals 1 dmg when opponent attacks | Hex: 2 dmg + opp ATK→1, opp DEF -1, Witch ATK +2 permanently |
| Slime | 2 | 4 | 2 | Regenerates 1 HP at end of each round | Engulf: 2 dmg + opponent DEF -2 permanently |
| Swamp Monster | 4 | 3 | 2 | Opponent SPD -2 at match start (mired in the bog) | Quagmire: 2 dmg + bog poison 2 dmg/round × 3 + opponent SPD -2 |
| Dragon | 5 | 3 | 3 | Scales reduce all incoming damage by 1 (min 1 per hit) | Fire Breath: 3 unblockable dmg + burns for 1 dmg/round × 3 |
| Knight | 3 | 5 | 2 | Heavy armour reduces all incoming damage by 1 (min 1 per hit) | Lancer Charge: guaranteed 4 dmg (ignores DEF) |
| Marine | 4 | 2 | 3 | Combat training: deals +1 dmg when winning an attack clash | Frag Out: 3 unblockable dmg + shrapnel 1 dmg/round × 2 |
| Ghost | 2 | 1 | 5 | Incorporeal: when attacked physically, roll d6 — 4-6: attack phases through Ghost (miss) | Haunt: 3 dmg + opponent passive disabled 3 rounds |
| Sasquatch | 4 | 3 | 2 | Wild Instinct: if opponent SPD ≥ 4, gains +2 ATK and +1 SPD at match start | Thunderclap: 2 dmg + opponent DEF -2 permanently |
| Yeti | 4 | 4 | 1 | Frozen Grip: each time Yeti deals damage, opponent loses 1 SPD (min 1, stacks) | Blizzard: 2 dmg + opponent SPD -2 + frostbite 1 dmg/round × 2 |
| Griffin | 4 | 2 | 5 | Dive Bomb: first attack of the match deals +2 bonus dmg | Talon Rake: 4 unblockable dmg |
| Minotaur | 5 | 3 | 2 | Labyrinthine Fury: Minotaur attacks cannot be dodged | Gore: 4 dmg; heals 2 HP if opponent is below 5 HP |
| Possessed Doll | 2 | 2 | 4 | Poltergeist: whenever Possessed Doll takes damage, the attacker takes 1 dmg back | Possession: 2 dmg + opponent skips next turn |
| Cthulhu | 5 | 4 | 2 | Cosmic Terror: opponent ATK -1 and SPD -1 at match start | Psychic Assault: 4 unblockable dmg + opponent passive disabled 3 rounds |
| Orc | 4 | 3 | 2 | Battle Frenzy: gains +1 ATK and +1 SPD each time it takes damage | Pillage: 3 dmg + steals opponent item if they have one |
| Ogre | 5 | 4 | 1 | Thick Skin: attacks from opponents with ATK ≤ 3 deal 0 damage | Boulder Throw: 4 unblockable dmg |
| Cerberus | 3 | 3 | 4 | Pack Instinct: when opponent drops to 5 HP or below, gains +2 ATK (triggers once) | Hellfire Bite: 3 dmg + opponent passive off 2 rounds + hellfire 1 dmg/round × 3 |
| Alien | 3 | 2 | 5 | Xenobiology: immune to poison, curse, and all damage-over-time effects | Acid Spit: 2 dmg + opponent DEF -2 permanently |
| Medusa | 3 | 3 | 3 | Stone Aura: opponent ATK -1 and DEF -1 at match start (partially petrified) | Full Gaze: opponent DEF -2, SPD -1, skips next turn |
| Giant Ape | 5 | 3 | 2 | Mighty Strength: attacks always deal at least 2 damage | Chest Pound: 2 dmg + opponent skips next turn |
| Giant Lizard | 4 | 4 | 2 | Armoured Hide: all incoming damage reduced by 1 (min 1 per hit) | Tail Sweep: 2 dmg + opponent skips next turn |
| Zombie | 3 | 2 | 1 | Undying: the first time Zombie would be eliminated, it survives at 1 HP instead | Infectious Bite: 2 dmg + opponent ATK -1 and DEF -1 permanently |
| Unicorn | 3 | 3 | 4 | Healing Aura: restores 1 HP at end of each round | Horn Pierce: 4 unblockable dmg |
| Leprechaun | 2 | 2 | 5 | Lucky: when taking any hit, roll d6 — 1-2: completely dodge the attack | Pot of Gold: heals self 2 HP + opponent skips next turn (distracted by gold) |

### Dice rolls (d6)

| Monster / Mechanic | When to roll | Result |
|--------------------|--------------|--------|
| **Pirate** — Passive | Roll at match start | 4–6: +1 all stats \| 1–3: no bonus |
| **Pirate** — Cannonball | Roll when special is used | 4–6: 4 dmg \| 1–3: miss |
| **Ghost** — Incorporeal | Roll each time Ghost is attacked physically | 4–6: miss \| 1–3: hit lands |
| **Leprechaun** — Lucky | Roll each time Leprechaun takes any hit | 1–2: dodge \| 3–6: hit lands |

---

### Notable counter relationships

- **Kraken** neutralises fast fighters — its SPD passive caps Ninja's Shadow Strike to 1 damage
- **Werewolf** resists **Vampire** — immune to Mesmerize
- **Witch** counters big bruisers — Hex guts a heavy hitter's ATK and DEF in one move
- **Kraken** and **Mummy** punish high-ATK fighters via Drag Under and passive curse
- **Alien** shrugs off the damage-over-time crowd (Poison Dagger, Quagmire, hellfire, frostbite)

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

There are **16 items**. The `Can't use` and `Bonus for` columns are matched by fighter name *or* tag.

| Item | Effect | Can't use | Bonus for |
|------|--------|-----------|-----------|
| Iron Sword | 2 unblockable dmg. Agile fighters get +1 bonus dmg. | giant, mechanical | agile |
| Magic Amulet | Absorbs next hit. Magic users also reflect 1 dmg back. | mechanical | magic_user |
| Health Potion | Restore 4 HP. Beasts get extra healing (6 HP). | undead, mechanical | beast |
| Poison Dagger | Poisons opponent 1 dmg/round × 3. Agile fighters and Witch deal double poison. | giant, mechanical | agile, Witch |
| Cannon | 3 unblockable dmg. Human fighters deal more (4 dmg). | agile, magic_user | human |
| Dark Crystal | Disables opponent passive 3 rounds. Undead also deal 1 bonus dmg. | — | undead |
| Rage Tonic | Permanently +2 ATK. Brutes gain +3 ATK instead. | mechanical, magic_user | brute |
| Speed Boots | Permanently +2 SPD. Agile fighters gain +3 SPD instead. | giant, mechanical | agile |
| Grenade | 3 unblockable dmg. Brutes hurl it harder for 4 dmg. | giant | brute |
| Shrink Spell | Magic users only. Opponent ATK -3, DEF -1. Bonus: also deals 2 dmg. | — | magic_user |
| Tome of Power | Magic users only. Permanently +2 ATK. Wizard also gains +1 SPD. | — | Wizard |
| Wolf Fang | Lycanthropes only. Triggers Transform immediately and heals 3 HP. | — | lycanthrope |
| Armour Polish | Permanently +2 DEF. Armoured fighters gain +3 DEF instead. | agile, magic_user, cosmic | armored |
| Elixir of Life | Heal 3 HP. Usable by anyone (even undead and mechanical). | — | nature |
| Holy Water | 3 dmg. Deals double dmg (6) to undead. Undead cannot use it. | undead | — |
| Cursed Idol | Eldritch and undead only. 3 dmg + opponent DEF -1 and ATK -1. | — | eldritch |

**Tags used for item and ability rules:** `agile`, `armored`, `beast`, `brute`, `cosmic`, `eldritch`, `giant`, `human`, `lycanthrope`, `magic_user`, `mechanical`, `mythic`, `nature`, `spirit`, `undead`

---

## Configuration

All fighter stats and item values live in **`config.json`** — no code changes needed to tweak balance.

### Changing fighter stats

```json
"fighters": [
  { "name": "Giant Lizard", "atk": 4, "def": 4, "spd": 2, "tags": ["giant", "beast"] }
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

### Quick reference

For the full monster and item stats, see the **Fighters** and **Items** tables above, or generate the printable rulebook (`python generate_html.py` → `rules.html`), which lays every monster and item out as a cut-out card with a tag cheat-sheet. The printable is the friendliest thing to keep at the table.
