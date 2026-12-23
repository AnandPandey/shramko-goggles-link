# Lane 190-foreign-mods: other programs' mods on the goggles

Research and design, no program code. Branch `lane/190-foreign-mods` from origin/main `e557756c`.

## Status

- [x] Vendor sources cloned read-only to `E:/ggl-190/src/<name>` (commits in "Vendors"); nothing was run
- [x] What we do today, first pass (`tinkerglass_guard.py`, `coexist_gate`, `UI_STATE`, `uninstall`)
- [ ] Vendor footprints with file:line
- [ ] Conflicts table
- [ ] Design
- [ ] Build stages

## Raw findings kept for a fresh worker

- We know one vendor: tinkerglass (`orchestrator/tinkerglass_guard.py`, `orchestrator/tg_coexist.py`). `UI_STATE`
  (`orchestrator/deploy_goggles3.py:1640`) calls every `dji_glasses` without `natartos` or `/vendor/tinkerglass` in
  its maps "stock", so any other vendor's screen program reads as DJI's own.
- Raven (`raven-analog/raven` 549c4bd) carries its own copy of the tinkerglass runtime under `/vendor/raven` with a
  daemon also called `tgd` (`standalone/runtime/boot/boot.rc:18-24`, `standalone/contract/device.json:10-25`): `pidof tgd`
  in `TG_STATE` (`orchestrator/tg_coexist.py:48`) hits it, `/vendor/tinkerglass` is absent, so `analog_in_memory`
  refuses with "Switch the goggles off and on" and that never helps while Raven starts at power-on.
- AnalG3N, djAI, analog-n3, OpenGoggles' bundle and OpenG3 patch `/vendor/lib64/gps.default.so` as the boot hook.
- `/vendor/natartos` is natartos' own folder name: our install writes into it and our uninstall removes all of it.

## Cost notes
