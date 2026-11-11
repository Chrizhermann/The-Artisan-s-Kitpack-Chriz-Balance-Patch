# Elementalist Druid — Redesign Design & Balance Spec

**Status:** fill-out draft. **Date:** 2026-06-16.
**Fork:** The Artisan's Kitpack — Chriz Balance Patch.

> **Recovered 2026-10-29** from an unreachable git blob (`4949c07`; it was never committed). Since then the
> Elementalist became Chris's **own separate mod**; this file moves to that repo once it exists. Decisions are
> now made pillar by pillar in conversation and recorded in the decision log below; Part B values are still
> Claude's suggestions unless the log says otherwise.

## Decision log

**2026-10-29 (Chris):**
- Kit name in game stays **Elementalist**; it **replaces** AK's Elementalist in the collection.
- **Four forms:** Fire, Earth, Water, Air.
- Identities: **Fire** = fire damage. **Earth** = physical protection and melee damage; little or no elemental
  damage (acid at most, undecided; no poison). **Water** = cold and/or healing. **Air** = speed and electricity.
- Look: **small form at low levels, big at high levels**. Every form must pass through doors (like the
  werewolf fix): big earth/air get own animation slots with `personal_space=3`.
- Balance target: a fun kit, neither under- nor overpowered; tune up or down once everything stands.
  AK's Shapeshifter and especially its high-level abilities (the Hivemaster's summoned creature) were too
  strong — **not a yardstick to match** (see B3).
- Elemental damage bonus (B0, +10 %/+20 %): Chris leans "probably not" — open, revisit at that pillar.

**2026-10-29 re-verification on BG2:EE 2.7.3.0** (details: Kitpack memory `project_elem_assets_inventory.md`):
- `SPPR731.ITM` (cited in Part A) and `SPWI977` are **Spell Revisions** files. Vanilla's fire form is
  `DRUFIR.ITM` (1d10 crush + 1d10 fire, +4, AC −5, THAC0 2, op135 polymorph). The set semantics below still
  hold (op54 p2=1 sets THAC0, op0 p2=16 sets base AC).
- Sprites: earth (0x7300) and air (0x7320) are `personal_space=5` and jam doors; their small variants and both
  fire sizes pass. BG2:EE has **no water-elemental art**: the game shows its own Greater Water Elemental and
  Olhydra with the **water weird** (0xEF10, one size). 0xE0F0 is the ice golem.

---

## How to use this document

