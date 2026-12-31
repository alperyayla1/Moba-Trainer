using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using MobaTrainer.Input;
using MobaTrainer.Persistence;
using MobaTrainer.UI;
using UnityEngine;
using UnityEngine.EventSystems;

namespace MobaTrainer.Flow
{
    /// <summary>
    /// Top-level state machine: Menu (title / drills / stats) → Countdown → Playing ⇄ Paused → Results,
    /// plus the Settings overlay. The arena stays alive behind the menus as a slowly orbiting background.
    /// A run is either Free Practice (the sandbox) or a <see cref="Scenario"/> drill.
    /// </summary>
    public class GameFlowController : MonoBehaviour
    {
        public enum State { Menu, Countdown, Playing, Paused, Results }

        public static GameFlowController Instance { get; private set; }

        [Header("Panels")]
        public MainMenuController mainMenu;
        public DrillsPanel drillsPanel;
        public HUDController hud;
        public PausePanel pausePanel;
        public SettingsPanel settingsPanel;
        public ResultsPanel resultsPanel;
        public StatsPanel statsPanel;

        [Header("World")]
        public GameObject arenaRoot;
        public SandboxController sandbox;
        public PlayerController player;
        public MobaCameraController cameraController;

        [Header("Drills")]
        public SkillshotScenario skillshot;
        public DodgeScenario dodge;
        public DuelScenario duel;
        public KitingScenario kiting;
        public LastHitScenario lastHit;
        public BlinkScenario blink;
        public ComboScenario combo;
        public AwarenessScenario awareness;
        public MinimapScenario minimap;
        [Tooltip("Extreme Survivor (separate mode, see Scripts/ExtremeSurvivor).")]
        public Scenario extremeSurvivor;
        [Tooltip("Starfall Circuit: experimental XP and augment mode.")]
        public Scenario riftSurvivor;
        [Tooltip("First-person aim drills, one per AimKind; on their own page of the mode select.")]
        public AimScenario[] aim = new AimScenario[0];
        public float countdownSeconds = 3f;

        public State CurrentState { get; private set; } = State.Menu;

        private Scenario activeScenario;     // null = free practice
        private State stateBeforePause;
        private float countdown;
        private int shownCount = -1;

        private void Awake()
        {
            Instance = this;
        }

        private void Start()
        {
            mainMenu.AddItem("Play", OpenDrills);   // Play -> mode select (Practice Tool is a card there)
            if (statsPanel != null) mainMenu.AddItem("Stats", OpenStatsFromMenu);
            if (statsPanel == null || resultsPanel == null || skillshot == null)
            {
                Debug.LogError("[MOBA Trainer] The scene is out of date. Run Tools > MOBA Trainer > Build Main Scene.");
            }
            mainMenu.AddItem("Settings", OpenSettings);
            mainMenu.AddItem("Quit", Quit);

            // Main modes (big cards) first, practice modes (small row) after.
            drillsPanel.AddDrill("Mixed", UIIcon.Duel, duel != null, () => StartScenario(duel), "duel", true);
            drillsPanel.AddDrill("Minimap", UIIcon.Radar, minimap != null, () => StartScenario(minimap), "minimap", true);
            if (extremeSurvivor != null) drillsPanel.AddDrill("Extreme Survivor", UIIcon.Power, true, () => StartScenario(extremeSurvivor), null, true);
            if (riftSurvivor != null) drillsPanel.AddDrill("Starfall Circuit", UIIcon.Power, true, () => StartScenario(riftSurvivor), null, true);
            drillsPanel.AddDrill("Practice Tool", UIIcon.Play, true, StartSandbox);
            drillsPanel.AddDrill("Skillshot", UIIcon.Skillshot, skillshot != null, () => StartScenario(skillshot), "skillshot");
            drillsPanel.AddDrill("Dodge", UIIcon.Dodge, dodge != null, () => StartScenario(dodge), "dodge");
            if (aim.Length > 0) drillsPanel.AddDrill("Aim", UIIcon.Mouse, true, drillsPanel.OpenAim);
            foreach (AimScenario a in aim)
            {
                AimScenario drill = a;
                drillsPanel.AddAimDrill(drill.Title, AimScenario.Description(drill.kind), () => StartScenario(drill), drill.Id);
            }
            drillsPanel.SetEndlessToggle(SettingsManager.Current.endlessDrills, on => SettingsManager.Instance?.Modify(d => d.endlessDrills = on));
            drillsPanel.BackRequested += CloseDrills;

            pausePanel.ResumeRequested += Resume;
            pausePanel.RestartRequested += Restart;
            pausePanel.SettingsRequested += OpenSettings;
            pausePanel.MenuRequested += ReturnToMenu;

            if (resultsPanel != null)
            {
                resultsPanel.RetryRequested += Restart;
                resultsPanel.StatsRequested += OpenStatsFromResults;
                resultsPanel.MenuRequested += ReturnToMenu;
            }
            if (statsPanel != null) statsPanel.BackRequested += CloseStats;

            foreach (Scenario s in Scenarios())
            {
                s.Completed += OnScenarioCompleted;
                s.gameObject.SetActive(false);
            }

            hud.Bind(player.Abilities, cameraController);

            hud.Hide(true);
            pausePanel.Hide(true);
            settingsPanel.Hide(true);
            drillsPanel.Hide(true);
            if (resultsPanel != null) resultsPanel.Hide(true);
            if (statsPanel != null) statsPanel.Hide(true);
            EnterMenuWorld();
            mainMenu.Show(true);
        }

