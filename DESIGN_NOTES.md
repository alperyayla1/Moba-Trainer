# DESIGN_NOTES — Reference: Blindfold Chess (`denizcos/chess-master-1`)

Analyzed commit `7885cb7` ("keyboard satisfaction mode", 2026-09-18). The reference clone is read-only and nothing in it was modified.
Every value below comes from the project files (scene YAML, prefabs, `.meta`, ProjectSettings, scripts). Sprite colors were sampled from the PNGs, using the median of the opaque pixels in the button face.

---

## 1. Engine & packages

| Item | Reference (Blindfold Chess) | New project (as created) |
|---|---|---|
| Unity | **6000.0.58f1** (Unity 6.0 LTS) | **6000.5.4f1** ⚠ mismatch, see Open Questions |
| Render pipeline | URP 17.0.4, **2D Renderer** (`Renderer2D.asset`, Global Light 2D) | URP 17.5.0, Universal (3D) renderer, PC + Mobile assets |
| Camera | Orthographic, size 5, Solid Color clear `#000000` (α 0) | n/a |
| Input handling | `activeInputHandler: 2` (**Both**). Input System 1.14.2 is installed but **unused**. All code calls legacy `Input.GetKeyDown(KeyCode…)` | Input System 1.19.0 |
| UI | UGUI 2.0 + **TextMeshPro** (no UI Toolkit anywhere) | UGUI 2.5.0 |
| Other packages | Netcode for GameObjects 2.4.4, Lobby 1.2.2, Relay 1.0.5, Timeline, Visual Scripting, 2D feature set, Test Framework | AI Navigation 2.0.13, Timeline, Test Framework |
| Post-processing | No Volume in the scene (DefaultVolumeProfile is the untouched URP default) | — |
| Player settings | Company **Marmotsoft**, 1920×1080, Fullscreen Window, not resizable, vSync on in the higher quality tiers | — |

## 2. UI approach

- **One Screen-Space Overlay Canvas** with a **CanvasScaler** set to Scale With Screen Size at **1920×1080**, match 0.5.
- Every screen is a **sibling panel under `Canvas`**. Screens are switched with `SetActive`: enable the mode's objects plus its panel, and disable the menu panel.
- The UI is **sprite-driven, not color-driven**. Almost every `Image` has color `#FFFFFF`, and the look comes from the sprites.
- Button `Selectable` transition: **Sprite Swap**, fade duration **0.1 s**, with Normal, Hover and Pressed sprites.

### Fonts
| Font | Use | Count |
|---|---|---|
| **Vinque Rg SDF** (Vinque, by Typodermic) | Primary font for everything: titles, buttons, scores, inputs, logs | 79 texts |
| LiberationSans SDF (TMP default) | Only leftover default input fields (password/code) and the big flash text | 10 texts |

All text is **Regular**, color **white**. No bold or italic, except italic placeholders in the leftover default fields.

**Type scale (pt at 1080p):** 300 (full-screen flash overlay, 49% α) · **100** (big score / target) · 60 (prompt) · **50** (text inputs) · 42 (menu tiles) · **36** (body, status, logs, headers) · **24** (button labels, settings) · 20 / 14 (small inputs).

### Color palette (exact hex)
**Backgrounds and overlays**
| Role | Hex | Alpha |
|---|---|---|
| Camera / base background | `#000000` | 1 |
| Title backdrop (radial vignette) | `#000000` edges to `#313131` center | 1 |
| Mode panel dim | `#000000` | 0.39 |
| Board panel wash | `#FFFFFF` | 0.39 |
| Settings panel (dark maroon glass) | `#432222` | 0.39 |
| Log / scroll view | `#151212` | 0.39 |
| Alt dark glass | `#2F2A2A` | 0.39 |
| Neutral greys used on solids | `#4D4D4D`, `#505050`, `#414141`, `#323232` | 1 |

**Accents** (from the button sprites and solid images)
| Role | Normal | Hover | Pressed |
|---|---|---|---|
| **Violet** (primary action: New Game, dropdowns) | `#6C1B71` | `#9D26A4` | `#48114C` |
| **Crimson** (destructive or secondary: Resign, Reveal, Close, Quit) | `#701B1B` | `#A52626` | `#4B1212` |
| Disabled | `#5D5D5D` | — | — |
| Dropdown list bg (solid) | `#601666` | | |
| Solid crimson accents | `#631414`, `#681718` | | |
| Unused pack colors (Blue/Green/Yellow) | `#1B3070` / `#467319` / `#716E1B` | | |

**Text**
| Role | Hex | Alpha |
|---|---|---|
| Primary | `#FFFFFF` | 1.0 |
| Secondary (menu mode list) | `#FFFFFF` | 0.65 |
| Hint / placeholder | `#FFFFFF` | 0.35–0.49 |
| Off-white | `#E9E4E4` | 1.0 |

**Feedback** (in code): `Color.green` for correct and `Color.red` for wrong (raw Unity colors), and a yellow highlight `new Color(1, .85, .2)` = `#FFD933`.

Overall identity: **black, vignetted, gothic serif, grungy beveled violet and crimson bars, translucent maroon glass panels, white text.**

### Button and panel style
- Buttons use the **"RPG Button 7"** Asset Store pack. Sources are 660×140 textured, beveled "grunge" bars in 5 colors plus Disabled plus a Border element. The pack's readme recommends Vinque.
- Typical in-game size **~251×85**, label 24 pt Vinque white, centered. The legacy menu tiles used 42 pt labels.
- Menu or exit button: a white outline "exit door" icon (`Icon_Exit.png`, 250 px) in the top-left of every mode panel.
- Panels: flat, sprite-less `Image` with a dark translucent tint (39% α). There are no rounded corners, borders, shadows or layout groups on the menus. Elements are placed with absolute anchors, usually top-left.
- The Settings panel has a transparent drag header (`DraggablePanel`), so the window can be moved.

