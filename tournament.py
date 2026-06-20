#!/usr/bin/env python3
"""Monster Tournament — playtesting simulator. Usage: python tournament.py --mode [pvp|pve|aivai]"""

import argparse
import csv
import json
import os
import random
import getpass

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

def load_config(path=DEFAULT_CONFIG_PATH):
    with open(path) as f:
        return json.load(f)

# ─── Item system ─────────────────────────────────────────────────────────────

class Item:
    def __init__(self, data: dict):
        self.data     = data
        self.name     = data["name"]
        self.category = data["category"]

    def can_use(self, fighter):
        """Returns (allowed: bool, bonus: bool). Checks fighter name and tags."""
        ids  = {fighter.name} | set(fighter.tags)
        only = set(self.data.get("only_for", []))
        if only and not bool(only & ids):
            return False, False
        cant  = set(self.data.get("cant_use", []))
        bonus = set(self.data.get("bonus_for", []))
        return not bool(cant & ids), bool(bonus & ids)

    def use(self, user, opponent):
        """Apply effect, return log lines. Caller sets user.item=None after."""
        _, bonus = self.can_use(user)
        d   = self.data
        tag = " (bonus!)" if bonus else ""
        log = [f"  {user.name} uses {self.name}!{tag}"]
        n   = self.name

        if n == "Iron Sword":
            dmg = d["bonus_damage"] if bonus else d["base_damage"]
            if opponent.amulet_active:
                log += _amulet_absorb(opponent, user)
            else:
                opponent.hp -= dmg
                log.append(f"  → {dmg} unblockable dmg → {opponent.name} HP:{opponent.hp}")
                if user.name == "Vampire" and user.passive_ok:
                    user.hp += 1
                    log.append(f"  Vampire heals 1 (HP:{user.hp})")

        elif n == "Magic Amulet":
            user.amulet_active   = True
            user.amulet_reflects = bonus
            msg = f" Reflects {d['reflect_damage']} dmg on hit!" if bonus else ""
            log.append(f"  → {user.name} shielded — next hit negated!{msg}")

        elif n == "Health Potion":
            heal = d["bonus_heal"] if bonus else d["base_heal"]
            user.hp += heal
            log.append(f"  → +{heal} HP (HP:{user.hp})")

        elif n == "Poison Dagger":
            dpd = d["bonus_dps"] if bonus else d["base_dps"]
            opponent.poison_rounds    = d["duration"]
            opponent.poison_per_round = max(opponent.poison_per_round, dpd)
            log.append(f"  → {opponent.name} poisoned: {dpd} dmg/round × {d['duration']}!")

        elif n == "Cannon":
            dmg = d["bonus_damage"] if bonus else d["base_damage"]
            if opponent.amulet_active:
                log += _amulet_absorb(opponent, user)
            else:
                opponent.hp -= dmg
                log.append(f"  → {dmg} unblockable dmg → {opponent.name} HP:{opponent.hp}")

        elif n == "Dark Crystal":
            if opponent.control_immune:
                log.append(f"  → {opponent.name} resists (Robot passive).")
            else:
                rounds = d["disable_rounds"]
                opponent.passive_disabled = max(opponent.passive_disabled, rounds)
                log.append(f"  → {opponent.name} passive disabled {rounds} rounds!")
                if bonus:
                    bdmg = d["bonus_damage"]
                    opponent.hp -= bdmg
                    log.append(f"  → Dark surge: {bdmg} dmg → {opponent.name} HP:{opponent.hp}")

        elif n == "Rage Tonic":
            gain = d["bonus_atk_gain"] if bonus else d["base_atk_gain"]
            user.atk += gain
            log.append(f"  → ATK permanently +{gain} (now {user.atk})!")

        elif n == "Speed Boots":
            gain = d["bonus_spd_gain"] if bonus else d["base_spd_gain"]
            user.spd += gain
            log.append(f"  → SPD permanently +{gain} (now {user.spd})!")

        elif n == "Grenade":
            dmg = d["bonus_damage"] if bonus else d["base_damage"]
            if opponent.amulet_active:
                log += _amulet_absorb(opponent, user)
            else:
                opponent.hp -= dmg
                log.append(f"  → {dmg} unblockable dmg → {opponent.name} HP:{opponent.hp}")

        elif n == "Shrink Spell":
            if opponent.control_immune:
                log.append(f"  → {opponent.name} resists (Robot passive).")
            else:
                atk_red = d.get("atk_reduction", 3)
                def_red = d.get("def_reduction", 1)
                opponent.atk  = max(1, opponent.atk  - atk_red)
                opponent.def_ = max(0, opponent.def_ - def_red)
                log.append(f"  → {opponent.name} shrunk! ATK –{atk_red} (now {opponent.atk}), DEF –{def_red} (now {opponent.def_})!")
                if bonus:
                    bdmg = d.get("bonus_damage", 2)
                    opponent.hp -= bdmg
                    log.append(f"  → Arcane surge: {bdmg} dmg → {opponent.name} HP:{opponent.hp}")

        elif n == "Tome of Power":
            atk_gain = d.get("base_atk_gain", 2)
            user.atk += atk_gain
            log.append(f"  → ATK permanently +{atk_gain} (now {user.atk})!")
            if bonus:
                spd_gain = d.get("bonus_spd_gain", 1)
                user.spd += spd_gain
                log.append(f"  → SPD permanently +{spd_gain} (now {user.spd})!")

        elif n == "Wolf Fang":
            if not user.transformed:
                user.atk, user.def_, user.spd = 5, 3, 5
                user.transformed = True
                log.append(f"  → {user.name} transforms instantly! Stats → ATK:5 DEF:3 SPD:5")
            else:
                log.append(f"  → Already transformed!")
            heal = d.get("base_heal", 3)
            user.hp += heal
            log.append(f"  → Heals {heal} HP (HP:{user.hp})")

        elif n == "Armour Polish":
            gain = d["bonus_def_gain"] if bonus else d["base_def_gain"]
            user.def_ += gain
            log.append(f"  → DEF permanently +{gain} (now {user.def_})!")

        elif n == "Elixir of Life":
            heal = d["bonus_heal"] if bonus else d["base_heal"]
            user.hp += heal
            log.append(f"  → +{heal} HP (HP:{user.hp})")

        elif n == "Holy Water":
            ids  = {opponent.name} | set(opponent.tags)
            dmg  = d["base_damage"] * 2 if bool(set(d.get("double_vs", [])) & ids) else d["base_damage"]
            if opponent.amulet_active:
                log += _amulet_absorb(opponent, user)
            else:
                opponent.hp -= dmg
                log.append(f"  → {dmg} dmg → {opponent.name} HP:{opponent.hp}"
                           + (" (DOUBLE vs undead!)" if dmg > d["base_damage"] else ""))

        elif n == "Cursed Idol":
            dmg = d["base_damage"] + (d.get("bonus_damage", 0) if bonus else 0)
            if opponent.control_immune:
                log.append(f"  → {opponent.name} resists debuff (Robot passive).")
                opponent.hp -= d["base_damage"]
                log.append(f"  → {d['base_damage']} dmg → {opponent.name} HP:{opponent.hp}")
            else:
                opponent.hp   -= dmg
                opponent.atk   = max(1, opponent.atk  - d.get("atk_reduction", 1))
                opponent.def_  = max(0, opponent.def_ - d.get("def_reduction", 1))
                log.append(f"  → {dmg} dmg → {opponent.name} HP:{opponent.hp}")
                log.append(f"  → Cursed! {opponent.name} ATK -1 (now {opponent.atk}), DEF -1 (now {opponent.def_})!")

        return log


def _amulet_absorb(defender, attacker):
    """Consume amulet, optionally reflect. Returns log lines."""
    lines = [f"  → {defender.name}'s Magic Amulet absorbs the hit!"]
    defender.amulet_active = False
    if defender.amulet_reflects:
        attacker.hp -= 1
        defender.amulet_reflects = False
        lines.append(f"  → Reflects 1 dmg → {attacker.name} HP:{attacker.hp}")
    return lines


ITEM_POOL = []   # populated by load_config() at startup


# ─── Fighter ─────────────────────────────────────────────────────────────────

