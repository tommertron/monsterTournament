#!/usr/bin/env python3
"""Generate a printable HTML rulebook + cards from config.json."""

import argparse
import json
import os

DEFAULT_CONFIG = os.path.join(os.path.dirname(__file__), "config.json")
DEFAULT_OUTPUT = os.path.join(os.path.dirname(__file__), "rules.html")


def load_config(path):
    with open(path) as f:
        return json.load(f)


# ─── CSS ─────────────────────────────────────────────────────────────────────

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: Georgia, serif;
    font-size: 10pt;
    color: #111;
    background: #fff;
    padding: 0.5in;
}

h1 { font-size: 22pt; text-align: center; margin-bottom: 4px; letter-spacing: 2px; }
h2 { font-size: 14pt; margin: 24px 0 10px; border-bottom: 2px solid #333; padding-bottom: 4px; }
h3 { font-size: 11pt; margin: 16px 0 6px; }

p  { margin-bottom: 8px; line-height: 1.5; }

.subtitle {
    text-align: center;
    font-style: italic;
    color: #555;
    margin-bottom: 32px;
}

/* ── Card grids ── */
.card-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 24px;
}

/* ── Fighter cards ── */
.fighter-card {
    width: 2.25in;
    min-height: 3.2in;
    border: 2px solid #222;
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    page-break-inside: avoid;
    font-size: 8.5pt;
}

.fighter-card .card-header {
    background: #222;
    color: #fff;
    padding: 6px 8px;
}

.fighter-card .card-header .name {
    font-size: 11pt;
    font-weight: bold;
    letter-spacing: 0.5px;
}

.fighter-card .card-header .hp {
    font-size: 8pt;
    opacity: 0.85;
    margin-top: 1px;
}

.fighter-card .stats {
    display: flex;
    justify-content: space-around;
    background: #eee;
    padding: 5px 4px;
    font-weight: bold;
    font-size: 9pt;
    border-bottom: 1px solid #aaa;
}

