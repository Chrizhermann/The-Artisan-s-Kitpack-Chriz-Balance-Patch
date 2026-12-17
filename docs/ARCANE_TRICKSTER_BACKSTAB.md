# Arcane Trickster sorcerer backstab

Component 8004 already sets the multiplier in `BACKSTAB.2DA`. Two passives
applied an extra −1 each, at levels 1 and 13. With the sorcerer installed
alone or last, the level 14 multiplier fell from ×3 to ×1. Installing the
mage/thief last overwrote the first passive and left the sorcerer at ×2.

This adapts [zach-hopkins’s upstream PR #68](https://github.com/TheArtisanBG/The-Artisan-s-Kitpack/pull/68).
Only `C0ATRSO.2DA` uses the private spells `C0ATS00` and `C0ATS03`.
The installer removes the permanent additive −1 effects (opcode 263) and
retargets the level 13 spell's self-removal effect. Component 20001 keeps
its own `C0ATR00` and `C0ATR03`. The progression table stays unchanged.

## Checking a new character

1. On a test installation with EEex, install or reinstall component 8004.
2. Create a fresh Arcane Trickster sorcerer without other backstab modifiers.
3. Check ×2 at levels 1 and 9, ×3 at 10, 12, 13, 14 and 17, and ×4 at 18.
   At level 14, attack a susceptible enemy from behind while hidden using
   an eligible melee weapon. Check the multiplier in the combat log.
4. Save, reload and repeat. If component 20001 is installed, check its
   mage/thief separately.

**Existing saves** can retain one or both old effects on a character,
including Nalia. Reinstalling updates the game resources. It leaves saved
characters untouched. Keep a backup and inspect the character's kit, effect
source and modifiers before considering any save repair.

## Regression test

Run from the repository root with a native WeiDU executable.

```sh
AT_TEST_WEIDU=/path/to/weidu python -m unittest tests.test_arcane_trickster_backstab -v
```

The tests run the main installer on generated IWD:EE tables, with a WeiDU
log entry standing in for EEex. They check both kit orders, reinstall and
uninstall, all 50 levels, the spell bytes, unrelated modifiers, Stealth
Caster and the class weapon grants. Combat requires a separate in-game check.