### Animations and transitions
- **No tweening library** (no DOTween or LeanTween) and **no Animators** on UI. Screen changes are **instant** `SetActive` swaps.
- Feel comes from **timed coroutines** rather than motion:
  - flash text (300 pt, 49% α) that shows for 1.2 s,
  - a blinking target square (`blinkInterval`),
  - correct/wrong square color that resets after a delay,
  - a board reveal for N seconds.
- `MusicManager.fadeDuration = 2` is declared but **never used**, so there are no music fades.

### Audio feedback
- **`UIButtonHoverSound`** is a singleton on the `UIAudio` prefab with DontDestroyOnLoad. It is the central SFX player and uses `PlayOneShot` on one AudioSource.
  - Hover (via `EventTrigger` or `HoverPlaySound`) plays a **mechanical-keyboard clack** sample (`hoverClip1`).
  - Click (`Button.onClick`, wired in the inspector) plays `click.wav`.
  - Switch / toggle plays `Clack_Minimal UI Sounds.wav`.
  - Typing plays one of 15 random clack samples at volume **0.45**, with separate delete and enter sounds (`KeyboardClackSoundRandom`).
  - The notification sound has its own AudioSource that ignores listener pause.
  - `AudioListener.pause` is set when the window loses focus.
- **`MusicManager`**: one title track, then a **shuffled dark-ambient playlist** (7 tracks in `MUSICAUDIO/`, Pixabay IDs), reshuffled after each loop.
- Settings: SFX toggle, Music toggle, Music volume (default **0.45**), Quit. Stored in **PlayerPrefs** (`GeneralSound`, `Music`, `MasterVolume`). **Esc** toggles the settings panel.
- Custom cursor: a pixel-art gauntlet (`Cursors v0.02/2665113.6_image.png`), applied with `CursorMode.ForceSoftware`. It is re-applied on focus and on scene change.

## 3. Menu flow and scene structure

```
SampleScene (the only scene in the build)
└─ Canvas (Overlay, 1920×1080)
   ├─ MainMenuPanelGOD      ← ACTIVE main menu
   │    title image (BLINDFOLD CHESS, glowing serif on a black vignette)
   │    mode list text (36pt, 65% white):  "a1: Coordinate Training / b2: … / e5: AI Battle / f6: Online"
   │    always-focused TMP input (50pt) → type the code + Enter → mode starts
   ├─ MainMenuPanelOld      ← legacy image-tile button menu (kept, inactive)
   ├─ CoordinateTrainPanel / CoordinateTraining2Panel / ColorModePanel / KnightModePanel
   ├─ BlindfoldModePanel (vs AI) / MultiplayerModePanel (lobby → room → battle)
   └─ Settings Panel (Esc, draggable, maroon glass)
Scene roots outside the Canvas: Main Camera, Global Light 2D, EventSystem, mode manager GameObjects
```

- **Signature interaction:** the main menu is **keyboard-first**. You type a short code instead of clicking, with an input field that is always focused (`AlwaysShowPlaceholder`) and keyboard clack SFX on every keystroke.
- Returning to the menu: the exit icon calls `CanvasUIManager.ReturnToMainMenu()`, which disables every Canvas child and non-essential scene root, then re-enables the menu objects.

## 4. Folders and code conventions

- **Flat** `Assets/Scripts/` holds all 31 scripts. There are **no namespaces and no asmdefs**. Editor tools live in `Assets/Editor/`.
- Asset folders are loosely named: `buttonss/`, `MUSICAUDIO/`, `Audio/`, `ChessAssets/`, and the vendor folders `RPG Button 7/` and `Cursors v0.02/`.
- File name ≠ class name in several places:

  | File | Class |
  |---|---|
  | `MainMenu.cs` | `MainMenuController` |
  | `MenuButton.cs` | `CanvasUIManager` |
  | `Hover.cs` | `HoverPlaySound` |
  | `Clacking.cs` | `KeyboardClackSoundRandom` |
  | `leScript.cs` | `LockBoardRect` |
  | `AutoFit.cs` | `ResponsiveGrid8x8` |

- **Naming patterns:** `XxxManager` for systems, `XxxMode` / `XxxModeManager` for game modes, `XxxUI` for mode views. PascalCase methods, camelCase fields.
- **Style:**
  - public serialized fields grouped with `[Header]` and `[Tooltip]`,
  - `[System.Serializable] ModeConfig { modeName, objectsToEnable[], modePanel }`,
  - singletons written as `public static X Instance { get; private set; }` plus DontDestroyOnLoad,
  - null-safe calls (`UIButtonHoverSound.Instance?.PlayClick()`),
  - C# events for cross-component callbacks (`OnAIMoveReady`),
  - coroutines for all timing,
  - `[DefaultExecutionOrder(-100)]` on a mode bootstrapper that wires sibling components.
- **Persistence:** PlayerPrefs only for settings. Game logs go to `persistentDataPath` as `.txt`. There is **no JSON save system**.

## 5. Reusable pieces

