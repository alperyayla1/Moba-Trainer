using System;
using System.Collections;
using System.IO;
using System.Reflection;
using MobaTrainer.Flow;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// Developer tool: plays the real scene without a window and saves screenshots of the map and of every
    /// ability in flight, so visual changes can be compared before / after.
    /// Unity.exe -batchmode -projectPath . -executeMethod MobaTrainer.EditorTools.GraphicsCapture.Run -shotDir C:\out
    /// (no -quit: it exits by itself).
    /// </summary>
    [InitializeOnLoad]
    public static class GraphicsCapture
    {
        private const string Key = "MobaTrainer.Capture";
        private static IEnumerator routine;
        private static int lastFrame = -1;
        private static double startedAt;
        private static Camera shotCam;
        private static string dir;

        static GraphicsCapture()
        {
            if (SessionState.GetString(Key, "").Length > 0) EditorApplication.update += Tick;
        }

        public static void Run()
        {
            string[] a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, "-shotDir");
            string target = i >= 0 && i + 1 < a.Length ? a[i + 1] : Path.GetFullPath("Temp/Shots");
            Directory.CreateDirectory(target);
            if (MobaTrainerAutoBuild.Outdated) MobaTrainerSetup.BuildAll();
            EditorSceneManager.OpenScene(MobaTrainerSetup.ScenePath);
            SessionState.SetString(Key, target);
            EditorApplication.update += Tick;
            EditorApplication.EnterPlaymode();
        }

        private static void Tick()
        {
            if (!EditorApplication.isPlaying) return;
            if (startedAt <= 0) startedAt = EditorApplication.timeSinceStartup;
            if (EditorApplication.timeSinceStartup - startedAt > 240) { Debug.LogError("[Capture] timeout"); Finish(2); return; }
            if (Time.frameCount == lastFrame) return;
            lastFrame = Time.frameCount;
            try
            {
                if (routine == null) { dir = SessionState.GetString(Key, ""); routine = Script(); }
                if (!routine.MoveNext()) Finish(0);
            }
            catch (Exception e) { Debug.LogException(e); Finish(1); }
        }

        private static void Finish(int code)
        {
            SessionState.EraseString(Key);
            EditorApplication.update -= Tick;
            Debug.Log("[Capture] done " + code);
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ script

        private static int waitUntil;
        private static bool Waiting => Time.frameCount < waitUntil;
        private static void Wait(int frames) => waitUntil = Time.frameCount + frames;

        private static IEnumerator Script()
        {
            Time.captureFramerate = 60;
            QualitySettings.vSyncCount = 0;
            Wait(20); while (Waiting) yield return null;
            GameFlowController flow = GameFlowController.Instance;
            Shot("00_menu", null);

            flow.StartSandbox();
            Wait(30); while (Waiting) { Keep(flow); yield return null; }
            PlayerController player = flow.player;
            var roster = player.GetComponent<HeroRoster>();
            roster.Locked = true;
            roster.Apply(0);
            foreach (TargetDummy d in UnityEngine.Object.FindObjectsByType<TargetDummy>(FindObjectsSortMode.None)) d.ResetUnit(2400f);

            Shot("01_overview", (new Vector3(0f, 46f, -31f), new Vector3(56f, 0f, 0f)));
            Shot("02_spawn", Game(player.transform.position));
            Shot("03_northwest", Game(new Vector3(-9f, 0f, 8f)));
            Shot("04_southeast", Game(new Vector3(9f, 0f, -8f)));
            Shot("05_edge", Game(new Vector3(15f, 0f, 6f)));
            Shot("06_close", (new Vector3(-4f, 9f, -10f), new Vector3(48f, 0f, 0f)));
            Perf("normal map", Game(Vector3.zero));

            // Wayfarer kit, fired sideways across the open middle.
            var from = new Vector3(-5f, 0f, -6.5f);
            var to = new Vector3(6f, 0f, -6.5f);
            var view = Game(new Vector3(0f, 0f, -5f));
            foreach (var step in new[] { (0, "10_q", 24), (1, "11_w", 26) })
            {
                player.ResetPlayer(from);
                Cast(player, step.Item1, to);
                Wait(step.Item3); while (Waiting) { Keep(flow); yield return null; }
                Shot(step.Item2, view);
                Shot(step.Item2 + "_zoom", (new Vector3(-1f, 8f, -12.5f), new Vector3(52f, 0f, 0f)));
                Wait(50); while (Waiting) { Keep(flow); yield return null; }
            }
            // Mark on a dummy, then the Q that detonates it.
            TargetDummy victim = UnityEngine.Object.FindFirstObjectByType<TargetDummy>();
            player.ResetPlayer(victim.Position + new Vector3(0f, 0f, -5f));
            Cast(player, 1, victim.Position);
            Wait(38); while (Waiting) { Keep(flow); yield return null; }
            Shot("12_w_mark", Game(victim.Position + Vector3.back * 2f));
            Cast(player, 0, victim.Position);
            for (int k = 0; k < 60 && victim.IsMarked; k++) { Keep(flow); yield return null; }
            Wait(3); while (Waiting) { Keep(flow); yield return null; }
            Shot("13_q_detonate", Game(victim.Position + Vector3.back * 2f));
            Wait(40); while (Waiting) { Keep(flow); yield return null; }

            player.ResetPlayer(from);
            Cast(player, 2, from + Vector3.right * 5f);
            Wait(19); while (Waiting) { Keep(flow); yield return null; }
            Shot("14_e", view);
            Wait(50); while (Waiting) { Keep(flow); yield return null; }
            player.ResetPlayer(from);
            Cast(player, 3, from + Vector3.right * 4f);
            Wait(5); while (Waiting) { Keep(flow); yield return null; }
            Shot("15_flash", view);
            Wait(40); while (Waiting) { Keep(flow); yield return null; }

            // Arcanist.
            roster.Apply(1);
            player.ResetPlayer(from);
            AbilityDefinition beam = roster.heroes[1].q;
            PlayerSkillSystem.Instance.CastBeam(player.Unit, beam, from, Vector3.right, 12f, MobaTrainer.Core.Palette.SpellArcane);
            Wait(20); while (Waiting) { Keep(flow); yield return null; }
            Shot("20_mage_q_charge", view);
            Wait(15); while (Waiting) { Keep(flow); yield return null; }
            Shot("21_mage_q_fire", view);
            Wait(40); while (Waiting) { Keep(flow); yield return null; }
            Cast(player, 1, new Vector3(2f, 0f, -5.5f));
            Wait(26); while (Waiting) { Keep(flow); yield return null; }
            Shot("22_mage_w", view);
            Wait(9); while (Waiting) { Keep(flow); yield return null; }
            Shot("23_mage_w_land", view);
            Wait(40); while (Waiting) { Keep(flow); yield return null; }
            Cast(player, 2, to);
            Wait(34); while (Waiting) { Keep(flow); yield return null; }
            Shot("24_mage_e", view);
            Wait(50); while (Waiting) { Keep(flow); yield return null; }

            // Every hero of the roster, standing and in the middle of Q.
            for (int h = 0; h < roster.heroes.Length; h++)
            {
                roster.Apply(h);
                player.ResetPlayer(from);
                Wait(25); while (Waiting) { Keep(flow); yield return null; }
                Shot("50_hero" + h, (new Vector3(-5f, 6.5f, -13f), new Vector3(42f, 0f, 0f)));
            }
            // Every dance at a few moments, then the Armorer's swap frame by frame (standing, then on the move).
            var close = (new Vector3(-5f, 4.6f, -11.5f), new Vector3(32f, 0f, 0f));
            for (int h = 0; h < roster.heroes.Length; h++)
            {
                roster.Apply(h);
                player.ResetPlayer(from);
                Wait(10); while (Waiting) { Keep(flow); yield return null; }
                player.Dance();
                for (int i = 0; i < 6; i++)
                {
                    Wait(i == 0 ? 40 : 75); while (Waiting) { Keep(flow); yield return null; }
                    Shot("7" + h + "_dance" + i, close);
                }
            }
            roster.Apply(2);
            for (int run = 0; run < 2; run++)
            {
                player.ResetPlayer(from);
                if (run == 1) player.Motor.MoveTo(from + new Vector3(8f, 0f, 0f));
                Wait(20); while (Waiting) { Keep(flow); yield return null; }
                Cast(player, 1, from + Vector3.forward * 5f);
                for (int i = 0; i < 10; i++)
                {
                    Wait(6); while (Waiting) { Keep(flow); yield return null; }
                    Vector3 p = player.transform.position;
                    Shot("8" + run + "_swap" + i, (p + new Vector3(0f, 4.6f, -6.5f), new Vector3(32f, 0f, 0f)));
                }
            }
            // The Armorer's five weapons: a basic attack and the weapon's Q on a dummy.
            roster.Apply(2);
            var kit = player.GetComponent<ArsenalKit>();
            for (int w = 0; w < ArsenalData.Count; w++)
            {
                player.ResetPlayer(from);
                victim.transform.position = from + new Vector3(4.6f, 0f, 0.4f);
                kit.EquipForPractice((ArsenalWeapon)w);
                Wait(10); while (Waiting) { Keep(flow); yield return null; }
                player.Attack.OrderAttack(victim);
                Wait(16); while (Waiting) { Keep(flow); victim.transform.position = from + new Vector3(4.6f, 0f, 0.4f); yield return null; }
                Shot("6" + w + "_arm_attack", view);
                player.Attack.OrderHold();
                Wait(25); while (Waiting) { Keep(flow); yield return null; }
                Cast(player, 0, victim.Position);
                Wait(31); while (Waiting) { Keep(flow); victim.transform.position = from + new Vector3(4.6f, 0f, 0.4f); yield return null; }
                Shot("6" + w + "_arm_q", view);
                Wait(60); while (Waiting) { Keep(flow); yield return null; }
            }

            // Enemy skills.
            EnemySkillSystem es = EnemySkillSystem.Instance;
            victim.transform.position = new Vector3(6f, 0f, -4f);
            player.ResetPlayer(new Vector3(-6f, 0f, -11f));
            es.FireLine(victim, Vector3.left, 11f, 1.2f, 11f, 0.5f, 1f, true, 0);
            es.FireLine(victim, new Vector3(-1f, 0f, -0.45f), 11f, 1f, 11f, 0.5f, 1f, false, 1);
            es.FireCircle(victim, new Vector3(-2f, 0f, -7.5f), 1.8f, 1f, 1f, 0);
            es.FireCircle(victim, new Vector3(2.5f, 0f, -8.5f), 1.6f, 1.1f, 1f, 1);
            Wait(24); while (Waiting) { Keep(flow); yield return null; }
            Shot("30_enemy_telegraph", view);
            Wait(26); while (Waiting) { Keep(flow); yield return null; }
            Shot("31_enemy_bolts", view);
            Wait(21); while (Waiting) { Keep(flow); yield return null; }
            Shot("32_enemy_impacts", view);
            Wait(60); while (Waiting) { Keep(flow); yield return null; }
            es.FireBeam(victim, new Vector3(-1f, 0f, -0.2f), 14f, 1.4f, 0.6f, 1f);
            Wait(25); while (Waiting) { Keep(flow); yield return null; }
            Shot("33_enemy_beam_charge", view);
            Wait(15); while (Waiting) { Keep(flow); yield return null; }
            Shot("34_enemy_beam", view);

            // Extreme Survivor's map.
            var survivor = flow.extremeSurvivor as MobaTrainer.ExtremeSurvivor.ExtremeSurvivorScenario;
            if (survivor != null && survivor.map != null)
            {
                survivor.map.Apply(true);
                Wait(20); while (Waiting) { Keep(flow); yield return null; }
                Shot("40_survivor", Game(new Vector3(0f, 0f, 0f)));
                Shot("41_survivor_overview", (new Vector3(0f, 46f, -31f), new Vector3(56f, 0f, 0f)));
                Perf("survivor map", Game(Vector3.zero));
                survivor.map.Apply(false);
            }
        }

        /// <summary>A headless editor has no focus, so the game pauses itself: keep it running.</summary>
        private static void Keep(GameFlowController flow)
        {
            if (flow.CurrentState == GameFlowController.State.Paused) flow.Resume();
        }

        private static void Cast(PlayerController player, int slot, Vector3 point)
        {
            player.Abilities.slots[slot].cooldown = 0f;
            typeof(PlayerAbilities).GetMethod("Cast", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(player.Abilities, new object[] { slot, point });
        }

        /// <summary>The in-game camera (pitch 56, distance 22) focused on a spot.</summary>
        private static (Vector3, Vector3) Game(Vector3 focus)
        {
            Quaternion rot = Quaternion.Euler(56f, 0f, 0f);
            focus.y = 0f;
            return (focus + new Vector3(0f, 0f, 0.5f) - rot * Vector3.forward * 22f, new Vector3(56f, 0f, 0f));
        }

        // ------------------------------------------------------------------ rendering

        private static RenderTexture Render((Vector3, Vector3)? pose, int w, int h, int times)
        {
            Camera cam = Camera.main;
            Vector3 p = cam.transform.position; Quaternion r = cam.transform.rotation; float fov = cam.fieldOfView;
            if (pose.HasValue)
            {
                cam.transform.SetPositionAndRotation(pose.Value.Item1, Quaternion.Euler(pose.Value.Item2));
                cam.fieldOfView = 40f;
            }
            var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt;
            for (int i = 0; i < times; i++) cam.Render();
            cam.targetTexture = null;
            cam.transform.SetPositionAndRotation(p, r);
            cam.fieldOfView = fov;
            return rt;
        }

        private static void Shot(string name, (Vector3, Vector3)? pose)
        {
            RenderTexture rt = Render(pose, 1600, 900, 1);
            RenderTexture.active = rt;
            var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            RenderTexture.active = null;
            RenderTexture.ReleaseTemporary(rt);
            File.WriteAllBytes(Path.Combine(dir, name + ".jpg"), tex.EncodeToJPG(92));
            UnityEngine.Object.DestroyImmediate(tex);
        }

        /// <summary>Average CPU+GPU cost of one 1080p frame (the read-back forces the GPU to finish).</summary>
        private static void Perf(string label, (Vector3, Vector3) pose)
        {
            float Measure(int n)
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                RenderTexture rt = Render(pose, 1920, 1080, n);
                AsyncGPUReadback.Request(rt).WaitForCompletion();
                RenderTexture.ReleaseTemporary(rt);
                return (float)sw.Elapsed.TotalMilliseconds;
            }
            Measure(20);
            float ms = (Measure(220) - Measure(20)) / 200f;
            Debug.Log($"[Capture] PERF {label}: {ms:F2} ms per 1080p frame");
        }
    }
}