        private Scenario[] Scenarios()
        {
            var list = new System.Collections.Generic.List<Scenario>();
            foreach (Scenario s in new Scenario[] { skillshot, dodge, duel, kiting, lastHit, blink, combo, awareness, minimap, extremeSurvivor, riftSurvivor })
            {
                if (s != null) list.Add(s);
            }
            list.AddRange(aim);
            return list.ToArray();
        }

        private void Update()
        {
            InputManager input = InputManager.Instance;
            if (input == null) return;

            if (!input.SuppressShortcuts && input.Pressed(GameAction.Pause))
            {
                if (settingsPanel.IsOpen) settingsPanel.Close();
                else if (statsPanel != null && statsPanel.IsOpen) CloseStats();
                else if (drillsPanel.IsOpen) CloseDrills();
                else if (CurrentState == State.Playing || CurrentState == State.Countdown) Pause();
                else if (CurrentState == State.Paused) Resume();
                // Results: Esc does nothing on purpose, so a stray key press can't skip past the score.
                // Leave through the panel's own Menu / Retry buttons.
            }

            if (CurrentState == State.Menu) MenuStroll(input);

            if (CurrentState != State.Menu && !settingsPanel.IsOpen && !input.SuppressShortcuts && input.Pressed(GameAction.Restart))
            {
                Restart();
            }

            if (CurrentState == State.Countdown) TickCountdown();
        }

        // ------------------------------------------------------------------ menu world

        /// <summary>Arena as a living backdrop: no dummies, idle player, orbiting camera.</summary>
        private void EnterMenuWorld()
        {
            Time.timeScale = 1f;
            EndActivities();
            FxSystem.Instance?.ClearAll();
            PlayerSkillSystem.Instance?.ClearAll();
            EnemySkillSystem.Instance?.ClearAll();
            if (arenaRoot != null) arenaRoot.SetActive(true);
            player.ResetPlayer(Vector3.zero);
            player.InputEnabled = false;
            if (player.Unit.healthBar != null) player.Unit.healthBar.gameObject.SetActive(false);
            cameraController.GameplayActive = false;
            cameraController.OrbitMode = true;
            CursorService.Instance?.SetGameplayMode(false);
            hud.SetCenterText(string.Empty);
            CurrentState = State.Menu;
        }

