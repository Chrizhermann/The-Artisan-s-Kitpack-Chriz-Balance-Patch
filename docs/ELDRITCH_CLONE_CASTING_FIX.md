# Eldritch Knight image armour-casting fix

Project Image and Simulacrum can retain an armour's equipped casting restriction
even after inheriting the Eldritch Knight's permanent exemption. The original
caster can therefore cast in the same armour while its image cannot.

This adapts [zach-hopkins's upstream PR #67](https://github.com/TheArtisanBG/The-Artisan-s-Kitpack/pull/67)
(reviewed head `6fe6ee5e24ccda94adb803e4f62a01e71543aed7`). Both kit installers
include one shared helper. With EEex present, the helper adds one `EKCLNFIX`
callback to each available image-initialization spell. Repeated includes do not
duplicate callbacks; absent EEex or absent image spells leave resources untouched.

The callback applies only to `C0EK` / `C0EK_SORC` Project Image or Simulacrum
actors. An active permanent, unconditional opcode-318 exemption for the matching
`C0ARCAS1` / `C0ARCAS2` resource is required. Only the matching item-sourced,
equipped opcode-177 restriction is marked for ordinary engine cleanup. The
callback does not unlink list nodes, grant exemptions, edit levels or spell
counts, or remove unrelated casting disables. Mislead and ordinary actors are
excluded. Expired protections do not authorize cleanup.

The installer checks the mod-owned armour EFF layout before patching and leaves
those EFFs unchanged. It handles missing image resources individually and rejects
truncated/unsupported input transactionally through WeiDU.

## Automated checks

```
luajit tests/eldritch_clone_fix.lua
EK_TEST_WEIDU=/path/to/native/weidu python -m unittest discover -s tests -p test_eldritch_clone_fix.py -v
```

The Lua checks use the production callback with fixture effect lists. The Python
checks execute the production WeiDU helper against generated spell resources and
the mod-owned armour EFFs. They cover both ability headers, repeat inclusion,
no-EEex and missing-resource paths, retained spell effects, existing callbacks,
rollback on unsupported input, and byte-exact uninstall restoration. They do not
require copyrighted game assets or add a runtime Python dependency.

For this adaptation, the eight Python checks pass with native WeiDU 24900 and
25100; all 25 Lua guard cases pass with LuaJIT. All three top-level TP2 files
also pass syntax checks with both WeiDU versions in both repository variants.

## Game acceptance still required for this adaptation

The upstream author reports successful native BG2:EE/EET testing in the linked
PR. That is external evidence, not a new game test of this fork adaptation.

On a copied EEex-enabled BG2:EE/EET installation, create both image types while
the original wears armour it is allowed to cast in. Each image should cast and
spend its own spell uses. Check that the original's uses and the Simulacrum's
reduced level remain intact. An image without the relevant armour exemption and
an image under an unrelated casting disable must remain restricted. Save/load,
multiplayer and other game/armour combinations require separate validation.

Close the game, reinstall the Eldritch Knight component, then restart the game
so EEex loads the new Lua file. Replacing only the mod's source folder does not
update installed game resources. Create fresh images after reinstalling. This
change does not migrate existing saved images.