| Reuse | What / how |
|---|---|
| ✅ Copy as-is | **Vinque Rg SDF** font asset + `.otf` · **RPG Button 7** sprites (Violet/Red/Disabled + Border) · `Icon_Exit.png` · gauntlet cursor · `click.wav`, `Clack_Minimal UI Sounds.wav`, keyboard clack sets (`keyboard/`, `NoDelayKeyboard/`), `switch-on/off.mp3` · `MUSICAUDIO/` ambient playlist |
| ♻ Port and upgrade | `UIButtonHoverSound`, `SettingsManager` (extend: SFX/music volume, graphics, FPS cap, keybinds, cast modes; JSON instead of PlayerPrefs), `MusicManager` (add the unused fade), `CursorManager`, `DraggablePanel`, `HoverPlaySound` / `DropdownHoverSound`, `KeyboardClackSoundRandom`, the `ModeConfig` panel-switching pattern, and the typed-code menu idea |
| ❌ Do not reuse | `Audio/chess.com audio/*`: these files appear to come from a commercial chess site and carry a licensing risk, so they should not ship in a Steam game. Also out: Stockfish, Netcode/Lobby/Relay, chess logic, `ChessAssets/`, and the legacy `Input.GetKeyDown` calls (rebinding needs the Input System) |

## 6. How the MOBA trainer will inherit this (proposal)

Where the new game has to diverge (3D arena, Input System), the change stays inside gameplay code. The visible layer (menus, fonts, colors, SFX) keeps the Blindfold Chess identity.

- **UI:** UGUI + TMP, one overlay canvas at 1920×1080, Vinque everywhere, RPG Button 7 Violet for primary and Crimson for secondary/destructive, 39% maroon/black glass panels, exit icon top-left, Esc opens settings, hover clack and click SFX, dark-ambient music.
- **Arena palette (derived, for placeholder 3D art):**

  | Element | Hex / treatment |
  |---|---|
  | Floor | near-black `#0E0B0B` with a faint `#151212` grid |
  | Arena rim / walls | `#2F2A2A` |
  | Player | violet `#9D26A4` with a `#6C1B71` ring |
  | Enemy telegraphs | crimson `#A52626` fill at about 25% α, `#701B1B` edge |
  | Hit flash | `#FFFFFF` |
  | Neutral units / targets | greys `#4D4D4D` / `#505050` |
  | Gold / CS feedback | `#FFD933` |

  This stays inside the reference palette apart from the reused yellow highlight.