        /// <summary>Menu toy: on the title screen and the mode select you can walk (click the arena), cast Q/W/E and Blink.</summary>
        private void MenuStroll(InputManager input)
        {
            if (settingsPanel.IsOpen || (statsPanel != null && statsPanel.IsOpen) || input.SuppressShortcuts) return;   // also playable behind the mode select
            CursorService cursor = CursorService.Instance;
            Camera cam = cameraController != null ? cameraController.GetComponent<Camera>() : Camera.main;
            if (cursor == null || cam == null || !cursor.TryGetGroundPoint(cam, out Vector3 point)) return;

            // Q / W / E / Blink work on the title screen too (aimed at the cursor).
            bool consumed = player.Abilities.HandleInput(input, point, out _);
            if (consumed) return;

            if (!input.Pressed(GameAction.Move) && !input.Pressed(GameAction.Select)) return;
            if (EventSystem.current != null && EventSystem.current.IsPointerOverGameObject()) return;
            player.Motor.MoveTo(point);
            FxSystem.Instance?.ClickIndicator(Arena.ClampStatic(point, player.Unit.radius), Palette.Hex(0x6FD35A, 0.9f));
        }

        private void OpenDrills()
        {
            mainMenu.Hide();
            drillsPanel.Show();
        }

        private void CloseDrills()
        {
            if (drillsPanel.CloseAim()) return;
            drillsPanel.Hide();
            mainMenu.Show();
        }

        private void OpenStatsFromMenu()
        {
            if (statsPanel == null) return;
            mainMenu.Hide();
            statsPanel.Show();
        }

        private void OpenStatsFromResults()
        {
            if (statsPanel == null) return;
            string mode = activeScenario != null ? activeScenario.Id : "skillshot";
            ReturnToMenu();
            mainMenu.Hide(true);
            drillsPanel.Hide(true);
            statsPanel.ShowMode(mode);
        }

        private void CloseStats()
        {
            if (statsPanel != null) statsPanel.Hide();
            mainMenu.Show();
        }

        // ------------------------------------------------------------------ runs

        public void StartSandbox()
        {
            activeScenario = null;
            HideMenus();
            BeginRun();
            hud.SetTitle(string.Empty, string.Empty);
            hud.SetStatsProvider(null);
            hud.SetCounters(sandbox);
            hud.Show();
            hud.ResetSlots();
        }

        public void StartScenario(Scenario scenario)
        {
            if (scenario == null) return;
            if (scenario is MobaTrainer.RiftSurvivor.RiftSurvivorScenario circuit)
            {
                MobaTrainer.RiftSurvivor.RiftLobby.Show(circuit, hud.theme, () => StartChosenScenario(scenario));
                return;
            }
            StartChosenScenario(scenario);
        }

        private void StartChosenScenario(Scenario scenario)
        {
            activeScenario = scenario;
            Scenario.Endless = SettingsManager.Current.endlessDrills;
            int level = DrillProgress.Level(scenario.Id);
            Scenario.Difficulty = level > 0 ? level : 5;
            HideMenus();
            BeginRun();
            hud.SetTitle(string.Empty, string.Empty);
            hud.SetStatsProvider(null);
            hud.SetCounters(scenario.ShowCounters ? scenario : null);
            hud.Show();
            hud.ResetSlots();
        }

        /// <summary>False when the current drill is UI-only (hero idle, normal cursor).</summary>
        private bool UsesPlayerControl => activeScenario == null || activeScenario.UsesPlayerControl;
        private bool MouseLook => activeScenario != null && activeScenario.MouseLook;

        private void HideMenus()
        {
            mainMenu.Hide();
            drillsPanel.Hide();
            if (statsPanel != null) statsPanel.Hide();
            if (resultsPanel != null) resultsPanel.Hide(true);
        }

        private void EndActivities()
        {
            if (sandbox != null) sandbox.End();
            foreach (Scenario s in Scenarios()) if (s.gameObject.activeSelf) s.End();
        }