class Fighter:
    def __init__(self, name, atk, def_, spd, tags=None):
        self.name      = name
        self.base_atk  = atk
        self.base_def  = def_
        self.base_spd  = spd
        self.tags      = tags or []
        self._reset_state()

    def _reset_state(self):
        self.atk = self.base_atk
        self.def_ = self.base_def
        self.spd  = self.base_spd
        self.hp   = 10
        # status effects
        self.passive_disabled   = 0
        self.special_removed    = False
        self.skip_turn          = False
        self.atk_hexed          = False
        self.transformed        = False
        self.dodge_next         = False
        self.first_dodged       = False
        self.trap_active        = 0
        self.vanish_this_round  = False
        self.overclock_pending  = False
        self.copied_special     = None
        # item state
        self.item               = None
        self.poison_rounds      = 0
        self.poison_per_round   = 0
        self.amulet_active      = False
        self.amulet_reflects    = False
        # new passive state
        self.damage_reduction   = 0      # Dragon, Knight, Giant Lizard
        self.regen_per_round    = 0      # Slime, Unicorn
        self.second_life_used   = False  # Zombie
        self.dive_bomb_active   = False  # Griffin
        self.cerberus_triggered = False  # Cerberus pack instinct
        self.frozen_grip_stacks = 0      # Yeti (tracks how many times applied)

    def reset_for_match(self):
        self._reset_state()

    def partial_reset_for_gauntlet(self):
        """Keep HP and permanent stat changes; clear per-match status effects."""
        self.passive_disabled  = 0
        self.skip_turn         = False
        self.dodge_next        = False
        self.first_dodged      = False
        self.vanish_this_round = False
        self.overclock_pending = False
        self.copied_special    = None
        self.trap_active       = 0
        self.amulet_active     = False
        self.amulet_reflects   = False
        self.poison_rounds     = 0
        self.poison_per_round  = 0
        self.item              = None
        self.damage_reduction  = 0
        self.regen_per_round   = 0
        self.second_life_used  = False
        self.dive_bomb_active  = False
        self.cerberus_triggered = False
        self.frozen_grip_stacks = 0
        # hp, atk, def_, spd, transformed, atk_hexed, special_removed preserved

    @property
    def passive_ok(self):
        return self.passive_disabled <= 0

    @property
    def control_immune(self):
        """Robot passive: immune to control/debuff effects (not damage)."""
        return self.name == "Robot" and self.passive_ok

    # ── Match-start passives ─────────────────────────────────────────────────

    def apply_match_start(self, opponent):
        lines = []
        n = self.name
        if n == "Ninja":
            self.dodge_next = True
            lines.append(f"  {n} passive: will auto-dodge the first attack.")
        elif n == "Pirate":
            roll = random.randint(1, 6)
            if roll >= 4:
                self.atk += 1; self.def_ += 1; self.spd += 1
                lines.append(f"  {n} rolled {roll} → +1 all stats "
                             f"(ATK:{self.atk} DEF:{self.def_} SPD:{self.spd})")
            else:
                lines.append(f"  {n} rolled {roll} → no bonus.")
        elif n == "Witch":
            self.trap_active = 2
            lines.append(f"  {n} passive: 2 traps placed!")
        elif n == "Mummy":
            lines.append(f"  {n} passive: 1 curse damage at end of each round.")
        elif n == "Kraken":
            lines.append(f"  {n} passive: {opponent.name}'s SPD treated as 1.")
            if opponent.atk >= 4:
                self.atk += 1
                lines.append(f"  {n} passive: senses strong prey — ATK +1 (now {self.atk})!")
        elif n == "Slime":
            self.regen_per_round = 1
            lines.append(f"  {n} passive: regenerates 1 HP each round.")
        elif n == "Unicorn":
            self.regen_per_round = 1
            lines.append(f"  {n} passive: healing aura — restores 1 HP each round.")
        elif n == "Swamp Monster":
            opponent.spd = max(1, opponent.spd - 2)
            lines.append(f"  {n} passive: {opponent.name} is mired — SPD -2 (now {opponent.spd})!")
        elif n == "Dragon":
            self.damage_reduction = 1
            lines.append(f"  {n} passive: scales reduce all incoming damage by 1.")
        elif n == "Knight":
            self.damage_reduction = 1
            lines.append(f"  {n} passive: heavy armour reduces all incoming damage by 1.")
        elif n == "Giant Lizard":
            self.damage_reduction = 1
            lines.append(f"  {n} passive: armoured hide reduces all incoming damage by 1.")
        elif n == "Griffin":
            self.dive_bomb_active = True
            lines.append(f"  {n} passive: circling above — first attack deals +2 bonus dmg!")
        elif n == "Zombie":
            lines.append(f"  {n} passive: will survive the first killing blow at 1 HP.")
        elif n == "Sasquatch":
            if opponent.spd >= 4:
                self.atk += 2; self.spd += 1
                lines.append(f"  {n} passive: Wild Instinct vs fast prey — ATK+2 SPD+1 "
                             f"(ATK:{self.atk} SPD:{self.spd})!")
            else:
                lines.append(f"  {n} passive: Wild Instinct (no bonus vs this opponent).")
        elif n == "Yeti":
            lines.append(f"  {n} passive: Frozen Grip — each hit reduces opponent SPD by 1.")
        elif n == "Minotaur":
            lines.append(f"  {n} passive: attacks cannot be dodged.")
        elif n == "Cthulhu":
            opponent.atk = max(1, opponent.atk - 1)
            opponent.spd = max(1, opponent.spd - 1)
            lines.append(f"  {n} passive: Cosmic Terror — {opponent.name} ATK -1, SPD -1 "
                        f"(ATK:{opponent.atk} SPD:{opponent.spd})!")
        elif n == "Medusa":
            opponent.atk  = max(1, opponent.atk  - 1)
            opponent.def_ = max(0, opponent.def_ - 1)
            lines.append(f"  {n} passive: Stone Aura — {opponent.name} ATK -1, DEF -1 "
                        f"(ATK:{opponent.atk} DEF:{opponent.def_})!")
        elif n == "Cerberus":
            lines.append(f"  {n} passive: Pack Instinct — gains +2 ATK when foe drops to ≤5 HP.")
        elif n == "Alien":
            lines.append(f"  {n} passive: Xenobiology — immune to poison, curse, and all DoT.")
        elif n == "Orc":
            lines.append(f"  {n} passive: Battle Frenzy — gains +1 ATK +1 SPD when hit.")
        elif n == "Possessed Doll":
            lines.append(f"  {n} passive: Poltergeist — reflects 1 dmg to any attacker.")
        elif n == "Ogre":
            lines.append(f"  {n} passive: Thick Skin — opponents with ATK ≤ 3 deal 0 damage.")
        elif n == "Ghost":
            lines.append(f"  {n} passive: Incorporeal — physical attacks have 50% miss chance.")
        elif n == "Marine":
            lines.append(f"  {n} passive: Combat Training — +1 dmg when winning attack clashes.")
        elif n == "Leprechaun":
            lines.append(f"  {n} passive: Lucky — 30% chance to dodge any incoming attack.")
        elif n == "Giant Ape":
            lines.append(f"  {n} passive: Mighty Strength — attacks always deal at least 2 dmg.")
        return lines

    # ── Stat helpers ─────────────────────────────────────────────────────────

    def effective_spd(self, opponent):
        if opponent.name == "Kraken" and opponent.passive_ok and self.name != "Robot":
            return 1
        return self.spd

    def effective_atk(self):
        return 1 if self.atk_hexed else self.atk

    def effective_def(self, attacker):
        if attacker.name == "Godzilla" and attacker.passive_ok and self.def_ <= 3:
            return 0
        return self.def_

    def calc_damage(self, opponent):
        base = max(1, self.effective_atk() - opponent.effective_def(self))
        if self.name == "Giant Ape" and self.passive_ok:
            base = max(2, base)
        if opponent.damage_reduction > 0 and opponent.passive_ok:
            base = max(1, base - opponent.damage_reduction)
        return base

    # ── Specials ─────────────────────────────────────────────────────────────
    # All return (log: list[str], cancelled_opponent_special: bool)

    def do_special(self, opponent, opp_used_special=False):
        if self.special_removed:
            return [f"  {self.name}'s special was removed — fizzles!"], False
        immune = opponent.name == "Robot" and opponent.passive_ok
        n = self.name
        if n == "Godzilla":       return self._sp_atomic_breath(opponent, immune)
        if n == "Ninja":          return self._sp_vanish(opponent, immune)
        if n == "Vampire":        return self._sp_mesmerize(opponent, immune)
        if n == "Robot":          return self._sp_overclock(opponent, immune)
        if n == "Wizard":         return self._sp_wizard(opponent, immune, opp_used_special)
        if n == "Pirate":         return self._sp_cannonball(opponent, immune)
        if n == "Werewolf":       return self._sp_transform(opponent, immune)
        if n == "Kraken":         return self._sp_drag_under(opponent, immune)
        if n == "Mummy":          return self._sp_ancient_curse(opponent, immune)
        if n == "Witch":          return self._sp_hex(opponent, immune)
        if n == "Slime":          return self._sp_engulf(opponent, immune)
        if n == "Swamp Monster":  return self._sp_quagmire(opponent, immune)
        if n == "Dragon":         return self._sp_fire_breath(opponent, immune)
        if n == "Knight":         return self._sp_lancer_charge(opponent, immune)
        if n == "Marine":         return self._sp_frag_out(opponent, immune)
        if n == "Ghost":          return self._sp_haunt(opponent, immune)
        if n == "Sasquatch":      return self._sp_thunderclap(opponent, immune)
        if n == "Yeti":           return self._sp_blizzard(opponent, immune)
        if n == "Griffin":        return self._sp_talon_rake(opponent, immune)
        if n == "Minotaur":       return self._sp_gore(opponent, immune)
        if n == "Possessed Doll": return self._sp_possession(opponent, immune)
        if n == "Cthulhu":        return self._sp_psychic_assault(opponent, immune)
        if n == "Orc":            return self._sp_pillage(opponent, immune)
        if n == "Ogre":           return self._sp_boulder_throw(opponent, immune)
        if n == "Cerberus":       return self._sp_hellfire_bite(opponent, immune)
        if n == "Alien":          return self._sp_acid_spit(opponent, immune)
        if n == "Medusa":         return self._sp_full_gaze(opponent, immune)
        if n == "Giant Ape":      return self._sp_chest_pound(opponent, immune)
        if n == "Giant Lizard":   return self._sp_tail_sweep(opponent, immune)
        if n == "Zombie":         return self._sp_infectious_bite(opponent, immune)
        if n == "Unicorn":        return self._sp_horn_pierce(opponent, immune)
        if n == "Leprechaun":     return self._sp_pot_of_gold(opponent, immune)
        return [f"  {n} has no special."], False

    def _immune_msg(self, opponent):
        return [f"  → {opponent.name} immune to control (Robot passive)."]

    def _sp_atomic_breath(self, opp, immune):
        log = [f"  {self.name}: Atomic Breath!"]
        opp.hp -= 3
        log.append(f"  → 3 unblockable dmg → {opp.name} HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_vanish(self, opp, immune):
        spd_diff = min(3, max(1, self.effective_spd(opp) - opp.spd))
        self.vanish_this_round = True
        log = [f"  {self.name}: Shadow Strike + Vanish!"]
        opp.hp -= spd_diff
        log.append(f"  → {spd_diff} unblockable dmg (SPD {self.spd}–{opp.spd}) → {opp.name} HP:{opp.hp}")
        log.append(f"  → {self.name} vanishes — attacks miss this round!")
        self._wizard_copy(opp)
        return log, False

    def _sp_mesmerize(self, opp, immune):
        log = [f"  {self.name}: Mesmerize!"]
        if opp.control_immune:
            return log + self._immune_msg(opp), False
        if opp.name == "Werewolf" and opp.passive_ok:
            log.append(f"  → {opp.name}'s primal mind resists Mesmerize!")
            self._wizard_copy(opp)
            return log, False
        opp.skip_turn = True
        opp.hp -= 2
        log.append(f"  → 2 dmg (blood drain) + {opp.name} skips next turn! HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_overclock(self, opp, immune):
        self.overclock_pending = True
        return [f"  {self.name}: Overclock! (second action this round)"], False

    def _sp_wizard(self, opp, immune, opp_used_special):
        if self.copied_special:
            sp = self.copied_special
            self.copied_special = None
            return self._sp_wizard_copied(opp, immune, sp)
        return self._sp_counterspell(opp, immune, opp_used_special)

    def _sp_counterspell(self, opp, immune, opp_used_special):
        log = [f"  {self.name}: Counterspell!"]
        cancelled = False
        if opp_used_special:
            cancelled = True
            log.append(f"  → {opp.name}'s special cancelled!")
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        return log, cancelled

    def _sp_wizard_copied(self, opp, immune, sp):
        log = [f"  {self.name} uses copied [{sp}]!"]
        damage_effects = {
            "Atomic Breath": lambda: self._deal(opp, 3, log),
            "Cannonball":    lambda: self._deal(opp, 4 if random.random() < .5 else 0, log),
        }
        control_effects = {
            "Mesmerize":     lambda: (log.append(f"  → {opp.name} skips next turn!"),     setattr(opp, "skip_turn", True)),
            "Ancient Curse": lambda: (log.append(f"  → {opp.name} passive disabled 3r!"), setattr(opp, "passive_disabled", 3)),
            "Drag Under":    lambda: (log.append(f"  → {opp.name}'s special removed!"),   setattr(opp, "special_removed", True)),
            "Hex":           lambda: (log.append(f"  → {opp.name}'s ATK set to 1!"),      setattr(opp, "atk_hexed", True)),
        }
        if sp in damage_effects:
            damage_effects[sp]()
        elif sp in control_effects:
            if opp.control_immune:
                log.append(f"  → {opp.name} immune to control (Robot passive).")
            else:
                control_effects[sp]()
        else:
            self._deal(opp, 2, log)
        return log, False

    def _deal(self, opp, dmg, log):
        if dmg > 0:
            opp.hp -= dmg
            log.append(f"  → {dmg} dmg → {opp.name} HP:{opp.hp}")
        else:
            log.append("  → MISS! No damage.")

    def _sp_cannonball(self, opp, immune):
        log = [f"  {self.name}: Cannonball!"]
        if random.random() < 0.5:
            opp.hp -= 4
            log.append(f"  → HIT! 4 dmg → {opp.name} HP:{opp.hp}")
        else:
            log.append("  → MISS! No damage.")
        self._wizard_copy(opp)
        return log, False

    def _sp_transform(self, opp, immune):
        log = [f"  {self.name}: Transform!"]
        if not self.transformed:
            self.atk, self.def_, self.spd = 5, 3, 5
            self.transformed = True
            self.hp += 3
            log.append(f"  → Stats permanently → ATK:5 DEF:3 SPD:5 | Heals 3 HP (HP:{self.hp})")
        else:
            log.append("  → Already transformed.")
        self._wizard_copy(opp)
        return log, False

    def _sp_drag_under(self, opp, immune):
        log = [f"  {self.name}: Drag Under!"]
        if opp.control_immune:
            return log + self._immune_msg(opp), False
        opp.special_removed = True
        opp.atk = max(1, opp.atk - 2)
        log.append(f"  → {opp.name}'s special removed + ATK –2 (now {opp.atk})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_ancient_curse(self, opp, immune):
        log = [f"  {self.name}: Ancient Curse!"]
        if opp.control_immune:
            return log + self._immune_msg(opp), False
        opp.passive_disabled = 3
        log.append(f"  → {opp.name}'s passive disabled for 3 rounds!")
        self._wizard_copy(opp)
        return log, False

    def _sp_hex(self, opp, immune):
        log = [f"  {self.name}: Hex!"]
        opp.hp -= 2
        log.append(f"  → Hex bolt: 2 dmg → {opp.name} HP:{opp.hp}")
        if opp.control_immune:
            return log + self._immune_msg(opp), False
        opp.atk_hexed  = True
        opp.def_       = max(0, opp.def_ - 1)
        self.atk      += 2            # Witch absorbs the stolen power
        log.append(f"  → {opp.name}'s ATK set to 1, DEF –1 (now {opp.def_})!")
        log.append(f"  → Witch absorbs the curse energy: ATK +2 (now {self.atk})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_engulf(self, opp, immune):
        log = [f"  {self.name}: Engulf!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.def_ = max(0, opp.def_ - 2)
            log.append(f"  → Armor dissolved — {opp.name} DEF -2 (now {opp.def_})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_quagmire(self, opp, immune):
        log = [f"  {self.name}: Quagmire!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        opp.poison_rounds    = max(opp.poison_rounds, 3)
        opp.poison_per_round = max(opp.poison_per_round, 2)
        log.append(f"  → Bog poison: 2 dmg/round × 3!")
        if not immune:
            opp.spd = max(1, opp.spd - 2)
            log.append(f"  → {opp.name} mired — SPD -2 (now {opp.spd})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_fire_breath(self, opp, immune):
        log = [f"  {self.name}: Fire Breath!"]
        opp.hp -= 3
        log.append(f"  → 3 unblockable dmg → {opp.name} HP:{opp.hp}")
        opp.poison_rounds    = max(opp.poison_rounds, 3)
        opp.poison_per_round = max(opp.poison_per_round, 1)
        log.append(f"  → Burns! 1 dmg/round × 3!")
        self._wizard_copy(opp)
        return log, False

    def _sp_lancer_charge(self, opp, immune):
        log = [f"  {self.name}: Lancer Charge!"]
        if opp.amulet_active:
            log += _amulet_absorb(opp, self)
        else:
            opp.hp -= 4
            log.append(f"  → 4 dmg (ignores DEF) → {opp.name} HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_frag_out(self, opp, immune):
        log = [f"  {self.name}: Frag Out!"]
        opp.hp -= 3
        log.append(f"  → 3 unblockable dmg → {opp.name} HP:{opp.hp}")
        opp.poison_rounds    = max(opp.poison_rounds, 2)
        opp.poison_per_round = max(opp.poison_per_round, 1)
        log.append(f"  → Shrapnel: 1 dmg/round × 2!")
        self._wizard_copy(opp)
        return log, False

    def _sp_haunt(self, opp, immune):
        log = [f"  {self.name}: Haunt!"]
        opp.hp -= 3
        log.append(f"  → 3 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.passive_disabled = max(opp.passive_disabled, 3)
            log.append(f"  → {opp.name} haunted — passive disabled 3 rounds!")
        self._wizard_copy(opp)
        return log, False

    def _sp_thunderclap(self, opp, immune):
        log = [f"  {self.name}: Thunderclap!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.def_ = max(0, opp.def_ - 2)
            log.append(f"  → Concussed! {opp.name} DEF -2 (now {opp.def_})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_blizzard(self, opp, immune):
        log = [f"  {self.name}: Blizzard!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.spd = max(1, opp.spd - 2)
            log.append(f"  → Frozen — {opp.name} SPD -2 (now {opp.spd})!")
        opp.poison_rounds    = max(opp.poison_rounds, 2)
        opp.poison_per_round = max(opp.poison_per_round, 1)
        log.append(f"  → Frostbite: 1 dmg/round × 2!")
        self._wizard_copy(opp)
        return log, False

    def _sp_talon_rake(self, opp, immune):
        log = [f"  {self.name}: Talon Rake!"]
        opp.hp -= 4
        log.append(f"  → 4 unblockable dmg → {opp.name} HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_gore(self, opp, immune):
        log = [f"  {self.name}: Gore!"]
        opp.hp -= 4
        log.append(f"  → 4 dmg → {opp.name} HP:{opp.hp}")
        if opp.hp < 5:
            self.hp += 2
            log.append(f"  → Finishing blow! {self.name} heals 2 HP (HP:{self.hp})")
        self._wizard_copy(opp)
        return log, False

    def _sp_possession(self, opp, immune):
        log = [f"  {self.name}: Possession!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.skip_turn = True
            log.append(f"  → {opp.name} possessed — skips next turn!")
        self._wizard_copy(opp)
        return log, False

    def _sp_psychic_assault(self, opp, immune):
        log = [f"  {self.name}: Psychic Assault!"]
        opp.hp -= 4
        log.append(f"  → 4 unblockable dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.passive_disabled = max(opp.passive_disabled, 3)
            log.append(f"  → Mind shattered — {opp.name} passive disabled 3 rounds!")
        self._wizard_copy(opp)
        return log, False

    def _sp_pillage(self, opp, immune):
        log = [f"  {self.name}: Pillage!"]
        opp.hp -= 3
        log.append(f"  → 3 dmg → {opp.name} HP:{opp.hp}")
        if opp.item:
            if immune:
                log.append(f"  → {opp.name} resists item theft (Robot passive).")
            else:
                stolen = opp.item
                opp.item  = None
                self.item = stolen
                log.append(f"  → {opp.name}'s {stolen.name} stolen!")
        self._wizard_copy(opp)
        return log, False

    def _sp_boulder_throw(self, opp, immune):
        log = [f"  {self.name}: Boulder Throw!"]
        if opp.amulet_active:
            log += _amulet_absorb(opp, self)
        else:
            opp.hp -= 4
            log.append(f"  → 4 unblockable dmg → {opp.name} HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_hellfire_bite(self, opp, immune):
        log = [f"  {self.name}: Hellfire Bite!"]
        opp.hp -= 3
        log.append(f"  → 3 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.passive_disabled = max(opp.passive_disabled, 2)
            log.append(f"  → {opp.name} passive disabled 2 rounds!")
        opp.poison_rounds    = max(opp.poison_rounds, 3)
        opp.poison_per_round = max(opp.poison_per_round, 1)
        log.append(f"  → Hellfire: 1 dmg/round × 3!")
        self._wizard_copy(opp)
        return log, False

    def _sp_acid_spit(self, opp, immune):
        log = [f"  {self.name}: Acid Spit!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.def_ = max(0, opp.def_ - 2)
            log.append(f"  → Armour melted — {opp.name} DEF -2 (now {opp.def_})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_full_gaze(self, opp, immune):
        log = [f"  {self.name}: Full Gaze!"]
        if not immune:
            opp.def_ = max(0, opp.def_ - 2)
            opp.spd  = max(1, opp.spd  - 1)
            opp.skip_turn = True
            log.append(f"  → {opp.name} petrified! DEF -2 (now {opp.def_}), "
                       f"SPD -1 (now {opp.spd}), skips next turn!")
        else:
            log += self._immune_msg(opp)
        self._wizard_copy(opp)
        return log, False

    def _sp_chest_pound(self, opp, immune):
        log = [f"  {self.name}: Chest Pound!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.skip_turn = True
            log.append(f"  → {opp.name} intimidated — skips next turn!")
        self._wizard_copy(opp)
        return log, False

    def _sp_tail_sweep(self, opp, immune):
        log = [f"  {self.name}: Tail Sweep!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.skip_turn = True
            log.append(f"  → {opp.name} knocked down — skips next turn!")
        self._wizard_copy(opp)
        return log, False

    def _sp_infectious_bite(self, opp, immune):
        log = [f"  {self.name}: Infectious Bite!"]
        opp.hp -= 2
        log.append(f"  → 2 dmg → {opp.name} HP:{opp.hp}")
        if not immune:
            opp.atk  = max(1, opp.atk  - 1)
            opp.def_ = max(0, opp.def_ - 1)
            log.append(f"  → Infected! {opp.name} ATK -1 (now {opp.atk}), DEF -1 (now {opp.def_})!")
        self._wizard_copy(opp)
        return log, False

    def _sp_horn_pierce(self, opp, immune):
        log = [f"  {self.name}: Horn Pierce!"]
        opp.hp -= 4
        log.append(f"  → 4 unblockable dmg → {opp.name} HP:{opp.hp}")
        self._wizard_copy(opp)
        return log, False

    def _sp_pot_of_gold(self, opp, immune):
        log = [f"  {self.name}: Pot of Gold!"]
        self.hp += 2
        log.append(f"  → {self.name} heals 2 HP (HP:{self.hp})!")
        if not immune:
            opp.skip_turn = True
            log.append(f"  → {opp.name} distracted by gold — skips next turn!")
        self._wizard_copy(opp)
        return log, False

    def _wizard_copy(self, opponent):
        if opponent.name == "Wizard" and opponent.passive_ok and self.name != "Robot":
            opponent.copied_special = {
                "Godzilla": "Atomic Breath", "Ninja":    "Shadow Strike",
                "Vampire":  "Mesmerize",     "Robot":    "Overclock",
                "Wizard":   "Counterspell",  "Pirate":   "Cannonball",
                "Werewolf": "Transform",     "Kraken":   "Drag Under",
                "Mummy":    "Ancient Curse", "Witch":    "Hex",
                "Slime":    "Engulf",        "Swamp Monster": "Quagmire",
                "Dragon":   "Fire Breath",   "Knight":   "Lancer Charge",
                "Marine":   "Frag Out",      "Ghost":    "Haunt",
                "Sasquatch":"Thunderclap",   "Yeti":     "Blizzard",
                "Griffin":  "Talon Rake",    "Minotaur": "Gore",
                "Possessed Doll": "Possession", "Cthulhu": "Psychic Assault",
                "Orc":      "Pillage",       "Ogre":     "Boulder Throw",
                "Cerberus": "Hellfire Bite", "Alien":    "Acid Spit",
                "Medusa":   "Full Gaze",     "Giant Ape":"Chest Pound",
                "Giant Lizard": "Tail Sweep","Zombie":   "Infectious Bite",
                "Unicorn":  "Horn Pierce",   "Leprechaun":"Pot of Gold",
            }.get(self.name)

    # ── Display ──────────────────────────────────────────────────────────────

    def status_line(self):
        tags = []
        if self.skip_turn:             tags.append("skip-turn")
        if self.passive_disabled > 0:  tags.append(f"passive-off({self.passive_disabled}r)")
        if self.special_removed:       tags.append("no-special")
        if self.atk_hexed:             tags.append("ATK=1")
        if self.transformed:           tags.append("transformed")
        if self.copied_special:        tags.append(f"copied:{self.copied_special}")
        if self.poison_rounds > 0:     tags.append(f"poison({self.poison_rounds}r)")
        if self.amulet_active:         tags.append("amulet")
        if self.item:                  tags.append(f"item:{self.item.name}")
        tag_str = f" [{', '.join(tags)}]" if tags else ""
        return (f"  {self.name:10s} HP:{self.hp:2d}  "
                f"ATK:{self.effective_atk()} DEF:{self.def_} SPD:{self.spd}{tag_str}")


# ─── AI & input ──────────────────────────────────────────────────────────────

def ai_choose(fighter, opponent):
    if fighter.skip_turn:
        return "Defend"
    # Item logic
    if fighter.item:
        allowed, _ = fighter.item.can_use(fighter)
        if allowed:
            nm = fighter.item.name
            if fighter.hp <= 4 and nm in {"Health Potion", "Magic Amulet"}:
                return "Item"
            if nm in {"Rage Tonic", "Speed Boots"}:   # always use permanent buffs asap
                return "Item"
            if fighter.hp >= 6 and nm in {"Iron Sword", "Cannon", "Poison Dagger"}:
                if random.random() < 0.4:
                    return "Item"
            if random.random() < 0.12:
                return "Item"
    if not fighter.special_removed and fighter.hp <= 4:
        return "Special"
    w = [50, 30, 0] if fighter.special_removed else [50, 30, 20]
    return random.choices(["Attack", "Defend", "Special"], weights=w)[0]


def human_choose(fighter):
    item_hint = f" / [I]{fighter.item.name}" if fighter.item else ""
    while True:
        raw = getpass.getpass(
            f"  {fighter.name} [A]ttack / [D]efend / [S]pecial{item_hint}: "
        ).strip().upper()
        if raw in ("A", "ATTACK"):            return "Attack"
        if raw in ("D", "DEFEND"):            return "Defend"
        if raw in ("S", "SPECIAL"):           return "Special"
        if raw in ("I", "ITEM") and fighter.item: return "Item"
        opts = "A, D, S" + (", I" if fighter.item else "")
        print(f"  Invalid — type {opts}.")


# ─── Match ───────────────────────────────────────────────────────────────────

class Match:
    def __init__(self, f1, f2, p1_human=False, p2_human=False, verbose=True, item_pool=None):
        self.f1        = f1
        self.f2        = f2
        self.p1_human  = p1_human
        self.p2_human  = p2_human
        self.verbose   = verbose
        self.item_pool = item_pool if item_pool is not None else ITEM_POOL
        self.rounds    = 0

    def _p(self, line):
        if self.verbose:
            print(line)

    def run(self, gauntlet_mode=False):
        if not gauntlet_mode:
            self.f1.reset_for_match()
            self.f2.reset_for_match()
        self.rounds = 0

        self._p(f"\n{'='*58}")
        if gauntlet_mode:
            self._p(f"  BATTLE: {self.f1.name} (HP:{self.f1.hp}) vs {self.f2.name} (HP:{self.f2.hp})")
        else:
            self._p(f"  MATCH: {self.f1.name} vs {self.f2.name}")
        self._p(f"{'='*58}")

        for f, opp in ((self.f1, self.f2), (self.f2, self.f1)):
            for line in f.apply_match_start(opp):
                self._p(line)

        if not gauntlet_mode:
            # Deal items
            for f in (self.f1, self.f2):
                usable = [i for i in self.item_pool if i.can_use(f)[0]]
                if usable:
                    f.item = random.choice(usable)
                    self._p(f"  {f.name} draws item: {f.item.name}!")
        else:
            for f in (self.f1, self.f2):
                if f.item:
                    self._p(f"  {f.name} has item: {f.item.name}!")

        while self.f1.hp > 0 and self.f2.hp > 0 and self.rounds < 50:
            self.rounds += 1
            self._round()

        if self.rounds >= 50 and self.f1.hp > 0 and self.f2.hp > 0:
            self._p("  [Draw — match timeout after 50 rounds]")
            winner = self.f1 if self.f1.hp >= self.f2.hp else self.f2
        else:
            winner = self.f1 if self.f1.hp > 0 else self.f2

        loser = self.f2 if winner is self.f1 else self.f1
        self._p(f"\n  WINNER: {winner.name}!  HP remaining: {winner.hp}  (rounds: {self.rounds})")
        self._p(f"  {winner.name} defeated {loser.name} with {winner.hp} HP to spare.")
        self._p(f"{'='*58}\n")
        result = {
            "winner":    winner.name,
            "loser":     loser.name,
            "rounds":    self.rounds,
            "winner_hp": winner.hp,
        }
        return winner, result

    def _round(self):
        f1, f2 = self.f1, self.f2
        self._p(f"\n--- Round {self.rounds} ---")
        self._p(f1.status_line())
        self._p(f2.status_line())
        # Cerberus pack instinct triggers when opponent drops to ≤5 HP
        for f, opp in ((f1, f2), (f2, f1)):
            if (f.name == "Cerberus" and f.passive_ok
                    and not f.cerberus_triggered and opp.hp <= 5 and opp.hp > 0):
                f.atk += 2
                f.cerberus_triggered = True
                self._p(f"  Cerberus senses weakness — ATK +2 (now {f.atk})!")

        a1 = self._get_action(f1, self.p1_human)
        a2 = self._get_action(f2, self.p2_human)

        if f1.skip_turn:
            f1.skip_turn = False; a1 = "Defend"
            self._p(f"  {f1.name} is mesmerized → forced Defend!")
        if f2.skip_turn:
            f2.skip_turn = False; a2 = "Defend"
            self._p(f"  {f2.name} is mesmerized → forced Defend!")

        self._p(f"  {f1.name}: {a1}  |  {f2.name}: {a2}")

        f1.vanish_this_round = False
        f2.vanish_this_round = False
        f1.overclock_pending = False
        f2.overclock_pending = False

        self._resolve(f1, a1, f2, a2)
        self._end_of_round()

    def _get_action(self, fighter, is_human):
        if fighter.skip_turn:
            return "Defend"
        return human_choose(fighter) if is_human else ai_choose(fighter, self.f2 if fighter is self.f1 else self.f1)

    # ── Resolution ───────────────────────────────────────────────────────────

    def _resolve(self, f1, a1, f2, a2):
        combo = (a1, a2)

        if combo == ("Defend", "Defend"):
            self._p("  Both defend — nothing happens.")

        elif combo == ("Attack", "Defend"):
            self._p(f"  {f1.name} attacks but {f2.name} blocks — 0 damage!")
            self._witch_trap(f2, f1)

        elif combo == ("Defend", "Attack"):
            self._p(f"  {f2.name} attacks but {f1.name} blocks — 0 damage!")
            self._witch_trap(f1, f2)

        elif combo == ("Attack", "Attack"):
            self._atk_vs_atk(f1, f2)

        # ── Special combos ───────────────────────────────────────────────────
        elif combo == ("Special", "Defend"):
            for l in f1.do_special(f2)[0]: self._p(l)
            self._handle_overclock(f1, f2)

        elif combo == ("Defend", "Special"):
            for l in f2.do_special(f1)[0]: self._p(l)
            self._handle_overclock(f2, f1)

        elif combo == ("Special", "Attack"):
            log, _ = f1.do_special(f2)
            for l in log: self._p(l)
            if f1.vanish_this_round:
                self._p(f"  {f1.name} vanished — {f2.name}'s attack misses!")
            elif f1.hp > 0 and f2.hp > 0:
                self._atk_lands(f2, f1)
            self._witch_trap(f1, f2)
            self._handle_overclock(f1, f2)

        elif combo == ("Attack", "Special"):
            log, _ = f2.do_special(f1)
            for l in log: self._p(l)
            if f2.vanish_this_round:
                self._p(f"  {f2.name} vanished — {f1.name}'s attack misses!")
            elif f1.hp > 0 and f2.hp > 0:
                self._atk_lands(f1, f2)
            self._witch_trap(f2, f1)
            self._handle_overclock(f2, f1)

        elif combo == ("Special", "Special"):
            spd1, spd2 = f1.effective_spd(f2), f2.effective_spd(f1)
            first, second = (f1, f2) if spd1 >= spd2 else (f2, f1)
            log1, cancelled = first.do_special(second, opp_used_special=True)
            for l in log1: self._p(l)
            if cancelled:
                self._p(f"  {second.name}'s special was counterspelled!")
            elif second.hp > 0 and first.hp > 0:
                log2, _ = second.do_special(first, opp_used_special=True)
                for l in log2: self._p(l)
            self._handle_overclock(f1, f2)
            self._handle_overclock(f2, f1)

        # ── Item combos ──────────────────────────────────────────────────────
        elif a1 == "Item" or a2 == "Item":
            self._resolve_item_combo(f1, a1, f2, a2)

    def _exec_active(self, actor, action, target, opp_used_special=False):
        """Execute a Special or Item action. Returns (log, cancelled)."""
        if action == "Special":
            return actor.do_special(target, opp_used_special=opp_used_special)
        # Item
        if actor.item:
            log = actor.item.use(actor, target)
            actor.item = None
            return log, False
        return [f"  {actor.name} has no item!"], False

    def _resolve_item_combo(self, f1, a1, f2, a2):
        """Handle any combo where at least one fighter uses an Item."""
        # Treat Item like Special for SPD ordering; Counterspell doesn't cancel items
        active1 = a1 in ("Item", "Special")
        active2 = a2 in ("Item", "Special")

        if active1 and active2:
            spd1, spd2 = f1.effective_spd(f2), f2.effective_spd(f1)
            first, fa, second, sa = (f1, a1, f2, a2) if spd1 >= spd2 else (f2, a2, f1, a1)
            log1, cancelled = self._exec_active(first, fa, second, opp_used_special=(sa == "Special"))
            for l in log1: self._p(l)
            # Items can't be counterspelled
            if cancelled and sa == "Special":
                self._p(f"  {second.name}'s special was counterspelled!")
            elif second.hp > 0 and first.hp > 0:
                log2, _ = self._exec_active(second, sa, first, opp_used_special=(fa == "Special"))
                for l in log2: self._p(l)
            self._handle_overclock(f1, f2)
            self._handle_overclock(f2, f1)

        elif active1 and a2 == "Attack":
            # f1 active, f2 attacks
            log, _ = self._exec_active(f1, a1, f2)
            for l in log: self._p(l)
            if f1.vanish_this_round:
                self._p(f"  {f1.name} vanished — {f2.name}'s attack misses!")
            elif f1.amulet_active and f1.hp > 0:
                for l in _amulet_absorb(f1, f2): self._p(l)
            elif f1.hp > 0 and f2.hp > 0:
                self._atk_lands(f2, f1)
            self._witch_trap(f1, f2)
            if a1 == "Special": self._handle_overclock(f1, f2)

        elif a1 == "Attack" and active2:
            # f2 active, f1 attacks
            log, _ = self._exec_active(f2, a2, f1)
            for l in log: self._p(l)
            if f2.vanish_this_round:
                self._p(f"  {f2.name} vanished — {f1.name}'s attack misses!")
            elif f2.amulet_active and f2.hp > 0:
                for l in _amulet_absorb(f2, f1): self._p(l)
            elif f1.hp > 0 and f2.hp > 0:
                self._atk_lands(f1, f2)
            self._witch_trap(f2, f1)
            if a2 == "Special": self._handle_overclock(f2, f1)

        elif active1 and a2 == "Defend":
            log, _ = self._exec_active(f1, a1, f2)
            for l in log: self._p(l)
            if a1 == "Special": self._handle_overclock(f1, f2)

        elif a1 == "Defend" and active2:
            log, _ = self._exec_active(f2, a2, f1)
            for l in log: self._p(l)
            if a2 == "Special": self._handle_overclock(f2, f1)

    # ── Combat helpers ───────────────────────────────────────────────────────

    def _atk_vs_atk(self, f1, f2):
        atk1, atk2 = f1.effective_atk(), f2.effective_atk()
        spd1, spd2 = f1.effective_spd(f2), f2.effective_spd(f1)

        if atk1 > atk2 or (atk1 == atk2 and spd1 >= spd2):
            winner, loser = f1, f2
        else:
            winner, loser = f2, f1

        # Ogre immunity: weak attackers bounce off
        if loser.name == "Ogre" and loser.passive_ok and winner.effective_atk() <= 3:
            self._p(f"  Clash! {winner.name}'s attack bounces off {loser.name}! (Thick Skin — 0 dmg)")
            self._witch_trap(f1, f2)
            self._witch_trap(f2, f1)
            return

        if self._try_ninja_dodge(loser, winner):
            self._witch_trap(f1, f2); self._witch_trap(f2, f1)
            return
        if self._try_ghost_phase(loser, winner):
            self._witch_trap(f1, f2); self._witch_trap(f2, f1)
            return
        if self._try_leprechaun_luck(loser, winner):
            self._witch_trap(f1, f2); self._witch_trap(f2, f1)
            return

        self._witch_trap(f1, f2)
        self._witch_trap(f2, f1)

        dmg = winner.calc_damage(loser)
        if winner.name == "Marine" and winner.passive_ok:
            dmg += 1
        if winner.dive_bomb_active and winner.passive_ok:
            dmg += 2
            winner.dive_bomb_active = False
            self._p(f"  {winner.name} dive bombs!")
        if loser.amulet_active:
            for l in _amulet_absorb(loser, winner): self._p(l)
        else:
            loser.hp -= dmg
            self._p(f"  Clash! {winner.name} wins → {dmg} dmg → {loser.name} HP:{loser.hp}")
            self._on_hit(winner, loser, dmg)

    def _atk_lands(self, attacker, defender):
        if defender.name == "Ogre" and defender.passive_ok and attacker.effective_atk() <= 3:
            self._p(f"  {attacker.name}'s attack bounces off {defender.name}! (Thick Skin — 0 dmg)")
            return
        if self._try_ninja_dodge(defender, attacker):
            return
        if self._try_ghost_phase(defender, attacker):
            return
        if self._try_leprechaun_luck(defender, attacker):
            return
        if defender.amulet_active:
            for l in _amulet_absorb(defender, attacker): self._p(l)
            return
        dmg = attacker.calc_damage(defender)
        if attacker.dive_bomb_active and attacker.passive_ok:
            dmg += 2
            attacker.dive_bomb_active = False
            self._p(f"  {attacker.name} dive bombs!")
        defender.hp -= dmg
        self._p(f"  {attacker.name} attacks → {dmg} dmg → {defender.name} HP:{defender.hp}")
        self._on_hit(attacker, defender, dmg)

    def _on_hit(self, attacker, defender, dmg):
        if dmg <= 0:
            return
        if attacker.name == "Vampire" and attacker.passive_ok:
            attacker.hp += 1
            self._p(f"  Vampire heals 1 (HP:{attacker.hp})")
        if defender.name == "Werewolf" and defender.passive_ok and not defender.transformed:
            defender.atk  += 1
            defender.def_ += 1
            self._p(f"  Werewolf passive: ATK→{defender.atk} DEF→{defender.def_}")
        if attacker.name == "Yeti" and attacker.passive_ok:
            defender.spd = max(1, defender.spd - 1)
            attacker.frozen_grip_stacks += 1
            self._p(f"  Yeti Frozen Grip: {defender.name} SPD -1 (now {defender.spd})")
        if defender.name == "Possessed Doll" and defender.passive_ok:
            attacker.hp -= 1
            self._p(f"  Poltergeist! {attacker.name} takes 1 dmg back (HP:{attacker.hp})")
        if defender.name == "Orc" and defender.passive_ok:
            defender.atk += 1
            defender.spd += 1
            self._p(f"  Orc Battle Frenzy: ATK→{defender.atk} SPD→{defender.spd}")

    def _try_ninja_dodge(self, ninja, attacker):
        if attacker.name == "Minotaur" and attacker.passive_ok:
            return False
        if ninja.name == "Ninja" and ninja.dodge_next and not ninja.first_dodged and ninja.passive_ok:
            ninja.first_dodged = True
            ninja.dodge_next   = False
            self._p(f"  {ninja.name} auto-dodges! (Ninja passive)")
            return True
        return False

    def _try_ghost_phase(self, defender, attacker):
        if defender.name == "Ghost" and defender.passive_ok and random.random() < 0.5:
            self._p(f"  {attacker.name}'s attack phases through {defender.name}! (50% miss)")
            return True
        return False

    def _try_leprechaun_luck(self, defender, attacker):
        if defender.name == "Leprechaun" and defender.passive_ok and random.random() < (2/6):
            self._p(f"  {defender.name} lucks out — attack misses! (Lucky passive)")
            return True
        return False

    def _witch_trap(self, witch, attacker):
        if witch.name == "Witch" and witch.trap_active > 0 and witch.passive_ok:
            witch.trap_active -= 1
            attacker.hp -= 1
            left = f" ({witch.trap_active} left)" if witch.trap_active else ""
            self._p(f"  Witch trap! {attacker.name} takes 1 dmg (HP:{attacker.hp}){left}")

    def _handle_overclock(self, robot, opponent):
        if robot.overclock_pending and robot.hp > 0 and opponent.hp > 0:
            robot.overclock_pending = False
            self._p(f"  {robot.name} Overclock second action — attacks!")
            self._atk_lands(robot, opponent)

    def _end_of_round(self):
        f1, f2 = self.f1, self.f2
        for f, opp in ((f1, f2), (f2, f1)):
            # Mummy curse
            if f.name == "Mummy" and f.passive_ok and opp.hp > 0:
                opp.hp -= 1
                self._p(f"  Mummy curse: {opp.name} takes 1 dmg (HP:{opp.hp})")
            # Poison / burn / DoT (Alien is immune)
            if f.poison_rounds > 0 and f.hp > 0:
                if f.name == "Alien" and f.passive_ok:
                    f.poison_rounds = 0
                    self._p(f"  {f.name} shrugs off DoT (Xenobiology).")
                else:
                    f.hp -= f.poison_per_round
                    f.poison_rounds -= 1
                    left = f" ({f.poison_rounds}r left)" if f.poison_rounds else " (cleared)"
                    self._p(f"  DoT: {f.name} takes {f.poison_per_round} dmg (HP:{f.hp}){left}")
            # Regen (Slime, Unicorn)
            if f.regen_per_round > 0 and f.hp > 0:
                f.hp += f.regen_per_round
                self._p(f"  {f.name} regenerates {f.regen_per_round} HP (HP:{f.hp})")
            # Zombie second life
            if f.name == "Zombie" and not f.second_life_used and f.hp <= 0:
                f.hp = 1
                f.second_life_used = True
                self._p(f"  {f.name} refuses to die! Rises at 1 HP! (second life used)")
            # Passive disabled countdown
            if f.passive_disabled > 0:
                f.passive_disabled -= 1
                if f.passive_disabled == 0:
                    self._p(f"  {f.name}'s passive restored!")


# ─── Roster ──────────────────────────────────────────────────────────────────

def make_fighters(config=None):
    src = (config or {}).get("fighters")
    if not src:
        raise RuntimeError("No fighters found — make sure config.json is present.")
    return [Fighter(f["name"], f["atk"], f["def"], f["spd"], f.get("tags", [])) for f in src]


# ─── Tournament ──────────────────────────────────────────────────────────────

def run_tournament(verbose=True, config=None):
    fighters = make_fighters(config)
    bracket  = random.sample(fighters, 8)

    if verbose:
        print("\n" + "="*58)
        print("  MONSTER TOURNAMENT — 8-FIGHTER SINGLE ELIMINATION")
        print("="*58)
        print("\n  BRACKET:")
        for i in range(0, 8, 2):
            print(f"    [{i//2+1}] {bracket[i].name:12s} vs {bracket[i+1].name}")

    t_round    = 1
    field      = bracket[:]
    all_results = []

    while len(field) > 1:
        if verbose:
            print(f"\n{'='*58}")
            print(f"  TOURNAMENT ROUND {t_round}  ({len(field)} fighters remain)")
            print(f"{'='*58}")
        next_field = []
        for i in range(0, len(field), 2):
            m = Match(field[i], field[i+1], verbose=verbose, item_pool=ITEM_POOL)
            winner, result = m.run()
            if winner is None:
                winner = field[i] if field[i].hp >= field[i+1].hp else field[i+1]
                result["winner"] = winner.name
            all_results.append(result)
            next_field.append(winner)
        field = next_field
        t_round += 1

    champion = field[0].name
    if verbose:
        print(f"\n{'*'*58}")
        print(f"  CHAMPION: {champion}!")
        print(f"{'*'*58}\n")

    return champion, all_results


# ─── Multi-run stats ─────────────────────────────────────────────────────────

def run_many(n, export_path=None, config=None):
    all_names = [f.name for f in make_fighters(config)]
    stats = {name: {"tournament_wins": 0, "match_wins": 0, "match_losses": 0,
                    "hp_remaining_sum": 0, "rounds_sum": 0, "match_count": 0}
             for name in all_names}

    print(f"Running {n} tournament(s)...")
    for i in range(n):
        champion, results = run_tournament(verbose=(n == 1), config=config)
        stats[champion]["tournament_wins"] += 1
        for r in results:
            w, l = r["winner"], r["loser"]
            stats[w]["match_wins"]        += 1
            stats[w]["hp_remaining_sum"]  += r["winner_hp"]
            stats[w]["rounds_sum"]        += r["rounds"]
            stats[w]["match_count"]       += 1
            stats[l]["match_losses"]      += 1
            stats[l]["rounds_sum"]        += r["rounds"]
            stats[l]["match_count"]       += 1
        if n > 1 and (i + 1) % max(1, n // 10) == 0:
            print(f"  {i+1}/{n} done...")

    _print_summary(stats, n)
    if export_path:
        _write_csv(stats, n, export_path)
        print(f"\n  Results written to {export_path}")


def _print_summary(stats, total_runs):
    print(f"\n{'='*70}")
    print(f"  RESULTS SUMMARY  ({total_runs} tournament(s))")
    print(f"{'='*70}")
    print(f"  {'Fighter':<12} {'T.Wins':>7} {'T.Win%':>7} {'M.Win%':>8} {'AvgHP':>7} {'AvgRnds':>9}")
    print("  " + "-"*68)
    rows = []
    for name, s in stats.items():
        matches = s["match_wins"] + s["match_losses"]
        if not matches:
            continue
        t_pct   = s["tournament_wins"] / total_runs * 100
        m_pct   = s["match_wins"] / matches * 100
        avg_hp  = s["hp_remaining_sum"] / s["match_wins"] if s["match_wins"] else 0
        avg_rnd = s["rounds_sum"] / s["match_count"] if s["match_count"] else 0
        rows.append((name, s["tournament_wins"], t_pct, m_pct, avg_hp, avg_rnd))
    for name, tw, tp, mp, ah, ar in sorted(rows, key=lambda r: r[2], reverse=True):
        print(f"  {name:<12} {tw:>7d} {tp:>6.1f}% {mp:>7.1f}% {ah:>7.1f} {ar:>9.1f}")
    print()


def _write_csv(stats, total_runs, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fighter", "tournament_wins", "tournament_win_pct",
                    "match_wins", "match_losses", "match_win_pct",
                    "avg_hp_remaining", "avg_rounds_per_match"])
        for name, s in stats.items():
            matches = s["match_wins"] + s["match_losses"]
            if not matches:
                continue
            w.writerow([
                name,
                s["tournament_wins"],
                round(s["tournament_wins"] / total_runs * 100, 2),
                s["match_wins"], s["match_losses"],
                round(s["match_wins"] / matches * 100, 2),
                round(s["hp_remaining_sum"] / s["match_wins"], 2) if s["match_wins"] else 0,
                round(s["rounds_sum"] / s["match_count"], 2) if s["match_count"] else 0,
            ])


# ─── Gauntlet ────────────────────────────────────────────────────────────────

class GauntletPlayer:
    def __init__(self, name, bench, items, is_human=False):
        self.name     = name
        self.bench    = list(bench)   # fighters not yet fielded
        self.items    = list(items)   # items not yet assigned
        self.is_human = is_human

    def field_fighter(self, opponent, verbose=False, shared_pool=None):
        """Pick a fighter from bench, optionally assign an item, return it ready."""
        if shared_pool is not None:
            self._discard_unusable(shared_pool, verbose)
        fighter = self._pick_fighter(opponent)
        fighter.reset_for_match()
        item = self._pick_item(fighter, opponent, shared_pool)
        if item:
            fighter.item = item
            self.items.remove(item)
        self.bench.remove(fighter)
        if verbose:
            item_str = f" with {item.name}" if item else ""
            opp_str  = f" vs {opponent.name} (HP:{opponent.hp})" if opponent else ""
            print(f"  {self.name} fields {fighter.name}{item_str}{opp_str}.")
        return fighter

    def _discard_unusable(self, shared_pool, verbose=False):
        """Discard items no remaining bench fighter can use."""
        if self.is_human:
            self._human_discard(shared_pool, verbose)
            return
        to_discard = [i for i in self.items
                      if not any(i.can_use(f)[0] for f in self.bench)]
        for item in to_discard:
            self.items.remove(item)
            shared_pool.append(item)
            if verbose:
                print(f"  {self.name} discards unusable {item.name} to the pool.")

    def _human_discard(self, shared_pool, verbose):
        unusable = [i for i in self.items
                    if not any(i.can_use(f)[0] for f in self.bench)]
        if not self.items:
            return
        print(f"\n  {self.name} — your items: {', '.join(i.name for i in self.items)}")
        if unusable:
            print(f"  (Unusable by remaining bench: {', '.join(i.name for i in unusable)})")
        raw = input("  Discard which items? Enter names separated by commas, or press Enter to keep all: ").strip()
        if not raw:
            return
        to_discard_names = {n.strip().lower() for n in raw.split(",")}
        for item in list(self.items):
            if item.name.lower() in to_discard_names:
                self.items.remove(item)
                shared_pool.append(item)
                print(f"  Discarded {item.name}.")

    def _pick_fighter(self, opponent):
        if not self.is_human:
            return random.choice(self.bench)
        print(f"\n  {self.name} — choose your next fighter:")
        for i, f in enumerate(self.bench, 1):
            print(f"  {i}. {f.name:10s}  ATK:{f.base_atk} DEF:{f.base_def} SPD:{f.base_spd}  HP:10")
        while True:
            try:
                n = int(input(f"  Pick (1-{len(self.bench)}): ")) - 1
                if 0 <= n < len(self.bench):
                    return self.bench[n]
            except (ValueError, EOFError):
                pass
            print("  Invalid.")

    def _pick_item(self, fighter, opponent, shared_pool=None):
        usable = [i for i in self.items if i.can_use(fighter)[0]]
        if not usable:
            return None
        if not self.is_human:
            bonus = [i for i in usable if i.can_use(fighter)[1]]
            return random.choice(bonus if bonus else usable)
        print(f"\n  Assign an item to {fighter.name}? (items remaining: {len(self.items)})")
        for i, item in enumerate(usable, 1):
            _, bon = item.can_use(fighter)
            print(f"  {i}. {item.name}" + (" ★ bonus!" if bon else ""))
        print(f"  {len(usable) + 1}. No item")
        while True:
            try:
                n = int(input(f"  Pick (1-{len(usable)+1}): ")) - 1
                if n == len(usable):
                    return None
                if 0 <= n < len(usable):
                    return usable[n]
            except (ValueError, EOFError):
                pass
            print("  Invalid.")


def deal_hands(config):
    """Deal fighters and items to 2 players. Returns (p1f, p1i, p2f, p2i, shared_pool)."""
    gcfg = (config or {}).get("gauntlet", {})
    n_f  = gcfg.get("fighters_per_hand", 3)
    n_i  = gcfg.get("items_per_hand", 2)

    all_fighters = make_fighters(config)
    random.shuffle(all_fighters)
    p1_fighters = all_fighters[:n_f]
    p2_fighters = all_fighters[n_f : n_f * 2]

    pool = ITEM_POOL[:]
    random.shuffle(pool)
    p1_items   = pool[:n_i]
    p2_items   = pool[n_i : n_i * 2]
    shared     = pool[n_i * 2:]        # remaining items drawn during the gauntlet

    return p1_fighters, p1_items, p2_fighters, p2_items, shared


def run_gauntlet(p1, p2, verbose=True, shared_pool=None, config=None):
    """Run one full gauntlet. Returns (winner_player, winning_fighter, match_results)."""
    if shared_pool is None:
        shared_pool = []
    gcfg        = (config or {}).get("gauntlet", {})
    draw_per_battle = gcfg.get("items_drawn_per_battle", 1)

    def _p(s):
        if verbose: print(s)

    _p(f"\n{'='*58}")
    _p(f"  GAUNTLET: {p1.name}  [{' | '.join(f.name for f in p1.bench)}]")
    _p(f"       vs   {p2.name}  [{' | '.join(f.name for f in p2.bench)}]")
    _p(f"  Item pool: {len(shared_pool)} cards remaining")
    _p(f"{'='*58}")

    match_results   = []
    battle_num      = 0
    gauntlet_winner = None
    winning_fighter = None

    f1 = p1.field_fighter(opponent=None, verbose=verbose, shared_pool=None)
    f2 = p2.field_fighter(opponent=None, verbose=verbose, shared_pool=None)

    while True:
        battle_num += 1
        _p(f"\n  ── Battle {battle_num} ──")
        m = Match(f1, f2, p1_human=p1.is_human, p2_human=p2.is_human,
                  verbose=verbose, item_pool=ITEM_POOL)
        winner_f, result = m.run(gauntlet_mode=True)
        match_results.append(result)

        if winner_f is f1:
            winner_p, loser_p, surviving = p1, p2, f1
        else:
            winner_p, loser_p, surviving = p2, p1, f2

        # Post-battle item draw
        for _ in range(draw_per_battle):
            for p in (p1, p2):
                if shared_pool:
                    drawn = shared_pool.pop(0)
                    p.items.append(drawn)
                    _p(f"  {p.name} draws {drawn.name} from the pool!")

        if not loser_p.bench:
            gauntlet_winner = winner_p
            winning_fighter = surviving
            _p(f"\n  {loser_p.name} is out of fighters!")
            break

        surviving.partial_reset_for_gauntlet()
        new_f = loser_p.field_fighter(opponent=surviving, verbose=verbose, shared_pool=shared_pool)

        if winner_p is p1:
            f1, f2 = surviving, new_f
        else:
            f1, f2 = new_f, surviving

    _p(f"\n{'*'*58}")
    _p(f"  GAUNTLET WINNER: {gauntlet_winner.name}!")
    _p(f"  {winning_fighter.name} stands last with {winning_fighter.hp} HP!")
    _p(f"{'*'*58}\n")
    return gauntlet_winner, winning_fighter, match_results


def simulate_gauntlets(n, config=None, export_path=None):
    all_names = [f.name for f in make_fighters(config)]
    stats = {name: {
        "team_wins": 0, "gauntlet_wins": 0,
        "match_wins": 0, "match_losses": 0,
        "times_drafted": 0, "hp_sum": 0,
        "rounds_sum": 0, "match_count": 0,
    } for name in all_names}

    print(f"Simulating {n} gauntlet(s)...")
    for i in range(n):
        p1f, p1i, p2f, p2i, shared = deal_hands(config)
        p1_names = [f.name for f in p1f]
        p2_names = [f.name for f in p2f]
        for name in p1_names + p2_names:
            stats[name]["times_drafted"] += 1

        p1 = GauntletPlayer("P1", p1f, p1i)
        p2 = GauntletPlayer("P2", p2f, p2i)

        winner_p, wf, results = run_gauntlet(p1, p2, verbose=(n == 1),
                                              shared_pool=shared, config=config)

        winning_team = p1_names if winner_p is p1 else p2_names
        for name in winning_team:
            stats[name]["team_wins"] += 1
        stats[wf.name]["gauntlet_wins"] += 1

        for r in results:
            w, l = r["winner"], r["loser"]
            if w in stats:
                stats[w]["match_wins"]  += 1
                stats[w]["hp_sum"]      += r["winner_hp"]
                stats[w]["rounds_sum"]  += r["rounds"]
                stats[w]["match_count"] += 1
            if l in stats:
                stats[l]["match_losses"] += 1
                stats[l]["rounds_sum"]   += r["rounds"]
                stats[l]["match_count"]  += 1

        if n > 1 and (i + 1) % max(1, n // 10) == 0:
            print(f"  {i+1}/{n} done...")

    _print_gauntlet_summary(stats, n)
    if export_path:
        _write_gauntlet_csv(stats, n, export_path)
        print(f"\n  Results written to {export_path}")


def _print_gauntlet_summary(stats, n):
    print(f"\n{'='*72}")
    print(f"  GAUNTLET RESULTS  ({n} run(s))")
    print(f"{'='*72}")
    print(f"  {'Fighter':<12} {'Drafted':>8} {'M.Win%':>8} {'TeamWin%':>10} {'LastStand%':>11} {'AvgHP':>7}")
    print("  " + "-"*70)
    rows = []
    for name, s in stats.items():
        if not s["times_drafted"]:
            continue
        matches = s["match_wins"] + s["match_losses"]
        m_pct  = s["match_wins"] / matches * 100 if matches else 0
        tw_pct = s["team_wins"]     / s["times_drafted"] * 100
        ls_pct = s["gauntlet_wins"] / s["times_drafted"] * 100
        avg_hp = s["hp_sum"] / s["match_wins"] if s["match_wins"] else 0
        rows.append((name, s["times_drafted"], m_pct, tw_pct, ls_pct, avg_hp))
    for r in sorted(rows, key=lambda x: x[3], reverse=True):
        name, drafted, mp, twp, lsp, hp = r
        print(f"  {name:<12} {drafted:>8d} {mp:>7.1f}% {twp:>9.1f}% {lsp:>10.1f}% {hp:>7.1f}")
    print()


def _write_gauntlet_csv(stats, n, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fighter", "times_drafted", "match_wins", "match_losses",
                    "match_win_pct", "team_wins", "team_win_pct",
                    "gauntlet_last_stand", "last_stand_pct", "avg_hp_remaining"])
        for name, s in stats.items():
            if not s["times_drafted"]:
                continue
            matches = s["match_wins"] + s["match_losses"]
            w.writerow([
                name,
                s["times_drafted"],
                s["match_wins"], s["match_losses"],
                round(s["match_wins"] / matches * 100, 2) if matches else 0,
                s["team_wins"],
                round(s["team_wins"]     / s["times_drafted"] * 100, 2),
                s["gauntlet_wins"],
                round(s["gauntlet_wins"] / s["times_drafted"] * 100, 2),
                round(s["hp_sum"] / s["match_wins"], 2) if s["match_wins"] else 0,
            ])


# ─── Fighter selection ───────────────────────────────────────────────────────

def select_fighter(fighters, prompt):
    print("\n  Fighters:")
    for i, f in enumerate(fighters, 1):
        print(f"  {i:2d}. {f.name:10s}  ATK:{f.base_atk} DEF:{f.base_def} SPD:{f.base_spd}  HP:10")
    while True:
        try:
            n = int(input(f"  {prompt} (1–{len(fighters)}): ")) - 1
            if 0 <= n < len(fighters):
                return fighters[n]
        except (ValueError, EOFError):
            pass
        print("  Invalid — enter a number.")


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Monster Tournament playtesting simulator",
        epilog="Modes: pvp=Player vs Player  pve=Player vs AI  aivai=8-fighter tournament",
    )
    parser.add_argument("--mode",
                        choices=["pvp", "pve", "aivai", "gauntlet", "gauntlet-pve"],
                        default="aivai",
                        help="pvp | pve | aivai | gauntlet | gauntlet-pve (default: aivai)")
    parser.add_argument("--runs",   type=int, default=1, metavar="N",
                        help="number of tournaments to simulate (aivai only, default: 1)")
    parser.add_argument("--export", metavar="FILE", default=None,
                        help="write stats CSV to this path (e.g. results.csv)")
    parser.add_argument("--config", metavar="FILE", default=DEFAULT_CONFIG_PATH,
                        help=f"JSON config file (default: config.json)")
    args = parser.parse_args()

    # Load config and populate globals
    global ITEM_POOL
    try:
        config = load_config(args.config)
        ITEM_POOL = [Item(d) for d in config.get("items", [])]
    except FileNotFoundError:
        print(f"  Config not found: {args.config} — using built-in defaults.")
        config = None
        ITEM_POOL = []

    fighters = make_fighters(config)

    if args.mode == "aivai":
        if args.runs > 1 or args.export:
            run_many(args.runs, export_path=args.export, config=config)
        else:
            run_tournament(verbose=True, config=config)

    elif args.mode == "pvp":
        print("\n  === PLAYER VS PLAYER ===")
        f1 = select_fighter(fighters, "Player 1: pick your fighter")
        f2 = select_fighter(fighters, "Player 2: pick your fighter")
        Match(f1, f2, p1_human=True, p2_human=True, item_pool=ITEM_POOL).run()

    elif args.mode == "pve":
        print("\n  === PLAYER VS AI ===")
        f1 = select_fighter(fighters, "Pick your fighter")
        remaining = [f for f in fighters if f is not f1]
        f2 = random.choice(remaining)
        print(f"\n  AI opponent: {f2.name}  (ATK:{f2.base_atk} DEF:{f2.base_def} SPD:{f2.base_spd})")
        Match(f1, f2, p1_human=True, p2_human=False, item_pool=ITEM_POOL).run()

    elif args.mode == "gauntlet":
        if args.runs > 1 or args.export:
            simulate_gauntlets(args.runs, config=config, export_path=args.export)
        else:
            p1f, p1i, p2f, p2i, shared = deal_hands(config)
            p1 = GauntletPlayer("Player 1", p1f, p1i)
            p2 = GauntletPlayer("Player 2", p2f, p2i)
            run_gauntlet(p1, p2, verbose=True, shared_pool=shared, config=config)

    elif args.mode == "gauntlet-pve":
        p1f, p1i, p2f, p2i, shared = deal_hands(config)
        p1 = GauntletPlayer("Player", p1f, p1i, is_human=True)
        p2 = GauntletPlayer("AI",     p2f, p2i, is_human=False)
        run_gauntlet(p1, p2, verbose=True, shared_pool=shared, config=config)


if __name__ == "__main__":
    main()
