"""Install the actual 8004 and 20001 components on generated EE resources.

Set AT_TEST_WEIDU to a native WeiDU executable. The EEex log entry only
satisfies the installer's prerequisite. No engine or saved game is involved.
"""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from test_sorcerer_weapon_usability import (
    BASE_SPL, BLANK_CLAB, CLASS_IDS, MOD_FOLDER, VANILLA_MAGE,
    _build_spl, _effect, _ids, _parse_spl, _weapprof,
)
from test_shapeshifter_personal_space import ONE_EMPTY_STRING_TLK, WEIDU, _raw_tree


NATIVE = os.environ.get("AT_TEST_WEIDU") or (WEIDU if os.name == "nt" else shutil.which("weidu"))
SORC = MOD_FOLDER / "Sorcerer/Arcane_Trickster"
MAGE = MOD_FOLDER / "MultiKit/Arcane_Trickster"
KIT = "C0_ARCANE_TRICKSTER_SORC"


@unittest.skipUnless(NATIVE, "Set AT_TEST_WEIDU to a native WeiDU executable")
class TricksterBackstabTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="akcb-backstab-")
        self.addCleanup(tmp.cleanup)
        self.game = game = Path(tmp.name)
        self.override = d = game / "override"
        d.mkdir()
        (game / "lang/en_us").mkdir(parents=True)
        (game / "lang/en_us/dialog.tlk").write_bytes(ONE_EMPTY_STRING_TLK)
        (game / "chitin.key").write_bytes(b"KEY V1  " + struct.pack("<4I", 0, 0, 24, 24))
        (game / "engine.lua").write_text('engine_name = "Icewind Dale - Enhanced Edition"\nengine_mode = 2\n')
        (game / "weidu.conf").write_text("lang_dir = en_us\n")
        (game / "weidu.log").write_text("~EEEX/EEEX.TP2~ #0 #0 // fixture marker\n")
        (d / "howparty.2da").write_text("2DA V1.0\n****\n ROW\n0 0\n")
        (d / "ui.menu").write_text("// EE 2.0 marker\n")
        (d / "class.ids").write_bytes(_ids({value: name for name, value in CLASS_IDS.items()}))
        (d / "kit.ids").write_text("IDS V1.0\n0x4000 TRUECLASS\n")
        (d / "kitlist.2da").write_text(
            "2DA V1.0\n*\n ROWNAME LOWER MIXED HELP ABILITIES PROFICIENCY UNUSABLE CLASS KITIDS\n"
            "0 TRUECLASS 0 0 0 * 0 0 0 0x4000\n")
        (d / "weapprof.2da").write_bytes(_weapprof(VANILLA_MAGE))
        (d / "backstab.2da").write_text(
            "2DA V1.0\n1\n " + " ".join(map(str, range(51))) + "\nTHIEF" + " 2" * 51 + "\n")
        for name, rows in (("clascolr", 5), ("clasiskl", 7), ("thiefscl", 8), ("clasthac", 1)):
            (d / (name + ".2da")).write_text("2DA V1.0\n0\n MAGE THIEF MAGE_THIEF\n" +
                                             "".join(f"W{i} 1 1 1\n" for i in range(rows)))
        # Lowercase fixture paths also work with WeiDU 249 on Linux.
        for path in (MOD_FOLDER / "ArtisansKitpack.TP2", MOD_FOLDER / "lib", MOD_FOLDER / "eeex",
                     MOD_FOLDER / "lua/m_c0src.lua", SORC, MAGE):
            for f in path.rglob("*") if path.is_dir() else [path]:
                if f.is_file():
                    dest = game / "artisanskitpack" / str(f.relative_to(MOD_FOLDER)).lower()
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, dest)

    def component(self, number, uninstall=False):
        action = "--force-uninstall-list" if uninstall else "--force-install-list"
        result = subprocess.run(
            [str(Path(NATIVE).resolve()), "artisanskitpack/artisanskitpack.tp2", "--no-auto-tp2",
             "--language", "0", "--noautoupdate", "--no-exit-pause", "--skip-at-view", action, str(number)],
            cwd=self.game, input=b"", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        log = result.stdout.decode(errors="replace")
        self.assertEqual(result.returncode, 0, log[-3000:])
        self.assertIn("SUCCESSFULLY REMOVED" if uninstall else "SUCCESSFULLY INSTALLED", log, log[-3000:])
        return _raw_tree(self.override)

    def check_sorcerer(self, files):
        rows = [line.split() for line in files["BACKSTAB.2DA"].decode().splitlines()]
        self.assertEqual([row[1:] for row in rows if row and row[0] == KIT],
                         [["2"] * 10 + ["3"] * 8 + ["4"] * 33])  # columns 0 through 50
        original = (SORC / "2das/C0ATRSO.2da").read_bytes()
        expected = original.replace(b"AP_C0ATR00", b"AP_C0ATS00").replace(b"AP_C0ATR03", b"AP_C0ATS03")
        self.assertEqual(files["C0ATRSO.2DA"], expected)
        self.assertEqual(files["LUC0ATRS.2DA"], (SORC / "2das/LUC0ATRS.2DA").read_bytes())
        for suffix, index in (("00", 0), ("03", 1)):
            # Compare the entire SPL including its header, effect order and untouched fields.
            expected = bytearray((SORC / f"spells/c0atr{suffix}.spl").read_bytes())
            (effects,), casting = _parse_spl(expected)
            self.assertFalse(casting)
            self.assertEqual(struct.unpack_from("<HBBiiB", effects[index]), (263, 2, 0, -1, 0, 9))
            header, _, offset = struct.unpack_from("<IHI", expected, 0x64)
            struct.pack_into("<H", expected, header + 0x1e, len(effects) - 1)
            del expected[offset + index * 48:offset + (index + 1) * 48]
            if suffix == "03":
                self.assertEqual(effects[0][20:28], b"C0ATR03\0")
                expected[offset + 20:offset + 28] = b"C0ATS03\0"
            self.assertEqual(files[f"C0ATS{suffix}.SPL"], expected)
        # Both Chriz Stealth Caster fixes still apply to the shared subspells.
        for name, opcode, row in (("A", 326, 142), ("B", 318, 143)):
            (effects,), _ = _parse_spl(files[f"C0ATR00{name}.SPL"])
            self.assertIn((opcode, 0, row), [struct.unpack_from("<H2xii", e) for e in effects])

    def check_mage(self, files):
        self.assertEqual(files["C0ATR.2DA"], (MAGE / "2das/C0ATR.2da").read_bytes())
        for suffix in ("00", "03"):
            self.assertEqual(files[f"C0ATR{suffix}.SPL"], (MAGE / f"spells/c0atr{suffix}.spl").read_bytes())

    def test_sorcerer_first_and_reinstall(self):
        before = _raw_tree(self.override)
        solo = self.component(8004)
        self.check_sorcerer(solo)
        self.assertFalse({"C0ATR00.SPL", "C0ATR03.SPL"} & solo.keys())
        self.assertEqual(self.component(8004), solo)
        both = self.component(20001)
        self.check_sorcerer(both)
        self.check_mage(both)
        self.assertEqual(self.component(20001, uninstall=True), solo)
        self.assertEqual(self.component(8004, uninstall=True), before)

    def test_mage_first(self):
        before = _raw_tree(self.override)
        mage = self.component(20001)
        self.check_mage(mage)
        both = self.component(8004)
        self.check_mage(both)
        self.check_sorcerer(both)
        self.assertEqual(self.component(8004, uninstall=True), mage)
        self.assertEqual(self.component(20001, uninstall=True), before)

    def test_weapon_grants_keep_both_passives(self):
        shutil.copyfile(BASE_SPL, self.override / "c0pr#cl.spl")
        for name in "ba dr fi mo pa pr rn th ma so sh".split():
            shutil.copyfile(BLANK_CLAB, self.override / f"clab{name}01.2da")
        table = self.component(8004)["C0ATRSO.2DA"].decode().splitlines()[3:]
        columns = list(zip(*(row.split()[1:] for row in table if row.strip())))
        self.assertEqual(len(columns), 50)
        for level, cells in enumerate(columns, 1):
            self.assertEqual(cells.count("AP_C0PR#CL"), 1)
            self.assertEqual(cells.count("AP_C0ATS00"), int(level == 1))
            self.assertEqual(cells.count("AP_C0ATS03"), int(level == 13))

    def test_other_modifiers_survive(self):
        other = [_effect(263, parameter1=n & 0xffffffff, timing=9) for n in (1, -2)]
        other += [_effect(263, parameter1=0xffffffff, timing=0),
                  _effect(263, parameter1=0xffffffff, target=1, timing=9),
                  _effect(263, parameter1=0xffffffff, parameter2=1, timing=9)]
        penalty = _effect(263, parameter1=0xffffffff, timing=9)
        template = self.game / "artisanskitpack/sorcerer/arcane_trickster/spells/c0atr00.spl"
        template.write_bytes(_build_spl([[other[0], penalty, *other[1:]]]))
        self.assertEqual(_parse_spl(self.component(8004)["C0ATS00.SPL"]), ([other], []))