- **Transitions:** the reference has none. I propose one small, shared, optional `UIFade` (CanvasGroup, 0.15 s) so the new game can feel a little smoother without breaking the family look. This is an open question below.
- **Code:** keep the reference conventions (Manager/Mode/UI suffixes, `[Header]` fields, `Instance` singletons for global services, C# events). Fix what doesn't scale: file name = class name, one namespace (`MobaTrainer.*`), per-area asmdefs, and a pooled, allocation-free gameplay loop.

## 7. Decisions (2026-09-28)
- Build on **Unity 6000.5.4f1** (the existing project).
- Main menu: **hybrid**. RPG-button scenario list plus typed codes as the keyboard-first signature.
- Active Input Handling: **Input System only**. Ported scripts will be migrated.
- Transitions: **subtle 0.15 s CanvasGroup fade** on panel changes.
- Asset licensing (Q4 below): still open.

## 8. Original open questions

1. **Unity version:** the reference is 6000.0.58f1, but the new project was created in **6000.5.4f1**. Should I build on 6.5 as it is, or should you recreate the project in 6000.0.58f1?
2. **Main menu style:** the live Blindfold Chess menu is the **typed-code menu** (`a1` + Enter). Should I keep that as the signature (for example type `d1` for Dodge), use RPG-button tiles, or build a hybrid?
3. **Input System only:** can I switch Active Input Handling to *Input System Package* only? The reference uses legacy input, but rebinding needs the new system.
4. **Asset licensing:** can you confirm you own or are licensed for RPG Button 7, the cursor pack, the Vinque font and the Pixabay music for a commercial Steam release? `chess.com audio` stays excluded either way.
5. **Fade transitions:** should I add the 0.15 s fade, or keep the reference's instant swaps?


## 9. Design direction v2 (2026-09-30) - replaces sections 2 and 6 for the new game
After seeing the first build, Alper rejected the Blindfold Chess look for this game as too old-fashioned. The new direction is **modern, fully minimal and dark-only, with smooth colours**.

| Token | Hex |
|---|---|
| Bg / BgElevated | `#0B0B0E` / `#111116` |
| Surface / hover / pressed | `#16161C` / `#1D1D25` / `#121217` |
| Border / strong | `#25252E` / `#34343F` |
| Text / muted / faint | `#EDEDF2` / `#9A9AA8` / `#5E5E6B` |
| Accent (soft violet) / hover / pressed | `#8B7CF6` / `#9D90F8` / `#7666E8` |
| Danger / Success / Highlight | `#EF5B6B` / `#3DD68C` / `#F5C451` |

**Type:** Inter (SIL OFL) in Regular, Medium and SemiBold, as dynamic TMP assets. Sizes 60 / 28 / 22 / 17 / 15 / 13.

**Shapes:** generated rounded rects (16 px panels, 10 px buttons, 8 px tags), 1.5 px hairline borders, no textures. Button styles are Primary (accent fill), Secondary (surface + border), Ghost and Danger.

**Motion:** 0.12 s colour transitions on hover, 0.15 s panel fades, a sliding tab underline and animated switches.

**Audio:** click sound only. There are no hover sounds and no typing clacks.

**Cursor:** a clean arrow by default; the gauntlet cursor stays available as an option.

**Kept from the reference:** single scene with panel switching, keyboard-first command bar (type a code), code conventions, ambient music.


## 10. Design direction v3 (2026-09-30) - current, supersedes v2 colours
Feedback on v2: too much text; wants a more graphical, modern menu with a **red-black atmosphere** and **no music for now**.

**Palette:**

| Token | Hex |
|---|---|
| Bg | `#060607` |
| Surface | `#131316` |
| Border | `#241C1E` |
| Accent red / hover / pressed | `#E23A45` / `#F0515B` / `#C42D38` |
| Text | `#F2F2F4` |
| Player | off-white `#E6E6EA` |
| Enemies | red |

**Icon-first UI:** 20 generated line icons (`Art/UI/Icons`, 128 px white PNGs, tinted at runtime).
- **Main menu:** a 3x3 grid of icon-only drill tiles. A single caption line names the hovered tile, and hovered tiles scale up and turn red. Gear and power icon buttons, a small `>` code bar, and a wordmark.
- **Settings:** icon tabs (speaker / monitor / mouse / keyboard), with the tab name shown as the only title.
- **Pause:** icon + one-word rows.
- **HUD:** the camera-lock state is shown as an icon.

**Atmosphere:** a breathing red glow, slowly counter-rotating dashed rings, and a dark-red vignette in the arena.

**Audio:** click only. MusicManager is not placed in the scene.


## 11. Design direction v4 (2026-09-30) - type replaced in section 19
Feedback: Inter looked robotic; wants a real menu (no command line), nothing useless on screen, a modern atmospheric look.

**Type:**
- **Cinzel** (Bold / SemiBold) for titles and menu items: uppercase, wide letterspacing.
- **Montserrat** (Regular / Medium / SemiBold) for body text.
- Both fonts are SIL OFL.

**Title screen:** the live 3D arena is the background, with a slow cinematic orbit camera, red ember and dust particles, dark red fog and a vignette.
- On the left: "MOBA / TRAINER" (the second word in red) above a red rule.
- The menu is PRACTICE / DRILLS / SETTINGS / QUIT. The hovered item slides right, with a red marker.
- There is no command bar, version number or brand text.

**Drills screen:** a 3x3 grid of icon cards with short Cinzel names. Locked drills are dimmed.

**Pause:** icon + Cinzel uppercase labels. The HUD title uses Cinzel.


## 12. Feel & kit v5 (2026-09-30) - current
**Scale:** 1 Unity unit = 100 game units of a typical MOBA.

**Player:**
- Move speed 3.25, gameplay radius 0.65 (dummies are the same).
- Attack range 5.5 (edge to edge), 0.625 attacks/s, windup 18.8 %, attack missile speed 20.

**World:**
- Arena radius 16.
- Camera pitch 56°, FOV 40, zoom 15–22.

**Kit** (generic names; the numbers follow a classic ranged marksman). Keys: Q, W, E + Blink.

| Key | Shape | Cast time | Range | Width | Speed | Cooldown |
|---|---|---|---|---|---|---|
| Q (Bolt) | line | 0.25 s | 12 | 1.2 | 20 | 4.5 s |
| W (Wave) | line | 0.25 s | 12 | 1.6 | 17 | 8 s |
| E (Shift) | blink 4.75, then a homing bolt at the nearest enemy within 7.5 | 0.25 s | — | — | 20 | 14 s |
| Blink (D or F) | blink | instant | 4 | — | — | 15 s |

**Casting rules:**
- During a cast time the character stops. Move orders are remembered and resume afterwards, and no auto-attack starts.
- Blink can be used during a cast time.
- The builder re-applies these numbers to the ability assets on every build.

**Cast mode:**
- Quick cast is the default for every key (settings v3 migration). Normal (left-click confirm) is opt-in per key.

**HUD:**
- Slots show only the bound key letter. There are no ability glyphs.
- The Blink slot is red-tinted and set apart by a small gap.

**Sensitivity converter:**
- Settings > Controls has a "Sensitivity from other MOBA" slider (0–100) and a fine-tune multiplier.
- Conversion: value/5 gives a Windows pointer notch, and the Windows notch multiplier is interpolated. Estimate only (assumes Enhance Pointer Precision is off).
- Examples: 35 → 0.625×, 50 → 1.0×.

**Naming:** the summoner-style reposition is called **Blink** everywhere in the UI.

**Audio:**
- The click plays on pointer-down.
- The DSP buffer is set to 256 (Best latency).

**Build:** don't output the Windows build into OneDrive-synced folders. Its `level0` was reported as corrupted there. Use a local folder such as `C:\Builds\MobaTrainer`.


## 13. Map & HUD v6 (2026-09-30) - current
**Arena:**
- Stylized stone plaza with a radius of 20.
- The floor uses the procedural `StylizedGround` shader: flagstones, moss, dirt, and main-light shadows. It fades to dark beyond the edge.

**Map layout (seeded, so it's identical on every build):**
- Two curved stone walls, NW and SE, point-mirrored. Each one has a grass pocket behind it.
- Two short walls, NE and SW.
- Pillars with brazier flames (8 point lights).
- About 70 low-poly pines ring the arena outside the play area.

**Collision:**
- Walls, pillars and pocket trees block movement. They are stored as circles in `ObstacleField`, and units slide along them.
- Skillshots fly over walls.

**Lighting:**
- Natural trilight ambient, a warm sun and a greenish-dark fog.
- Neutral vignette.
- The red-black palette is now only for menus and UI.

**Units:**
- Player HP bar, selection ring and move-click marker are green.
- Dummies are clay-red with red HP bars.

**HUD (minimal):**
- Only the key slots, plus hits / misses / timer pills above them.
- No title, no stats block.

**Settings:**
- Autosaved about 0.35 s after any change.
- Also saved on panel close, on quit, on focus loss, when leaving Play mode, and after migrations.
- Stored in the local JSON file `persistentDataPath/Save/settings.json`.


## 14. v7 (2026-10-04): intense tuning, cliff walls, hero rig
**Intense training defaults:**
- Cooldowns: Q 1.5 s, W 3 s, E 5 s, Blink 6 s.
- Attack speed: 1.25 attacks per second.

**Walls:**
- Chunky rock outcrops built on a smoothed spine, with a bulging width.
- Three-tier flat-shaded cliff: a wide foot, a rough ledge, and a mossy mound top.
- Small pines and grass grow on top. Braziers stand at both tips.
- Collision circles follow the foot of the cliff.

**Characters:**
- An original low-poly "Wayfarer": travel coat, scarf, satchel, and a glowing focus stone in the right hand.
- Player look: blue and gold. Sparring partners: crimson.
- The heroes have been modelled in Blender since v45 (section 18). Enemies and dummies still use this simple rig.
- Its animation is fully procedural (`CharacterAnimator`):
  - run cycle driven by real ground speed;
  - idle breathing;
  - attack arm raise during windup, plus recoil;
  - cast thrust;
  - blink squash;
  - hit flinch.
- Enemies face their movement direction, or the player when they are idle.

**Not done:** no character from an existing game is reproduced.


## 15. v8 (2026-10-04): marksman kit rules, menu stroll, layout
**Q (Bolt):**
- Damage 80. Cooldown 2.5 s.
- On hit, all ability cooldowns (not Blink) drop by 1.5 s.
- Detonates a mark.

**W (Wave):**
- Deals no damage. A hit marks the enemy for 4 s, shown as a golden pulsing ring.
- Q or E detonates the mark for +100 damage. Auto-attacks do not.

**E (Shift):**
- Blink 4.75. Then a bolt hits one enemy within 7.5 of the landing point.
- A marked enemy is targeted first.
- Detonates a mark.

**Blink:** instant, 6 s cooldown.

**Cast times:** Q, W and E 0.25 s.

**Projectiles:**
- HDR white-gold core, stretched along the flight path, with an additive tapered trail (`AdditiveTrail` shader).
- W uses a bigger, more golden projectile.
- Hits flash gold.

**Title screen:** clicking the arena, not the menu, walks the hero there.

**Characters:**
- Models scaled ×1.3; the hitbox is still 0.65.
- HP bars sit at 2.95.

**Layout:**
- Long cliffs moved into the middle ring.
- Short outcrops at the corners.
- Two small juke rocks near the centre, without braziers.
- Dummies are clamped out of the walls.


## 16. v9 (2026-10-04): drills, results, stats
**Mark detonation:** auto-attacks now detonate W marks too, as do Q and E.

**Framework:**
- `Scenario` base class: Begin → 3-2-1 countdown → StartRunning → Completed(RunRecord) → Results panel.
- Enemies are pooled `TargetDummy` instances (hero rig) driven by `EnemyBrain`. The brain makes them juke around a range band and throw line or circle skillshots, standing still during the cast time and leading the target some of the time.
- `EnemySkillSystem` handles the enemy shots:
  - telegraphed lanes that fill during the windup, then a magenta-red bolt;
  - circles that fill, then hit.

**Skillshot (60 s):**
- 3 juking enemies at 6.5–10.5 range; they respawn elsewhere.
- Score = hits ×100 + mark detonations ×150 + kills ×200.

**Dodge (60 s):**
- 4 invulnerable casters at radius 10. The player cannot die.
- Shots ramp: interval 2.6→1.1 s, speed 16→22, windup 0.4→0.25. Circles start after 15 s.
- Score = dodged ×10 − hits taken ×40.

**Duel:**
- 900 HP each. The enemy jukes, throws Q-like lines (90 dmg) and circles (70 dmg). 2-minute cap.
- Win score: 1000 + HP left % ×10 + speed bonus. Loss score: damage dealt % ×5.

**Stats:**
- `StatsStore` keeps every run in `Save/stats.json` (cap 1000).
- Stats page per drill: runs, best, average of the last 10, key rate (accuracy / dodge rate / win rate), a chart of the last 20 scores with the best highlighted, the latest 6 runs, and total minutes trained.

**Menu:** Practice / Drills / Stats / Settings / Quit.


## 17. The Armorer (2026-12-28): five-weapon marksman

Third hero (Settings > Game > Champion). An original character: a gunslinger with messy blue hair (our own mid blue, two small purple strands: one over the forehead, one at the side) and pale skin with a little warmth (`SKIN`, chalk white until v58), a choker, headphones around the neck, a black tank top closed up to the neck that leaves a narrow strip of the belly bare (`SHIRT_END`, about 60% of what the source picture showed) and a chest strap under a slim black jacket with a silver cross and red blocks on the sleeve, two small belts hanging from its hem, baggy cargos with netting on one thigh, striped webbing on the hips, combat boots and a narrow stepped cleaver on the back (decoration only). Few, calm colours; the black of the jacket keeps readable folds and the trousers stay plum. Drawn 18% larger than the other heroes (`ArmorerSize`, 25% until v57) so the outfit reads well from the game camera; hitbox and ranges are the same. Rules and timings follow a classic weapon-rotation marksman (reference patch 26.19); names, look, colours and sounds are ours.

**Weapons (v51):** one family, polished moonstone blades around a slim dark core, wound grips with a small crescent hook. Longsight: needle-thin slit rifle, green tip. Leech: scythe pistol with a long and a short crescent, red edges. Anchor: ring cannon with a violet orb and two horns. Cinder: pistol opening into a wide crescent mouth, blue. Halo: throwing star with four hooked blades. Sentry: the star on three curved blades. The same colours are used for shots, marks and the HUD (`ArsenalData.Colors`); thrown discs are small stars (`MeshFactory.Chakram`).

**Rotation:** two weapons in hand, three on the rack, 20 charges each (the reference has 50; shorter here so the rotation comes up more often). An attack costs 1, Q costs 10 (or whatever is left). Only Q and W: no E and no R. An empty weapon goes to the back of the rack; the next one takes its hand, its Q waits 1.5 s and W is blocked for 1 s. Each weapon keeps its own Q cooldown.

| Weapon | Attack | Q |
|---|---|---|
| Longsight | +1 range | Long Shot: line, marks. The next attack on a marked enemy reaches 18, uses the off-hand, uses up all marks (+30 each) and costs no charge |
| Leech | instant, heals 8% of the damage (20% on skills), overheal becomes a shield; a red streak flies from the target to the hero; windup can't be cancelled | Barrage: 1.75 s, +25% speed, alternating weapons, off-hand first; every hit triggers on-hit effects (items) at 25% strength |
| Anchor | slow 30% easing to 15% | Shackle: roots every slowed enemy 1 s, also with the shot still in the air |
| Cinder | 110% on the target itself (also when it stands alone), fan behind it 81% | Fan Fire: cone, then an off-hand attack at everyone hit |
| Halo | disc must come back first; catching it resets the attack. Attack rate therefore depends on the distance (v55, measured, no stacked discs): 2.8x normal at the target, 1.6x at 2, about normal at 4, 0.8x at full range | Sentry: copies the off-hand. Skills with Halo collect discs (up to 20, 5 s) that raise its damage; they fly along with every throw and the HUD shows the bonus in percent |

**Off-hand effects on the skills:** the off-hand's full on-hit effect comes along on four of the five Qs.

| Off-hand | What it adds to Long Shot's follow-up, Barrage, Fan Fire and Sentry |
|---|---|
| Longsight | marks (not on Long Shot: there the main weapon shoots instead) |
| Leech | heals |
| Anchor | slows and makes the target shackle-able |
| Cinder | splash behind the target |
| Halo | collects discs from skills; the Long Shot follow-up throws a disc that comes back as one too |

Shackle has no off-hand effect, as in the reference.

**Cancel rules (only with this kit, `PlayerAttack.kit`):**
- A move order cancels a windup, except in its last 1/30 s: then the shot fires and the order runs right after.
- W interrupts nothing. A swap during a windup keeps the old weapon's shot; a swap during Fan Fire changes the volley.
- A skill pressed in a windup that can't be cancelled any more is cast right after the shot. Barrage (no cast time) cuts it off.
- Fan Fire leaves from where the cast started, Long Shot from where you are at the end (Blink during the cast).
- W pressed in the last 0.5 s of its cooldown is queued.

**Tuning:** `ArsenalData.cs` and `BuildArmorerSkills()`. Balanced against the Wayfarer (v54), attack damage 44.67 because the reference hero also gains attack damage with his levels. Measured in the game on one target at the drills' attack speed: Wayfarer 203 damage per second, Armorer 196 over a full rotation (before: 125); first 3 s 600 against 475 (before: 289); the twelve measured weapon pairs lie between 114 and 213. Cooldowns are shortened except the swap. The drills' 2x attack speed counts as +100% bonus attack speed (8 Barrage shots, faster disc return and Sentry).

**Our own calls (no reference number):** fan length and angle behind a Cinder hit, marked-shot speed, Extreme Survivor ratios. Not in: sentry health (nothing here attacks sentries), critical hits, mana.

**Sounds:** all hero sounds (skills and, since v54, the basic attacks of every hero and weapon, the life steal and the thrown discs), the enemy, survivor and aim drill sounds come from ElevenLabs sound effects v3, softened (highs cut from 4.5 kHz, equal perceived loudness). The script reads the key from `ELEVENLABS_API_KEY`; it is never stored. Prompts and script: `Sound/SFX_Variants/ElevenLabs/generate_elevenlabs.py.txt`. The Arcanist's W thump sits at 0.528 s, when the orb lands.

**Code:** `ArsenalKit` (rules), `ArsenalData` (numbers, names, combos), `ArsenalHud`, `MobaTrainerSetup.Armorer.cs` (weapons in the hands, skills). An empty E slot is built and hidden in the HUD, because the next hero may have one.

## 18. Heroes from Blender (2026-12-28)

All heroes were redrawn and animated in Blender 4.5: Wayfarer, Arcanist and Armorer with five weapons and the sentry. All are original designs.

| Hero | Clips besides Idle, Walk, Stop, Attack, Blink, Hit, Death |
|---|---|
| Wayfarer | Bolt (Q), Wave (W), Shift (E) |
| Arcanist | Charge (Q held, loop), Beam (Q released), RuneBlast (W), ShockOrb (E) |
| Armorer | StandLongsight, StandLeech, StandAnchor, StandCinder, StandHalo, WalkLongsight, WalkLeech, WalkAnchor, WalkCinder, WalkHalo (loops), three waiting movements per weapon (IdleLongsight1 to IdleHalo3), AttackToRun and SkillToRun + weapon + number, LongShot, Barrage (loop), Shackle, FanFire, Sentry, Swap |

**Rules of the animation (`HeroAnimator`):**
- The hit frame of a clip lands exactly when the windup or cast ends, whatever the attack speed.
- A cancelled attack drops its clip at once. Moving after the shot cuts the follow-through, so orb-walking looks crisp.
- An upper body layer keeps an action going while the legs run (Barrage, Charge, right after a shot).
- Walk speed follows the real ground speed, so the planted foot stays where it is.
- Armorer walk (v56, posture and carrying v57): legs, hips and the rhythm of the upper body come from a recording of a real person walking briskly (`Design Preview/Heroes/mocap/`, see section 21). Steps of about 40% of his height (the recording's own were longer), feet close to one line, heel first, the foot rolls over the ball. The whole body leans forward from the ankles with a straight back: the head is ahead of the hips in every frame (v56 leaned back up to 7 degrees, which looked as if the head was left behind). No jog with pumping arms: the weapon hand stays low beside or behind the hip, the free hand floats in front. Our own are the posture and the way each weapon is carried (`CARRY` in `build_armorer.py`): Longsight over the shoulder, Leech low with the blade trailing behind, Anchor heavy on a long arm, Cinder beside the hip, Halo on the open hand. The five clips have the same steps, so a weapon change on the move keeps the step. Played at the speed the feet cover (`ArmorerWalkSpeed`, printed by `build_armorer.py`).
- Armorer stances (v55, movement v56, `STANCES` in `build_armorer.py`): `Idle` is the ready pose right after a move or an action. After `stanceDelay` (0.6 s) he stands up straight in the stance of the weapon in his main hand: Longsight with the rifle upright against the shoulder; Leech with the weight on the left leg and the blade raised beside the chest; Anchor with the feet apart, the heavy cannon hanging and the left fist on the hip; Cinder wide and side-on with the burner over the shoulder; Halo with the feet close together and the disc held out in front. The shifts of weight and the glances come from a recording of a person standing (6 s loop), every weapon at another moment of it, with breathing on top. `HeroAnimator.stances` holds the clip names in weapon order (built from the clips called Stand + weapon); changing the weapon while standing blends straight over. Heroes without these clips stay in `Idle`. After a plain walk he goes straight into the stance; the ready pose only follows an attack or skill.
- Armorer waiting (v57, `WAIT` in `build_armorer.py`): after 3 to 5 s in a stance, then every 4 to 8 s, he does something small that fits the weapon, three for each, never the same twice in a row: takes aim and lowers the rifle again, lays it over the shoulder, twirls the blade around the finger, looks along its edge, heaves the cannon onto the shoulder, spins the disc, looks around. Any order or weapon change ends it at once. The weapon turns in its socket (`twirl` in the pose), the hand does not. New ones: add a clip named Idle + weapon + next number.
- Armorer from a shot into the walk (v57, `to_run` in `build_armorer.py`): each weapon has its own clip for its attack (AttackToRun) and its skill (SkillToRun). It begins at the moment of the shot on the upper body layer while the legs already walk: recoil, then chest, arm and weapon leave the aim one after the other and swing round into the carrying pose. The last frame is the walk itself at the same step. One clip for each foot, four for the barrage. Without a fitting clip (other heroes, the last bullet) the action ends as before.
- Running (Wayfarer and Arcanist, v51, `run_cycle` in `hero_lib.py`): arms swing against the legs, hips and shoulders turn against each other, the body dips on the landing foot. Every other start begins with the other foot.
- Weight (v51, looks only): the body swings into a new direction within about 0.1 s, banks into turns, leans into a start and back when it stops, and a `Stop` clip settles the stand. The motor still turns and moves at once, so controls and hit tests are unchanged. Values: `turnTime`, `leanAngle`, `bankAngle` in `HeroAnimator`.
- Coat tails, straps, the belts on the Armorer's jacket, robe, scarf, hair and beard are simulated in Blender and baked into the clips.

**Looks (v51):** semi-realistic proportions instead of toy shapes, for all three heroes. About 165,000 to 187,000 triangles each, the Armorer about 120,000.
- Armorer: see section 17.
- Wayfarer: chestnut hair, golden scarf, long teal coat with gold edging, plated gauntlet and pauldron with focus stones on the right arm, tall boots.
- Arcanist: old rune scholar with long white hair and beard, indigo robe with gold bands, star-stitched mantle, rune stole, gnarled crystal staff, two floating rune stones.

**How they are built:** `anatomy.py` holds the shared body, heads and hands, sculpted from blended volumes (`sculpt.py`). `outfit.py` puts garments, trims, badges, faces and hair strands on it. The other heroes' clothes are in `wayfarer_shape.py` and `arcanist_shape.py`, draped with Blender's cloth simulation. `paint.py` paints the colours (shadow, base and light colour per material, chosen by folds, occlusion and height). Simulated cloth is cached in the temp folder, so only changed garments are simulated again.

**Armorer from a Tripo character (v50):** the body is the owner's own Tripo Studio model, `tripo/Armorer_Tripo.glb`. `tripo/prepare.py` (normal Python with numpy, scipy and Pillow; `tripo/glb.py` reads the file) cuts the arms free from the jacket, closes both sides, trims the puffed sleeves a little (since v55 they stay wide from the shoulder to the elbow, only the cuff is gathered), removes the hands from the pockets, sorts the triangles into garments (`WEAR`), refines the mesh and cuts it into pattern pieces for the texture. `build_armorer.py` adds hands in fingerless gloves, choker, headphones, neckline and lower end of the tank top (`shirt_front`, a sheet that bends with the skin below it), straps and cleaver, gives every garment its own colour ramp (`TONES`: the picture only supplies light and folds), fits the skeleton and the clips and bakes the textures, including `Armorer_Normal.png`. `AtlasMaterial` uses a `_Normal.png` when there is one.

`weapons.py` traces the weapons from a side drawing: every plate is lofted between two edge lines given in pixels, so a shape is changed by moving those points.

In the clips, robe chains can collide with the legs (`collide` in `Animator`) and cloth rests on the ground instead of sinking into it.

**Changing a hero:** for the Armorer first run `python tripo/prepare.py tripo/Armorer_Tripo.glb <work folder>` and pass that work folder as third argument. The models are scripts in `Design Preview/Heroes` (`hero_lib.py` is the shared toolkit). `blender -b --factory-startup -P build_armorer.py -- <folder> look` renders pictures, `clips` shows every animation, `export` writes the FBX and textures for `Art/Characters/<Hero>`. If a hit frame or the printed WALKSPEED changes, update `HitFrames` in `MobaTrainerSetup.Heroes.cs` or the walk speed in the builder, then raise `SceneVersion`.

The older models (primitive Arcanist, AnimeHero) only step in when an FBX is missing.


## 19. Type and settings screen v53 (2026-12-29)
**Type:** IM Fell English SC (SIL OFL) for every text, Noto Sans KR for Hangul. Only the game name on the title screen stays in Pirata One. The face is fine and looks small, so the scene builder makes three font assets from the one file: Text and Strong are drawn 18 % larger with heavier strokes, Display 8 % larger. The face only has small old-style figures, so digits are enlarged by 24 % and the assets are frozen (static); Unity would empty dynamic ones when it builds the player. This replaces Cinzel and Montserrat (section 11).

**Sharpness:** in fullscreen the game always runs at the screen's own resolution (`SettingsManager.ApplyVideo`). Unity otherwise keeps the size of the last start, and a smaller picture stretched over the screen blurs all text.

**Settings screen:** covers the whole screen instead of a small window.
- Left: search box, then the categories Game, Mouse, Keybinds, Video, Audio, Language in capitals. The chosen one sits on a strip of torn red paper with its sections listed below; a click scrolls there. "ESC Back" is in the bottom left corner.
- Right: a large red title and one long list of sections. The section under the mouse lies on a sheet of torn paper and its entry on the left lights up.
- Rows: label left, control right next to it. All options are visible as dots with a tick, switches show a dash or a tick, sliders have a ring as knob with the value beside it.
- Search looks through all categories, in English and the chosen language, ignoring accents. While typing, game shortcuts are off.
- The paper, dots and knobs are white PNGs in `Art/UI/Ornate`, drawn by `Design Preview/settings_ui.py` and tinted in code. `SettingsPanel.cs` lists the settings, `SettingsPanel.Layout.cs` draws them.

## 20. v54 (2026-12-29): settings per champion, aim drills
**Settings per champion:** Settings > Game > "Change settings for" picks All champions or one of the three. Combat switches and cast modes then belong to that choice; the section titles show whose they are. A change under All champions sets everyone. A change for one champion gives that champion an own copy (`ChampionSettings`), the others keep the shared values. Keys, mouse, video and audio are the same for everyone. Code: `SettingsData.For`, `Change`; settings version 8 also moves a saved hero number after the second Wayfarer entry was removed.

**Heroes:** Wayfarer, Arcanist, Armorer. The blue Wayfarer entry is gone.

**Aim drills:** the five drills of our 1vs1 game, behind the small Aim plate at the end of the practice row, with their own page: static clicking, dynamic clicking, smooth tracking, reactive tracking, target switching. 60 s, levels 1 to 10, all open, best score per level.
- `AimScenario` builds a grid room far below the arena with its own first-person camera (90 degrees at 4:3); the arena camera draws nothing during the run.
- The mouse turns the view directly: sensitivity (Settings > Mouse > Aim drill sensitivity, 2 as in the 1vs1 game) x 0.022 degrees per count, no smoothing and no acceleration. `CursorService.LookMode` locks the pointer; pause and results free it.
- Score: clicking 100 per hit x accuracy, tracking 10 per tick on target (20 ticks a second), switching 100 per target plus 4 per tick.
- Stats: the last tab opens the five drills.

## 21. v56 (2026-12-29): recorded movement, momentum between clips, exact aim drills
**Recorded movement:** `mocap/convert.py` turns a stretch of a motion recording (BVH) into one clean loop in leg lengths and degrees (`walk.json`, `stand.json`); `mocap/retarget.py` puts it on a hero. Both steps are averaged with their mirror image, so the loop does not limp. The feet are rebuilt from heel to toe: whatever part of the sole is lowest rests on the moving floor.
- Source: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu; created with funding from NSF EIA-0196217), free to use, also in games that are sold; only the recordings themselves may not be resold. Walk: subject 104, trial 28, frames 257 to 375. Standing: subject 82, trial 8, frames 120 to 840. Only the converted curves are in the repo.

**Between clips (`PoseBlend`, all heroes):** no cross-fades any more. The Animator jumps to the new clip at once, so hit frames stay exact; the difference to the old pose, with its place and its speed, runs out along a curve that starts and ends without a jerk. An attack or skill while moving no longer restarts the walk. Inside a clip the body passes its key poses in motion and only rests where a movement turns round (`keyed` in `hero_lib.py`, all three heroes re-exported). Clips are imported without keyframe reduction, which made slow movement tremble.

**Aim drills:** mouse events are taken one by one in the order they came in, so a click counts exactly where the crosshair was, also in the middle of a fast flick. A crosshair with a dark outline, a short flash and a shrinking ball on every hit, one clock and one score at the top. The frame limit is doubled (up to 300) while a drill runs. Leaving a drill goes back to the list of aim drills.

## 22. v57 (2026-12-30): forward-leaning walk, waiting movements, ways out of a shot
The Armorer only, see the three points on walk, waiting and shots in section 18, rules of the animation. Checked with uneven frames around 144 a second and constant clicks, as in a real game, because the earlier test with a fixed 60 frames and an upper limit only ("not more than 14 degrees forward") let a walk pass that leaned back.

**Arms that whirled (all heroes, `hero_lib.py`):** in some shots the weapon spun once round itself within a single key frame (33 ms), seen as a flicker. Every key pose was right; the game fills in between them, and there the forearm turned by 180 degrees one way and the hand the other.
- `limb`: upper and lower bone now roll about the same hinge. The elbow pole as reference changes its sign in a tight bend.
- `hand_turn`: where aim and top of a hand would pass each other between two keys, the hand turns the short way instead of blending the vectors.
- The Shackle slam and the Arcanist's orb throw take three frames instead of one.
- When adding clips, check them between the key frames too (say 8 steps each): the way a hand turns must not be much longer than the direct one.
