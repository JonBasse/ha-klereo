# Changelog

All notable changes to this project will be documented in this file.

## [1.21.1] — 2027-01-02

### Fixed

- **The heating thermostat no longer triggers deprecation warnings on Home Assistant 2026.12** ([#230](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/230), GitHub #65). It now provides the `native_*` temperature members that Home Assistant requires from 2027.11, and keeps the old ones so that older releases work as before.

## [1.21.0] — 2026-11-02

### Added

- **French translation of the setup and options forms** ([#216](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/216)). Entity names stay in English: translating them would change the `entity_id` of new installations. A test fails if `fr.json` and `en.json` stop carrying the same keys.

### Fixed

- **A refusal from Klereo inside an HTTP 200 now reads as a failure** ([#211](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/211)). Klereo can answer `{"status":"error","detail":...}` with a 200. A refused read used to count as a successful refresh with no data, so every entity went unavailable and the log said nothing. It now fails the update and logs Klereo's own reason, and a pool whose read is refused at startup retries instead of loading empty. A refused write used to look like it worked; the service call now fails with that reason. When the pool listing is refused during setup, the form says it cannot connect, not that the account has no pools.
- **A refused password now asks you for your credentials** ([#212](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/212)). Klereo refuses a login with a 200, and the integration read that as a passing failure: after a password change it retried forever and never asked for the new one. It now opens the re-authentication prompt, at startup as well as when the session expires, including when the refusal arrives while reading a pool. Only the refusal Klereo actually sends counts: any other answer without a token, a body that is not JSON or a network failure stays a temporary error, so an outage does not ask anyone for a password. The setup and re-authentication forms follow the same rule and now say they cannot connect in those cases, not that the password is wrong.
- **Re-authentication stays on the same account and reloads once** ([#215](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/215)). The form accepted another Klereo account and moved the entry onto it; it now refuses it and stays open so a typo can be corrected. Case and surrounding spaces are ignored, and entries created by older versions are compared on the username they log in with, so none is locked out. The form is filled with your username, and a successful re-authentication reloads the entry once instead of twice.
- **Home Assistant 2024.12.0 is now the declared minimum** ([#213](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/213)). `hacs.json` announced 2024.4.0, but re-authentication needs 2024.11 and the options form needs 2024.12, so older versions could install the integration and then crash in those two flows.
- **Writes now re-read Klereo at most once a minute** ([#214](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/214)). Each write triggered a full re-read, limited only by Home Assistant's ten-second default, so an automation or a dragged slider could read six times a minute on your account, against a ten-minute floor everywhere else. A lone write still re-reads at once, and the last write of a burst is always read back. Klereo publishes no limit, so one minute is a judgement, not a known threshold. A refused command still clears from the screen immediately, now without a re-read. Inside that minute, a setpoint set from the thermostat can show its old value until the re-read arrives, and a press of the refresh button runs at the end of the minute.
- **A refused login no longer writes Klereo's response to the debug log** ([#217](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/217)). The line now names the response's keys, never their values, the rule set by [#196](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/196).
- **The documentation no longer says Klereo sends no power reading at all** ([#217](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/217)). That stopped being true in 1.20.0 for variable-speed Filtration pumps. The README and the Filtration power option now say so, and that the energy sensors still read only the figure you enter.

### Changed

- **CI runs on Python 3.14 again**, the version Home Assistant runs in production, and Renovate no longer moves it ([#217](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/217)).

## [1.20.0] — 2026-10-01

### Fixed

- **The debug log no longer prints your box PIN and customer reference** ([#196](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/196)). Every refresh logged Klereo's whole account response, `pin`, `compta` and `idAddress` included, in clear — the same fields the diagnostics export redacts. Debug logs get pasted into public issues as readily as the export, so the line is gone; the same response is already in the export, redacted. If you posted a debug log in an issue before this version, check it for those three fields.

### Added

- **A speed control for variable-speed ("analogue") Filtration pumps** — a new `number.filtration_speed` entity on output 1, bounded `0..PumpMaxSpeed`, always writing `newMode=Manual`.
  - **Source: the upstream Jeedom plugin.** Klereo's `GetPoolDetails` carries a top-level `PumpMaxSpeed` field — undocumented by Klereo itself (`docs/klereo-api.md`'s field lists are elided, réserve 1) but read by [`MrWaloo/jeedom-klereo`](https://github.com/MrWaloo/jeedom-klereo)'s `klereo.class.php`: `PumpMaxSpeed > 1` marks an "Analogic pump" (l.632, 912, 1429), and upstream exposes a slider bounded `0..PumpMaxSpeed` whose value is sent verbatim as `newState` under `newMode=Manual` (l.1493-1495, 1511-1513). This entity ports that mechanism — a per-installation range read from the wire, not a fixed three-step menu.
  - ✅ **`PumpMaxSpeed` is confirmed on a real installation** — a reporter's Home Assistant diagnostics export carries `"PumpMaxSpeed": 3` on an analogue Filtration pump, output 1. Until then it was read on the upstream plugin's testimony alone, the same evidentiary status `SetParam.php` and `SetAutoOff.php` already carry in this codebase (shipped since #128 / #162 on that basis). The entity is only ever created when a payload actually carries the field AND reports it above 1 (`number._extract_numbers`) — never invented, the same rule `KlereoAutoOffNumber` already follows for `offDelay`. An installation with a fixed-speed (or no) Filtration pump gets no entity here.
  - **Kept as a separate entity from the existing Output Mode select on purpose.** `select.KlereoOutputModeSelect` already owns Manual / Time Slots / Timer / Regulation / … for every output including this one; folding speed into the same control would give two entities the power to disagree about the output's mode.
  - ✅ **Reports a value under Regulation as well as Manual — `real_status`, not `status`, while the box is regulating.** Reading `status` literally there does not track the live speed: a reporter's diagnostics exports, following intentional setpoint changes (raising, then lowering, a regulation target), show `real_status` agreeing with the pump's own live telemetry (`ExtraParams.PmpRunningSpeed`) and with an externally measured change in its power draw (~80 W → ~360 W), where `status` agreed with neither. `real_status` is the box's current TARGET and updates promptly; the pump's own telemetry is the physically measured reality and lags a few minutes behind during a transition — confirmed across two later sessions too: six further diagnostics exports reproduce it on a further Regulation change, and three more capturing a Manual speed change directly show the same lag on the write path. Documented on `const.PUMP_TELEMETRY_TYPES` so it isn't re-discovered as a bug. Manual reads `status`; an installation whose payload never carries `real_status` at all reports nothing under Regulation rather than guessing.
  - `real_status` is parsed onto `KlereoOutput` the same way `off_delay` already is (#162): a FEATURE reads it, so it is no longer left as noise for the raw diagnostics export alone. Defaults to `None`, never `0`, so an installation that sends no `realStatus` reports nothing rather than a false "stopped".
  - **Everything else on this output stays consistent with a CONFIRMED analogue pump's speed steps** (`entity.KlereoEntity._is_analogue_pump`, shared by every gate below — a fixed-speed pump keeps the plain ON/OFF/relay behaviour everywhere, unchanged):
    - `select.KlereoOutputModeSelect._state_for_mode` preserves whatever speed step was last read when the output returns to Manual, instead of binarizing it to plain ON/OFF. `coordinator.KlereoCoordinator._show_confirmed_output` carries the matching gate on its Manual-write side.
    - `switch.KlereoSwitch` follows the speed step: any value above 0 reads as on, under both Manual (`status`) and Regulation (`real_status`, including a genuine stop — the reporter's own `Filtration Speed` entity history shows it reaching 0, not a display glitch) — matching the official Klereo app, which shows Filtration as running at any speed step, not just step 1. Writing is unaffected: the switch still only ever sends plain Manual/On (speed 1) or Manual/Off; the slider stays the only way to pick a step above 1.
  - ✅ **The write path is measured on one installation**: three diagnostics exports around a slider change from speed 1 to 2, and the debug log of that command — `SetOut` Manual / `newState 2` queued, confirmed by `WaitCommand` in under four seconds, `status` and `realStatus` at 2 on the next poll, the pump's own telemetry following a few minutes later. If you own a variable-speed Filtration pump of another make, please report on [GitHub](https://github.com/JonBasse/ha-klereo/issues) whether each step does what its number suggests on your hardware.
  - Contributed by [@frGregM](https://github.com/frGregM) in [GitHub #62](https://github.com/JonBasse/ha-klereo/pull/62), imported in [#194](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/194) — the first outside contribution to this project.

- **Filtration pump telemetry sensors**, read from `ExtraParams.Pmp*` — `Filtration Pump Power`, `Running Speed`, `Speed Setpoint`, `RPM`, `Flow`, `Status`, `Error Code`, `Timeout`. Requested alongside the speed control above, from the same reporter's diagnostics exports. Plain `sensor` entities in the main entity list, same as everything else this integration exposes; each has its own icon rather than the generic default.
  - 🔴 **UNDOCUMENTED everywhere this project otherwise looks**: absent from `docs/klereo-api.md` and read by NOTHING in the upstream Jeedom plugin, which names no `Pmp*` key at all. Sourced entirely from one reporter's own exports, `const.PUMP_TELEMETRY_TYPES` carries the full citation.
  - Reach `sensor` through the existing curated `PARAM_NAMES` gate (`_extract_sensors`) — the same mechanism every other `params`/`ExtraParams` sensor already uses, so no new extraction code was needed. Created only for the keys a given payload actually carries; an installation without this telemetry gets none of them, same as every other gate in this file.
  - ✅ **`PmpSpeed` and `PmpRunningSpeed` carry a `%` unit — confirmed by the reporter directly.** `PmpFlow` and `PmpRPM` stay unitless: the reporter did not confirm either, so this project does not extend the same confidence to them on the strength of a plausible-looking name or range alone.
  - ✅ **`PmpTimeout` (the one field that changed mid-investigation) is resolved as a self-clearing transient, not an open fault.** It went `0` → `1` across a regulation setpoint change and stayed `1` through the speed transition (previous entry), then returned to `0` on its own a few minutes later — confirmed in Home Assistant's own history. The reporter found no trace of it anywhere in the Klereo app, no alert and no indicator. What specifically triggers it remains unknown, but "does it stay stuck" is answered: no.
  - ⚠️ `PmpStatus` is exposed on the reporter's own "presumably on/off" reading — a guess they offered themselves, not something confirmed elsewhere. Kept as a raw number rather than turned into a `binary_sensor` on the strength of "presumably".

## [1.19.0] — 2026-09-16

### Changed

- **The Heating switch (output 4) is created disabled on new installations** ([#183](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/183)). On a KlereoTherm, "on" is not a complete command: the switch has to choose a mode — it sends *Heating* — and nothing on it says so. [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55) proposed removing it; the mode select and the thermostat already cover the equipment and show the mode.
  - **Existing installations are not touched.** A switch you already have stays enabled and behaves exactly as before, so no automation or dashboard breaks. Home Assistant applies the default only when an entity is first registered, and a test holds that against the real registry.
  - **Why not remove it:** removing entities people use is something this integration does not do, and it would not remove the guess — the thermostat's own *turn on* picks *Heating* too, because Home Assistant requires it to pick a mode. The difference is that the thermostat shows which one.
  - ⚠️ Known limit, unchanged: on a reversible heat pump, an enabled Heating switch reads *on* while the pump is cooling.
- **A debug log no longer fills with `Regulation … has no reference probe`** ([GitHub #55](https://github.com/JonBasse/ha-klereo/issues/55)). The line was written once per probe on every refresh — fourteen times a cycle on [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55)'s installation, most of the volume of his log — for a normal installation with no pressure sensor. It is gone; an index naming a probe the payload does not carry still warns, and the `-1` itself stays readable in the diagnostics export.

## [1.18.1] — 2026-09-11

### Fixed

- **A command Klereo refuses no longer stays on screen until the next poll** ([#181](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/181)). The switch, the mode select and both kinds of number show your change the moment you make it, before Klereo has answered. When Klereo then **refused** it — insufficient rights, bad parameters, or a request that never left — you got an error, but the entity kept showing the refused state for up to ten minutes, and an automation reading it saw the same thing.
  - **The cause was a rule copied from upstream.** The Jeedom plugin re-reads the pool only after a success (status 9), and that is sound there: it shows nothing before the verdict. Carried over next to our immediate feedback, the same rule left the refused state standing. Home Assistant does not repaint it either — its service handler re-reads an entity only after a call that returned, and only if the entity polls on its own, which ours do not.
  - **The integration now re-reads Klereo after every command, whatever the outcome**, in one place for all three writes (`SetOut`, `SetParam`, `SetAutoOff`). The entity returns to what the **box** says, not to a remembered previous value: on a refusal the two are the same, and only the box's answer is still right if something else changed in between.
  - No extra load on Klereo: a refused command costs the same single re-read an accepted one always did, and Home Assistant's own debounce still applies.

## [1.18.0] — 2026-09-08

### Changed

- **`realStatus` is the physical state of a relay and `status` is the commanded one — measured, written down, and `switch`/`select` still read `status`** ([#141](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/141)). No behaviour changes: this ships the answer to a question that had been open since 2026-08-28, and the reasons the answer does not license a swap.
  - **The measurement.** [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55) posted a diagnostics export taken **while his heat pump was heating**. Three of his ten outputs are commanded on (`status: 1`): output 1 has run `51 162 044` and reads `realStatus: 1`; outputs 3 and 4 have **never run** (`totalTime: 0`) and read `realStatus: 0`. Meanwhile `AqOnOff`, `AqPower` and `AqPACMode` all read `1` — the pump heats, and not through either relay.
  - 🔴 **The run times are a second witness, not a restatement of the first.** Where a `params` counter names the same equipment, it and `outs[].totalTime` carry the same value: `PHMinus_TotalTime` equals `outs[2].totalTime` exactly (`127218`, a stopped output whose counter cannot drift) and `Filtration_TotalTime` matches `outs[1].totalTime` to 351 (a running one, which does). `Chauff_TotalTime` is `0`, like both divergent outputs.
    - ⚠️ **That correspondence is measured on three equipments and is NOT a general identity — the fourth contradicts it.** `params` carries only four `*_TotalTime` keys; output 15 counts `7680`, no `params` key equals `7680`, and `ElectroChlore_TotalTime` — the only plausible partner — reads `0`. Writing it as an identity would repeat, one paragraph away, the mistake this same entry corrects about the key count: taking a reading for a shape. The narrower measured claim is enough for the argument, since both divergent outputs are heat-typed (`type: 8`) and `Chauff_TotalTime` is `0` like them. **Where the two fields disagree, `realStatus` agrees with the counter and `status` does not** — and that argument stands on its own, without interpreting the `Aq*` fields no source names.
  - 🔴 **Naming the fields is not permission to swap them.** `data.get("realStatus", 0)` reads `0` on an installation that does not send the key, indistinguishable from a relay genuinely open: switching would turn off **everyone's** outputs to fix the display of one. Two installations have been read, both carry the key, and two are not all. The refusal is now held by behaviour — `tests/test_real_status_gate.py` asserts that an output really running on an installation with no `realStatus` stays on — and not only by the field-list guard from [#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145), which stays green for a parser that fills `status` from `realStatus`.
  - ⚠️ **The cost is asserted rather than hidden.** On an output whose relay does nothing the switch shows the command and not the world. That is the shape of [GitHub #58](https://github.com/JonBasse/ha-klereo/issues/58), and it is now a measured limitation instead of an unexplained one.
  - ✅ **Step 2 of the ticket's plan is done, and negative**: `realStatus` appears **zero** times in the whole upstream Jeedom plugin (clone at `10e35cf`, 2026-09-08), which drives its own on/off from `$out['status']`. Not proof — a reimplementation can miss a field the way we did — but it moves the burden onto whoever wants the swap.
  - **Step 3 — asking Klereo — is still open**, and the field is still absent from the elided lists of the official document.

### Fixed

- 🔴 **A confirmed command now reaches every entity of that output, not only the one you touched** ([#174](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/174)). Starting the heat pump from the thermostat or from **Heating Mode** left the **Heating** switch reading `off` for up to ten minutes, on a pump that had physically restarted and that Klereo's own client already showed as heating. Measured by [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55) on 2026-09-08.
  - **The cause is local to this integration, and that took a measurement to establish.** `select` and `switch` each wrote their OWN state optimistically before sending, so whichever entity you actuated moved at once and its siblings waited for the next poll — five minutes by default, ten on the box's own refresh period. The competing reading was that Klereo answers with a partially fresh payload, `mode` updated and `status` not, which would have made this a fact about the box that no amount of local optimism should hide. It is refuted: in the diagnostics export of 2026-09-08, `mode` and `status` are two fields of **one** `outs[]` element carrying **one** `updateTime` (`684` on output 4), so they cannot have different freshness.
  - **One source of optimism, in the coordinator.** A command names an *output*, not the entity that sent it, and the coordinator is the only place that sees `switch`, `select` and `climate` at once. Writing it three times is what [#166](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/166) already paid for with the KlereoTherm state table, which is now shared rather than copied.
  - 🔴 **It is written into the typed model and is overwritten by the next payload, never sticky.** `_async_update_data` rebuilds the models from scratch on every poll, so a payload that *contradicts* the optimism wins. That is the constraint the ticket refused to build without: an optimism outliving a contradicting refresh would mask a genuine cloud-side lag rather than remove one, and the export that refuted that reading covers exactly one installation. A test turns red on stickiness, and two more turn red if the optimism spills onto a neighbouring output or another pool.
  - 🔴 **`AUTO` is never written into `status`.** Only Manual states a relay; every other mode sends `AUTO`, which means "the box decides" and says nothing about the relay. The same export shows output 1 in Regulation reporting `status: 1` — a running relay under automatic control — so echoing the commanded `AUTO` would have flipped a running switch to `off` and invented the very lie this fix removes.
  - **Only a confirmed command is shown.** Unconfirmed is not a verdict ([#140](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/140)); painting one across three entities would restore the silence [#95](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/95) exists to remove, where a rejection reads exactly like a success.

### Documentation

- **`docs/klereo-api.md` now describes `outs[]`, which the official source elides entirely** ([#141](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/141)). The full key table, the `realStatus` / `status` verdict with the payload that carries it, and the upstream reading.
  - 🔴 **"Eleven keys, of which the parser drops seven" was never a shape** — it was the Bioul bench. @nopbop's export carries **thirteen** keys on eight of its ten outputs (`recurDate`, `recurMode`) and eleven on the other two: the count varies **inside one payload**, one level below [#138](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/138)'s lesson that containers vary by installation. Corrected in `models.py`, `CLAUDE.md` and the [#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145) fixture comment — the fixture itself is left as measured rather than widened to a union it never carried.
  - ✅ **The unit of `outs[].totalTime` is narrowed, not closed.** The analogy with `params.<Equipment>_TotalTime` is no longer an analogy where the two meet — three equipments out of four carry the same value on both sides — so the remaining inference is at the other end of that equality: seconds comes from upstream dividing by 3600 for hours, corroborated by `Filtration_TodayTime: 30511` being 8 h 28 as seconds and an impossible 21 days as minutes.
  - ⚠️ **`map: 31` on both divergent outputs is written as an open hypothesis, with what would settle it** — never as the reason. `IORename` is empty in this export, `map` is read nowhere upstream, and a correlation over two outputs of one installation is not a mechanism.

## [1.17.0] — 2026-09-08

### Added

- **A refresh button, one per pool** ([#164](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/164)). `button.<pool>_refresh_from_klereo` re-reads your data from the Klereo cloud immediately instead of waiting for the next poll. Asked for by [@StephanH27](https://github.com/JonBasse/ha-klereo/issues/61), because both web interfaces have one.
  - 🔴 **This ticket was refused once, and the refusal was overturned by measurement, not by argument.** The stated reason was that no endpoint in any of the three known API sources performs a synchronisation, so a button calling `async_request_refresh()` would be an inert mechanism imitating something the web interface does for real — a fourth [#115](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/115) / [#130](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/130) / [#101](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/101). [@StephanH27](https://github.com/JonBasse/ha-klereo/issues/61) then captured the network tab while clicking it, on **both** interfaces: v1 emits **one** `POST GetPoolDetails.php` and nothing else; v3 emits the same call plus eleven cached PNGs. **The web button re-reads. It pushes nothing at the box.** The reasoning was sound and the premise was false — the two gestures coincide, so a local refresh is a faithful implementation rather than a substitute for one.
  - **The entity is named for what it does.** "Refresh from Klereo" names the cloud as the source; nothing here talks to the controller at the poolside, and a name like *Sync* or *Update pool* would promise a conversation that does not happen. That was the one part of the refusal that survived the capture.
  - 🔴 **It is held to the same 10-minute pace as the polling floor**, and says so when it refuses. [#139](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/139) put that floor under the update interval because Klereo refreshes server-side every ten minutes and bans accounts that poll faster — a cost that lands on the **user's** account. `button.press` is a service any automation can call in a loop, so an unbounded button would have handed that floor straight back through the service door. The limit lives in the coordinator, not in the entity, so a second caller cannot walk around it.
  - ⚠️ **The window is measured between two button refreshes, not since the last poll.** Refusing a press that lands soon after an automatic poll would refuse nearly every press an installation at the default interval could ever make — an entity that is present and practically inert, which is the failure this repository has now recorded three times. The first press is always served, and the button adds at most one call per floor period on top of the polling it already permits.
- **Energy consumption sensors for the Home Assistant Energy dashboard** ([#163](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/163)). Enter a power in **Options** — one field per piece of equipment — and `<Equipment> Energy Today` / `Total` appear in kWh beside the run-time counters, declared `energy` / `total_increasing` so the Energy dashboard will take them. Asked for by [@StephanH27](https://github.com/JonBasse/ha-klereo/issues/60) on 2026-09-03.
  - **Nothing new is read from the API.** The run time was already on the wire, already parsed and already exposed in seconds since [#54](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/54); the kilowatt-hours are that time multiplied by the power, `× watts / 3600 / 1000`. This is the pattern `DERIVED_COUNTER_TYPES` already uses for product volumes, with a watt where the flow rate is.
  - ⚠️ `outs[].totalTime` plays **no part**, and an earlier draft of this ticket that built on it was wrong. Its unit is an unmeasured inference; the counters used here are the ones upstream divides by 3600 to get hours, which fixes the second for *those* keys. No change to `KlereoOutput`, and no reopening of [#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145).
  - 🔴 **An equipment with no power entered gets NO entity** — not one reading zero, not one with a "reasonable" default. A default would put a credible number, in a unit that has a price, into a dashboard someone reads to decide, which is the plausible lie [#105](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/105) refuses. And on a `total_increasing`, `0` is not "unknown" to Home Assistant: it is recorded as a **counter reset**, costing a spurious cycle in the statistics. The same gate applies to the counter: a power entered for hardware the box does not report meters nothing.
  - **The existing run-time sensors are untouched.** `Filtration Time Today` and its siblings are entities people have already wired into automations; the energy sensors are added beside them, never in their place, and two tests assert it.
  - Clearing a power — or setting it to 0 — removes its energy sensors again. That is why the options form validates but never defaults these fields.
  - **The approximation is the user's, and he measured it**: a day of absence compared against his own utility meter read a 751 W delta for a 750 W pump. He also notes it will not hold on an inverter heat pump, which is exactly why the power is per equipment and entered rather than assumed.
  - **Out of scope, deliberately:** an instantaneous *power* sensor. A binary signal sampled by a poll at 10-minute floor ([#139](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/139)) integrates wrong, and wrong in silence. These counters are integrated **at the source** by the box, which removes the problem instead of moving it.
- **An auto-off timer for every output** ([#162](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/162)). `number.<pool>_<output>_auto_off_timer` exposes Klereo's *Temps minuterie* — how long an output runs before switching itself off — in **minutes**, adjustable from 1 to 600. It is the last capability the upstream Jeedom plugin had and this integration did not, found by the three-source crossing of [#147](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/147).
  - 🔴 **`SetAutoOff.php` was attested by upstream code and never by a reply from `connect.klereo.fr`** — this ticket was blocked on that for five days, and on nothing else. It was settled on 2026-09-08 by a two-stage probe designed to change nothing: a call naming **no output** answered `{"status":"error","detail":"Mauvais délais"}` — **a route that does not exist does not *validate* an `offDelay`, it 404s** — and an idempotent rewrite of `240 → 240` returned `cmdID 4399790`, then `status: 9, detail: "Ok"`. The relevé is in `docs/klereo-api.md` § *Poser un délai d'extinction automatique*.
  - ✅ **The account that measured it is at `access: 10`**, so this endpoint asks for **no professional access** — which was the real question to settle before building. An entity that answered `status 13` for most users would not have been worth having.
  - 🔴 **An output whose payload carries no `offDelay` gets NO entity** — not one pinned at `0`, not a fallback. The five outputs of one installation all carry the field, and nothing says that is universal; `plans` already is not ([#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128), [#135](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/135), [#138](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/138)).
  - **The write is confirmed, never assumed.** `SetAutoOff` only *queues* and returns a `cmdID`; the verdict comes from `CommandStatus` through `_async_confirm_command`, like every other write since [#95](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/95). An HTTP 200 says nothing — `status 13` reads exactly like success on the wire.
  - ⚠️ **`KlereoOutput` grew a field, and that is not a reversal of [#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145).** #145 refused to widen the model *to make payload fields visible* — the raw diagnostics export already does that, and a field nothing reads is noise. This one is read by a feature, and the coordinator hands the platforms typed models rather than raw dicts, so it has to be carried there. The guard test that held #145's line was **re-aimed rather than deleted**: it now enumerates the allowed fields and still asserts that `realStatus` — read by the export and by nothing else — stays out.
  - 🔴 **Two things about this timer stay UNMEASURED, and the integration asserts neither.** What `offDelay: 0` does — disable the timer, or be refused? The floor offered is `1`, which is upstream's own declared floor, so only values known to be accepted are offered and nothing is claimed about the one that is not. And what the timer *means* on an output that is not in Manual mode: one installation's output 1 runs under regulation and still reports `offDelay: 5`. The entity is deliberately **not** hidden, disabled or annotated there — all three would answer a question nobody has asked the box. Both are written in `README.md`, because silence would itself be the claim.

### Documented
- **The `number` water setpoint and the `climate` thermostat are gated on DIFFERENT things, on purpose** ([#172](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/172)). No behaviour changed, and none should: the ticket opened describing the two as "disagreeing about output 4", and reading the two write paths showed they never speak about the same object. `number` writes `SetParam.php` with `poolID`, `paramID` and `newValue` — **no output index anywhere on that path** — so it is gated on `is_setpoint_offered` (access, `HeaterMode`). `climate` exists only where output 4 is reported, because its modes write `SetOut.php` with `outIdx: 4`. A setpoint is a parameter of the **pool**; a heat mode is a property of an **output**.
  - **The internal proof is in `climate.py` itself**, which already calls both gates separately: `async_set_hvac_mode` goes through output 4, `async_set_temperature` through `is_setpoint_offered` — the same gate as `number`. A thermostat is a **composite** object, and aligning the gates would break that composition.
  - 🔴 **Both "corrections" the original ticket weighed destroy something.** Barring `number` on output 4 **deletes** a writable setpoint from an installation that has a real one — the shape of [#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128) / [#135](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/135). Creating `climate` without output 4 **invents** a thermostat whose mode control writes to an output the box does not report. Doing nothing is not the soft option here; it is the only one that destroys nothing.
  - **Nobody loses a capability.** The measured bench carries `outs` = 0, 1, 2, 3, 9 with `HeaterMode: 1` and `access: 10`: a writable water setpoint and no thermostat. Every output it does have already carries a `switch` and a `select`; the thermostat is only a comfortable wrapper around output 4, and where there is no output 4 there is nothing to wrap.
  - ⚠️ **One question stays open, and it now has a named mechanism rather than a blank** (updated 2026-09-08): whether a box with a `HeaterMode` but no output 4 actually *acts* on a `ConsigneEau` write. The parameter is real there — the bench reports `EauMin: 0` / `EauMax: 40` — but nobody has written to it in that configuration. **What changed is why the configuration exists at all.** It read as a leftover; it is not one. The `plan64` survey of 2026-09-08 (`docs/klereo-api.md` § *La programmation horaire*) found the bench's output 9 — *Aux 4* — programmed 06h15→21h00, and its owner names that output as **his heat pump**. A third-party heat pump on an auxiliary relay is all-or-nothing and lives on whatever output it is wired to; output 4 is the **KlereoTherm**, Klereo's own product with its heat modes. The two coexist, and `OUT_IDX_HEATING = 4` is not weakened by either. So a box regulating water temperature through a pump on Aux 4 explains `HeaterMode: 1` and a bounded, writable `ConsigneEau` without any output 4 — these values have real machinery behind them. 🔴 **This does not close the question**: a plausible, named mechanism is not a measurement. Nobody has yet written a setpoint on that installation and observed an effect. Measuring it would still change this paragraph and not the gates — whichever way it lands, removing the entity would be wrong and inventing a thermostat would be wrong.
- **The capture settles something beyond this ticket, and it is a negative result.** It is the first direct measurement of what Klereo's own web client puts on the wire, and it adds **no endpoint** to the eight that [#147](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/147) cross-tabulated from the three known sources — recorded in `docs/klereo-api.md` § *Surface complète*. ⚠️ Its scope is written next to it: one gesture, one installation. It says nothing about the interface's other buttons.
- **The `plan64` schedule decoding is settled, and the previous survey's two negative claims were WRONG.** `docs/klereo-api.md` § *La programmation horaire* said "the three `plan64` present decode to all zeros" and "on the bench, outputs 2 and 9 have no entry". A second probe on the same installation, 2026-09-08, read `plans` in full: it carries **ten** entries, `plans[0..9]`, and `plans[9]` — output 9, *Aux 4* — is **programmed**. The 2026-09-03 survey never enumerated the container; its negative conclusion rested entirely on that partial read, which is why it is corrected in place rather than quietly replaced.
  - ✅ **The bit order is decided by a STRUCTURAL property, not by which decoding looked nicer.** `plans[9]` is `AAAA/v///////w8A` — twelve bytes, **59 bits set**. Under "low nibble first, LSB→MSB" those 59 bits form **one contiguous interval**, 06h15 → 21h00: span 59 equals the bit count, zero holes, one block. The three other candidate orders scatter the same 59 bits into two or three blocks with 1 or 5 holes. A wrong transcription has no reason to produce a contiguous schedule.
  - ✅ **The owner confirms the schedule**, asked before being shown the result: *Aux 4* is his **heat pump**, which "follows the automatic programming", and "yes, normally" from 06h15 to 21h00.
  - ⚠️ **The strength of that testimony is recorded because it is not total** — "à priori", "normally". It is a **confident but not certain** confirmation. The hard half is the structural property; the human half is the clock. **Together they are the measurement — neither alone is.** The testimony alone would not separate 06h00 from 06h15; the structure alone would not say these bits are a real schedule rather than a lucky pattern.
  - ⚠️ **He switched that pump off by hand last week pending winterisation, and this contradicts nothing.** `plan64` is the **stored** programme, not the output's live state — a schedule survives a manual shutdown, which is exactly why it is still readable while the equipment is idle. Reading "he turned it off" as an objection confuses the timer with the relay.
  - 🔴 **Still read-only, and this changes nothing about that.** No endpoint in any of the three sources writes a schedule. The decoding makes reading possible; it does not make writing possible.

### Verified
- **552 tests** (up from 477): twenty-two new for the button, twenty-eight for the energy sensors, six for the disjoint gates, nineteen for the auto-off timer.
- 🔴 **The suite is discriminant in both directions**, which is the whole point given what this ticket was nearly refused for:
  - Removing the rate limit reddens **five** cases — every refusal, and the count of calls that reach the API under hammering.
  - Making the guard bar the *first* press too — the over-correction that yields an inert entity — reddens **eleven**, including every positive control.
  - Making the press a no-op reddens **ten**. Without that mutant, "the button refreshes" would be an assertion no test could falsify.
  - Untying the button's floor from the polling floor reddens **four**, the README agreement among them — the same instrument `test_scan_interval.py` uses to stop a documented constraint drifting away from the constant that enforces it.
- **The no-write control is asserted on the absence of a call to `set_output` / `set_param`, never on the resulting state.** A `SetOut` that queues, answers status 9 and leaves the payload as it was is indistinguishable from a refresh when read from the outside. Adding a write to `async_press` reddens two cases; the state-based version of the same test would stay green.
- **Negative control**: the refused presses write nothing either — a refusal must not fall back to a command.
- 🔴 **Seven mutants were run against the auto-off tests, and every one of them reddened**: defaulting an absent `offDelay` to `0` in the model reddens **two**; dropping the presence gate so every output gets a timer reddens **one**; sending the raw float straight to the wire instead of an integer reddens **one**; skipping `_async_confirm_command`, so a merely *queued* command reads as a success, reddens **two** — the `status 13` rejection among them; lowering the floor to `0`, the unmeasured value, reddens **two**, including the README agreement; making the entity ignore the refresh reddens **one**; and un-narrowing `available`, so a vanished output stays pinned to its last reading, reddens **one**.
- **The `0`-default mutant is why the presence gate is controlled TWICE.** The first two controls build a `KlereoOutput` by hand, so neither of them can see the *parser* default an absent `offDelay` to `0` — which is exactly how that gate stops working while still looking guarded. The third goes through `KlereoPoolDetails.from_dict`, the call the coordinator actually makes, and it is the one the mutant catches.
- Of the twenty-eight energy tests, **six are negative controls** — the ones that carry the ticket.
- 🔴 **Those controls are discriminant, not decorative.** Four mutants were run against them: defaulting an absent power to 0 W reddens **five** cases; removing the counter-presence gate reddens **one**; giving the options form a `default=0` instead of a suggested value reddens **two**; and letting the energy sensor take the run-time sensor's place reddens **two**. Without them, an entity that always reports `0` would satisfy every other assertion in the file — it is indistinguishable from a correct one on a pump at rest.

## [1.16.0] — 2026-09-07

### Fixed

- 🔴 **The heat pump's `newState` is now the one the official client sends, and it is decided by the mode you are switching TO** ([#166](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/166)). Setting output 4 to **Heating** sent `newState = 2` (Auto); the Klereo web client sends `1` (On). Switching to Auto and stopping the pump were already right. Measured on the wire — three captures by [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55) and two by [@StephanH27](https://github.com/JonBasse/ha-klereo/issues/55), on two installations, 2026-09-06.
  - **This is the first time this pairing has been measured rather than inferred.** The rule it replaces — *"any mode other than Manual expects AUTO rather than ON/OFF"* — comes from the upstream Jeedom plugin and had been carried, unquestioned and copied into three call sites, since the integration was written.
  - ⚠️ **The hypothesis this repository held for two days was that `newState` depended on the state the pump was LEAVING** — `1` to come out of *Stopped*, `2` for an ordinary mode change. It is refuted: the capture of *Auto → Heating* leaves a running pump and still sends `1`. Two different starting states, one target, one value.
  - ⚠️ **Cooling is deliberately unchanged.** Nobody in either thread owns a reversible heat pump, so that cell of the table is unmeasured — and `1, 2, ?, 0` offers no pattern to extrapolate from. An unmeasured cell keeps the behaviour that shipped rather than acquiring a plausible guess.
  - The table now lives in **one** place (`state_for_heat_mode`), shared by `switch`, `select` and `climate`. The rule it replaces existed as three separate copies, which is the drift [#118](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/118) already paid for once.
  - **The other half of that capture is now settled too**, by a further measurement on 2026-09-07 — see the water-setpoint entry below ([#170](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/170)). The question was whether the box accepts a setpoint write while the value reads the `-2000` sentinel. It does.

- 🔴 **A disabled water setpoint no longer makes itself permanently undisableable** ([#170](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/170)). Where `ConsigneEau` read Klereo's `-2000` "setpoint disabled" sentinel, the integration created no `number` entity, withheld the thermostat's target-temperature dial and refused the write outright. Since nothing could write the value, the value stayed `-2000` — **the guard produced the very condition it claimed to respect**, and that loop is why [#55](https://github.com/JonBasse/ha-klereo/issues/55) stayed stuck for a month.
  - **Measured on 2026-09-07** by [@StephanH27](https://github.com/JonBasse/ha-klereo/issues/55) on an installation carrying the sentinel: starting the pump from the official v1 client queues two commands, and **both** `WaitCommand` responses answer `status: 9, detail: "Ok"` — so whichever of the two carried the `SetParam`, the box accepted it. The box's own front panel corroborates it, going from `Arrêté` to **`25.0 °C`** — exactly the `newValue` of the captured `SetParam` — and staying there after the pump was stopped again.
  - **What was refuted is a written claim, not an oversight.** The refusal's stated reason was that "the write would be discarded by the box". That reasoning was correct for [#124](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/124) — an on/off heater accepts *Cooling*, answers status 9 and does nothing — and it was carried here **by analogy rather than by measurement**. The analogy does not hold.
  - **The sentinel is a VALUE, not a permission**, and the fix separates the two questions everywhere they were conflated. The entity now exists and reads `unknown`; the dial is offered; the write goes through. Reading is unchanged — `-2000` is still never rendered as a temperature.
  - ⚠️ **Deliberately narrow: the three other setpoints keep their bar.** `ConsignePH`, `ConsigneRedox` and `ConsigneChlore` fall back to a read-only sensor precisely when the writable entity is refused. Lifting the bar for them would **replace** `sensor.ph_setpoint` with `number.ph_setpoint` on every installation carrying a sentinel — a deleted entity and a broken automation, which is [#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128) and [#135](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/135) again. `ConsigneEau` has no such fallback, so barring it deleted an entity into nothing at all. That asymmetry is the fix, not a shortcut.
  - **It also closes a gap in the opposite direction.** The thermostat used to offer a target-temperature dial on hardware whose `HeaterMode` carries no setpoint, because the dial was derived from the reading rather than from the permission. That gate now actually fires.
  - ⚠️ **This does not replicate the official client's `SetParam`-before-`SetOut` ordering**, and that is deliberate: only the responses were captured, never the request body, so where v1 gets the value it writes is still unknown. Inventing one is the failure this project keeps refusing. After this fix the value comes from the user, and none is invented.
  - ⚠️ Only `-2000` was measured. `-1000` ("unknown") is treated the same because barring it removed nothing either — on `ConsigneEau` it produced no entity at all.

### Verified

- **477 tests** (up from 463): nine new for the `newState` table, five more for the setpoint guard.
- 🔴 **The witness is discriminant in both directions**, which is what separates it from a test that is green over an inert mechanism:
  - Restoring the old rule (`AUTO` for any mode above Off) reddens **exactly five** cases — the shared table, and one per call site plus `climate.turn_on`.
  - Flipping uniformly to `ON` — the change a careless reading of the capture would make, and the one [@nopbop](https://github.com/JonBasse/ha-klereo/issues/55) warned against — reddens **exactly seven**: every Auto, Cooling and unknown-mode control across the three layers. Without that second mutant the controls would be indistinguishable from assertions that cannot fail.
- **Negative control**: an unrecognised heat mode resolves to `AUTO`, never to `OFF`. `OFF` is the command that stops the heat pump, so resolving "unknown" to it would repeat the shape of [#58](https://github.com/JonBasse/ha-klereo/issues/58), where turning the heating on switched it off.
- 🔴 **The setpoint guard is witnessed in both directions too**, and the two mutants redden **disjoint** sets of tests — which is what proves the new condition carries weight rather than merely passing:
  - Restoring the unconditional bar (the old behaviour) reddens **five** cases, all of them the water setpoint: its `number` entity, its value mapping, the thermostat's dial and the write.
  - Removing the bar entirely reddens **four** *different* cases, none of them the water setpoint: the pH and Redox read-only sensors, and the two controls that prove a sentinel takes down its own setpoint and no neighbour. Without this second mutant, "the guard is narrow" would be an assertion no test could falsify.
- **Negative control**: a `HeaterMode` of 3 — on/off heating without a setpoint — still withholds the dial and still refuses the write. The measurement refuted the sentinel, not [#124](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/124).
- **Negative control**: outputs other than 4 are untouched — Manual still carries the on/off state, and Time Slots, Timer and Regulation still send `AUTO`. The measurement covers output 4 and nothing else.

## [1.15.0] — 2026-09-03

### Security

- 🔴 **Real installation identifiers were committed in the test fixtures, and are removed** ([#147](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/147)). `tests/test_diagnostics.py` carried a real box `pin`, a real `compta` customer reference and a real account `username` in clear — including inside the fixture of the class that asserts the username *is* redacted. They were introduced on 2026-08-26 by the commit that fixed [#122](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/122), stood for eight days, and were served publicly by `raw.githubusercontent.com` for that whole time. Every one is replaced with a structurally identical synthetic value.
  - ⚠️ **This removes them from the working tree, not from the git history.** Two commits still contain them, and rewriting a public repository's history is a separate decision with its own costs. Treat these values as disclosed.
  - 🔴 **`gitleaks` runs over the full history in CI and stayed green the entire time — correctly.** A Klereo pin and a short alphanumeric customer reference have no distinctive shape, so a scanner that searches by the *form* of a secret returns a false negative for every credential whose form is unremarkable. This is not a gitleaks misconfiguration and tuning it would not have helped.
  - The new `tests/test_fixture_secrets.py` searches by **position** instead: it walks the AST of every file in `tests/` and requires that any literal sitting under a key in `TO_REDACT` appear on an explicit list of synthetic values. Position is a property the payload cannot hide, and the check is inverted on purpose — pasting a real payload into a fixture fails until somebody lists that value by hand, which is deliberate rather than accidental.

### Changed

- **The diagnostics export now publishes `podinfo`, and still summarises `register`** ([#147](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/147)). The two containers were blanked together for one shared reason — nobody had measured them — and the measurement **split them**. Measured on two installations: Bioul on 2026-09-03, and @nopbop's export of 2026-09-02.
  - **`podinfo` is four integers**: an application number and three ping counters. The doubt was entirely about `app`, whose name — unlike the ping counters — does not imply its type; a string there could have held a build id, a serial or a MAC. It is an int in the low hundreds, and the reasoning that keeps `device` in clear applies unchanged: an ordinal says nothing without `podSerial`, which is redacted.
  - 🔴 **`register` stays summarised for a reason that is arithmetic, not caution.** It holds the customer reference and the box pin — both already redacted by name — plus the installer id `proID`, which is **the last dash-delimited field of that pin**. Dropping the container on the reasonable-looking ground that its sensitive keys are individually covered would publish a fragment of the value just blanked.
  - This is the defect of [#154](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/154) in a **third shape**. There, a value escaped under a different *name* (`title`, `unique_id`). Here it escapes as a *substring* — which a filter matching on key names is structurally unable to see, however complete its list of names becomes. Per-key redaction is the treatment that looks more rigorous and is the one that leaks.

### Verified

- **463 tests** (up from 426), thirty-seven of them new — one case per literal, so a batch that loses one still passes on the others.
- **Guard proved discriminant**: restoring the real pin reddens exactly four cases, each naming its own file and line. It then caught a fixture value added later in this same release — its first real occasion, and it worked.
- **Both directions of the `podinfo`/`register` split are discriminant**: putting `podinfo` back into the unjudged set reddens two tests, and taking `register` out reddens three, including the one asserting no fragment of the pin is published. That last one carries a negative control running the by-name filter over `register` alone, which shows the installer id walking out in clear beside the redacted pin — so the leak is demonstrated, not hypothesised.
- 🔴 **Positive control on the scan itself**, carrying the whole file: a renamed key or a walk that matched nothing would make every other assertion pass vacuously, since "nothing found" and "nothing wrong" are otherwise the same green. It asserts the scan finds at least twenty values and that `pin`, `compta`, `username` and `password` are among the keys seen.
- **Negative control**: the two real values are asserted *absent* from the synthetic list, so a list that grew to cover everything cannot masquerade as a working guard.

## [1.14.0] — 2026-09-03

### Security

- 🔴 **The diagnostics export no longer publishes your Klereo username** ([#154](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/154)). `data.username` was redacted; `title` and `unique_id` — which carry the **same string** under different names — were not. `async_redact_data` matches on key *names*, and `config_flow.py` assigns the account name to both (`title = data[CONF_USERNAME]` verbatim at l.42, lowercased into `unique_id` at l.63), so the filter blanked one copy and published two. Reported by [@nopbop](https://github.com/JonBasse/ha-klereo/issues/58) in the first export sent after 1.13.0 invited reporters to attach one.
  - ⚠️ **1.13.0 and 1.13.1 are affected.** An export produced by either contains your Klereo username in clear. The README now says so where it previously promised the opposite.
  - 🔴 **The envelope is judged as a population, not patched by two names.** Adding `title` and `unique_id` to `TO_REDACT` would fix this leak and leave the next one armed — it is the third time in this file that a value has walked past the filter under a name nobody had enumerated (#122, #147, this). Every one of the sixteen keys of `ConfigEntry.as_dict()` now carries a verdict, and a key in **neither** set is summarised to its shape instead of published: when a Home Assistant release adds a field, it fails closed and a test demands somebody rule on it.
  - ⚠️ **They are deliberately NOT in `TO_REDACT`.** That set recurses at every depth, and `title` is a word Klereo could plausibly use inside a payload we want to read — blanking it everywhere would trade this leak for a blind spot. The remedy is applied to the envelope and nowhere else.

### Fixed

- 🔴 **Credentials that log in but match no pool are now refused at setup, with a message that names the cause** ([#155](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/155)). The configuration field was labelled **Email**; this API matches only the Klereo **username**. An e-mail address authenticates *successfully* and then returns no pool, so `validate_input` — which only ever called `login()` — declared success, the entry was created, and the user was left with an integration carrying zero entities and no error anywhere. Reported by [@bernardPetit](https://github.com/JonBasse/ha-klereo/issues/56) on 2026-06-08, who diagnosed it himself and waited 87 days.
  - **Authentication was never the question being asked.** The flow now reads the pool listing too and raises `NoPoolsFound`, which is deliberately **not** a subclass of `InvalidAuth`: collapsing them would tell the reporter his password was wrong, when it is the only part of his input that was right.
  - **The label is fixed in all four places** it lived — `strings.json` and `translations/en.json`, `user` and `reauth_confirm` — plus a `data_description` that says in words that this is *not* the e-mail address. Renaming alone would not have been enough: Klereo's own app accepts the e-mail at sign-in, so the habit has to be contradicted, not just unlabelled.
  - **A listing failure stays `cannot_connect`.** An unreachable API and an empty pool list are different facts, and only the second is about the username — reporting the first as `no_pools` would send someone whose network is down hunting for their Klereo username.
  - The shape-juggling that reads the pool list is now `api.extract_system_list`, shared with the coordinator rather than copied, so the two cannot come to disagree about what "no pools" means.

### Verified

- **426 tests** (up from 397) across both fixes — nine new for the redaction, twenty for the config flow. The defect was never in the redaction logic — it was in the **fixture**: all four `entry.as_dict.return_value` stubs carried exactly `data` and `options`, so the twelve envelope keys the real object also carries could not be asserted on, and the suite was green over a leak it was structurally unable to see. The new tests build a real `MockConfigEntry`, so the fixture can never again be smaller than the object it stands for.
- **The witness is discriminant, proved by running it against the unfixed code**: neutralising the envelope pass reddens exactly three tests and nothing else.
- **The strongest arm asserts over the serialised export**, not over the two keys now known to be guilty — checking `title` and `unique_id` by name would pass on precisely the blindness being fixed, since the previous set was already complete against every key anyone had thought of.
- **Two negative controls**: the useful envelope keys (`domain`, `source`, `version`, `disabled_by`) are asserted to survive, because an export redacted into uselessness is one nobody pastes; and the credential inside `data` is re-asserted, so fixing the envelope cannot unfix #122.
- **Witness proved discriminant**: removing the guard reddens exactly seven tests and nothing else.
- **Six shapes of "no pool"** are refused, one parametrised case each rather than one batch — `{"response": []}`, `{"list_systems": []}`, `[]`, `{}`, `None` and a non-container.
- 🔴 **Negative control**: a real pool still validates. Without it, `raise NoPoolsFound` unconditionally would pass every other arm — a guard that rejects everyone is indistinguishable from one that works.
- ⚠️ **The fixture encoded the bug.** `USER_INPUT` used `test@example.com` as the username and asserted it back as the entry title, so the suite was green over precisely the input being reported as broken. It is now a username, and the two tests that stubbed only `login()` — the same omission the flow itself had — stub the listing too.

## [1.13.1] — 2026-08-30

### Fixed

- 🔴 **A disabled setpoint no longer renders as `-2000`** ([#137](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/137)). `-2000` is Klereo's marker for *setpoint disabled* and `-1000` for *unknown*. `number` already refused both through `is_setpoint_offered`, and `climate` refused them too — `sensor` was the one path that never did. So an entity named **pH Setpoint** could hold `-2000` and feed Home Assistant's statistics, graphs and averages a plausible, wrong number as though the pool were regulating to minus two thousand.
  - 🔴 **The value is mapped, never the existence.** Not creating the entity would satisfy "no `-2000` on the dashboard" and be a regression: it deletes a sensor installs already have and breaks any automation referencing it — the harm [#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128) and [#135](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/135) exist to prevent, the second of them four days old. `None` renders as `unknown`, which is precisely what the sentinel says.
  - **Both assignment sites, not one.** `KlereoParamSensor` sets `_attr_native_value` in `__init__` *and* in `_handle_coordinator_update`. Treating either alone gives an entity that is right at startup and wrong afterwards — or the reverse, depending on which payload arrives first. Each site has its own witness, and the two directions of a refresh are asserted separately so a fix that latched on the first sentinel cannot pin the entity to `unknown` forever.
  - ⚠️ **This is a latent path, not a user report.** All three measured installations carry real values for `ConsignePH`, `ConsigneRedox` and `ConsigneChlore`. Only `ConsigneEau` is sentinel in the wild, and it stopped being a sensor in #135. Said plainly rather than left to imply someone is looking at a broken dashboard.
  - ⚠️ **A guard against a regression this fix could have introduced.** `regul_modes` is read **unfiltered** on purpose ([#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94) — narrowing it would delete entities), so a value there is whatever Klereo sent, and a bare `value in PARAM_SENTINELS` raises `TypeError` on anything unhashable. That would have turned "one setpoint reads `-2000`" into "the sensor platform does not set up at all". The measured payloads carry only scalars there, so this is a guard, not a sighting.

### Verified

- **397 tests** (up from 387). **Six negative controls**, each reddening its own witness and nothing else: the construction site left unmapped; the refresh site left unmapped; the `isinstance` guard removed; the mask written `if not value` (which swallows every zeroed counter — `PARAM_COUNTER_TYPES` is full of them); `-1` added to the sentinel set, which `const.py` calls "a false friend that happens to work" since `NO_REFERENCE_PROBE` uses it for *no reference probe*; and the entity suppressed instead of its value masked.
- **`0` and `-1` are asserted to survive**, one parametrised case each. Without them, "the sentinel is masked" would be compatible with "any small negative number is masked", which is the over-correction the issue names.

## [1.13.0] — 2026-08-30

### Added

- 🔴 **The diagnostics export now carries the raw `GetPoolDetails` payload** ([#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145)). It exported `asdict()` of the typed models and nothing else, so it was **structurally blind to every field the integration does not already parse** — that is, to exactly the fields the next question is about. `outs[]` carries eleven keys and `KlereoOutput` parses four; the seven it drops (`cloneSrc`, `flags`, `map`, `offDelay`, `realStatus`, `totalTime`, `updateTime`) were invisible.
  - This is not a comfort gap. The export is the **only remote instrument this project has** — it unblocked [#54](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/54), refuted [#117](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/117) and produced [#122](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/122). Answering [#141](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/141) needed `realStatus`, which meant a direct API call with the **owner's own credentials**. No reporter can do that for us, and we cannot ask them to.
  - ⚠️ `KlereoSystemInfo.raw` did not cover this: it holds the **`GetIndex`** response, which carries no `outs`. The two halves stay disjoint — `info.raw` is the `GetIndex` entry, `details.raw` the `GetPoolDetails` element — so nothing is published twice.
  - ⚠️ **`KlereoOutput` was deliberately NOT widened.** A field nothing reads is noise, and [#138](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/138) refused exactly that a week ago. The raw payload answers the question *instead of* growing the model; a negative control asserts the typed output still has four fields, so a later "while we're here" cannot pass unnoticed.

### Changed

- 🔴 **Five keys of that payload that nobody had ever ruled on now carry a written verdict** ([#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145)). `TO_REDACT` is a **security claim**, not a convenience: reporters are asked to paste this export into **public** issues on the strength of "credentials are redacted automatically". Publishing a raw payload means publishing an object whose key list comes from the server and can change without notice — and **a key nobody has judged is not a safe key**. That was the fault of #122, one layer shallower: `username` walked past the filter because nobody had enumerated what the object actually held.
  - **`plans` — in clear.** The only one of the five whose contents are *measured*: upstream reads it as a list of `{index, plan64}`, the base64 time-slot programme of an output (`klereo.class.php:1095`). It says when equipment runs, not who owns it, and the same schedule is already visible through the `select` entities.
  - **`device` — in clear.** `docs/klereo-api.md` documents it as "index du bassin dans le POD", measured `0` in [GitHub #57](https://github.com/JonBasse/ha-klereo/issues/57). An ordinal that says nothing without `podSerial`, which is redacted.
  - **`idLinked` — in clear**, on exactly the ground `idSystem` is: an internal Klereo key naming another system, tied to no person. Measured `None` in GitHub #57. ⚠️ It is **not** `idAddress`, the key of the postal address, which *is* redacted — the names are close and the verdicts are opposite.
  - **`register` — redacted.** Contents never measured and named in **no** source: not upstream, not `docs/klereo-api.md`, not any issue. The name reads two ways and only one is safe — a hardware register dump like the `tabHW`/`tabSW` beside it, or a *registration* record, which is where a name, an e-mail or an order reference would live.
  - **`podinfo` — redacted.** Same absence of evidence with a stronger prior: it is by name the information block of the POD, the box whose two identifiers are *both* already redacted (`podSerial`, `pin`). Redaction matches on key **names**, so the same serial repeated in there under any other spelling — `serial`, `sn`, `mac` — would have gone out in clear.
  - 🔴 **Those two are redacted to their SHAPE, not to a blank.** Blanking them would be safe and would recreate, one level down, the very blind spot this issue is about: nobody could ever judge them from an export, and the only way out would be another direct API call with the owner's credentials. The export now names their keys without publishing a single value, so the **next** export anyone pastes settles the question. A negative control feeds the summariser a container full of values and fails if any of them reaches the output.
  - The summary pass runs over the **whole** export, not over the raw payload alone. A rule applied at one address is a rule that misses the next address.

### Fixed

- **The README's list of redacted fields had drifted behind `TO_REDACT`, and now cannot again** ([#145](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/145)). It named five fields where the set held eleven — `podSerial`, `Address` and `emailNotify` were redacted and documented nowhere. The list is written *as an enumeration*, deliberately ("so you can decide rather than trust a blanket promise"), so a list that is really a sample is worse than none.
  - This is where #145 turned a latent gap into a live one: all three of those ride on the `GetPoolDetails` payload, which nothing exported before this release.
  - A test now asserts, one key at a time, that every member of `TO_REDACT` is named in the README — by its wire name **inside its backticks**, since a bare substring would let `Address` be satisfied by the `idAddress` two words away. Four fields described in prose (`password`, `jwt`, `token`, `login`, `username`) map to the wording a user actually sees; anything else added to the set has to appear verbatim or the suite reddens.
  - The section also now says what a reader could not have known: that the export carries the raw API response, that `register` and `podinfo` are blanked for a *different* reason than the credentials, and that a multi-pool account should attach the file rather than paste it.

### Verified

- **The redaction reaches the raw payload, and it reaches depth.** `pin` coming back `**REDACTED**` *from the raw payload* is what distinguishes "redacted" from "redacted at the one address we already had our eyes on" — the export's own blind spot, restated. A sensitive key nested **two levels deep**, and one inside a **list of dicts**, are both asserted rather than assumed: `async_redact_data` recurses through mappings and lists, and that recursion is the half that makes the security claim true or false.
- **Size, measured rather than discovered at a reporter's.** On a payload built from the 70 top-level keys of GitHub #57 with the measured probe and output shapes, one pool's export goes from **9.5 KiB to 22.2 KiB** — ×2.34. Comfortably pasteable for one pool; ⚠️ a **three-pool account lands near 64 KiB**, which is GitHub's per-comment limit, so multi-pool reporters should attach the file rather than paste it.
- **387 tests** (up from 344). **Nine negative controls**, each reddening its own witness and nothing else: the coordinator not passing the payload; the coordinator passing the *merged* view instead; the model dropping it; the summary pass removed; `podinfo` dropped from the unjudged set; `coordinator_data` left unredacted; the summariser leaking values instead of key names; the three cleared keys redacted anyway; and the README reverted to its pre-#145 wording.

## [1.12.0] — 2026-08-30

### Changed

- **Command confirmation no longer blocks, and a write is now legible in the log** ([#140](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/140)). Klereo documents two routes for reading back a queued command: `WaitCommand`, which waits for the end of execution, and `CommandStatus`, which returns immediately. The integration used the blocking one under a 10-second client timeout. The reporter of [GitHub #58](https://github.com/JonBasse/ha-klereo/issues/58) measured the real latency at **1 to 2 seconds**, consistently, which left the blocking route nothing to buy — it only held a user-facing service call open.
  - 🔴 **The route and the poll are one change, not two.** `CommandStatus` returning immediately means a single call lands on an in-flight status almost every time; switching the route alone would have reported **every** write as unconfirmed — silently, at debug level, and looking exactly like a success. A negative control covers it.
  - **A rejection stays a verdict.** Status 13 and friends leave the loop at once instead of being polled into an exhausted ceiling, which would have downgraded a refusal to "unconfirmed" — the failure [#95](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/95) exists to prevent. Also covered by its own negative control.
  - **An exhausted ceiling is a warning, not a debug line.** Giving up on a command is not routine and should not require debug logging to notice.

- 🔴 **The default polling interval is now 10 minutes, and 10 is also the minimum** ([#139](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/139)). Klereo's own API documentation says the server refreshes every 10 minutes and warns that polling faster risks a ban — verbatim, relayed by the reporter of [GitHub #58](https://github.com/JonBasse/ha-klereo/issues/58) on 2026-08-28 and now committed to `docs/klereo-api.md`. The integration was defaulting to 5 and allowing 1.
  - **This is not a freshness trade-off.** Above one call per 10 minutes the server returns the same payload, so the faster interval bought no information at all — it only spent risk.
  - **And the risk was not ours.** A ban lands on the *user's* Klereo account, costing them this integration *and* their normal access to the service, for something they never asked for.
  - 🔴 **The floor binds on read, not only on the options form.** `scan_interval` is a persisted option and `__init__.py` serves whatever is stored, so bounding the form alone would have left every install configured before this release polling at its old rate, silently — the form is only re-validated if the user happens to open it. `KlereoCoordinator` therefore clamps what it is given.
  - ⚠️ If you had deliberately set a *slower* interval, it is untouched: the bound is from below only, and a negative control covers that so "clamped to 10" can never quietly become "forced to 10".
  - ⚠️ **What the source does not say**, and what this release does not claim: neither the ban threshold nor its window, nor whether anyone was ever banned. What is established is that faster polling is *useless* and that Klereo *warns*. That is enough to change the default and not enough to alarm.
  - The options form now carries a description explaining the floor — a bound with no stated reason is a bound someone removes.
  - 337 tests. Four negative controls, each reddening its own witness and nothing else: the clamp removed, the form floor lowered, the default lowered, and the README reverted to its old wording.

### Fixed

- **A successful write used to log nothing at all** ([#140](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/140)). Confirmation only spoke on degraded paths — no command id, an unreadable status, a rejection, a command still in flight. On `status: 9` it was silent.
  - 🔴 So the silence meant two opposite things: *"Home Assistant never sent anything"* and *"sent, accepted, and confirmed by Klereo"* produced **the same trace — none**. The reporter of [GitHub #55](https://github.com/JonBasse/ha-klereo/issues/55) hit exactly that while testing his heat pump and asked where to look; there was nowhere.
  - Every write now logs its emission before the answer is known, and its verdict with the `cmdID`, both at debug level. A reporter can tell those two cases apart without us, and correlate the id with a direct REST call.

- **`SETTING_CONTAINERS` no longer states a rule one payload cannot support** ([#138](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/138)). Its comment said an installation returns *all three* containers, and used that to retire the "which one does this install send?" framing of [#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94). One installation does; Bioul returns `ExtraParams` **empty**. The sentence was true of the payload it came from and false as a generalisation — and it was as a generalisation that it retired something.
  - No behaviour was ever wrong: an empty container adds no key and overwrites none, which is exactly what the merge order guarantees. The **precedence** half of #94 stays retired.
  - The **coverage** half does not. Any key upstream reads only from `ExtraParams` — the hybrid chlorine counter `HybChl_*` is one — cannot exist on an installation that returns it empty, and nothing here distinguishes "no hybrid pump" from "container not sent". The comment now says so.
  - ⚠️ Deliberately left alone: `models.py` cannot tell an **absent** `ExtraParams` from a **present-but-empty** one, so we do not know which Bioul returns. Recording the difference would add a field nobody reads, for a question nothing is currently waiting on.

- **`docs/klereo-api.md` no longer records the polling cadence as unverified.** Its reserve 3 named this exact missing sentence when the document was committed on 2026-08-24; @nopbop supplied it on 2026-08-28, and it now has its own section.

## [1.11.0] — 2026-08-27

### Fixed

- 🔴 **A disabled water setpoint no longer appears as a sensor reading `-2000`** ([#135](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/135)) — a regression introduced in 1.10.0 and fixed before it could reach anyone who had not already updated. The read-only fallback added in [#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128) was right for the pH, Redox and chlorine setpoints, which **were** sensors before they became writable, so keeping theirs deletes nothing. It was wrong for the water setpoint, which never was one: there the fallback did not preserve an entity, it **invented** one — and since this platform does not filter sentinels, the invented value was `-2000`. That is the same pinned-nonsense control 1.9.0 refused to create for the thermostat, reintroduced through the fallback door.
  - Measured on a live diagnostics export, not inferred: an installation reporting `access: 10` with `ConsigneEau: -2000`. The reporter of [GitHub #55](https://github.com/JonBasse/ha-klereo/issues/55) carries the same sentinel.
  - **The rule is "never delete", not "always fall back".** A setpoint that was already a sensor keeps its sensor even at a sentinel — removing it would be the very harm #128 exists to avoid. The asymmetry is deliberate and tested in both directions.
  - ⚠️ If you installed 1.10.0 and gained a *Water Setpoint* sensor reading -2000, this release stops providing it; remove it from the entity registry.
  - Same measurement settles an open question from #128: `access` **is** readable in practice, and at level 10 that installation keeps its three setpoint sensors and gains no writable ones — which is #128's fallback working exactly as designed. Without it, three entities would have disappeared.

- 🔴 **Entities now actually become unavailable when their probe or output disappears** ([#130](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/130)). Five platforms set availability as an attribute — `self._attr_available = False`. `CoordinatorEntity.available` is itself a **property**, and a property shadows that attribute entirely, so the assignment changed nothing any entity ever reported. A sensor whose probe vanished from the payload kept its last reading **forever**, silently; only a failed refresh made anything unavailable, and that is global to every entity at once.
  - Availability is now a property on `KlereoEntity`, narrowed by each platform that follows a particular probe or output. `super().available` stays in the conjunction, so a failed refresh keeps barring — that was the half that already worked.
  - The pattern was already written and shipped in the `climate` entity ([#118](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/118)); this propagates it to the other five and moves the shared half into the base class rather than copying it eight times.
  - ⚠️ **This is a visible behaviour change.** Dashboards and automations that read a Klereo entity may start seeing `unavailable` where they never have. That state is the truthful one — the value they were reading was stale — but it is new, and templates that assume a number may need a guard.
  - 🔴 **The nine assertions covering this were green over a completely inert mechanism**, because they asserted the attribute the code had just written rather than what Home Assistant reads. The same failure as [#115](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/115), a second time. Every one is rewritten to assert `.available`, and the proof that the distinction is real is that before the fix the `is False` assertions reddened while the `is True` ones stayed green — `_attr_available` defaults to `True`, so they were passing for a reason unrelated to the code.
  - 324 tests. Seven negative controls, each reddening its own witness: the base rule removed, `super().available` dropped, and the narrowing dropped in each of `sensor`, `binary_sensor`, `switch`, `select` and `climate`.

## [1.10.0] — 2026-08-27

### Added

- **pH, Redox and chlorine setpoints are now writable** ([#128](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/128) / [GH #54](https://github.com/JonBasse/ha-klereo/issues/54)). They were already exposed as read-only sensors; they now become `number` entities on accounts allowed to write them, alongside the water setpoint that was the integration's only writable one.
  - **Upstream writes exactly four setpoints and no others**, and this now matches them one for one. The Klereo API's `SetParam` takes an arbitrary parameter name, so it may well accept more — but every extra name would be a guess, which is the mistake [#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94) exists to record.
  - 🔴 **The "pH drift adjustment" the request asked for does not exist upstream.** It appears in no command, under no name, anywhere in the Jeedom plugin. It is absent here on purpose, not by oversight.
  - **They need account access level 16 (advanced user), not 20 (pool professional)** — the direct answer to the question the reporter asked. Level 20 gates the *outputs* 2, 3, 8 and 15, and never a setpoint.
  - The pH setpoint carries one extra condition upstream, `pHMode > 0`, which this integration had never read. An installation that regulates no pH is not offered a pH setpoint to write.
  - **Bounds come from the payload** (`pHMin`/`pHMax`, `OrpMin`/`OrpMax`). Chlorine has no bounds keys at all and is fixed at 0–5 mg/L, exactly as upstream: inventing a `ChloreMin`/`ChloreMax` pair to make the table uniform would be a guessed wire name.

### Changed

- 🔴 **A setpoint whose write is refused now keeps its read-only sensor** instead of disappearing. Before this change the `sensor` platform dropped every key that *could* be a `number`, without asking whether the `number` had actually been created — so promoting the three setpoints above would have **deleted** them outright from every account below access 16, including the account of the reporter who asked for the feature. Both platforms now share one guard, and cannot disagree about a key.
  - As a consequence, a read-only account (access 5) or a heat pump without a setpoint now shows a **Water Setpoint** sensor where it previously showed nothing. That is an addition, and the safe direction.
  - ⚠️ **On an account that *can* write them, the three former sensors are replaced by `number` entities with new IDs.** The old `sensor.*_ph_setpoint`, `*_redox_setpoint` and `*_chlorine_setpoint` entities stop being provided and will show as unavailable until removed from the entity registry. Automations referencing them need updating to the `number.*` equivalents.

- ⚠️ **What this could not be verified against:** no installation in the file is known to sit at access level 16, so no test proves a write actually lands. A refusal has been visible as command status 13 since [#115](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/115) — but only for someone who tries.

## [1.9.0] — 2026-08-27

### Added

- **A `climate` entity for the heat pump** ([#118](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/118) / [GH #59](https://github.com/JonBasse/ha-klereo/issues/59)). It aggregates what was already exposed separately — the water probe, the `ConsigneEau` setpoint, the KlereoTherm mode and the on/off write — in the form Home Assistant's thermostat card expects. The four KlereoTherm modes map one for one onto Home Assistant's `off` / `auto` / `cool` / `heat`, which is a rename rather than an adaptation.
  - **The existing switch, select and number entities are not replaced.** They are what people have already wired into automations; this one is added beside them.
  - **`hvac_modes` is the same table as the mode select**, shared in one place rather than copied. A thermostat offering `cool` on an on/off heater would be the defect fixed below, more visible — and a second copy of that table is a drift waiting to happen.
  - **Created only where a heating output is actually reported**, and the current temperature is read from the probe Klereo says it regulates on, not from whichever probe happens to report °C first.
  - 🔴 **A disabled water setpoint keeps the entity and drops the target.** Both measured installations report `ConsigneEau: -2000`. The thermostat still shows the water temperature and still switches the pump, rather than pinning a control to -2000 °C or vanishing; a temperature write is refused outright, since a service call can reach an entity that does not advertise the feature.
  - **Turning it on sends *Heating*, never *Auto*** — the 1.5.3 fix carried over rather than re-decided, and right for every heating type including those that cannot do Auto at all.
  - ⚠️ **What this could not be verified against:** the one installation this repository has direct access to has no heating output at all, so no test proves a command reaches a real heat pump. [GitHub #55](https://github.com/JonBasse/ha-klereo/issues/55) is open on exactly that.
  - 26 tests. Six negative controls, each reddening its own witness: copying the mode table instead of sharing it, reading the wrong probe, creating the entity without a heat pump, exposing a sentinel setpoint, turning on into Auto, and setting availability as an attribute.

- **Probe sensors now say which regulation they drive** ([#107](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/107)). A pool often carries two probes reading °C and only one of them is the one the box heats on; Klereo names it, in four fields (`EauCapteur`, `pHCapteur`, `TraitCapteur`, `PressionCapteur`) this integration had never read. They now surface as a `regulation_reference` attribute on the designated probe sensors — an attribute rather than a new entity, since the reading was already exposed and it was its **role** that was missing.
  - Confirmed on a live payload (GitHub [#57](https://github.com/JonBasse/ha-klereo/issues/57), 2026-08-26): `EauCapteur: 16`, `pHCapteur: 17`, `TraitCapteur: 18`, and all three resolve to probes of the matching type.
  - 🔴 **`-1` means "this regulation has no reference probe", not "unknown".** The same payload carries `PressionCapteur: -1` on a pool with no pressure sensor. Both cases end up creating no attribute, so only the log tells them apart: a regulation with no probe stays at debug, while an index naming a probe the payload does not carry is a self-contradicting payload and earns a warning. Confusing the two would cry wolf on every pool without a pressure sensor.
  - It is deliberately **not** `PARAM_SENTINELS`. Those mark a disabled or unknown *setpoint*, and a setpoint of `-1` is a real value — reusing them here would be a false friend that happens to work.
  - The attribute is a list, and **absent** rather than empty on a probe that drives nothing: an empty list reads as a claim that we looked and found none, which is not what an installation sending no reference fields is saying.
  - 10 tests. Four negative controls, each reddening its own witness: treating `-1` as unresolved, emitting the attribute when empty, defaulting an absent field to `0` (a valid probe index), and freezing the attribute at creation instead of re-reading it.

- **Consumption counters and product consumption** — the oldest request on the tracker, open since March and asked by three reporters ([#54](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/54) / [GH #54](https://github.com/JonBasse/ha-klereo/issues/54)).
  - **Run time**, as sensors: filtration, pH- pump, liquid chlorine pump, hybrid chlorine pump and heating, each as *Today* and *Total*, plus chlorine produced by electrolysis. Exposed in the API's own units — **seconds**, and milligrams for the electrolysis — rather than divided down to hours the way the Jeedom plugin does: Home Assistant renders a duration by itself, and a sensor whose value equals the payload is one a bug report can quote.
  - 🔴 **Product consumption in millilitres and litres**, which is what was actually asked for — litres of pH-, not hours of pump. Klereo does not send a volume: it sends a run time and a dosing-pump flow rate, and the app multiplies them. This is the one figure here the API does not carry, and it is the rule the platform now follows: **we compute only what is not on the wire.**
  - **Each sensor appears only if the payload carries its keys**, so an installation shows the equipment it has and nothing else. A consumption sensor additionally needs the flow rate: no flow rate, no consumption entity — and the run-time sensor stays, because it never needed one. That gate is a reading, not a guess.
  - It is also what keeps the two chlorine pumps exclusive. Upstream branches on a `HybrideMode` flag to choose between the liquid and the hybrid pump; the payload already says which one exists, and a second source for a fact we can read directly is a drift waiting to happen.
  - **The keys are admitted by name, never by a `*_TodayTime` suffix rule.** A suffix rule would look identical on all three measured payloads and then admit whatever Klereo adds next, sight unseen — the mistake [#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94) exists to record. Every name comes from the upstream plugin, and every one is now confirmed on a live payload — the flow-rate keys included, read in [GitHub #55](https://github.com/JonBasse/ha-klereo/issues/55) on 2026-08-26.
  - ⚠️ **No pH+ counter exists.** The original report asked for pH+ alongside pH- and chlorine; neither the upstream plugin nor any measured payload carries one.
  - 17 tests. Five negative controls, each reddening its own witness: removing the flow-rate gate, dropping the counter units, removing the curated list, swapping the daily and total divisors, and turning an unreadable reading into `0` instead of unknown.

### Fixed

- 🔴 **The heating output offered `Auto` and `Cooling` to hardware that has neither.** Output 4's mode select handed out all four KlereoTherm modes regardless of the heating type installed, so an on/off heater was offered *Cooling* ([#124](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/124)). Upstream has never done this: `klereo.class.php` l.929 builds the list from `HeaterMode`, and only 2 (KlereoTherm heat pump) and 4 (other heat pump) get Auto and Cooling. Type 1 — a heat pump *or* an on/off heater — is what the measured installation has.
  - 🔴 **Nothing signalled it, and nothing could have.** Picking the inert option gets `{"status":"ok"}` and a box status of 9. There is no refusal to catch: it is a command the hardware accepts and does not execute. ⚠️ The two-step confirmation repaired in 1.8.0 ([#115](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/115)) reads that 9 and **confirms** it — verification proves transmission, never effect. Third occurrence of the same shape, after [#104](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/104) and [#105](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/105).
  - **An unknown heating type still gets all four modes.** The gate is written as a positive list of the types *known* to be heat-only — 0, 1 and 3 — which is the inverse of upstream's "everything that is not 2 or 4". The two differ exactly on a value we cannot read, and there over-filtering is the dangerous direction: it would delete a control an installation uses today, to fix an option that is merely inert. Same rule as [#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94) and #104, biting the other way round.
  - **Offering is narrowed; reading is not.** A heat-only installation that nevertheless *reports* Cooling is still shown as Cooling. Refusing to read a mode we chose not to offer would turn "our gate is wrong here" into "unknown" — the #105 failure, one level up — and that report is the only signal that the gate is mis-typed.
  - The gate is re-read on every refresh, not only at discovery: an entity is created once, so a `HeaterMode` arriving in a later payload would otherwise never take effect.
  - It does **not** touch output 4's switch. Turning an on/off heater on with `HEAT_MODE_HEATING` stays correct for every type — that is the 1.5.3 fix. It does not guess `aqPACType` either; no measured payload carries it.
  - 16 tests. Two negative controls, one per direction, and they discriminate: neutralising the filter reddens the three heat-only types and nothing else; treating an *unknown* type as heat-only reddens the "unknown never bars" arms **and two pre-existing tests** — which is the harm made visible, since those fixtures are installations carrying no `HeaterMode` at all.

- **A release's three places can no longer diverge in silence** ([#101](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/101)). Publishing correctly requires `manifest.json`, a `CHANGELOG.md` section and a `vX.Y.Z` tag to say the same number, and nothing verified it. `scripts/check_release_agreement.py` now does, as a CI job on every push.
  - **It checks every tag, not only the current version.** Checking the manifest alone would not have caught **v1.5.2 — tagged and published with no CHANGELOG section at all**, because by the time anyone looked the manifest had moved on. ⚠️ That section is **not** invented retroactively: its content is lost, a plausible one would turn a visible hole into a false certainty, and it is allowlisted instead — which keeps the check able to fail on a *new* hole rather than being permanently red.
  - 🔴 **No tags found is a failure, never a pass.** A shallow checkout leaves nothing to disagree, so the check would otherwise report success having verified nothing.
  - **The published half is a ritual step, not a CI job, and that is measured rather than chosen.** The issue proposed a `release: [published]` trigger; this repository has **zero** Forgejo releases — only tags — so that trigger would never fire, and a check that cannot fire is worse than none.
  - 🔴 **Its first version reported a correctly-published release as broken.** It compared a local *commit* sha against GitHub's *tag object* sha, which differ on an annotated tag — every tag here is one. Both unit-test fixtures agreed with whatever the code asked them for; only running it against the real v1.8.1 showed it. The check now resolves the ref to a commit on both sides.
  - `CLAUDE.md` points at the script instead of describing it — prose describing a control is what #89 already cost this repository once.
  - ⚠️ **Its first CI run went red, and the guard was right.** `actions/checkout` fetches no tags by default, so a test that swept them found none and the "no tags" guard fired in the `test` job. The lesson is about the test, not the guard: a unit test must not depend on how the job running it checks out the repository. The tag sweep is covered by fixtures and by the job whose checkout sets `fetch-depth: 0` for exactly this reason.
  - 19 tests, plus the negative control the issue asked for, run against the real tree: bumping `manifest.json` without touching `CHANGELOG.md` fails the check, removing v1.5.2 from the allowlist fails it, and both real published releases pass.

- **The new `climate` entity reports availability through a property, not `_attr_available`.** `CoordinatorEntity.available` is itself a property, so it shadows that attribute entirely and assigning to it changes nothing an entity ever reports. 🔴 **The integration's other five platforms all do exactly that**, so their entities never go unavailable when their probe or output disappears from the payload — and nine tests assert the attribute the code just assigned, staying green over a mechanism that does nothing. Measured 2026-08-26 with a positive control, and filed as [#130](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/130) rather than repaired here: fixing it changes what five platforms report, which deserves its own release note and not a line in a feature PR.

### Changed

- **The README explains what to do when an entity's ID does not match its name** ([#121](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/121)). Home Assistant derives an entity ID from its name once, at creation, and never revisits it — so an installation set up before v1.5.2, when two probe types were mapped to each other's names, still carries `sensor.klereo_water_temperature` on its **air** probe. The displayed name has been right since the fix; the ID is frozen wrong for good.
  - 🔴 **Nothing looks wrong.** Both entities exist, carry plausible readings in the right unit, and the UI shows the name, which is correct. It only bites someone who writes the entity ID into a template or an automation and quietly gets the other probe — a pool reading 23.7 °C instead of 28.3 °C is credible in any season.
  - The note **explains how to tell the two readings apart from the values themselves**, rather than asking anyone to take a name on trust: water has a large thermal mass and barely moves, air swings several degrees across a day. The steadier one is the water. Being the warmer one is *not* a reliable test — an unheated pool on a hot afternoon is the cooler of the two.
  - **A note, not a `repairs` entry.** Renaming entity IDs from code would break the automations the freeze exists to protect, and nothing distinguishes an ID frozen wrong from one the user chose. A repair flow firing on someone who renamed their entities deliberately would be a new nuisance in exchange for a defect nobody has reported.
  - A test now pins the two probe-type names explicitly, so the inversion cannot come back: it would be invisible on screen for existing users and permanent for new ones. An entity name is a public API from the first install onwards.
- The README no longer says which settings container an installation returns "has never been measured". It has been, three times, and installations differ: `RegulModes` and `params` are always present, `ExtraParams` on some installations only.

## [1.8.1] — 2026-08-26

### Security

- 🔴 **Diagnostics exports leaked the account username, the box `pin` and Klereo's customer reference.** Redaction covered the password and the session token and nothing else — so an export contained `username` in clear, which is the half of the credential the password is not ([#122](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/122)).
  - This is not theoretical exposure: the project **asks reporters to paste diagnostics into public issues** on the strength of "credentials are redacted automatically". Anyone who did as they were told published their login.
  - ⚠️ **A user had already judged this correctly.** Pasting a payload in GitHub [#57](https://github.com/JonBasse/ha-klereo/issues/57), the reporter hand-redacted `pin`, `compta` and the pool nickname to `XXX` rather than trust the promise. `TO_REDACT` now encodes his judgement.
  - `username`, `pin`, `compta`, `idAddress`, `podSerial`, `Address` and `emailNotify` are now redacted. The system id, pool nickname, access level and every probe/output/parameter reading are deliberately **not** — an export redacted into uselessness is one nobody pastes, and the export is what unblocks these reports.
  - The README now **lists** what is and is not redacted instead of promising "sensitive data", and warns that a raw **debug log** carries no redaction at all.
  - 🔴 **Exports already published are not repaired by this.** Redaction happens at generation time; a file pasted yesterday still reads as it did.
  - 6 tests, one per field rather than one batch — a batch that loses a field to a typo still passes on the others, which is how a redaction set comes to cover less than it claims. The negative control is that over-redacting the system id or pool nickname reddens its own test: breaking the export would not be a fix.

## [1.8.0] — 2026-08-26

### Fixed

- 🔴 **Command confirmation never fired — on any install, since 1.6.0.** 1.7.0 fixed `_command_id` to read the `response` shapes `docs/klereo-api.md` documents, and left `_command_status` reading only the bare integer and the JSON array. The first payload anyone has **measured** (GitHub [#55](https://github.com/JonBasse/ha-klereo/issues/55), 2026-08-26, four samples) is neither: `response` is a single **object**, `{"cmdID": …, "status": 9, "startTime": …, "updateTime": …, "detail": "Ok"}`. It fell through to "no status", so every write logged `unreadable command status` and returned unconfirmed ([#115](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/115)).
  - The cost is not the log line: a **status 13 (insufficient rights) never raised**, which is the exact silent failure `#95` built this mechanism to remove, and `#104` later had to work around at the gating level. Statuses 10, 11, 17 and 19 were equally mute.
  - **The object form is now read**, matched on `cmdID` the way the array branch already was. A `cmdID` naming a *different* command disqualifies the verdict; a missing one does not, since no install has been measured to always send it.
  - Reading a third shape cannot regress the two already read — the same property that made 1.7.0's change safe without hardware.
- 🔴 **Why 11 passing tests proved nothing.** Every test in `TestCommandConfirmation` and `TestDocumentedListShape` builds its own fixture from the two *assumed* shapes, so all of them stayed green while the mechanism was inert. A test whose fixture is the assumption it should be controlling discriminates nothing. The 6 new tests quote the reported payload **verbatim**, and the negative control is that removing the `cmdID` guard reddens exactly the one test written for it.
- This does **not** explain the heat pump that still fails to start on a status 9, also reported in GH #55. The verdict becomes readable; it does not become different.

### Changed

- **The debug line that records the payload shape now logs what each setting container CARRIES**, not only that it is present. Its first real reading (GitHub [#57](https://github.com/JonBasse/ha-klereo/issues/57), 2026-08-26) showed `RegulModes`, `params` and `ExtraParams` **all three present in the same response** — which retires the "which container does this installation return?" framing of [#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94) and leaves the question that actually blocks [#54](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/54) untouched: which *keys* each of them carries.
  - 🔴 An instrument one level too shallow reads as an answer. This line was added in 1.6.0 precisely so the next report would be a measurement rather than a guess; it cost a second round-trip to a reporter anyway, because top-level names cannot say where `ConsigneEau` or the consumption counters live.
  - A container the payload **omits** is not logged, rather than logged as empty — "not sent" and "sent empty" are different facts about the API, and telling them apart is the whole point of the line.
  - The three container names are now one constant, pinned by a test to the merge order `settings` implements. Nothing else stopped a comment from asserting the opposite of the code beside it, which this project has shipped once already.

### Added

- **Klereo's alerts are now a sensor.** `state` is the number of active alerts, and the full list — code, label, the meaning of its parameter, `level`, timestamp — is in its attributes, so `> 0` is a trigger and the attributes say what is wrong ([#57](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/57), requested by an external reporter who also chose this shape over one entity per alert code).
  - ~50 alert labels ported from the upstream Jeedom plugin. `docs/klereo-api.md` does not document alerts at all — its field lists are elided — so upstream is the only source, cross-checked against the one payload anyone has measured (GitHub [#57](https://github.com/JonBasse/ha-klereo/issues/57), 2026-08-26).
  - 🔴 **The state is `len(alerts)`, never Klereo's `alertCount`.** The measured payload carries `alertCount: 0` beside one active alert — the reporter noticed it himself. Reading that field would show a healthy `0` over a real alert, on the entity whose whole job is to not be a false green. Upstream computes the count the same way; the reported figure is exposed as an attribute so a divergence stays visible instead of silent.
  - 🔴 **`param` means a different thing per code**, and rendering it raw would be wrong for most: a probe index for 1, 7, 8, 10 and 36; a flow id for 13 and 14; an output index for 35; an error code for 50-52, 54 and 61; a pump id for 53. Probe and output params resolve against **this installation's own** payload rather than a ported lookup table. A code with no documented `param` meaning gets no description rather than a plausible one.
  - **The entity exists even when nothing is wrong.** The `alerts` key is *absent* from a healthy payload, not present and empty, so keying the entity on it would create a sensor that appears only during a fault and takes its history away on recovery.
  - An alert code absent from the table is counted and shown by its number. The upstream table has real gaps and Klereo can add codes; dropping an unknown alert would hide a real one.
- 6 tests for the measured object shape, 25 for the alert sensor and 4 for the payload instrument (**191 total**, up from 156).

## [1.7.0] — 2026-08-25

### Fixed

- **The command confirmation added in 1.6.0 was shaped against a guess, and probably never fired.** `#95` was written without documentation and said so — `_command_id`'s comment declared *"The response shape is NOT measured"*. Klereo's own API documentation arrived on 2026-08-24 ([`docs/klereo-api.md`](docs/klereo-api.md), supplied by the reporter of [GH #58](https://github.com/JonBasse/ha-klereo/issues/58)) and describes `response` as a **JSON ARRAY** whose elements carry `cmdID`, `status`, `startTime`, `updateTime` and `detail` — while the code required `response` to be a **bare integer**. On the documented shape that check is false always, so the "rejected by Klereo" error was unreachable and 1.6.0 degraded to the pre-`#95` behaviour: write, do not verify ([#106](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/106)).
  - **Both shapes are now read**, in `_command_id` and in the new `_command_status`. Which one is live is still unmeasured; reading both cannot regress whichever it turns out to be, and that property is what made this safe to change without hardware.
  - The status is matched on **`cmdID`**, not on position — the documentation says each element represents a command, so a multi-element response is well-formed and taking `[0]` would report another command's verdict as ours.
  - Klereo's free-text **`detail`** is now surfaced in the error, since it is the only part of a rejection that can name the actual cause.
  - An empty `response: []` is treated as "no verdict yet", never as a rejection.
- 🔴 **Why no existing test caught this:** all eight of them mocked `{"status": "ok", "response": 9}`, the same integer form the code assumed. They were measuring the code's agreement with its own assumption rather than with the API — no quantity of tests of that family would have found it. The 7 new tests are written against the documented shape, and the negative control is that reintroducing the bare-integer read reddens exactly those and leaves the 8 original ones green.
- **An output in a mode the integration did not know was reported as "Manual".** `OUTPUT_MODES` carried four modes; Klereo's API documentation lists **ten** ([`docs/klereo-api.md`](docs/klereo-api.md)). Anything outside the four fell through to `self._modes[0]` — so an output genuinely in *Synchro filtration* appeared in Manual, a plausible value indistinguishable from the real thing, with nothing logged ([#105](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/105)).
  - **Four modes are now exposed and selectable**: Filtration Sync (4), Maintenance (6), Pulse (8) and Automatic (9), alongside the existing Manual, Time Slots, Timer and Regulation.
  - Modes **5 and 7 are deliberately never offered** — the documentation marks both *"USAGE INTERNE !! Ne pas utiliser"*. An output reporting one now reads as unknown rather than as Manual.
  - **The fallback is gone, and that is the actual fix.** Widening the table alone would have left the next undocumented mode reading as Manual. An unknown, unreadable or missing mode now reports nothing at all, which Home Assistant renders as unknown.
  - The heating output (4) is untouched and keeps its four KlereoTherm modes — upstream validates `{0,1,2,3}` there on the same line that validates the eight elsewhere.
- Two existing tests asserted the old behaviour and are superseded rather than adapted: one pinned "all four options", the other asserted that a *missing* mode reads as Manual — the defect itself, written down as an expectation.
- **The four "Pro" outputs offered controls that could never work.** Klereo's documentation says `newMode` is *"NON VALABLE POUR LES SORTIES 2,3,4,8,15"* ([`docs/klereo-api.md`](docs/klereo-api.md)). 1.5.3 fixed output 4, whose meaning there **is** known (the KlereoTherm mode); outputs **2, 3, 8 and 15** — pH corrector, disinfectant, flocculant, hybrid disinfectant — were never handled, and the integration built a `switch` and a `select` for every output without ever reading `access` ([#104](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/104)).
  - They are now **not offered below professional access (20)**, which is what upstream does rather than guessing the semantics (`klereo.class.php:1188`).
  - 🔴 **An unknown `access` never gates.** The field is optional, and "we do not know" must not remove an entity a working installation already has — the same rule, and the same reason, as the setpoint gate added in 1.6.0.
  - This does not guess what `newMode` means on those outputs for an account that *does* have access 20. The documentation says the value differs, never what it is; that stays unknown and unimplemented.
- Note that `#95` made this **visible** without fixing it: since 1.6.0 a write to one of these outputs surfaces status 13 (insufficient rights) instead of failing silently, so non-professional accounts started seeing errors on entities that should never have been offered.

### Changed
- Widening the table was safe without hardware because two independently written sources agree on the exact set Klereo accepts for writes — the documentation's ten minus its two internal-use entries, and the upstream plugin's `{0,1,2,3,4,6,8,9}` (`klereo.class.php:1198`).

### Added

- **Klereo's own API documentation is now committed** at [`docs/klereo-api.md`](docs/klereo-api.md) — supplied by the reporter of [GH #58](https://github.com/JonBasse/ha-klereo/issues/58) on 2026-08-24 and, until then, held only in a tracker comment. Everything this integration knew about the wire format came from re-implementing the Jeedom plugin or from guessing; this is the first primary source. Its header states what it leaves open, including the setpoint-container question it does **not** settle.
- 28 tests across the three fixes (**156 total**, up from 128).

## [1.6.0] — 2026-08-23

### Fixed

- **The water setpoint was read from a guessed container, so it appeared for nobody.** `ConsigneEau` is the only entry in `PARAM_TYPES` and therefore the integration's only `number` entity; it was read from `RegulModes`, a container the introducing commit declares guessed in its own comment and whose name appears nowhere in the upstream Jeedom plugin — which reads every setpoint from `params`. **Three** containers are now read — `RegulModes`, `params` and `ExtraParams` — in that order of precedence, so the change can only add a value, never alter one an existing install already shows ([#94](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/94)).
  - `ExtraParams` comes from an external reporter who read their own diagnostic export and named it alongside `params` ([GH #54](https://github.com/JonBasse/ha-klereo/issues/54), 2026-06-17) — the first real payload measured here, and independent confirmation that `params` is what the integration actually receives.
- **Setpoint bounds came from a hard-coded 10-40.** They now come from the `EauMin` / `EauMax` the API sends for your installation; the hard-coded pair is only a fallback.
- **Sentinel values were displayed as readings.** `-2000` (setpoint disabled) and `-1000` (unknown) no longer create an entity.
- **A rejected command looked exactly like a successful one.** `SetOut` and `SetParam` do not execute — they *queue*, and return a cmdID immediately, so their HTTP 200 means "accepted for execution", never "executed". The integration took that reply for a result, discarded the cmdID and refreshed. Every write is now confirmed through `WaitCommand`, and a status other than 9 raises an error in Home Assistant carrying the status label ([#95](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/95)).
  - The costly one is **13, insufficient rights**: upstream bars outputs 2, 3, 8 and 15 below access level 20, so a non-professional account commanding its pH corrector got a silent success.
  - Statuses 0 (pending) and 1 (running) are not failures and do not raise.
  - A command whose outcome cannot be read — no cmdID in the reply, which is what an expired JWT returns — logs a warning and behaves as before. The reply's shape is not measured, and turning a guess into a hard failure would break every write on an assumption.
  - A rejected command no longer triggers a data refresh; upstream refreshes only on status 9.

### Added

- The water setpoint is now gated the way upstream gates it, so it stops being offered where the hardware or the account does not have it: account `access` below 10, and `HeaterMode` 0 (no heat pump) or 3 (on/off heat pump, no setpoint). An **unknown** value never gates — a payload carrying neither field keeps the entity it has today.
- Keys from `params` and `ExtraParams` are exposed as read-only sensors only through the curated `PARAM_NAMES` list; upstream reads those containers at 40+ sites, so taking every key would create dozens of entities in every install.
- A `debug` trace of the detail payload's top-level keys on each refresh — the instrument that stops the container from being a guess at the next report.
- `API_URL_COMMAND_STATUS`, `CMD_STATUS_OK`, `CMD_STATUS_IN_FLIGHT` and `CMD_STATUS_LABELS` in `api.py`, plus `KlereoApi.command_status()`.
- 38 tests across the three fixes (**128 total**, up from 90).
- **HACS and `hassfest` validation run again**, on GitHub, where `hacs/action` can see the repository it is validating ([#89](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/89)). They had run nowhere since 2026-07-15. Two locks had to be lifted, neither of them CI configuration: the push-mirror moved to SSH + a per-repo deploy key (the classic PAT lacks the `workflow` scope, and GitHub rejects the *entire ref*), and repository-level GitHub Actions were re-enabled.

## [1.5.3] — 2026-08-23

### Fixed

- **The Heating switch turned the heat pump off instead of on.** On output 4, `SetOut`'s `newMode` carries the KlereoTherm mode, not the output mode — so the `OUT_MODE_MAN` (= 0) that every other output needs means **Off** there. The API answered `{"status":"ok"}` either way, so the command failed silently. `switch.turn_on` now sends `HEAT_MODE_HEATING`/`OUT_STATE_AUTO` and `turn_off` sends `HEAT_MODE_STOP`/`OUT_STATE_OFF` ([#55](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/55), [GH #58](https://github.com/JonBasse/ha-klereo/issues/58)).
- **The Heating mode select offered the wrong options.** Output 4 now lists `Off` / `Auto` / `Cooling` / `Heating` instead of Manual / Time Slots / Timer / Regulation, reads its current option from the same table, and pairs a non-Off mode with `newState = 2` (Automatic).
- **Every non-Manual mode change sent the wrong `newState`.** The select reused the output's current ON/OFF status; only Manual carries an ON/OFF state, while Time Slots, Timer and Regulation all expect `OUT_STATE_AUTO` (2). Manual now clamps a non-ON status to OFF rather than forwarding a meaningless `2`.
- The Heating switch reports **on** for status `2` (Automatic); on that output only `Off` means off.

### Added

- `OUT_STATE_AUTO`, `OUT_IDX_HEATING`, `HEAT_MODE_*` and `HEAT_MODES` in `api.py`, each carrying its upstream citation (`klereo.class.php` l.1377-1380 and the `outIndex === 4` branch at l.1525+).
- 13 tests covering the heating output's switch and select, plus the AUTO-state rule on ordinary outputs (90 tests total, up from 77).

## [1.5.1] — 2026-03-05

### Added

- **test_config_flow.py** — 10 tests covering `validate_input` (success, API errors, HTTP errors, timeout, password hashing) and `hash_password` utility ([#36](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/36)).
- **test_diagnostics.py** — 3 tests covering diagnostics output structure, sensitive field redaction, and `TO_REDACT` contents ([#37](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/37)).
- **test_number.py** — 6 tests covering `KlereoNumber` creation, initial value, `async_set_native_value`, coordinator update, availability, and device info ([#38](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/38)).
- **test_api.py** — 6 new tests for `_request_with_retry` (transient error retry, retry exhaustion, non-401 propagation) and `_parse_response` (valid JSON, invalid JSON, HTTP errors).
- Test suite now covers **56 tests** across 6 files (up from 31).

## [1.5.0] — 2026-03-05

### Changed

- Extracted `hash_password()` helper in `const.py` — replaces 3 duplicated SHA-1 hashing call sites ([#29](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/29)).
- Moved API wire constants (`API_URL_*`, `OUT_MODE_*`, `OUT_STATE_*`, `API_VERSION`, `API_COM_MODE`) from `const.py` to `api.py` where they belong ([#43](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/43)).
- Extracted `setup_discovery()` helper in `entity.py` — replaces triplicated discovery boilerplate across sensor, switch, and number platforms ([#31](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/31)).
- Config entry migration now uses HA's formal `async_migrate_entry` with `VERSION = 2` instead of inline migration in `async_setup_entry` ([#32](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/32)).

## [1.4.0] — 2026-03-05

### Fixed

- Entities now correctly become **unavailable** when their data disappears from the API (all entity types) ([#34](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/34)).
- `SensorStateClass.MEASUREMENT` is now applied per probe type — Cover Position and Generic sensors no longer produce misleading long-term statistics ([#26](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/26)).
- `KlereoParamSensor` now shows human-readable names (e.g. "Filtration Mode") instead of raw API keys ([#27](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/27)).
- `KlereoParamSensor` no longer applies `state_class: MEASUREMENT` indiscriminately.

### Changed

- Switch and number commands now route through `KlereoCoordinator` methods (`async_set_output`, `async_set_param`) instead of calling the API client directly — centralizes error handling and post-command refresh ([#30](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/30)).

## [1.3.1] — 2026-03-05

### Fixed

- Removed broad `except Exception` in coordinator that swallowed programming errors — unexpected exceptions now propagate with full tracebacks ([#46](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/46)).
- Guarded `int(status)` in switch against `ValueError` for non-numeric API responses — logs a warning and defaults to off ([#25](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/25)).
- Excluded `PARAM_TYPES` keys from sensor discovery to prevent duplicate entities (e.g. `ConsigneEau` appearing as both sensor and number) ([#28](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/28)).
- Fixed early return in `_handle_coordinator_update` for `KlereoParamSensor` and `KlereoNumber` — entities now correctly become unavailable when their system disappears from the API instead of keeping stale state ([#24](https://forgejo.dragonlance.xyz/JonBasse/ha-klereo/issues/24)).

## [1.3.0] — 2026-02-23

### Added

- **Number entities** — Water temperature setpoint (`ConsigneEau`) as an adjustable number entity (10–40 °C).
- **Diagnostics platform** — Download redacted diagnostic data for troubleshooting.
- **Re-authentication flow** — Expired credentials prompt re-entry instead of requiring removal.
- **Configurable scan interval** — Options flow to set polling interval (1–60 minutes).
- **Dynamic entity discovery** — New probes/outputs are added automatically without restart.
- **CI/CD pipeline** — GitHub Actions for linting (ruff), testing (pytest), and HACS validation.
- **Test suite** — 31 tests covering API client, coordinator, sensors, and switches.
- **KlereoCoordinator** — Dedicated coordinator subclass with parallel API fetching.
- **KlereoEntity base class** — Shared base with DeviceInfo and `has_entity_name`.
- **Type annotations** — Added throughout the codebase.

### Fixed

- Switch status comparison now handles string values from the API (`"1"` / `"0"`).
- `KlereoApiError` (JSON parse errors) no longer incorrectly triggers re-authentication.
- `device_info` uses safe `.get()` to prevent `KeyError` on partial API data.
- `KlereoParamSensor` now has `state_class` for long-term statistics support.
- Narrowed bare `except Exception` to specific error types.
- Normalized config entry `unique_id` to prevent duplicate entries.

### Security

- Credentials stored as SHA-1 hash instead of plaintext, with automatic migration.
- `firebase-debug.log` removed from repository.
- Diagnostics redacts sensitive data from both config entry and coordinator data.

### Changed

- Minimum Home Assistant version bumped to **2024.4** (from 2024.1).
- API client uses `asyncio.Lock` for re-authentication to prevent concurrent login storms.
- API client retries on transient errors (`ClientConnectionError`, `TimeoutError`) with 2s backoff.
- Switch commands wrapped with `HomeAssistantError` and use optimistic state updates.
- O(1) entity lookup via index dicts instead of linear scans.
- Extracted `_parse_response` helper to DRY up JSON parsing in API client.

## [1.2.0] — 2026-02-02

### Fixed

- Fixed broken switch commands — API parameter names were wrong.
- Fixed switch mode value — was sending mode=1 (Time Slots) instead of mode=0 (Manual).
- Fixed stale entities — sensors and switches never updated after initial load.
- Fixed sensor type mapping — types 1 (Air Temp) and 5 (Water Temp) were swapped.

### Added

- Proper error differentiation in config flow (`CannotConnect` vs `InvalidAuth`).
- Unique ID on config entries to prevent duplicate setups.
- Named constants for output modes and states.
- `SensorStateClass.MEASUREMENT` for long-term statistics.
- Config flow translations.

### Removed

- Dead `binary_sensor.py` that never created entities.

## [1.1.0] — Initial HACS Release

### Added

- Probe sensors for water quality monitoring.
- Output switches for pool equipment control.
- Regulation parameter sensors.
- Config flow for credential setup.
