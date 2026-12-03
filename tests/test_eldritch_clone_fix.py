"""Native WeiDU fixtures for the production image helper; no game assets needed."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WEIDU = os.environ.get('EK_TEST_WEIDU')
U16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
U32 = lambda b, o: struct.unpack_from('<I', b, o)[0]


def effect(opcode, resource='', p2=0):
    b = bytearray(48)
    struct.pack_into('<H', b, 0, opcode)
    b[2] = 1
    struct.pack_into('<I', b, 8, p2)
    b[13] = 2
    b[18] = 100
    b[20:28] = resource.encode().ljust(8, b'\0')
    return bytes(b)


def spell(image_type, headers=1, existing=False):
    b = bytearray(0x72 + headers * 40)
    b[:8] = b'SPL V1  '
    struct.pack_into('<H', b, 0x1c, 4)
    struct.pack_into('<IHI', b, 0x64, 0x72, headers, len(b))
    effects = []
    for i in range(headers):
        h = 0x72 + i * 40
        struct.pack_into('<H', b, h, 1)
        b[h + 12] = 1
        struct.pack_into('<H', b, h + 16, 1 + i * 10)
        current = [effect(237, p2=image_type), effect(139, 'ORIGINAL')]
        if existing: current += [effect(402, 'ekclnfix')]
        struct.pack_into('<HH', b, h + 30, len(current), len(effects))
        effects += current
    return bytes(b) + b''.join(effects)


def ability_effects(b):
    start = U32(b, 0x6a)
    return [[b[start + j * 48:start + (j + 1) * 48]
             for j in range(U16(b, h + 32), U16(b, h + 32) + U16(b, h + 30))]
            for h in range(U32(b, 0x64), U32(b, 0x64) + U16(b, 0x68) * 40, 40)]


def snapshot(path):
    return {f.name.lower(): f.read_bytes() for f in path.iterdir() if f.is_file()}


@unittest.skipUnless(WEIDU, 'Set EK_TEST_WEIDU to a native WeiDU executable')
class ImageInstallerTests(unittest.TestCase):
    def fixture(self, eeex=True, images=('projimag', 'simulacr'), headers=1, existing=False):
        tmp = tempfile.TemporaryDirectory(prefix='ek-clone-')
        self.addCleanup(tmp.cleanup)
        game = Path(tmp.name)
        override = game / 'override'; override.mkdir()
        (game / 'lang/en_us').mkdir(parents=True)
        (game / 'chitin.key').write_bytes(b'KEY V1  ' + struct.pack('<4I', 0, 0, 24, 24))
        (game / 'lang/en_us/dialog.tlk').write_bytes(b'TLK V1  ' + struct.pack('<HII', 0, 0, 18))
        (game / 'engine.lua').write_text('engine_name = "Baldur\'s Gate II - Enhanced Edition"\nengine_mode = 1\n')
        (game / 'weidu.conf').write_text('lang_dir = en_us\n')
        for part in ('lib', 'eeex'): (game / 'artisanskitpack' / part).mkdir(parents=True)
        for part, name in [('lib', 'eldritch_clone_fix.tpa'), ('eeex', 'M_EKCF.lua')]:
            shutil.copyfile(ROOT / 'ArtisansKitpack' / part / name,
                            game / 'artisanskitpack' / part / name.lower())
        for name in ('C0ARCAS1.EFF', 'C0ARCAS2.EFF'):
            shutil.copyfile(ROOT / 'ArtisansKitpack/MultiKit/Eldritch_Knight/spells' / name,
                            override / name.lower())
        for name in images:
            (override / (name + '.spl')).write_bytes(spell(2 if name == 'projimag' else 3, headers, existing))
        (override / 'unrelated.spl').write_bytes(spell(1))
        if eeex: (override / 'm___eeex.lua').write_text('-- fixture loader marker\n')
        (game / 'test.tp2').write_text('BACKUP ~backup~\nAUTHOR ~fixtures~\n'
            'BEGIN ~first kit include~\nOUTER_SPRINT MOD_FOLDER ~artisanskitpack~\n'
            'INCLUDE ~artisanskitpack/lib/eldritch_clone_fix.tpa~\n'
            'BEGIN ~second kit include~\nOUTER_SPRINT MOD_FOLDER ~artisanskitpack~\n'
            'INCLUDE ~artisanskitpack/lib/eldritch_clone_fix.tpa~\n')
        return game

    def run_weidu(self, game, action, component=0, success=True):
        result = subprocess.run([str(Path(WEIDU).resolve()), 'test.tp2', '--noautoupdate',
            '--no-exit-pause', '--skip-at-view', action, str(component)],
            cwd=game, input=b'', stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = result.stdout.decode(errors='replace')
        self.assertEqual(result.returncode == 0, success, log[-5000:])
        return log

    def assert_patched(self, before, game):
        after = snapshot(game / 'override')
        for name, old in before.items():
            if name not in ('projimag.spl', 'simulacr.spl'):
                self.assertEqual(after[name], old, name)
                continue
            new = after[name]
            self.assertEqual(new[:0x64], old[:0x64], name)
            for previous, current in zip(ability_effects(old), ability_effects(new)):
                callbacks = [e for e in current if U16(e, 0) == 402 and e[20:28].upper() == b'EKCLNFIX']
                self.assertEqual(len(callbacks), 1, name)
                self.assertEqual([e for e in current if e not in callbacks],
                                 [e for e in previous if not (U16(e, 0) == 402 and e[20:28].upper() == b'EKCLNFIX')], name)
        self.assertEqual(after['m_ekcf.lua'], (ROOT / 'ArtisansKitpack/eeex/M_EKCF.lua').read_bytes())
        self.assertEqual(set(after) - set(before), {'m_ekcf.lua'})

    def test_install_both_headers_idempotent_includes_and_uninstall(self):
        game = self.fixture(headers=2)
        before = snapshot(game / 'override')
        originals = {p: (game / p).read_bytes() for p in ('chitin.key', 'lang/en_us/dialog.tlk')}
        self.run_weidu(game, '--force-install-list')
        self.assert_patched(before, game)
        once = snapshot(game / 'override')
        self.run_weidu(game, '--force-install-list', 1)
        self.assertEqual(snapshot(game / 'override'), once)
        self.run_weidu(game, '--force-uninstall-list', 1)
        self.assertEqual(snapshot(game / 'override'), once)
        self.run_weidu(game, '--force-uninstall-list')
        self.assertEqual(snapshot(game / 'override'), before)
        for p, original in originals.items(): self.assertEqual((game / p).read_bytes(), original)

    def test_without_eeex_changes_nothing(self):
        game = self.fixture(eeex=False)
        before = snapshot(game / 'override')
        self.run_weidu(game, '--force-install-list')
        self.assertEqual(snapshot(game / 'override'), before)

    def test_without_image_resources_changes_nothing(self):
        game = self.fixture(images=())
        before = snapshot(game / 'override')
        self.run_weidu(game, '--force-install-list')
        self.assertEqual(snapshot(game / 'override'), before)

    def test_missing_one_image_only_patches_the_other(self):
        for name in ('projimag', 'simulacr'):
            with self.subTest(name=name):
                game = self.fixture(images=(name,))
                before = snapshot(game / 'override')
                self.run_weidu(game, '--force-install-list')
                self.assert_patched(before, game)

    def test_existing_callback_is_preserved_once(self):
        game = self.fixture(existing=True)
        before = snapshot(game / 'override')
        self.run_weidu(game, '--force-install-list')
        self.assert_patched(before, game)
        for name in ('projimag.spl', 'simulacr.spl'):
            self.assertEqual(snapshot(game / 'override')[name], before[name])

    def test_unsupported_armour_effect_rolls_back(self):
        for field in ('opcode', 'parent', 'truncated'):
            with self.subTest(field=field):
                game = self.fixture()
                p = game / 'override/c0arcas2.eff'
                b = bytearray(p.read_bytes())
                if field == 'opcode': struct.pack_into('<I', b, 0x10, 12)
                elif field == 'parent': b[0x94:0x9c] = b'OTHER\0\0\0'
                else: b = b[:20]
                p.write_bytes(b)
                before = snapshot(game / 'override')
                self.run_weidu(game, '--force-install-list', success=False)
                self.assertEqual(snapshot(game / 'override'), before)

    def test_truncated_image_rolls_back_first_image_and_lua(self):
        game = self.fixture()
        (game / 'override/simulacr.spl').write_bytes(b'truncated')
        before = snapshot(game / 'override')
        self.run_weidu(game, '--force-install-list', success=False)
        self.assertEqual(snapshot(game / 'override'), before)


class IntegrationTests(unittest.TestCase):
    def test_both_kit_installers_include_the_helper_once(self):
        include = 'INCLUDE ~%MOD_FOLDER%/lib/eldritch_clone_fix.tpa~'
        for name in ('Eldritch_Knight.tpa', 'Eldritch_Knight_Sorc.tpa'):
            self.assertEqual((ROOT / 'ArtisansKitpack/lib' / name).read_text().count(include), 1)


if __name__ == '__main__': unittest.main()