        private void BeginRun()
        {
            Time.timeScale = 1f;
            EndActivities();
            FxSystem.Instance?.ClearAll();
            PlayerSkillSystem.Instance?.ClearAll();
            EnemySkillSystem.Instance?.ClearAll();

            if (activeScenario == null) sandbox.Begin();
            else activeScenario.Begin();

            if (player.Unit.healthBar != null) player.Unit.healthBar.gameObject.SetActive(true);
            cameraController.OrbitMode = false;
            cameraController.target = player.transform;
            cameraController.ResetCamera();
            cameraController.GameplayActive = true;
            CursorService.Instance?.SetGameplayMode(UsesPlayerControl, MouseLook);

            if (activeScenario == null)
            {
                player.InputEnabled = true;
                hud.SetCenterText(string.Empty);
                CurrentState = State.Playing;
            }
            else
            {
                // Countdown: you can look around, but nothing moves yet.
                player.InputEnabled = false;
                countdown = countdownSeconds;
                shownCount = -1;
                CurrentState = State.Countdown;
            }
        }

        private void TickCountdown()
        {
            countdown -= Time.deltaTime;
            int n = Mathf.CeilToInt(countdown);
            if (n != shownCount)
            {
                shownCount = n;
                hud.SetCenterText(n > 0 ? n.ToString() : "GO");
            }
            if (countdown > 0f) return;
            hud.SetCenterText(string.Empty);
            player.InputEnabled = UsesPlayerControl;
            CurrentState = State.Playing;
            activeScenario.StartRunning();
        }

        private void OnScenarioCompleted(Scenario s, RunRecord record)
        {
            if (s != activeScenario) return;
            // Endless runs are practice only: shown, but not saved to the stats history.
            int previousBest = s.IsEndless ? StatsStore.PreviousBest(record) : StatsStore.Add(record);
            player.InputEnabled = false;
            player.Motor.Stop();
            CursorService.Instance?.SetGameplayMode(false);
            CurrentState = State.Results;
            // Level progress: 75% or more on your highest level unlocks the next one.
            int unlocked = 0;
            if (!s.IsEndless && DrillProgress.HasLevels(record.mode) && DrillProgress.Report(record.mode, record.difficulty, record.Rating()))
                unlocked = DrillProgress.Unlocked(record.mode);
            if (resultsPanel != null) resultsPanel.ShowResult(s.Title, record, previousBest, s.IsEndless, unlocked);
            drillsPanel?.RefreshLevels();
        }

        /// <summary>
        /// The game keeps running in the background (runInBackground, for music); but when another window
        /// takes focus (alt-tab, a queue pop bringing the MOBA client to the front) a run is paused in every
        /// mode so you don't die while away. Resume from the pause menu.
        /// </summary>
        private void OnApplicationFocus(bool hasFocus)
        {
            if (!hasFocus) Pause();
        }

        public void Pause()
        {
            if (CurrentState != State.Playing && CurrentState != State.Countdown) return;
            stateBeforePause = CurrentState;
            CurrentState = State.Paused;
            Time.timeScale = 0f;
            player.InputEnabled = false;
            CursorService.Instance?.SetGameplayMode(false);
            pausePanel.Show();
        }

        public void Resume()
        {
            if (CurrentState != State.Paused) return;
            if (settingsPanel.IsOpen) settingsPanel.Close();
            pausePanel.Hide();
            Time.timeScale = 1f;
            CurrentState = stateBeforePause;
            player.InputEnabled = CurrentState == State.Playing && UsesPlayerControl;
            CursorService.Instance?.SetGameplayMode(UsesPlayerControl, MouseLook);
        }

        public void Restart()
        {
            if (CurrentState == State.Menu) return;
            if (settingsPanel.IsOpen) settingsPanel.Close();
            pausePanel.Hide(true);
            if (resultsPanel != null) resultsPanel.Hide(true);
            BeginRun();
        }

        public void ReturnToMenu()
        {
            if (settingsPanel.IsOpen) settingsPanel.Close();
            pausePanel.Hide();
            if (resultsPanel != null) resultsPanel.Hide();
            hud.Hide();
            hud.SetStatsProvider(null);
            hud.SetCounters(null);
            bool fromAim = activeScenario is AimScenario;
            EnterMenuWorld();
            if (!fromAim)
            {
                mainMenu.Show();
                return;
            }
            // Back to the list of aim drills, to pick the next one or another level.
            activeScenario = null;
            mainMenu.Hide(true);
            drillsPanel.Show();
            drillsPanel.OpenAim();
        }

        public void OpenSettings()
        {
            settingsPanel.Show();
        }

        public void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