- **Part A (Locked mechanics)** = my job (Claude). Opcodes, structure, install logic. Read for context; flag anything wrong, but you don't need to fill it.
- **Part B (FILL-OUT — balance)** = your job. Every cell is **prefilled with my suggestion**, anchored to the AK Werewolf (this mod's proven balanced player-form). **Edit any value.** Cells flagged 🟡 are the ones most wanting your balance eye (they drive damage/survivability).
- **Part C (Together)** = sprite/animation choice + in-game testing.

All numbers are buildable with **native opcodes — no EEex dependency** (only the Water heal bonus may need a hook; flagged).

---

## Part A — Locked mechanics (my job)

**Kit:** Druid-only, single-class (kit_class 11), `unusable` bit reused from the current C0ELEM slot.

**Form mechanic (all forms):** `op 53` (Animation Change) + `op 111` (Create Magical Weapon = the form's natural weapon ITM) + **omit `op 144/145`** so all spells stay castable. **No `op 135` CRE-swap** — you keep your own druid HP/saves and the form layers a stat package via the weapon's equipped effects (werewolf / vanilla-HLA pattern). Revert via a paired innate (`op 112` removes the form weapon + `op 135`→original, like SPWI977).

**Damage driver (important):** melee damage is governed by the **STR we set**, not the weapon dice (BG2 exceptional-STR table: 18=+2, 19=+7, 20=+8, 21=+9, 22=+10, 23=+11). So dice stay modest (werewolf is 2d4+1); the STR value is the real lever.

**Set vs bonus semantics (verified against SPPR731.ITM + C0SS-F.ITM, IESDP param2):** the vanilla HLA forms and the werewolf **SET** their combat profile, they do not add bonuses (`param2=1` = flat/set on STR/DEX/APR/THAC0; `op0 param2=16` = set base AC). We follow the same with two deliberate exceptions to avoid downgrading a strong druid:
- **STR/DEX:** `op44`/`op15` `param2=1` (set) **but using the werewolf "greater of your stat or the form's" guard** → never a downgrade for a giant-strength/high-DEX character.
- **CON:** **not set at all** → you keep your own druid HP (no swings).
- **APR:** `op1 param2=1` (set to the form's value — 2, or 3 for air). Upgrade for a druid (base 1).
- **Base AC:** `op0 param2=16` (set base AC to the form value). Worn ring/cloak/amulet/bracer AC still stacks on top. Upgrade for an armorless druid.
- **THAC0:** `op54 param2=1` (set to the form value, e.g. 8). Upgrade — druids have poor priest-table THAC0 (~11 at L15).

So every "STR/DEX/APR/AC/THAC0" number in Part B is a **set value** (STR/DEX via greater-of guard), not a cumulative bonus.

**Passive damage/resist:** `op 332` (Specific Damage Modifier, p2: 1=fire 2=cold 3=elec 4=acid) for damage; `op 27/28/29/30` for resist. Baseline grants **+10%** each. While in a form, the matching element's `op 332` gets a second **+10%** instance (stacks → +20%) and the other three are suppressed (`op 321` remove + reapply on transform).

**Casting in form:** all spells castable from form unlock; casting-speed penalty via `op 189` (NEGATIVE param1 = slower): −2, then −1, then none. Gated by druid level (per-tier form-weapon variants selected by the form SPL's ability-header min-level field, like C0SS-F's 1/6/10/15 thresholds).

**Enchantment-to-hit:** form weapon's header enchant field (0x60). **+4 hits everything incl. Kangaxx** (demilich needs +4; nothing needs +5). Final tier = +4.

**Affinity map:** Fire→fire, Water→cold, Air→lightning, Earth→acid. Water also +healing.

**Compatibility:** SCS / Spell Revisions / IWDification aware (op 332 + op 12 elemental bits work across SR's op146 sub-spell delivery; damage bonus misses mis-typed druid spells — Thorn Spray/Spike Stones/Alicorn Lance = magic, Earthquake = none — accepted). RA-Sphere/Deities-of-Faerun compat mirrored from Hivemaster. No EEex dependency except possibly the Water heal bonus.

**Disadvantages:** no armor (robe usability = Part C check); no animal shapeshift; no Animal-sphere spells; no Summoning spells (incl. Insect Plague / Creeping Doom / Elemental Summoning — you *become* the elemental). No stat penalty.

**HLAs:** strip vanilla SPPR731/732 (Elemental Transformation) from the kit's HLA table; placeholder HLA = Dragon's Breath; full slate later.

**Spellbook cleanup** (mod-leak spells with other mods): **deferred to phase 2**, flagged.

---

## Part B — FILL-OUT (your job): balance values

### B0. Global passive (all levels)

| Field | Suggested | Your value |
|---|---|---|
| Baseline elemental damage dealt (each of fire/cold/elec/acid) | +10% | |
| Baseline elemental resist (each) | +10% | |
| In-form matching-element damage (doubled) 🟡 | +20% | |
| In-form: suppress other 3 elements' damage bonus? | yes | |
| Water-form healing/regen bonus 🟡 | +20% | |

### B1. Progression curve

| Druid level | Unlock | Uses/day 🟡 | Transform cost | Cast penalty |
|---|---|---|---|---|
| 1–2 | passives + spells only | — | — | — |
| 3 | **Lesser** forms (all 4) | 2 | action | −2 |
| 7 | **Standard** forms | 3 | action | −2 |
| 10 | — | 4 | **free action** | −1 |
| 12 | **Greater** forms | 5 | free | −1 |
| 14 | — | 5 | free | **0** |
| 15 | **Final** forms | **at-will** | free | 0 |

### B2. Form packages

> AC = resulting **base AC in form** (lower = better; worn ring/cloak/amulet/bracer AC **stacks on top**). STR/DEX = set values (greater-of rule). Strike = weapon enchant (hit-immunity bypass). "Immunities" = normal weapons + poison + hold + stun.

#### 🔥 FIRE — the caster form (weakest melee, premier spellcaster)

| Field | Lesser (L3) | Standard (L7) | Greater (L12) | Final (L15) |
|---|---|---|---|---|
| STR 🟡 | 16 | 17 | 18 | 18 |
| DEX | 16 | 17 | 18 | 19 |
| APR 🟡 | 2 | 2 | 2 | 2 |
| Base AC 🟡 | 6 | 4 | 2 | 0 |
| Weapon dice 🟡 | 1d6 slash | 1d6 slash | 1d8 slash | 1d8 slash |
| On-hit fire rider 🟡 | 1d4 | 1d4 | 1d6 | 1d6 |
| Strike as | +1 | +2 | +3 | +4 |
| Fire resist | 50% | 75% | 100% | immune |
| Phys resist (all) 🟡 | 0% | 10% | 15% | 20% |
| Magic resistance 🟡 | 0% | 0% | 0% | 10% |
| Immunities (norm wpn/poison/hold/stun) 🟡 | no | no | yes | yes |
| +% fire spell damage | +20% | +20% | +20% | +20% |
| Regen (HP/round) 🟡 | 0 | 0 | 0 | 1 |
| ~melee DPR (FYI) | ~9 | ~11 | ~16 | ~20 |

#### 💧 WATER — the tank/healer form

| Field | Lesser (L3) | Standard (L7) | Greater (L12) | Final (L15) |
|---|---|---|---|---|
| STR 🟡 | 18 | 19 | 20 | 21 |
| DEX | 16 | 17 | 18 | 19 |
| APR 🟡 | 2 | 2 | 2 | 2 |
| Base AC 🟡 | 6 | 4 | 1 | −1 |
| Weapon dice 🟡 | 1d6 crush | 1d8 crush | 1d8 crush | 1d8 crush |
| Strike as | +1 | +2 | +3 | +4 |
| Cold resist | 25% | 50% | 75% | 100% |
| Fire resist | 0% | 25% | 50% | 50% |
| Phys resist (all) 🟡 | 10% | 20% | 25% | 30% |
| Magic resistance 🟡 | 0% | 0% | 0% | 10% |
| Immunities | no | no | yes | yes |
| +% cold spell damage | +20% | +20% | +20% | +20% |
| +% healing/regen 🟡 | +20% | +20% | +20% | +20% |
| Regen (HP/round) 🟡 | 0 | 1 | 1 | 2 |
| ~melee DPR (FYI) | ~12 | ~20 | ~24 | ~27 |

#### 🌪 AIR — the fast form (3 attacks, low per-hit)

| Field | Lesser (L3) | Standard (L7) | Greater (L12) | Final (L15) |
|---|---|---|---|---|
| STR 🟡 | 16 | 17 | 18 | 18 |
| DEX | 18 | 19 | 20 | 21 |
| APR 🟡 | 2 | 3 | 3 | 3 |
| Base AC 🟡 | 5 | 3 | 1 | −1 |
| Weapon dice 🟡 | 1d4 pierce | 1d6 pierce | 1d6 pierce | 1d6 pierce |
| On-hit lightning rider 🟡 | 0 | 1d2 | 1d3 | 1d4 |
| Strike as | +1 | +2 | +3 | +4 |
| Electricity resist | 50% | 75% | 100% | immune |
| Missile resist | 20% | 40% | 50% | 60% |
| Phys resist (all) 🟡 | 0% | 10% | 15% | 20% |
| Magic resistance 🟡 | 0% | 0% | 10% | 15% |
| Immunities | no | no | yes | yes |
| +% lightning spell damage | +20% | +20% | +20% | +20% |
| Regen (HP/round) 🟡 | 0 | 0 | 0 | 1 |
| ~melee DPR (FYI) | ~11 | ~17 | ~17 | ~17 |

#### 🪨 EARTH — the bruiser (highest STR → biggest hits; weak to crushing)

| Field | Lesser (L3) | Standard (L7) | Greater (L12) | Final (L15) |
|---|---|---|---|---|
| STR 🟡 | 19 | 21 | 22 | 23 |
| DEX | 9 | 8 | 8 | 8 |
| APR 🟡 | 2 | 2 | 2 | 2 |
| Base AC 🟡 | 7 | 5 | 3 | 2 |
| Weapon dice 🟡 | 1d8 crush | 1d10 crush | 1d10 crush | 1d10 crush |
| Strike as | +1 | +2 | +3 | +4 |
| Acid resist | 25% | 50% | 75% | 100% |
| Phys S/P/M resist 🟡 | 10% | 20% | 30% | 40% |
| Crushing resist (weakness) | 0% | 0% | 0% | 0% |
| Magic resistance 🟡 | 0% | 0% | 0% | 10% |
| Immunities | no | no | yes | yes |
| +% acid spell damage 🟡 | +20% | +20% | +20% | +20% |
| Regen (HP/round) 🟡 | 0 | 0 | 0 | 1 |
| ~melee DPR (FYI) | ~16 | ~26 | ~29 | ~33 |

> 🟡 **Earth flag:** STR 23 (+11/hit) + 40% phys + 20% acid spell damage (Acid Storm / Vitriolic Sphere) is the strongest combo. Trim STR, acid-% , or phys here if it feels too good — or leave for playtest.

### B3. Reference — AK Werewolf L15 (the yardstick, do not edit)

> 2026-10-29: Chris finds AK's Shapeshifter somewhat too strong, so this is an upper bound to stay clearly
> below, not a target.

STR/DEX 20, AC −4, **3 APR**, 2d4+1 strike **+4**, bleed 4/rd×3 stacking, **50% MR**, 40% elem resist (all), 15% phys (all), immune +1 weapons, regen 3/rd, casts no penalty. **~40+ DPR.** Every form above sits intentionally *below* this, trading melee for casting + element-matching + own-element immunity.

---

## Part C — Together (sprite + testing)

### C1. Sprite / animation per form (op 53 target — we pick & eyeball in-game)

| Form | Candidate anim slot(s) | Chosen |
|---|---|---|
| Fire | 0x7310 big / 0x7311 small (both pass doors) | small → big (2026-10-29) |
| Water | 0xEF10 water weird (one size), or a blue recolour of the air elemental (small + big) | open |
| Air | 0x7320 big (ps 5 → own slot ps 3) / 0x7321 small | small → big (2026-10-29) |
| Earth | 0x7300 big (ps 5 → own slot ps 3) / 0x7301 small | small → big (2026-10-29) |
| (Cold alt, unused — water covers cold) | 0xE0F0 ice golem (ps 5) | — |

### C2. Per-level test checklist (your in-game pass)

Spawn an Elementalist, verify at each milestone:

- [ ] L1–2: +10% elem damage/resist passive present; spells castable; no form
- [ ] L3: Lesser forms (all 4) available; 2 uses/day; transform costs action; −2 cast in form; matching spell +20%; other elements' bonus suppressed in form
- [ ] L7: Standard forms; 3 uses/day
- [ ] L10: free-action transform; −1 cast; 4 uses/day
- [ ] L12: Greater forms; immunities on; 5 uses/day
- [ ] L14: no cast penalty
- [ ] L15: Final forms; at-will; +4 strike hits Kangaxx-tier; DPR feels right vs werewolf
- [ ] Equipment: AC stacks with rings/cloak; STR never downgrades; ring effects persist; gear locked in form
- [ ] Disadvantages enforced: no armor, no animal forms, no summon/animal-sphere spells

---

## Open / deferred

- Spellbook cleanup (mod-leak spells) — phase 2
- Full HLA slate (Dragon's Breath placeholder for now)
- Water heal bonus implementation (only non-native piece)
- Earth+acid power level — revisit in playtest
- Mephit forms (earlier/weaker L1 option) — possible future