.fighter-card .stats span { text-align: center; }
.fighter-card .stats .label { display: block; font-size: 6.5pt; font-weight: normal; color: #555; }

.fighter-card .ability {
    padding: 5px 8px;
    border-bottom: 1px solid #ddd;
    flex: 1;
}

.fighter-card .ability .ability-label {
    font-size: 6.5pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #777;
    margin-bottom: 2px;
}

.fighter-card .ability .ability-text {
    line-height: 1.35;
}

.fighter-card .tags {
    padding: 4px 8px;
    font-size: 7pt;
    color: #777;
    font-style: italic;
    border-top: 1px solid #eee;
}

/* ── Item cards ── */
.item-card {
    width: 2.25in;
    min-height: 2.4in;
    border: 2px solid #444;
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    page-break-inside: avoid;
    font-size: 8.5pt;
}

.item-card .card-header {
    background: #444;
    color: #fff;
    padding: 5px 8px;
}

.item-card .card-header .name {
    font-size: 10pt;
    font-weight: bold;
}

.item-card .card-header .category {
    font-size: 7pt;
    opacity: 0.75;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.item-card .desc {
    padding: 6px 8px;
    flex: 1;
    line-height: 1.35;
}

.item-card .restrictions {
    padding: 4px 8px 6px;
    font-size: 7.5pt;
    border-top: 1px solid #ddd;
    line-height: 1.5;
}

.cant  { color: #900; }
.bonus { color: #060; }
.only  { color: #007; }

/* ── Rules section ── */
.rules table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 14px;
    font-size: 9pt;
}

.rules th {
    background: #222;
    color: #fff;
    padding: 5px 8px;
    text-align: left;
}

.rules td {
    border: 1px solid #ccc;
    padding: 4px 8px;
    vertical-align: top;
}

.rules tr:nth-child(even) td { background: #f5f5f5; }

.rules ul, .rules ol {
    margin: 4px 0 10px 18px;
    line-height: 1.7;
}

.section-break {
    page-break-before: always;
}

.page-break {
    page-break-after: always;
    height: 0;
}

@media print {
    body { padding: 0.3in; }
    .no-print { display: none; }
    h2 { page-break-after: avoid; }
}
"""


# ─── Builders ────────────────────────────────────────────────────────────────

def fighter_card(f):
    name    = f["name"]
    atk     = f["atk"]
    def_    = f["def"]
    spd     = f["spd"]
    tags    = ", ".join(f.get("tags", []))
    passive = f.get("passive", "—")
    special = f.get("special", "—")

    return f"""
<div class="fighter-card">
  <div class="card-header">
    <div class="name">{name}</div>
    <div class="hp">HP: 10</div>
  </div>
  <div class="stats">
    <span><span class="label">ATK</span>{atk}</span>
    <span><span class="label">DEF</span>{def_}</span>
    <span><span class="label">SPD</span>{spd}</span>
  </div>
  <div class="ability">
    <div class="ability-label">Passive</div>
    <div class="ability-text">{passive}</div>
  </div>
  <div class="ability">
    <div class="ability-label">Special</div>
    <div class="ability-text">{special}</div>
  </div>
  <div class="tags">{tags}</div>
</div>"""


def item_card(item):
    name     = item["name"]
    category = item.get("category", "")
    desc     = item.get("desc", "")
    cant     = item.get("cant_use", [])
    bonus    = item.get("bonus_for", [])
    only     = item.get("only_for", [])

    restr = ""
    if only:
        restr += f'<div class="only">Only: {", ".join(only)}</div>'
    elif cant:
        restr += f'<div class="cant">✗ Can\'t use: {", ".join(cant)}</div>'
    if bonus:
        restr += f'<div class="bonus">★ Bonus: {", ".join(bonus)}</div>'

    return f"""
<div class="item-card">
  <div class="card-header">
    <div class="name">{name}</div>
    <div class="category">{category}</div>
  </div>
  <div class="desc">{desc}</div>
  <div class="restrictions">{restr if restr else '<span style="color:#aaa">No restrictions</span>'}</div>
</div>"""


def fighter_stats_table(fighters):
    rows = ""
    for f in fighters:
        rows += f"""
    <tr>
      <td><strong>{f['name']}</strong></td>
      <td>{f['atk']}</td><td>{f['def']}</td><td>{f['spd']}</td>
      <td>{f.get('passive','—')}</td>
      <td>{f.get('special','—')}</td>
    </tr>"""
    return f"""
<table>
  <tr>
    <th>Fighter</th><th>ATK</th><th>DEF</th><th>SPD</th>
    <th>Passive</th><th>Special</th>
  </tr>{rows}
</table>"""


def items_table(items):
    rows = ""
    for item in items:
        cant  = ", ".join(item.get("cant_use", [])) or "—"
        only  = ", ".join(item.get("only_for", []))
        bonus = ", ".join(item.get("bonus_for", [])) or "—"
        restrict = f"Only: {only}" if only else f"✗ {cant}"
        rows += f"""
    <tr>
      <td><strong>{item['name']}</strong></td>
      <td>{item.get('desc','—')}</td>
      <td>{restrict}</td>
      <td>{bonus}</td>
    </tr>"""
    return f"""
<table>
  <tr>
    <th>Item</th><th>Effect</th><th>Restrictions</th><th>Bonus for</th>
  </tr>{rows}
</table>"""


# ─── Rules HTML ──────────────────────────────────────────────────────────────

def tags_table(fighters):
    """Build the 'monster tags' reference table from the live roster."""
    tag_map = {}
    for f in fighters:
        for t in f.get("tags", []):
            tag_map.setdefault(t, []).append(f["name"])
    rows = ""
    for tag in sorted(tag_map):
        label = tag.replace("_", " ").title()
        rows += f'\n  <tr><td>{label}</td><td>{", ".join(tag_map[tag])}</td></tr>'
    return f'<table>\n  <tr><th>Tag</th><th>Fighters</th></tr>{rows}\n</table>'


RULES_HTML = """
<div class="rules section-break">

<h2>Gauntlet Rules</h2>

<h3>What you need</h3>
<ul>
  <li>Monster Cards &amp; Item Cards (cut from this sheet)</li>
  <li>10 HP tokens per fighter — coins, a d10, or tally marks</li>
  <li><strong>1–2 six-sided dice (d6)</strong> — needed for several monster abilities</li>
  <li>Something to hide your action choice each round (a cupped hand works)</li>
</ul>

<h3>Dice rolls (d6)</h3>
<p>Several monsters and items use a d6 roll. All results below use a standard six-sided die:</p>
<table>
  <tr><th>Monster / Mechanic</th><th>When to roll</th><th>Result</th></tr>
  <tr><td><strong>Pirate</strong> — Passive</td><td>Roll at match start</td><td>4–6: +1 to all stats &nbsp;|&nbsp; 1–3: no bonus</td></tr>
  <tr><td><strong>Pirate</strong> — Cannonball</td><td>Roll when special is used</td><td>4–6: 4 damage &nbsp;|&nbsp; 1–3: miss</td></tr>
  <tr><td><strong>Ghost</strong> — Incorporeal</td><td>Roll each time Ghost is attacked physically</td><td>4–6: attack phases through (miss) &nbsp;|&nbsp; 1–3: hit lands</td></tr>
  <tr><td><strong>Leprechaun</strong> — Lucky</td><td>Roll each time Leprechaun takes any hit</td><td>1–2: completely dodge &nbsp;|&nbsp; 3–6: hit lands</td></tr>
</table>

<h3>Setup</h3>
<ol>
  <li>Shuffle the Monster Cards. Deal <strong>3 to each player</strong> face-down. (No duplicates.)</li>
  <li>Shuffle the Item Cards. Deal <strong>2 to each player</strong> face-down.</li>
  <li>Each player looks at their cards privately.</li>
</ol>

<h3>Starting a battle</h3>
<ol>
  <li>Both players secretly choose which monster to send first, then reveal simultaneously.</li>
  <li>Each player may assign <strong>one Item Card</strong> from their hand to their active monster (face-down, then reveal). Saving items for later is valid.</li>
  <li>Place 10 HP tokens on each active monster.</li>
</ol>

<h3>Each round</h3>
<p>Both players secretly choose one action, then reveal at the same time:</p>
<table>
  <tr><th>Action</th><th>What it does</th></tr>
  <tr><td><strong>Attack</strong></td><td>Clash with your opponent</td></tr>
  <tr><td><strong>Defend</strong></td><td>Block — an incoming Attack deals 0 damage this round</td></tr>
  <tr><td><strong>Special</strong></td><td>Trigger your monster's special ability (once is best, but reusable)</td></tr>
  <tr><td><strong>Item</strong></td><td>Use the item assigned to your monster (one-time, then discard)</td></tr>
</table>

<h3>Resolving actions</h3>
<table>
  <tr><th>Matchup</th><th>Result</th></tr>
  <tr><td>Attack vs Defend</td><td>Attacker deals 0 damage</td></tr>
  <tr><td>Attack vs Attack</td><td>Higher ATK wins → deals ATK − opponent DEF (min 1). Tied ATK? Higher SPD wins.</td></tr>
  <tr><td>Attack vs Special</td><td>Special resolves first; attack lands unless the special prevented it</td></tr>
  <tr><td>Special vs Special</td><td>Both resolve — higher SPD goes first</td></tr>
  <tr><td>Defend vs Special</td><td>Special resolves normally</td></tr>
  <tr><td>Item (any)</td><td>Resolves in SPD order alongside the other action</td></tr>
</table>

<h3>Between battles</h3>
<ul>
  <li>When a monster reaches 0 HP, that battle ends.</li>
  <li>The <strong>winner stays on the field</strong> — keep their HP tokens as they are.</li>
  <li>Temporary effects (poison, mesmerize, passive disables) clear. Permanent changes (stat boosts, Transform, Hex) carry over.</li>
  <li>Both players draw <strong>1 item</strong> from the remaining deck.</li>
  <li>The losing player fields their next monster (10 HP) and may assign one item from their hand.</li>
</ul>

<h3>Winning</h3>
<p>The first player to <strong>run out of monsters loses</strong>. Their opponent wins the gauntlet.</p>
<p><strong>Tiebreaker:</strong> If both players' last monsters are knocked out in the same round, the player whose monster had more HP before the killing blow wins. If still tied, replay the final battle with fresh monsters.</p>

<h3>Monster tags (for item rules)</h3>
__TAGS_TABLE__

<h3>Notable counter relationships</h3>
<ul>
  <li><strong>Kraken</strong> counters <strong>Ninja</strong> — Kraken's passive caps Ninja's SPD to 1, gutting Shadow Strike</li>
  <li><strong>Werewolf</strong> resists <strong>Vampire</strong> — immune to Mesmerize</li>
  <li><strong>Witch / Wizard</strong> counter <strong>big bruisers</strong> — Hex and Shrink Spell cripple a heavy hitter's ATK</li>
  <li><strong>Mummy</strong> punishes turtling — 1 curse damage every round, no way to block it</li>
</ul>

</div>
"""


# ─── Main ────────────────────────────────────────────────────────────────────

def build_html(config):
    fighters = config.get("fighters", [])
    items    = config.get("items", [])

    fighter_cards_html = "\n".join(fighter_card(f) for f in fighters)
    item_cards_html    = "\n".join(item_card(i)    for i in items)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Monster Tournament — Printable Rules &amp; Cards</title>
  <style>{CSS}</style>
</head>
<body>

<h1>Monster Tournament</h1>
<p class="subtitle">Printable Rules &amp; Cards — Gauntlet Edition</p>

<!-- ── Fighter cards ── -->
<h2>Monster Cards</h2>
<p class="no-print" style="font-size:9pt;color:#666;margin-bottom:10px;">
  Print, cut out, and sleeve like trading cards. Each fighter starts with 10 HP.
</p>
<div class="card-grid">
{fighter_cards_html}
</div>

<div class="page-break"></div>

<!-- ── Item cards ── -->
<h2>Item Cards</h2>
<p class="no-print" style="font-size:9pt;color:#666;margin-bottom:10px;">
  Shuffle separately. Each player draws 2 at game start; 1 more per player after each battle.
</p>
<div class="card-grid">
{item_cards_html}
</div>

<div class="page-break"></div>

<!-- ── Quick reference tables ── -->
<h2>Fighter Quick Reference</h2>
<div class="rules">
{fighter_stats_table(fighters)}
</div>

<h2>Item Quick Reference</h2>
<div class="rules">
{items_table(items)}
</div>

{RULES_HTML.replace("__TAGS_TABLE__", tags_table(fighters))}

</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(
        description="Generate printable HTML rulebook from config.json"
    )
    parser.add_argument("--config", default=DEFAULT_CONFIG, metavar="FILE",
                        help=f"config JSON (default: config.json)")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, metavar="FILE",
                        help=f"output HTML file (default: rules.html)")
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"Error: config not found at {args.config}")
        raise SystemExit(1)

    html = build_html(config)
    with open(args.output, "w") as f:
        f.write(html)

    print(f"Generated {args.output}  ({len(config.get('fighters',[]))} fighters, {len(config.get('items',[]))} items)")


if __name__ == "__main__":
    main()
