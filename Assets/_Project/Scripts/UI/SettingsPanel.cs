using System;
using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Input;
using MobaTrainer.Localization;
using MobaTrainer.Persistence;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MobaTrainer.UI
{
    /// <summary>
    /// Full-screen settings: categories on the left (the chosen one on a strip of torn paper, its sections listed
    /// below it), one long list of sections on the right. The section under the mouse lies on a sheet of paper.
    /// This part holds the settings themselves; SettingsPanel.Layout.cs draws them.
    /// Every change applies live and is saved to settings.json when the screen closes.
    /// </summary>
    public partial class SettingsPanel : UIPanel
    {
        private enum Category { Game, Mouse, Keybinds, Video, Audio, Language }

        [Header("Theme")]
        public UITheme theme;

        [Header("References")]
        public Button closeButton;
        public TMP_InputField search;
        public RectTransform navigation;
        public TextMeshProUGUI title;
        public RectTransform content;
        public ScrollRect scrollRect;

        public event Action Closed;

        private static readonly int[] FpsValues = { 60, 120, 144, 165, 240, 360, 0 };
        private static readonly string[] FpsLabels = { "60", "120", "144", "165", "240", "360", "Unlimited" };
        private static readonly string[] WindowLabels = { "Borderless", "Fullscreen", "Windowed" };
        private static readonly string[] CastModeLabels = { "Normal", "Quick", "Quick + Indicator" };
        private static readonly string[] BlinkKeyLabels = { "D", "F" };
        private static readonly string[] HeroLabels = { "Wayfarer", "Arcanist (mage)", "Armorer (5 weapons)", "Wayfarer (anime)", "Wayfarer (Tripo)", "Wayfarer (Choke)", "Wayfarer (simple)", "Arcanist (simple)" };
        /// <summary>Who the combat and cast settings are changed for: 0 = everyone at once, then the champions.</summary>
        private static readonly string[] ScopeLabels = { "All champions", "Wayfarer", "Arcanist", "Armorer", "Wayfarer (anime)", "Wayfarer (Tripo)", "Wayfarer (Choke)", "Wayfarer (simple)", "Arcanist (simple)" };
        private static readonly string[] LockLabels = { "Free", "Locked" };
        private static readonly GameAction[] CastKeys = { GameAction.AbilityQ, GameAction.AbilityW, GameAction.AbilityE, GameAction.Blink };

        /// <summary>Every rebindable action of the current kit, grouped (Ability 4 and the shield are not part of it).</summary>
        private static readonly (string title, GameAction[] actions)[] KeyGroups =
        {
            ("Movement", new[] { GameAction.Move, GameAction.Select, GameAction.AttackMove, GameAction.Stop, GameAction.Hold }),
            ("Abilities", new[] { GameAction.AbilityQ, GameAction.AbilityW, GameAction.AbilityE, GameAction.Blink }),
            ("Items", new[] { GameAction.Item1, GameAction.Item2, GameAction.Item3, GameAction.Item4, GameAction.Item5 }),
            ("Camera", new[] { GameAction.CameraLock, GameAction.CameraCenter }),
            ("General", new[] { GameAction.Restart, GameAction.Pause }),
        };

        private static SettingsManager S => SettingsManager.Instance;
        private static SettingsData D => SettingsManager.Current;

        private readonly Dictionary<GameAction, TextMeshProUGUI> bindingLabels = new Dictionary<GameAction, TextMeshProUGUI>();
        private Action<int> paintBlinkKey;
        private bool rebuildDirty;
        private int scope = -1;                  // champion whose combat and cast settings are shown, -1 = all

        private void Awake()
        {
            if (closeButton != null) closeButton.onClick.AddListener(Close);
            if (search != null) search.onValueChanged.AddListener(OnSearch);
        }

        private void OnEnable()
        {
            if (InputManager.Instance != null) InputManager.Instance.BindingsChanged += RefreshBindingLabels;
        }

        private void OnDisable()
        {
            if (InputManager.Instance != null) InputManager.Instance.BindingsChanged -= RefreshBindingLabels;
        }

        protected override void OnShown()
        {
            query = string.Empty;
            scope = -1;
            if (search != null) search.SetTextWithoutNotify(string.Empty);
            Rebuild();
        }

        protected override void OnHidden()
        {
            if (search != null && search.isFocused) search.DeactivateInputField();
            if (InputManager.Instance != null && InputManager.Instance.IsRebinding) InputManager.Instance.CancelRebind();
            if (SettingsManager.Instance != null) SettingsManager.Instance.SaveIfDirty();
        }

        public void Close()
        {
            if (!IsOpen) return;
            Hide();
            Closed?.Invoke();
        }

        // ------------------------------------------------------------------ the settings

        private void BuildCategory(Category category)
        {
            building = category;
            switch (category)
            {
                case Category.Game: BuildGame(); break;
                case Category.Mouse: BuildMouse(); break;
                case Category.Keybinds: BuildKeybinds(); break;
                case Category.Video: BuildVideo(); break;
                case Category.Audio: BuildAudio(); break;
                case Category.Language: BuildLanguage(); break;
            }
        }

        private void BuildGame()
        {
            InputManager input = InputManager.Instance;

            Section("Champion");
            Choice("Champion", HeroLabels, Mathf.Clamp(D.hero, 0, HeroLabels.Length - 1), i => S.Modify(d => d.hero = i));
            Choice("Change settings for", ScopeLabels, scope + 1, i =>
            {
                scope = i - 1;
                rebuildDirty = true;    // the rows below show the values of that champion
            });

            ChampionSettings c = D.For(scope);
            string whose = ScopeLabels[scope + 1];
            Section("Combat", whose);
            if (input != null)
            {
                // Keys are the same for every champion.
                paintBlinkKey = Choice("Blink key", BlinkKeyLabels, BlinkKeyIndex(),
                    i => InputManager.Instance.ApplyBinding(GameAction.Blink, i == 1 ? "<Keyboard>/f" : "<Keyboard>/d"));
            }
            Toggle("Auto attack", c.autoAttackWhenIdle, on => Change(s => s.autoAttackWhenIdle = on));
            Toggle("Attack move on cursor", c.attackMoveOnCursor, on => Change(s => s.attackMoveOnCursor = on));
            Toggle("Attack move without click (key only)", c.attackMoveOnKeyPress, on => Change(s => s.attackMoveOnKeyPress = on));
            Toggle("Show attack range", c.showRangeOnAttackMove, on => Change(s => s.showRangeOnAttackMove = on));

            Section("Cast mode", whose);
            foreach (GameAction ga in CastKeys)
            {
                int slot = GameActionInfo.CastSlot(ga);
                string key = input != null ? input.BindingShort(ga) : ga.ToString();
                Choice($"{Loc.T(GameActionInfo.DisplayName(ga))}  <color=#6E6E78>{key}</color>", CastModeLabels, (int)c.castModes[slot],
                    i => Change(s => s.castModes[slot] = (CastMode)i));
            }
            Toggle("Cast the pressed spell upon pressing another spell", c.queueAbilities, on => Change(s => s.queueAbilities = on));

            Section("Camera");
            Choice("Camera on start", LockLabels, D.cameraLockedByDefault ? 1 : 0, i => S.Modify(d => d.cameraLockedByDefault = i == 1));
            Range("Camera move speed (mouse)", 5f, 60f, D.edgePanSpeed, v => v.ToString("0"), v => S.Modify(d => d.edgePanSpeed = v));

            Section("Online");
            Range("Practice with ping", 0f, 150f, D.simulatedLatencyMs, v => Mathf.RoundToInt(v) + " ms", v => S.Modify(d => d.simulatedLatencyMs = Mathf.RoundToInt(v)), true);
        }

        /// <summary>One combat or cast setting, for all champions at once or only the chosen one.</summary>
        private void Change(Action<ChampionSettings> change) => S.Modify(d => d.Change(scope, change));

        private void BuildMouse()
        {
            Section("Mouse");
            Range("Mouse speed", 0f, 100f, D.otherGameSensitivity, v => v.ToString("0"), v =>
            {
                float converted = SensitivityConverter.FromOtherGame(v);   // same 0-100 scale as a MOBA client
                S.Modify(d => { d.otherGameSensitivity = Mathf.RoundToInt(v); d.cursorSensitivity = converted; });
            }, true);
            Range("Cursor size", 0.5f, 2f, D.cursorScale, v => v.ToString("0.00") + "x", v => S.Modify(d => d.cursorScale = v));
            Range("Aim drill sensitivity", 0.1f, 8f, D.aimSensitivity, v => v.ToString("0.00"), v => S.Modify(d => d.aimSensitivity = v));
            Toggle("Keep mouse inside the window", D.confineCursor, on => S.Modify(d => d.confineCursor = on));
        }

        private void BuildVideo()
        {
            Section("Display");
            Choice("Window mode", WindowLabels, (int)D.windowMode, i => S.Modify(d => d.windowMode = (WindowModeSetting)i));
            int fps = Array.IndexOf(FpsValues, D.fpsCap);
            Choice("Frame rate limit", FpsLabels, fps < 0 ? 2 : fps, i => S.Modify(d => d.fpsCap = FpsValues[i]));
            Toggle("V-Sync", D.vSync, on => S.Modify(d => d.vSync = on));
            Toggle("Show FPS", D.showFps, on => S.Modify(d => d.showFps = on));
        }

        private void BuildAudio()
        {
            Section("Volume");
            Range("Master", 0f, 1f, D.masterVolume, Percent, v => S.Modify(d => d.masterVolume = v));
            Range("Effects", 0f, 1f, D.sfxVolume, Percent, v => S.Modify(d => d.sfxVolume = v));
            Range("Music", 0f, 1f, D.musicVolume, Percent, v => S.Modify(d => d.musicVolume = v));

            Section("Output");
            Toggle("Sound effects", D.sfxEnabled, on => S.Modify(d => d.sfxEnabled = on));
            Toggle("Lo-fi music", D.musicEnabled, on => S.Modify(d => d.musicEnabled = on));
        }

        private void BuildLanguage()
        {
            Section("Language");
            Choice("Language", Loc.NativeNames, Mathf.Max(0, D.language), i =>
            {
                S.Modify(d => d.language = i);
                rebuildDirty = true;    // next frame, so every label follows
            });
        }

        private void BuildKeybinds()
        {
            InputManager input = InputManager.Instance;
            if (input == null) return;
            Note("Click a key, then press the new one  -  Esc cancels");
            foreach ((string group, GameAction[] actions) in KeyGroups)
            {
                Section(group);
                foreach (GameAction ga in actions)
                {
                    Button key = KeyCap(GameActionInfo.DisplayName(ga), input.BindingDisplay(ga));
                    TextMeshProUGUI label = UIFactory.Label(key);
                    bindingLabels[ga] = label;
                    if (!GameActionInfo.IsRebindable(ga))
                    {
                        key.interactable = false;
                        continue;
                    }
                    key.onClick.AddListener(() =>
                    {
                        if (input.IsRebinding) return;
                        UIFactory.SetLabelColors(key, Palette.Accent, Palette.Accent);
                        label.text = "Press a key";
                        input.StartRebind(ga, ok => RefreshBindingLabels());
                    });
                }
            }
            ActionRow("Reset to defaults", () => input.ResetAllBindings());
        }

        private static string Percent(float v) => Mathf.RoundToInt(v * 100f) + "%";

        /// <summary>0 = D, 1 = F, -1 = the player bound Blink to another key.</summary>
        private static int BlinkKeyIndex()
        {
            string path = InputManager.Instance.BindingPath(GameAction.Blink);
            if (string.Equals(path, "<Keyboard>/d", StringComparison.OrdinalIgnoreCase)) return 0;
            return string.Equals(path, "<Keyboard>/f", StringComparison.OrdinalIgnoreCase) ? 1 : -1;
        }

        private void RefreshBindingLabels()
        {
            InputManager input = InputManager.Instance;
            if (input == null) return;
            paintBlinkKey?.Invoke(BlinkKeyIndex());
            foreach (KeyValuePair<GameAction, TextMeshProUGUI> kv in bindingLabels)
            {
                if (kv.Value == null) continue;
                kv.Value.text = input.BindingDisplay(kv.Key);
                Button b = kv.Value.GetComponentInParent<Button>(true);
                if (b != null) UIFactory.SetLabelColors(b, Palette.Text, Palette.Text);
            }
        }
    }
}
