using System.Collections.Generic;
using MobaTrainer.Audio;
using MobaTrainer.Core;
using MobaTrainer.Persistence;
using MobaTrainer.UI;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace MobaTrainer.Gameplay
{
    public enum AimKind { StaticClicking, DynamicClicking, SmoothTracking, ReactiveTracking, TargetSwitching }

    /// <summary>
    /// First-person aim drills (60 s, levels 1-10, all open), the same five as in our 1vs1 game: click still or
    /// moving targets, or hold fire and stay on them. The mouse turns the view; targets sit on a sphere around
    /// the eye and hits are exact ray-sphere tests. Mouse events are taken one by one, in the order they came in, so
    /// a click counts exactly where the crosshair was at that moment, however fast the flick and whatever the frame
    /// rate. Everything lives in a small room far below the arena.
    /// Clicking scores 100 per hit × accuracy, tracking 10 per tick on target (20 ticks a second),
    /// switching 100 per target plus 4 per tick.
    /// </summary>
    public class AimScenario : Scenario
    {
        [Header("Aim")]
        public AimKind kind;
        public HUDController hud;
        [Tooltip("Lit material for the targets (tinted per target).")]
        public Material targetMaterial;
        [Tooltip("Unlit material for the grid lines of the room.")]
        public Material lineMaterial;

        /// <summary>How far in front of the eye targets live.</summary>
        private const float Distance = 12f;
        private const float TrackRate = 20f;
        /// <summary>Degrees per mouse count at sensitivity 1 (the usual first-person shooter scale).</summary>
        private const float DegreesPerCount = 0.022f;
        /// <summary>90° wide at 4:3.</summary>
        private const float VerticalFov = 73.74f;
        private static readonly Vector3 Eye = new Vector3(0f, -500f, 0f);
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private static readonly Color TargetColor = new Color(0.22f, 0.86f, 1f), OnTargetColor = new Color(1f, 0.42f, 0.25f);

        private class Target
        {
            public GameObject go;
            public Renderer renderer;
            public Vector2 angles, velocity, wanted;      // degrees: x = yaw, y = pitch (up)
            public float nextTurn, born, health;
            public Color shown;
        }

        /// <summary>A target that was just hit: shrinks away in a moment.</summary>
        private class Pop
        {
            public GameObject go;
            public Renderer renderer;
            public float started = -1f;
        }

        private readonly List<Target> targets = new List<Target>();
        private MaterialPropertyBlock block;
        private GameObject room;
        private Camera view, arenaCamera;
        private int arenaMask;
        private RectTransform crosshair;
        private readonly List<Image> arms = new List<Image>();
        private TextMeshProUGUI scoreText, timeText;
        private int shownScore = -1, shownAccuracy = -1, shownSeconds = -1;
        private float yaw, pitch, trackTime, nextTick, flash;
        private int shots, hits, expired, kills;
        private readonly List<Pop> pops = new List<Pop>();
        private readonly List<Vector2> clicks = new List<Vector2>();     // where the view was at each click since the last frame
        private bool listening, wasDown, held;
        private int lookFrame = -1;                                      // the first frame the mouse was locked

        public override string Id => DrillProgress.AimIds[(int)kind];
        public override string Title => Name(kind);
        public override bool UsesPlayerControl => false;
        public override bool MouseLook => true;
        public override bool ShowCounters => false;                      // has its own score and clock at the top
        public override int Hits => kind == AimKind.TargetSwitching ? kills : hits;
        public override int Misses => shots - hits + expired;

        public static string Name(AimKind k)
        {
            switch (k)
            {
                case AimKind.StaticClicking: return "Static clicking";
                case AimKind.DynamicClicking: return "Dynamic clicking";
                case AimKind.SmoothTracking: return "Smooth tracking";
                case AimKind.ReactiveTracking: return "Reactive tracking";
                default: return "Target switching";
            }
        }

        public static string Description(AimKind k)
        {
            switch (k)
            {
                case AimKind.StaticClicking: return "Small still targets. Flick to each one and click it.";
                case AimKind.DynamicClicking: return "Moving targets that change direction. Click them as they travel.";
                case AimKind.SmoothTracking: return "One target glides around. Hold the left button and stay on it.";
                case AimKind.ReactiveTracking: return "One target that turns suddenly. Hold the left button and stay on it.";
                default: return "Several targets. Hold the left button on one until it pops, then take the next.";
            }
        }

        // ------------------------------------------------------------------ level 1 (easy) to 10 (very hard)

        private static float T => (Mathf.Clamp(Difficulty, 1, DrillProgress.AimLevels) - 1) / (DrillProgress.AimLevels - 1f);
        private bool Tracking => kind >= AimKind.SmoothTracking;

        private float Radius
        {
            get
            {
                switch (kind)
                {
                    case AimKind.StaticClicking: return Mathf.Lerp(0.55f, 0.22f, T);
                    case AimKind.DynamicClicking: return Mathf.Lerp(0.55f, 0.2f, T);
                    case AimKind.SmoothTracking: return Mathf.Lerp(0.65f, 0.25f, T);
                    case AimKind.ReactiveTracking: return Mathf.Lerp(0.65f, 0.32f, T);
                    default: return Mathf.Lerp(0.55f, 0.24f, T);
                }
            }
        }

        private int Count
        {
            get
            {
                switch (kind)
                {
                    case AimKind.StaticClicking: return 3;
                    case AimKind.DynamicClicking: return 2;
                    case AimKind.TargetSwitching: return Difficulty <= 3 ? 3 : Difficulty <= 7 ? 4 : 5;
                    default: return 1;
                }
            }
        }

        /// <summary>Metres per second.</summary>
        private float Speed
        {
            get
            {
                switch (kind)
                {
                    case AimKind.DynamicClicking: return Mathf.Lerp(1.6f, 7.5f, T);
                    case AimKind.SmoothTracking: return Mathf.Lerp(2f, 8.5f, T);
                    case AimKind.ReactiveTracking: return Mathf.Lerp(2.2f, 7f, T);
                    case AimKind.TargetSwitching: return Difficulty <= 2 ? 0f : Mathf.Lerp(0.8f, 4.5f, T);
                    default: return 0f;
                }
            }
        }

        /// <summary>Seconds between direction changes.</summary>
        private Vector2 TurnGap
        {
            get
            {
                switch (kind)
                {
                    case AimKind.ReactiveTracking: return new Vector2(Mathf.Lerp(0.9f, 0.4f, T), Mathf.Lerp(1.8f, 0.9f, T));
                    case AimKind.DynamicClicking: return new Vector2(0.7f, 1.6f);
                    default: return new Vector2(1.2f, 2.6f);
                }
            }
        }

        /// <summary>Static clicking from level 8: a target vanishes (a miss) when it isn't hit in time.</summary>
        private float Lifetime => kind == AimKind.StaticClicking && Difficulty >= 8 ? Mathf.Lerp(3.2f, 2.2f, (Difficulty - 8) / 2f) : 0f;

        /// <summary>Target switching: seconds on target until it pops.</summary>
        private float FullHealth => Mathf.Lerp(0.3f, 0.55f, T);

        /// <summary>Half size of the area targets use, in degrees.</summary>
        private Vector2 Field
        {
            get
            {
                switch (kind)
                {
                    case AimKind.StaticClicking: return new Vector2(Mathf.Lerp(16f, 26f, T), Mathf.Lerp(7f, 11f, T));
                    case AimKind.TargetSwitching: return new Vector2(Mathf.Lerp(24f, 45f, T), Mathf.Lerp(10f, 16f, T));
                    case AimKind.ReactiveTracking: return new Vector2(32f, 9f);
                    default: return new Vector2(36f, 15f);
                }
            }
        }

        // ------------------------------------------------------------------ run

        protected override void OnBegin()
        {
            HideEnemiesFrom(0);
            shots = hits = expired = kills = 0;
            trackTime = yaw = pitch = flash = 0f;
            shownScore = shownAccuracy = shownSeconds = -1;
            clicks.Clear();
            held = false;
            wasDown = Mouse.current != null && Mouse.current.leftButton.isPressed;     // the click that started the drill isn't a shot
            Listen(true);
            SettingsManager.Instance?.SetFastFrames(true);
            BuildRoom();
            BuildUi();
            for (int i = 0; i < Count; i++) targets.Add(NewTarget());
            ShowTargets(false);          // they appear when the countdown is over
            Look();
        }

        protected override void OnStart()
        {
            ShowTargets(true);
            clicks.Clear();
            foreach (Target t in targets) t.born = Time.time;
        }

        /// <summary>The mouse belongs to the view now (not in a menu, not in the first frames after locking it, when the
        /// jump to the middle of the window could still come in as movement).</summary>
        private bool Looking
        {
            get
            {
                MobaTrainer.Input.CursorService cursor = MobaTrainer.Input.CursorService.Instance;
                bool on = Time.timeScale > 0f && cursor != null && cursor.LookMode;
                if (!on) lookFrame = -1;
                else if (lookFrame < 0) lookFrame = Time.frameCount;
                return on && Time.frameCount - lookFrame >= 2;
            }
        }

        protected override void Update()
        {
            if (!Looking)
            {
                clicks.Clear();
                held = false;
            }
            Look();
            base.Update();
            if (!Running) clicks.Clear();
            Effects();
        }

        private void Listen(bool on)
        {
            if (listening == on) return;
            listening = on;
            if (on) InputSystem.onEvent += OnMouse;
            else InputSystem.onEvent -= OnMouse;
        }

        /// <summary>Every mouse event as it comes in. Raw movement: no smoothing, no acceleration.</summary>
        private void OnMouse(InputEventPtr e, InputDevice device)
        {
            if (!(device is Mouse mouse) || (!e.IsA<StateEvent>() && !e.IsA<DeltaStateEvent>())) return;
            bool looking = Looking;
            if (looking && mouse.delta.ReadUnprocessedValueFromEvent(e, out Vector2 d))
            {
                float scale = SettingsManager.Current.aimSensitivity * DegreesPerCount;
                yaw = Mathf.Repeat(yaw + d.x * scale + 180f, 360f) - 180f;
                pitch = Mathf.Clamp(pitch + d.y * scale, -89f, 89f);
            }
            if (!mouse.leftButton.ReadUnprocessedValueFromEvent(e, out float button)) return;
            bool down = button > 0.5f;
            if (looking && down && !wasDown) clicks.Add(new Vector2(yaw, pitch));
            // A button that was already down when the drill took over the mouse has to be let go first.
            held = looking && down && (held || !wasDown);
            wasDown = down;
        }

        private void Look()
        {
            if (view != null) view.transform.rotation = Quaternion.Euler(-pitch, yaw, 0f);
        }

        protected override void OnTick(float dt)
        {
            // Shots are checked against the targets where they were on screen, then the targets move on.
            if (Tracking) Track(dt);
            else Click();
            Move(dt);

            int seconds = Mathf.CeilToInt(IsEndless ? elapsed : Mathf.Max(0f, runDuration - elapsed));
            if (timeText != null && seconds != shownSeconds)
            {
                shownSeconds = seconds;
                timeText.SetText("{0}:{1:00}", seconds / 60, seconds % 60);
            }
            int score = Score, accuracy = Mathf.RoundToInt(Accuracy * 100f);
            if (scoreText == null || (score == shownScore && accuracy == shownAccuracy)) return;
            shownScore = score;
            shownAccuracy = accuracy;
            scoreText.SetText("{0}   <size=60%>{1}%</size>", score, accuracy);
        }

        private float Accuracy => shots + expired > 0 ? hits / (float)(shots + expired) : 0f;

        private int Score
        {
            get
            {
                if (!Tracking) return Mathf.RoundToInt(hits * 100f * Accuracy);
                return kind == AimKind.TargetSwitching ? kills * 100 + hits * 4 : hits * 10;
            }
        }

        protected override void FillRecord(RunRecord r)
        {
            r.score = Score;
            r.casts = shots + expired;
            r.hits = hits;
            r.kills = kills;
            r.missed = expired;
            ShowTargets(false);
            if (crosshair != null) crosshair.gameObject.SetActive(false);
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            Listen(false);
            SettingsManager.Instance?.SetFastFrames(false);
            foreach (Target t in targets) if (t.go != null) Destroy(t.go);
            targets.Clear();
            foreach (Pop p in pops) if (p.go != null) Destroy(p.go);
            pops.Clear();
            arms.Clear();
            if (room != null) room.SetActive(false);
            if (arenaCamera != null) { arenaCamera.cullingMask = arenaMask; arenaCamera = null; }
            if (crosshair != null) Destroy(crosshair.gameObject);
            if (scoreText != null) Destroy(scoreText.gameObject);
            if (timeText != null) Destroy(timeText.gameObject);
            if (hud != null) hud.SetHeroBar(true);
        }

        // ------------------------------------------------------------------ clicking and tracking

        private void Click()
        {
            if (Lifetime > 0f)
            {
                foreach (Target t in targets)
                {
                    if (Time.time - t.born < Lifetime) continue;
                    expired++;
                    Place(t, false);
                }
            }
            foreach (Vector2 at in clicks)
            {
                shots++;
                Target hit = UnderCrosshair(at);
                GameSfx.Play(hit != null ? "aim_hit" : "aim_shot", hit != null ? 0.5f : 0.35f);
                if (hit == null) continue;
                hits++;
                Burst(hit);
                Place(hit, false);
            }
            clicks.Clear();
        }

        private void Track(float dt)
        {
            var aim = new Vector2(yaw, pitch);
            Target on = UnderCrosshair(aim);
            if (kind != AimKind.TargetSwitching) foreach (Target t in targets) Tint(t, held && t == on ? OnTargetColor : TargetColor);
            if (!held)
            {
                trackTime = 0f;
                return;
            }
            trackTime += dt;
            const float step = 1f / TrackRate;
            for (; trackTime >= step; trackTime -= step)
            {
                shots++;
                on = UnderCrosshair(aim);
                if (on == null) continue;
                hits++;
                if (kind != AimKind.TargetSwitching) continue;
                on.health -= step;
                if (on.health <= 0.001f)
                {
                    kills++;
                    GameSfx.Play("aim_hit", 0.5f);
                    Burst(on);
                    Place(on, false);
                }
                else Tint(on, Color.Lerp(OnTargetColor, TargetColor, on.health / FullHealth));     // the redder, the closer to popping
            }
            if (on != null && Time.time >= nextTick)
            {
                nextTick = Time.time + 0.1f;
                GameSfx.Play("aim_tick", 0.14f);
            }
        }

        private Target UnderCrosshair(Vector2 look)
        {
            Vector3 forward = Direction(look);
            Target best = null;
            float nearest = float.MaxValue;
            foreach (Target t in targets)
            {
                Vector3 to = t.go.transform.position - Eye;
                float along = Vector3.Dot(to, forward);
                if (along <= 0f) continue;
                float miss = (to - forward * along).magnitude;
                if (miss > Radius || miss >= nearest) continue;
                nearest = miss;
                best = t;
            }
            return best;
        }

        // ------------------------------------------------------------------ targets

        private Renderer Ball(string name)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = name;
            DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(room.transform, false);
            go.transform.localScale = Vector3.one * Radius * 2f;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = targetMaterial;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            return r;
        }

        private Target NewTarget()
        {
            Renderer r = Ball("AimTarget");
            var t = new Target { go = r.gameObject, renderer = r };
            Place(t, true);
            return t;
        }

        /// <summary>The target that was hit shrinks away where it was, and the crosshair lights up.</summary>
        private void Burst(Target t)
        {
            flash = 0.12f;
            Pop p = pops.Find(x => x.started < 0f);
            if (p == null)
            {
                Renderer r = Ball("AimPop");
                pops.Add(p = new Pop { go = r.gameObject, renderer = r });
            }
            p.started = Time.time;
            p.go.transform.position = t.go.transform.position;
            p.go.SetActive(true);
        }

        private void Effects()
        {
            foreach (Pop p in pops)
            {
                if (p.started < 0f) continue;
                float k = (Time.time - p.started) / 0.12f;
                if (k >= 1f)
                {
                    p.started = -1f;
                    p.go.SetActive(false);
                    continue;
                }
                p.go.transform.localScale = Vector3.one * Radius * 2f * (1f - k) * (1f + 0.5f * k);
                block ??= new MaterialPropertyBlock();
                block.SetColor(BaseColor, Color.Lerp(Color.white, OnTargetColor, k));
                p.renderer.SetPropertyBlock(block);
            }
            if (flash <= 0f && arms.Count > 0 && arms[0].color == Color.white) return;
            flash = Mathf.Max(0f, flash - Time.deltaTime);
            foreach (Image arm in arms) arm.color = flash > 0f ? OnTargetColor : Color.white;
        }

        private void Place(Target target, bool first)
        {
            Vector2 field = Field, aim = new Vector2(yaw, pitch), angles = Vector2.zero;
            float gap = Mathf.Rad2Deg * Radius * 4f / Distance;
            for (int i = 0; i < 40; i++)
            {
                angles = new Vector2(Random.Range(-field.x, field.x), Random.Range(-field.y, field.y));
                // A tracked target starts near the middle; a new one to click or switch to always needs a flick.
                if (kind == AimKind.SmoothTracking || kind == AimKind.ReactiveTracking) angles *= 0.3f;
                else if (!first && Vector2.Distance(angles, aim) < Mathf.Max(6f, gap * 2f)) continue;
                bool free = true;
                foreach (Target o in targets) if (o != target && Vector2.Distance(o.angles, angles) < gap) free = false;
                if (free) break;
            }
            target.angles = angles;
            target.born = Time.time;
            target.health = FullHealth;
            target.velocity = target.wanted = NewVelocity();
            target.nextTurn = Time.time + Random.Range(TurnGap.x, TurnGap.y);
            Tint(target, TargetColor);
            Put(target);
        }

        private void Move(float dt)
        {
            if (Speed <= 0f) return;
            Vector2 field = Field;
            foreach (Target t in targets)
            {
                if (Time.time >= t.nextTurn)
                {
                    t.nextTurn = Time.time + Random.Range(TurnGap.x, TurnGap.y);
                    t.wanted = NewVelocity();
                    if (kind != AimKind.SmoothTracking) t.velocity = t.wanted;     // the others turn at once
                }
                if (kind == AimKind.SmoothTracking) t.velocity = Vector2.Lerp(t.velocity, t.wanted, 1f - Mathf.Exp(-2.2f * dt));
                t.angles += t.velocity * dt;
                Bounce(ref t.angles.x, ref t.velocity.x, ref t.wanted.x, field.x);
                Bounce(ref t.angles.y, ref t.velocity.y, ref t.wanted.y, field.y);
                Put(t);
            }
        }

        private static void Bounce(ref float at, ref float speed, ref float wanted, float limit)
        {
            if (Mathf.Abs(at) <= limit) return;
            float side = Mathf.Sign(at);
            at = side * limit;
            speed = -side * Mathf.Abs(speed);
            wanted = -side * Mathf.Abs(wanted);
        }

        /// <summary>Degrees per second, mostly sideways.</summary>
        private Vector2 NewVelocity()
        {
            float tilt = kind == AimKind.ReactiveTracking ? 20f : 50f;
            float a = Random.Range(-tilt, tilt) * Mathf.Deg2Rad;
            return new Vector2(Mathf.Cos(a) * (Random.value < 0.5f ? -1f : 1f), Mathf.Sin(a)) * (Speed / Distance * Mathf.Rad2Deg);
        }

        private static Vector3 Direction(Vector2 angles) => Quaternion.Euler(-angles.y, angles.x, 0f) * Vector3.forward;
        private static void Put(Target t) => t.go.transform.position = Eye + Direction(t.angles) * Distance;

        private void Tint(Target t, Color c)
        {
            if (t.shown == c) return;
            t.shown = c;
            block ??= new MaterialPropertyBlock();
            block.SetColor(BaseColor, c);
            t.renderer.SetPropertyBlock(block);
        }

        private void ShowTargets(bool on)
        {
            foreach (Target t in targets) t.go.SetActive(on);
        }

        // ------------------------------------------------------------------ room, crosshair, score

        private void BuildRoom()
        {
            if (room == null)
            {
                room = new GameObject("AimRoom");
                room.transform.SetParent(transform, false);
                room.transform.position = Eye;
                view = new GameObject("AimCamera").AddComponent<Camera>();
                view.transform.SetParent(room.transform, false);
                view.nearClipPlane = 0.05f;
                view.farClipPlane = 60f;
                view.fieldOfView = VerticalFov;
                view.clearFlags = CameraClearFlags.SolidColor;
                view.backgroundColor = new Color(0.047f, 0.043f, 0.05f);
                view.depth = 10f;
                var lines = new GameObject("Grid", typeof(MeshFilter), typeof(MeshRenderer));
                lines.transform.SetParent(room.transform, false);
                lines.GetComponent<MeshFilter>().sharedMesh = GridMesh();
                var r = lines.GetComponent<MeshRenderer>();
                r.sharedMaterial = lineMaterial;
                r.shadowCastingMode = ShadowCastingMode.Off;
            }
            room.SetActive(true);
            arenaCamera = hud != null && hud.ArenaCamera != null ? hud.ArenaCamera : Camera.main;
            if (arenaCamera == null) return;
            arenaMask = arenaCamera.cullingMask;
            arenaCamera.cullingMask = 0;           // the arena isn't seen during the drill
        }

        /// <summary>A room of 32 × 16 × 32 m with a line every 2 m, so turning the view is easy to read.</summary>
        private static Mesh GridMesh()
        {
            const float half = 16f, low = -6f, high = 10f;
            var v = new List<Vector3>();
            void Line(Vector3 a, Vector3 b) { v.Add(a); v.Add(b); }
            for (float x = -half; x <= half; x += 2f)
            {
                foreach (float s in new[] { -half, half })
                {
                    Line(new Vector3(x, low, s), new Vector3(x, high, s));
                    Line(new Vector3(s, low, x), new Vector3(s, high, x));
                }
                Line(new Vector3(x, low, -half), new Vector3(x, low, half));
                Line(new Vector3(-half, low, x), new Vector3(half, low, x));
            }
            for (float y = low; y <= high; y += 2f)
            {
                foreach (float s in new[] { -half, half })
                {
                    Line(new Vector3(-half, y, s), new Vector3(half, y, s));
                    Line(new Vector3(s, y, -half), new Vector3(s, y, half));
                }
            }
            var index = new int[v.Count];
            for (int i = 0; i < index.Length; i++) index[i] = i;
            var mesh = new Mesh { name = "AimGrid" };
            mesh.SetVertices(v);
            mesh.SetIndices(index, MeshTopology.Lines, 0);
            return mesh;
        }

        private void BuildUi()
        {
            if (hud == null) return;
            hud.SetHeroBar(false);
            crosshair = UIFactory.Rect("AimCrosshair", hud.transform);
            UIFactory.Place(crosshair, UIFactory.Center, UIFactory.Center, Vector2.zero, new Vector2(40f, 40f));
            crosshair.SetAsFirstSibling();
            foreach (bool outline in new[] { true, false })
            {
                foreach (Vector2 dir in new[] { Vector2.zero, Vector2.up, Vector2.down, Vector2.left, Vector2.right })      // a dot and four arms
                {
                    Image arm = UIFactory.Image(crosshair, "Arm", outline ? new Color(0f, 0f, 0f, 0.9f) : Color.white, hud.theme.white);
                    if (!outline) arms.Add(arm);
                    Vector2 size = dir == Vector2.zero ? new Vector2(3f, 3f) : dir.x == 0f ? new Vector2(3f, 8f) : new Vector2(8f, 3f);
                    UIFactory.Place(arm.rectTransform, UIFactory.Center, UIFactory.Center, dir * 10f, outline ? size + Vector2.one * 3f : size);
                }
            }
            scoreText = UIFactory.Text(hud.theme, hud.transform, "AimScore", "", 40f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Display);
            MobaTrainer.Localization.Localizer.Exclude(scoreText);
            UIFactory.Place(scoreText.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -36f), new Vector2(500f, 56f));
            timeText = UIFactory.Text(hud.theme, hud.transform, "AimTime", "", 24f, Palette.TextMuted, TextAlignmentOptions.Center, TextWeight.Heading);
            MobaTrainer.Localization.Localizer.Exclude(timeText);
            UIFactory.Place(timeText.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -92f), new Vector2(300f, 34f));
        }
    }
}
