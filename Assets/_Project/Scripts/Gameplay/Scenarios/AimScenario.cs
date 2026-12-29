using System.Collections.Generic;
using MobaTrainer.Audio;
using MobaTrainer.Core;
using MobaTrainer.Persistence;
using MobaTrainer.UI;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace MobaTrainer.Gameplay
{
    public enum AimKind { StaticClicking, DynamicClicking, SmoothTracking, ReactiveTracking, TargetSwitching }

    /// <summary>
    /// First-person aim drills (60 s, levels 1-10, all open), the same five as in our 1vs1 game: click still or
    /// moving targets, or hold fire and stay on them. The mouse turns the view; targets sit on a sphere around
    /// the eye and hits are exact ray-sphere tests. Everything lives in a small room far below the arena.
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

        private readonly List<Target> targets = new List<Target>();
        private MaterialPropertyBlock block;
        private GameObject room;
        private Camera view, arenaCamera;
        private int arenaMask;
        private RectTransform crosshair;
        private TextMeshProUGUI scoreText;
        private int shownScore = -1, shownAccuracy = -1;
        private float yaw, pitch, trackTime, nextTick;
        private int shots, hits, expired, kills;

        public override string Id => DrillProgress.AimIds[(int)kind];
        public override string Title => Name(kind);
        public override bool UsesPlayerControl => false;
        public override bool MouseLook => true;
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
            trackTime = yaw = pitch = 0f;
            shownScore = shownAccuracy = -1;
            BuildRoom();
            BuildUi();
            for (int i = 0; i < Count; i++) targets.Add(NewTarget());
            ShowTargets(false);          // they appear when the countdown is over
            Look();
        }

        protected override void OnStart()
        {
            ShowTargets(true);
            foreach (Target t in targets) t.born = Time.time;
        }

        protected override void Update()
        {
            if (Time.timeScale > 0f && MobaTrainer.Input.CursorService.Instance != null && MobaTrainer.Input.CursorService.Instance.LookMode) Look();
            base.Update();
        }

        /// <summary>Raw mouse movement, no smoothing and no acceleration.</summary>
        private void Look()
        {
            Vector2 d = Mouse.current != null ? Mouse.current.delta.ReadValue() : Vector2.zero;
            float scale = SettingsManager.Current.aimSensitivity * DegreesPerCount;
            yaw = Mathf.Repeat(yaw + d.x * scale + 180f, 360f) - 180f;
            pitch = Mathf.Clamp(pitch + d.y * scale, -89f, 89f);
            if (view != null) view.transform.rotation = Quaternion.Euler(-pitch, yaw, 0f);
        }

        protected override void OnTick(float dt)
        {
            Move(dt);
            Mouse mouse = Mouse.current;
            if (Tracking) Track(dt, mouse != null && mouse.leftButton.isPressed);
            else Click(mouse != null && mouse.leftButton.wasPressedThisFrame);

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
            foreach (Target t in targets) if (t.go != null) Destroy(t.go);
            targets.Clear();
            if (room != null) room.SetActive(false);
            if (arenaCamera != null) { arenaCamera.cullingMask = arenaMask; arenaCamera = null; }
            if (crosshair != null) Destroy(crosshair.gameObject);
            if (scoreText != null) Destroy(scoreText.gameObject);
            if (hud != null) hud.SetHeroBar(true);
        }

        // ------------------------------------------------------------------ clicking and tracking

        private void Click(bool pressed)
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
            if (!pressed) return;
            shots++;
            Target hit = UnderCrosshair();
            GameSfx.Play(hit != null ? "aim_hit" : "aim_shot", hit != null ? 0.5f : 0.35f);
            if (hit == null) return;
            hits++;
            Place(hit, false);
        }

        private void Track(float dt, bool held)
        {
            Target on = UnderCrosshair();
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
                on = UnderCrosshair();
                if (on == null) continue;
                hits++;
                if (kind != AimKind.TargetSwitching) continue;
                on.health -= step;
                if (on.health <= 0.001f)
                {
                    kills++;
                    GameSfx.Play("aim_hit", 0.5f);
                    Place(on, false);
                }
                else Tint(on, Color.Lerp(Color.white, OnTargetColor, on.health / FullHealth));
            }
            if (on != null && Time.time >= nextTick)
            {
                nextTick = Time.time + 0.1f;
                GameSfx.Play("aim_tick", 0.14f);
            }
        }

        private Target UnderCrosshair()
        {
            Vector3 forward = view.transform.forward;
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

        private Target NewTarget()
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = "AimTarget";
            DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(room.transform, false);
            go.transform.localScale = Vector3.one * Radius * 2f;
            var t = new Target { go = go, renderer = go.GetComponent<Renderer>() };
            t.renderer.sharedMaterial = targetMaterial;
            t.renderer.shadowCastingMode = ShadowCastingMode.Off;
            t.renderer.receiveShadows = false;
            Place(t, true);
            return t;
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

        private static void Put(Target t) => t.go.transform.position = Eye + Quaternion.Euler(-t.angles.y, t.angles.x, 0f) * Vector3.forward * Distance;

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
                foreach (Vector2 dir in new[] { Vector2.up, Vector2.down, Vector2.left, Vector2.right })
                {
                    Image arm = UIFactory.Image(crosshair, "Arm", outline ? new Color(0f, 0f, 0f, 0.8f) : new Color(0.35f, 1f, 0.45f), hud.theme.white);
                    Vector2 size = dir.x == 0f ? new Vector2(2f, 7f) : new Vector2(7f, 2f);
                    UIFactory.Place(arm.rectTransform, UIFactory.Center, UIFactory.Center, dir * 7.5f, outline ? size + Vector2.one * 2f : size);
                }
            }
            scoreText = UIFactory.Text(hud.theme, hud.transform, "AimScore", "", 40f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Display);
            MobaTrainer.Localization.Localizer.Exclude(scoreText);
            UIFactory.Place(scoreText.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -36f), new Vector2(500f, 56f));
        }
    }
}
