using System.Collections.Generic;
using MobaTrainer.Audio;
using MobaTrainer.Core;
using MobaTrainer.Flow;
using MobaTrainer.Gameplay;
using MobaTrainer.Input;
using MobaTrainer.Persistence;
using MobaTrainer.UI;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace MobaTrainer.EditorTools
{
    public static partial class MobaTrainerSetup
    {
        // ------------------------------------------------------------------ prefabs

        private static GameObject NewPrimitive(PrimitiveType type, string name, Transform parent, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            return go;
        }

        private static ProceduralFlatMesh NewFlat(string name, Transform parent, Material mat, ProceduralFlatMesh.Shape shape,
            float radius, Color color, float thickness = 0.06f, float centerAlpha = 1f, float edgeAlpha = 0f, float y = 0.015f)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(0f, y, 0f);
            go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            var flat = go.AddComponent<ProceduralFlatMesh>();
            flat.shape = shape;
            flat.radius = radius;
            flat.thickness = thickness;
            flat.centerAlpha = centerAlpha;
            flat.edgeAlpha = edgeAlpha;
            flat.color = color;
            return flat;
        }

        private static HealthBar NewHealthBar(Transform parent, Material mat, Color fill, float height)
        {
            var root = new GameObject("HealthBar");
            root.transform.SetParent(parent, false);
            root.transform.localPosition = new Vector3(0f, height, 0f);
            var bar = root.AddComponent<HealthBar>();
            bar.background = NewQuad("Background", root.transform, mat);
            bar.fill = NewQuad("Fill", root.transform, mat);
            bar.shield = NewQuad("Shield", root.transform, mat);
            bar.fillColor = fill;
            return bar;
        }

        private static MeshRenderer NewQuad(string name, Transform parent, Material mat)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            var mr = go.GetComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            return mr;
        }

        private static T SavePrefab<T>(GameObject temp, string file) where T : Component
        {
            string path = PrefabDir + "/" + file + ".prefab";
            GameObject asset = PrefabUtility.SaveAsPrefabAsset(temp, path);
            Object.DestroyImmediate(temp);
            return asset.GetComponent<T>();
        }

        private static Prefabs BuildPrefabs(Materials m)
        {
            var p = new Prefabs();

            // Ground marker
            var marker = new GameObject("GroundMarker", typeof(MeshFilter), typeof(MeshRenderer));
            marker.GetComponent<MeshRenderer>().sharedMaterial = m.transparent;
            marker.AddComponent<GroundMarker>();
            p.marker = SavePrefab<GroundMarker>(marker, "GroundMarker");

            // Projectile (player and enemy): empty root moved by the skill systems, drawn by SpellVisual.
            Mesh flatQuad = SaveMesh("SpellQuad", AssetCopy(MeshFactory.Quad()));
            var proj = new GameObject("PlayerProjectile");
            var spell = proj.AddComponent<SpellVisual>();
            MeshRenderer Layer(string layerName)
            {
                var layer = new GameObject(layerName, typeof(MeshFilter), typeof(MeshRenderer));
                layer.transform.SetParent(proj.transform, false);
                layer.GetComponent<MeshFilter>().sharedMesh = flatQuad;
                var mr = layer.GetComponent<MeshRenderer>();
                mr.sharedMaterial = m.spell;
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveShadows = false;
                return mr;
            }
            spell.groundLight = Layer("GroundLight");
            spell.tail = Layer("Tail");
            spell.body = Layer("Body");
            spell.body.sortingOrder = 2;
            spell.tail.sortingOrder = 1;
            var trailGo = new GameObject("Trail");
            trailGo.transform.SetParent(proj.transform, false);
            var trail = trailGo.AddComponent<TrailRenderer>();
            trail.sharedMaterial = LoadOrMakeTrailMaterial();
            trail.time = 0.22f;
            trail.minVertexDistance = 0.08f;
            trail.widthCurve = new AnimationCurve(new Keyframe(0f, 1f), new Keyframe(0.35f, 0.6f), new Keyframe(1f, 0f));
            trail.alignment = LineAlignment.View;
            trail.textureMode = LineTextureMode.Stretch;
            trail.shadowCastingMode = ShadowCastingMode.Off;
            trail.receiveShadows = false;
            trail.numCapVertices = 4;
            spell.trail = trail;

            p.projectile = SavePrefab<Transform>(proj, "PlayerProjectile");

            // Target dummies: red caster (default), blue caster, melee.
            p.dummy = BuildDummyPrefab(m, "TargetDummy", EnemyLook);
            p.dummyBlue = BuildDummyPrefab(m, "TargetDummyBlue", EnemyBlueLook);
            p.dummyMelee = BuildDummyPrefab(m, "TargetDummyMelee", EnemyMeleeLook);
            p.dummyFire = BuildDummyPrefab(m, "TargetDummyFire", EnemyFireLook);
            p.dummySwarm = BuildDummyPrefab(m, "TargetDummySwarm", EnemySwarmLook);
            p.dummyCards = BuildDummyPrefab(m, "TargetDummyCards", EnemyCardsLook);

            return p;
        }

        private static TargetDummy BuildDummyPrefab(Materials m, string name, CharacterLook look)
        {
            var dummy = new GameObject(name);
            var visual = new GameObject("Visual");
            visual.transform.SetParent(dummy.transform, false);
            CharacterBuild enemyChar = BuildCharacter(visual.transform, look, true);
            NewFlat("Shadow", visual.transform, m.transparent, ProceduralFlatMesh.Shape.Disc, 0.6f, new Color(0f, 0f, 0f, 0.35f));
            NewFlat("Ring", visual.transform, m.transparent, ProceduralFlatMesh.Shape.Ring, 0.7f, Palette.Hex(0xE0443C, 0.8f), 0.06f, 1f, 0f, 0.02f);
            HealthBar dummyBar = NewHealthBar(visual.transform, m.healthBar, Palette.Hex(0xE0443C), 2.95f);
            var td = dummy.AddComponent<TargetDummy>();
            td.team = Team.Enemy;
            td.radius = 0.65f; // 65-unit gameplay radius, like a typical ranged champion
            td.height = 2.3f;
            td.maxHealth = 400f;
            td.visualRoot = visual;
            td.healthBar = dummyBar;
            td.flashRenderers = enemyChar.flashRenderers;
            return SavePrefab<TargetDummy>(dummy, name);
        }

        // ------------------------------------------------------------------ scene

        private static void BuildScene(UITheme theme, Materials mats, Abilities abilities, Prefabs prefabs)
        {
            Scene scene = SceneManager.GetActiveScene();

            // Re-resolve prefab references from disk in case an asset refresh unloaded them.
            prefabs.marker = AssetDatabase.LoadAssetAtPath<GroundMarker>(PrefabDir + "/GroundMarker.prefab");
            prefabs.projectile = AssetDatabase.LoadAssetAtPath<Transform>(PrefabDir + "/PlayerProjectile.prefab");
            prefabs.dummy = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummy.prefab");
            prefabs.dummyBlue = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummyBlue.prefab");
            prefabs.dummyMelee = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummyMelee.prefab");
            prefabs.dummyFire = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummyFire.prefab");
            prefabs.dummySwarm = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummySwarm.prefab");
            prefabs.dummyCards = AssetDatabase.LoadAssetAtPath<TargetDummy>(PrefabDir + "/TargetDummyCards.prefab");

            // Lighting & environment ------------------------------------------------
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Palette.Hex(0x9DB0BF);
            RenderSettings.ambientEquatorColor = Palette.Hex(0x6E7A6E);
            RenderSettings.ambientGroundColor = Palette.Hex(0x3A3A31);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = Palette.Hex(0x1A201D);
            RenderSettings.fogDensity = 0.011f;

            var lightGo = new GameObject("Directional Light");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.color = Palette.Hex(0xFFF1DC);
            light.intensity = 1.35f;
            light.shadows = LightShadows.Soft;
            light.shadowStrength = 0.7f;
            lightGo.transform.rotation = Quaternion.Euler(52f, -32f, 0f);

            VolumeProfile profile = BuildVolumeProfile();
            var volumeGo = new GameObject("Global Volume");
            var volume = volumeGo.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;

            // Camera ----------------------------------------------------------------
            var camGo = new GameObject("Main Camera");
            camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Palette.Hex(0x131816);
            cam.fieldOfView = 40f;
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 200f;
            camGo.AddComponent<AudioListener>();
            var camData = cam.GetUniversalAdditionalCameraData();
            camData.renderPostProcessing = true;
            camData.antialiasing = AntialiasingMode.None;
            var camCtrl = camGo.AddComponent<MobaCameraController>();
            camGo.transform.SetPositionAndRotation(new Vector3(0f, 20f, -19f), Quaternion.Euler(56f, 0f, 0f));

            // Systems ---------------------------------------------------------------
            var systems = new GameObject("Systems");
            systems.AddComponent<SettingsManager>();
            systems.AddComponent<InputManager>();
            CursorService cursorService = systems.AddComponent<CursorService>();
            var uiAudio = systems.AddComponent<UIAudio>();
            uiAudio.audioSource = systems.AddComponent<AudioSource>();
            uiAudio.audioSource.playOnAwake = false;
            uiAudio.clickClip = AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Sound/UIClick.wav");
            if (uiAudio.clickClip == null) uiAudio.clickClip = LoadClip("SFX/Click.wav");

            // Background music: original procedurally generated lo-fi tracks (Sound/Music), shuffled.
            var musicGo = new GameObject("Music");
            var music = musicGo.AddComponent<MusicManager>();
            music.musicSource = musicGo.AddComponent<AudioSource>();
            music.musicSource.playOnAwake = false;
            // Sound/MusicDark (licensed dark-fantasy tracks) replaces the lo-fi set when it has clips.
            var tracks = new List<AudioClip>();
            string musicDir = Root + "/Sound/Music";
            if (AssetDatabase.IsValidFolder(Root + "/Sound/MusicDark") && AssetDatabase.FindAssets("t:AudioClip", new[] { Root + "/Sound/MusicDark" }).Length > 0)
                musicDir = Root + "/Sound/MusicDark";
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { musicDir }))
            {
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(guid));
                if (clip != null) tracks.Add(clip);
            }
            music.backgroundMusicClips = tracks.ToArray();

            var eventSystem = new GameObject("EventSystem");
            eventSystem.AddComponent<EventSystem>();
            // Left without an actions asset on purpose: the module falls back to its built-in
            // default UI actions at runtime (AssignDefaultActions() throws when called from edit code).
            eventSystem.AddComponent<InputSystemUIInputModule>();

            // Arena -----------------------------------------------------------------
            var arenaGo = new GameObject("Arena");
            var arena = arenaGo.AddComponent<Arena>();
            arena.radius = ArenaRadius;

            var floorGo = new GameObject("Floor", typeof(MeshFilter), typeof(MeshRenderer));
            floorGo.transform.SetParent(arenaGo.transform, false);
            floorGo.GetComponent<MeshFilter>().sharedMesh = SaveFloorMesh();
            var floorRenderer = floorGo.GetComponent<MeshRenderer>();
            floorRenderer.sharedMaterial = mats.floor;
            floorRenderer.shadowCastingMode = ShadowCastingMode.Off;

            var fxGo = new GameObject("FxSystem");
            fxGo.transform.SetParent(arenaGo.transform, false);
            var fx = fxGo.AddComponent<FxSystem>();
            fx.markerPrefab = prefabs.marker;
            fx.transparentMaterial = mats.transparent;
            fx.spellMaterial = mats.spell;
            fx.sparks = BuildSparks(fxGo.transform, mats.particle);

            var skillGo = new GameObject("PlayerSkillSystem");
            skillGo.transform.SetParent(arenaGo.transform, false);
            var skills = skillGo.AddComponent<PlayerSkillSystem>();
            skills.projectilePrefab = prefabs.projectile;
            skills.markerPrefab = prefabs.marker;
            skills.transparentMaterial = mats.transparent;
            skills.telegraphMaterial = mats.telegraph;
            skills.spellMaterial = mats.spell;

            var indicatorGo = new GameObject("CastIndicator");
            indicatorGo.transform.SetParent(arenaGo.transform, false);
            var indicator = indicatorGo.AddComponent<CastIndicator>();
            indicator.shapeMaterial = mats.telegraph;
            indicator.rangeRing = InstantiateMarker(prefabs.marker, indicatorGo.transform, "RangeRing");
            indicator.shape = InstantiateMarker(prefabs.marker, indicatorGo.transform, "Shape");
            indicator.destination = InstantiateMarker(prefabs.marker, indicatorGo.transform, "Destination");
            indicator.attackRangeRing = InstantiateMarker(prefabs.marker, indicatorGo.transform, "AttackRange");

            PlayerController player = BuildPlayer(arenaGo.transform, mats, abilities, indicator, cam);

            BuildEnvironment(arenaGo.transform, mats.particle);
            BuildAtmosphere(arenaGo.transform, mats.particle);
            MapVariant survivalMap = BuildSurvivalMap(arenaGo.transform, mats.particle, light);
            // Starfall Circuit is switched off for now (EnableStarfallCircuit); its code stays in Scripts/RiftSurvivor.
            MapVariant starfallMap = EnableStarfallCircuit ? BuildStarfallMap(arenaGo.transform, light) : null;

            var enemySkillGo = new GameObject("EnemySkillSystem");
            enemySkillGo.transform.SetParent(arenaGo.transform, false);
            var enemySkills = enemySkillGo.AddComponent<EnemySkillSystem>();
            enemySkills.projectilePrefab = prefabs.projectile;
            enemySkills.markerPrefab = prefabs.marker;
            enemySkills.transparentMaterial = mats.transparent;
            enemySkills.telegraphMaterial = mats.telegraph;

            var sandboxGo = new GameObject("Sandbox");
            sandboxGo.transform.SetParent(arenaGo.transform, false);
            var sandbox = sandboxGo.AddComponent<SandboxController>();
            sandbox.dummyPrefab = prefabs.dummy;
            sandbox.player = player;

            var drillsGo = new GameObject("Drills");
            drillsGo.transform.SetParent(arenaGo.transform, false);
            T Drill<T>(string name) where T : Scenario
            {
                var go = new GameObject(name);
                go.transform.SetParent(drillsGo.transform, false);
                var sc = go.AddComponent<T>();
                sc.dummyPrefab = prefabs.dummy;
                sc.bluePrefab = prefabs.dummyBlue;
                sc.meleePrefab = prefabs.dummyMelee;
                sc.firePrefab = prefabs.dummyFire;
                sc.cardsPrefab = prefabs.dummyCards;
                sc.player = player;
                return sc;
            }
            var skillshotDrill = Drill<SkillshotScenario>("SkillshotDrill");
            var dodgeDrill = Drill<DodgeScenario>("DodgeDrill");
            var duelDrill = Drill<DuelScenario>("DuelDrill");
            var minimapDrill = Drill<MinimapScenario>("MinimapDrill");
            var extremeDrill = Drill<MobaTrainer.ExtremeSurvivor.ExtremeSurvivorScenario>("ExtremeSurvivorDrill");
            var riftDrill = EnableStarfallCircuit ? Drill<MobaTrainer.RiftSurvivor.RiftSurvivorScenario>("StarfallCircuitDrill") : null;

            Material aimTarget = MakeMaterial("AimTarget", FindShader("Universal Render Pipeline/Lit"));
            aimTarget.SetFloat("_Smoothness", 0.35f);
            EditorUtility.SetDirty(aimTarget);
            Material aimGrid = MakeMaterial("AimGrid", FindShader("Universal Render Pipeline/Unlit"));
            aimGrid.SetColor("_BaseColor", new Color(0.24f, 0.22f, 0.26f));
            EditorUtility.SetDirty(aimGrid);
            var aimDrills = new AimScenario[5];
            for (int i = 0; i < aimDrills.Length; i++)
            {
                aimDrills[i] = Drill<AimScenario>("Aim" + (AimKind)i);
                aimDrills[i].kind = (AimKind)i;
                aimDrills[i].targetMaterial = aimTarget;
                aimDrills[i].lineMaterial = aimGrid;
            }

            camCtrl.target = player.transform;

            // UI ----------------------------------------------------------------------
            Canvas canvas = NewCanvas("UI", 0, true);
            MainMenuController menu = BuildMainMenu(theme, canvas.transform);
            DrillsPanel drills = BuildDrills(theme, canvas.transform);
            HUDController hud = BuildHud(theme, canvas.transform);
            PausePanel pause = BuildPause(theme, canvas.transform);
            SettingsPanel settings = BuildSettings(theme, canvas.transform);
            ResultsPanel results = BuildResults(theme, canvas.transform);
            StatsPanel stats = BuildStats(theme, canvas.transform);

            Canvas cursorCanvas = NewCanvas("CursorCanvas", 32000, false);
            var cursorImg = UIFactory.Rect("Cursor", cursorCanvas.transform).gameObject.AddComponent<RawImage>();
            cursorImg.raycastTarget = false;
            cursorService.cursorRect = cursorImg.rectTransform;
            cursorService.cursorImage = cursorImg;
            BuildCursors(cursorService);
            cursorImg.texture = cursorService.normalTextures[1];
            cursorImg.rectTransform.sizeDelta = new Vector2(30f, 30f);

            // Flow --------------------------------------------------------------------
            var flowGo = new GameObject("GameFlow");
            var flow = flowGo.AddComponent<GameFlowController>();
            flow.mainMenu = menu;
            flow.drillsPanel = drills;
            flow.hud = hud;
            flow.pausePanel = pause;
            flow.settingsPanel = settings;
            flow.arenaRoot = arenaGo;
            flow.sandbox = sandbox;
            flow.player = player;
            flow.cameraController = camCtrl;
            flow.resultsPanel = results;
            flow.statsPanel = stats;
            flow.skillshot = skillshotDrill;
            flow.dodge = dodgeDrill;
            flow.duel = duelDrill;
            flow.minimap = minimapDrill;
            flow.extremeSurvivor = extremeDrill;
            flow.riftSurvivor = riftDrill;
            if (riftDrill != null)
            {
                riftDrill.swarmPrefab = prefabs.dummySwarm;
                riftDrill.map = starfallMap;
            }
            extremeDrill.swarmPrefab = prefabs.dummySwarm;
            extremeDrill.map = survivalMap;
            extremeDrill.config = MobaTrainer.ExtremeSurvivor.EditorTools.SurvivorAssets.EnsureConfig();
            minimapDrill.hud = hud;
            flow.aim = aimDrills;
            foreach (AimScenario a in aimDrills) a.hud = hud;

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
        }

        private static Material LoadOrMakeTrailMaterial()
        {
            Material m = MakeMaterial("ProjectileTrail", FindShader("MobaTrainer/AdditiveTrail"));
            m.SetFloat("_Intensity", 1.8f);
            m.SetFloat("_CoreWidth", 0.22f);
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>A mesh made at runtime, as one that can be saved.</summary>
        private static Mesh AssetCopy(Mesh mesh)
        {
            Mesh copy = Object.Instantiate(mesh);
            copy.hideFlags = HideFlags.None;
            return copy;
        }

        /// <summary>One shared emitter for every spark in the game; FxSystem calls Emit.</summary>
        private static ParticleSystem BuildSparks(Transform parent, Material mat)
        {
            var go = new GameObject("Sparks");
            go.transform.SetParent(parent, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            ParticleSystem.MainModule main = ps.main;
            main.loop = true;
            main.playOnAwake = true;
            main.maxParticles = 1200;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = 0.45f;
            ParticleSystem.EmissionModule em = ps.emission;
            em.enabled = false;
            ParticleSystem.ShapeModule sh = ps.shape;
            sh.enabled = false;
            ParticleSystem.SizeOverLifetimeModule size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, 1f, 1f, 0f));
            ParticleSystem.LimitVelocityOverLifetimeModule drag = ps.limitVelocityOverLifetime;
            drag.enabled = true;
            drag.drag = 3f;
            drag.limit = 50f;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.lengthScale = 2.2f;
            r.velocityScale = 0.05f;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.sortingOrder = 3;
            return ps;
        }

        private static AudioClip LoadClip(string relative)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Audio/" + relative);
            if (clip == null) Debug.LogWarning("[MOBA Trainer] Missing audio: " + relative);
            return clip;
        }

        private static GroundMarker InstantiateMarker(GroundMarker prefab, Transform parent, string name)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab.gameObject, parent);
            go.name = name;
            go.SetActive(false);
            return go.GetComponent<GroundMarker>();
        }

        private static Mesh SaveFloorMesh()
        {
            string path = GenDir + "/ArenaFloor.asset";
            Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing != null) AssetDatabase.DeleteAsset(path);
            Mesh mesh = MeshFactory.FloorDisc(ArenaRadius + 16f);
            mesh.hideFlags = HideFlags.None;
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        private static VolumeProfile BuildVolumeProfile()
        {
            string path = GenDir + "/ArenaVolume.asset";
            if (AssetDatabase.LoadAssetAtPath<VolumeProfile>(path) != null) AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);

            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(0.95f);
            bloom.intensity.Override(0.85f);
            bloom.scatter.Override(0.62f);
            AssetDatabase.AddObjectToAsset(bloom, profile);

            var vignette = profile.Add<Vignette>(true);
            vignette.intensity.Override(0.36f);
            vignette.smoothness.Override(0.45f);
            vignette.color.Override(Color.black);
            AssetDatabase.AddObjectToAsset(vignette, profile);

            var grade = profile.Add<ColorAdjustments>(true);
            grade.saturation.Override(12f);
            grade.contrast.Override(8f);
            AssetDatabase.AddObjectToAsset(grade, profile);

            var tonemap = profile.Add<Tonemapping>(true);
            tonemap.mode.Override(TonemappingMode.Neutral);
            AssetDatabase.AddObjectToAsset(tonemap, profile);

            EditorUtility.SetDirty(profile);
            return profile;
        }

        private static PlayerController BuildPlayer(Transform parent, Materials m, Abilities a, CastIndicator indicator, Camera cam)
        {
            var go = new GameObject("Player");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(0f, 0f, -6f);

            var visual = new GameObject("Visual");
            visual.transform.SetParent(go.transform, false);
            // Heroes modelled in Blender; the older models only step in when an FBX is missing.
            // The number is the ground speed of the Walk clip, printed by the Blender script (WALKSPEED).
            string[] wayfarerClips = { "Bolt", "Wave", "Shift" };
            CharacterBuild hero = BuildBlenderHero(visual.transform, "Wayfarer", 3.2344f, wayfarerClips) ?? BuildAnimeHero(visual.transform) ?? BuildCharacter(visual.transform, PlayerLook, false);
            CharacterBuild mage = BuildBlenderHero(visual.transform, "Arcanist", 2.6122f, new[] { "Beam", "RuneBlast", "ShockOrb" }) ?? BuildMageCharacter(visual.transform, false);
            ArmorerBuild armorer = BuildArmorer(visual.transform, parent);
            // Every other version of the two, to compare and choose from (same kits).
            CharacterBuild anime = BuildAnimeHero(visual.transform) ?? hero;
            CharacterBuild tripo = BuildTripoHero(visual.transform) ?? hero;
            CharacterBuild choke = BuildImportedHero(visual.transform, false) ?? hero;
            CharacterBuild simple = BuildCharacter(visual.transform, PlayerLook, false);
            CharacterBuild simpleMage = BuildMageCharacter(visual.transform, false);
            foreach (CharacterBuild other in new[] { mage, armorer.body, anime, tripo, choke, simple, simpleMage }) if (other != hero) other.model.gameObject.SetActive(false);

            NewFlat("Shadow", go.transform, m.transparent, ProceduralFlatMesh.Shape.Disc, 0.6f, new Color(0f, 0f, 0f, 0.35f));
            NewFlat("SelectionRing", go.transform, m.transparent, ProceduralFlatMesh.Shape.Ring, 0.7f, Palette.Hex(0x5BD14E, 0.85f), 0.06f, 1f, 0f, 0.02f);

            var shield = new GameObject("ShieldBubble");
            shield.transform.SetParent(go.transform, false);
            NewFlat("Fill", shield.transform, m.transparent, ProceduralFlatMesh.Shape.Disc, 1.05f, new Color(1f, 1f, 1f, 0.12f), 0.06f, 0.4f, 1f, 0.025f);
            NewFlat("Edge", shield.transform, m.transparent, ProceduralFlatMesh.Shape.Ring, 1.05f, new Color(1f, 1f, 1f, 0.8f), 0.08f, 1f, 0f, 0.03f);
            shield.SetActive(false);

            HealthBar bar = NewHealthBar(go.transform, m.healthBar, Palette.Hex(0x5BD14E), 2.95f);

            var unit = go.AddComponent<Unit>();
            unit.team = Team.Player;
            unit.radius = 0.65f;
            unit.height = 2.3f;
            unit.maxHealth = 600f;
            unit.healthBar = bar;
            unit.flashRenderers = hero.flashRenderers;

            var motor = go.AddComponent<PlayerMotor>();
            motor.facingRoot = visual.transform;
            go.AddComponent<PlayerAttack>();
            var abilities = go.AddComponent<PlayerAbilities>();
            abilities.indicator = indicator;
            abilities.shieldBubble = shield;
            abilities.slots = new[]
            {
                new PlayerAbilities.Slot { action = GameAction.AbilityQ, ability = a.q },
                new PlayerAbilities.Slot { action = GameAction.AbilityW, ability = a.w },
                new PlayerAbilities.Slot { action = GameAction.AbilityE, ability = a.e },
                new PlayerAbilities.Slot { action = GameAction.Blink, ability = a.blink },
            };

            var kit = go.AddComponent<ArsenalKit>();
            kit.weaponSkills = a.weapons;
            kit.mainModels = armorer.main;
            kit.offModels = armorer.off;
            kit.sentryModels = armorer.sentries;

            HeroRoster.Hero Wayfarer(string title, CharacterBuild look) => new HeroRoster.Hero
            {
                displayName = title, attackSound = "atk_wayfarer", model = look.model.gameObject, flashRenderers = look.flashRenderers, q = a.q, w = a.w, e = a.e,
            };
            // Arcanist base stats from the reference mage, converted with the Wayfarer's own ratios
            // (Wayfarer = reference marksman: 600 HP, 325 MS, 550 range, 60 AD -> 600 / 3.25 / 5.5 / 40).
            // Mage: 575 HP, 340 MS, 525 range, 20% windup, 55 AD. Attack speed is the real one, 0.658 a second with a
            // ratio of 0.625 (not doubled for the drills like the marksmen's): a mage lives from his spells.
            HeroRoster.Hero Arcanist(string title, CharacterBuild look) => new HeroRoster.Hero
            {
                displayName = title, attackSound = "atk_arcanist", model = look.model.gameObject, flashRenderers = look.flashRenderers, q = a.mageQ, w = a.mageW, e = a.mageE,
                maxHealth = 575f, moveSpeed = 3.40f, attackRange = 5.25f, attacksPerSecond = 0.658f, attackSpeedRatio = 0.625f / 0.658f, windupFraction = 0.20f,
                attackDamage = 40f * 55f / 60f, survivorADScale = 55f / 60f,
            };

            var roster = go.AddComponent<HeroRoster>();
            roster.heroes = new[]
            {
                // Order matches Settings > Game > Champion (SettingsPanel.HeroLabels).
                Wayfarer("Wayfarer", hero),
                Arcanist("Arcanist", mage),
                // Armorer: 600 HP, 325 MS, 550 range, 0.665 AS, 15.333% windup, 55 AD + 12 from three levels of stat points, same conversion. Q starts as the
                // first weapon's skill; ArsenalKit keeps it on the held weapon.
                new HeroRoster.Hero
                {
                    displayName = "Armorer", model = armorer.body.model.gameObject, flashRenderers = armorer.body.flashRenderers,
                    q = a.weapons[0], w = a.swap, arsenal = true,        // no E, no R
                    healthBarHeight = 2.95f + HeroHeight * (ArmorerSize - 1f),
                    maxHealth = 600f, moveSpeed = 3.25f, attackRange = 5.5f, attacksPerSecond = ArsenalData.ReferenceAttackSpeed * 2f, windupFraction = 0.15333f,
                    attackDamage = 40f * 67f / 60f, survivorADScale = 67f / 60f,
                },
                Wayfarer("Wayfarer (anime)", anime),
                Wayfarer("Wayfarer (Tripo)", tripo),
                Wayfarer("Wayfarer (Choke)", choke),
                Wayfarer("Wayfarer (simple)", simple),
                Arcanist("Arcanist (simple)", simpleMage),
            };

            var controller = go.AddComponent<PlayerController>();
            controller.worldCamera = cam;
            return controller;
        }

        // ------------------------------------------------------------------ UI builders

        private static Canvas NewCanvas(string name, int sortingOrder, bool raycaster)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = LayerMask.NameToLayer("UI");
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = sortingOrder;
            canvas.pixelPerfect = false;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;
            if (raycaster) go.AddComponent<GraphicRaycaster>();
            return canvas;
        }

        private static T NewPanel<T>(Transform canvas, string name, UITheme theme) where T : UIPanel
        {
            RectTransform rt = UIFactory.Stretch(UIFactory.Rect(name, canvas));
            rt.gameObject.AddComponent<CanvasGroup>();
            var panel = rt.gameObject.AddComponent<T>();
            panel.fadeDuration = theme.fadeDuration;
            return panel;
        }

        private static readonly Vector2 Center = new Vector2(0.5f, 0.5f);

        private static Image Decor(Transform parent, string name, Sprite sprite, Color color, Vector2 anchor, Vector2 pos, float size)
        {
            Image g = UIFactory.Image(parent, name, color, sprite);
            UIFactory.Place(g.rectTransform, anchor, Center, pos, new Vector2(size, size));
            return g;
        }

        /// <summary>Shared animated backdrop: black, breathing red glow, slowly counter-rotating rings.</summary>
        private static void Backdrop(UITheme theme, Transform t, bool rings)
        {
            UIFactory.Stretch(UIFactory.Image(t, "Background", Palette.Bg, theme.white, true).rectTransform);

            // Minimal: flat black, no glows or rings.
        }

        /// <summary>Game name shown on the title screen.</summary>
        public const string GameTitle = "Skiiiiiiiil";

        private static MainMenuController BuildMainMenu(UITheme theme, Transform canvas)
        {
            var menu = NewPanel<MainMenuController>(canvas, "MainMenu", theme);
            menu.theme = theme;
            Transform t = menu.transform;

            // Title screen: the game name in a condensed blackletter on the left and the menu items
            // under it (left-aligned). No glows, no effects.
            const float left = 140f;
            // The live arena shows through (you can walk and cast behind the menu); a soft gradient
            // keeps the left side readable. Nothing here blocks clicks on the arena.
            Image grad = UIFactory.Image(t, "Gradient", Color.white, theme.gradientLeft);
            grad.rectTransform.anchorMin = new Vector2(0f, 0f);
            grad.rectTransform.anchorMax = new Vector2(0f, 1f);
            grad.rectTransform.pivot = new Vector2(0f, 0.5f);
            grad.rectTransform.sizeDelta = new Vector2(1150f, 0f);
            grad.rectTransform.anchoredPosition = Vector2.zero;

            TextMeshProUGUI t1 = UIFactory.Text(theme, t, "Title", GameTitle, 150f, Palette.Text, TextAlignmentOptions.TopLeft, TextWeight.Title);
            t1.enableAutoSizing = true;
            t1.fontSizeMax = 150f;
            t1.fontSizeMin = 60f;
            MobaTrainer.Localization.Localizer.Exclude(t1);
            UIFactory.Place(t1.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left, -200f), new Vector2(1500f, 190f));

            RectTransform list = UIFactory.Rect("Items", t);
            UIFactory.Place(list, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left - 4f, -460f), new Vector2(560f, 360f));
            VerticalLayoutGroup vl = UIFactory.VerticalGroup(list, 4f);
            vl.childForceExpandWidth = false;
            menu.itemList = list;
            return menu;
        }

        private static DrillsPanel BuildDrills(UITheme theme, Transform canvas)
        {
            var drills = NewPanel<DrillsPanel>(canvas, "Drills", theme);
            drills.theme = theme;
            Transform t = drills.transform;

            UIFactory.Stretch(UIFactory.Image(t, "Shade", Palette.Bg.WithAlpha(0.45f), theme.white, false).rectTransform);


            Button back = UIFactory.IconButton(theme, t, "Back", UIIcon.Close, 48f, 18f, Palette.TextMuted, Palette.Text);
            UIFactory.Place((RectTransform)back.transform, UIFactory.TopRight, UIFactory.TopRight, new Vector2(-72f, -92f), new Vector2(48f, 48f));
            drills.backButton = back;

            const float gap = 20f;
            Vector2 card = drills.cardSize;
            RectTransform grid = UIFactory.Rect("Grid", t);
            UIFactory.Place(grid, Center, Center, new Vector2(0f, -50f), new Vector2(card.x * 3f + gap * 2f, card.y * 3f + gap * 2f));
            var gl = grid.gameObject.AddComponent<GridLayoutGroup>();
            gl.cellSize = card;
            gl.spacing = new Vector2(gap, gap);
            gl.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            gl.constraintCount = 3;
            gl.childAlignment = TextAnchor.MiddleCenter;
            drills.grid = grid;
            return drills;
        }

        private static void BuildAtmosphere(Transform parent, Material mat)
        {
            // Soft sunlit motes drifting over the plaza (fire sparks live on the braziers).
            MakeParticles(parent, "Motes", mat, 10f, 150, new Vector2(10f, 16f), new Vector2(0.06f, 0.16f),
                new Color(1f, 0.95f, 0.8f, 0.35f), new Color(1f, 1f, 0.9f, 0.15f), new Vector2(0.02f, 0.12f), 0.25f);
        }

        private static void MakeParticles(Transform parent, string name, Material mat, float rate, int max, Vector2 life, Vector2 size,
            Color colorA, Color colorB, Vector2 rise, float noiseStrength)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(0f, 0.4f, 0f);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            ParticleSystem.MainModule main = ps.main;
            main.duration = 10f;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(life.x, life.y);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0f, 0.1f);
            main.startSize = new ParticleSystem.MinMaxCurve(size.x, size.y);
            main.startColor = new ParticleSystem.MinMaxGradient(colorA, colorB);
            main.maxParticles = max;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.useUnscaledTime = true;
            main.playOnAwake = true;

            ParticleSystem.EmissionModule em = ps.emission;
            em.rateOverTime = rate;

            ParticleSystem.ShapeModule sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Box;
            sh.scale = new Vector3(60f, 1f, 60f);

            ParticleSystem.VelocityOverLifetimeModule vel = ps.velocityOverLifetime;
            vel.enabled = true;
            vel.space = ParticleSystemSimulationSpace.World;
            vel.x = new ParticleSystem.MinMaxCurve(-0.15f, 0.15f);
            vel.y = new ParticleSystem.MinMaxCurve(rise.x, rise.y);
            vel.z = new ParticleSystem.MinMaxCurve(-0.15f, 0.15f);

            ParticleSystem.NoiseModule noise = ps.noise;
            noise.enabled = true;
            noise.strength = noiseStrength;
            noise.frequency = 0.25f;
            noise.scrollSpeed = 0.15f;

            ParticleSystem.ColorOverLifetimeModule col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.15f), new GradientAlphaKey(0.8f, 0.7f), new GradientAlphaKey(0f, 1f) });
            col.color = new ParticleSystem.MinMaxGradient(g);

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Billboard;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
        }

        private static HUDController BuildHud(UITheme theme, Transform canvas)
        {
            var hud = NewPanel<HUDController>(canvas, "HUD", theme);
            hud.theme = theme;
            hud.GetComponent<CanvasGroup>().blocksRaycasts = false;
            Transform t = hud.transform;

            hud.titleText = UIFactory.Text(theme, t, "Title", "FREE PRACTICE", theme.sizeSmall, Palette.TextMuted, TextAlignmentOptions.Center, TextWeight.Heading);
            hud.titleText.characterSpacing = 12f;
            UIFactory.Place(hud.titleText.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -28f), new Vector2(1000f, 24f));
            hud.hintText = UIFactory.Text(theme, t, "Hint", "", theme.sizeCaption, Palette.TextFaint, TextAlignmentOptions.Center);
            UIFactory.Place(hud.hintText.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -52f), new Vector2(1400f, 22f));

            Image plate = UIFactory.Rounded(theme, t, "AbilityBar", Palette.BgElevated.WithAlpha(0.9f), theme.radiusPanel);
            RectTransform bar = plate.rectTransform;
            UIFactory.Place(bar, UIFactory.BottomCenter, UIFactory.BottomCenter, new Vector2(0f, 28f), new Vector2(460f, 80f));
            Image barOutline = UIFactory.Outline(theme, bar, Palette.Border, theme.radiusPanel);
            barOutline.gameObject.AddComponent<LayoutElement>().ignoreLayout = true;
            HorizontalLayoutGroup hl = UIFactory.HorizontalGroup(bar, 8f, TextAnchor.MiddleCenter);
            hl.padding = new RectOffset(10, 10, 10, 10);
            var fitter = bar.gameObject.AddComponent<ContentSizeFitter>();
            fitter.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            hud.abilityBar = bar;

            // Counters: hits / misses / time, small pills right above the ability bar.
            RectTransform counters = UIFactory.Rect("Counters", t);
            UIFactory.Place(counters, UIFactory.BottomCenter, UIFactory.BottomCenter, new Vector2(0f, 118f), new Vector2(400f, 30f));
            UIFactory.HorizontalGroup(counters, 8f, TextAnchor.MiddleCenter);
            hud.counterRow = counters;
            hud.hitsText = CounterPill(theme, counters, "Hits", UIIcon.Skillshot, Palette.Text);
            hud.missesText = CounterPill(theme, counters, "Misses", UIIcon.Close, Palette.Accent);
            hud.timeText = CounterPill(theme, counters, "Time", null, Palette.TextMuted);
            hud.timeText.text = "00:00";

            hud.statsText = UIFactory.Text(theme, t, "Stats", "", theme.sizeCaption, Palette.TextMuted, TextAlignmentOptions.TopLeft, TextWeight.Medium);
            hud.statsText.lineSpacing = 14f;
            UIFactory.Place(hud.statsText.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(32f, -28f), new Vector2(700f, 120f));

            hud.cameraIcon = UIFactory.Icon(theme, t, "CameraIcon", UIIcon.Lock, 18f, Palette.TextFaint);
            UIFactory.Place(hud.cameraIcon.rectTransform, UIFactory.BottomRight, UIFactory.BottomRight, new Vector2(-60f, 34f), new Vector2(18f, 18f));
            hud.cameraText = UIFactory.Text(theme, t, "CameraKey", "Y", theme.sizeCaption, Palette.TextFaint, TextAlignmentOptions.Left, TextWeight.Medium);
            UIFactory.Place(hud.cameraText.rectTransform, UIFactory.BottomRight, UIFactory.BottomRight, new Vector2(-24f, 32f), new Vector2(30f, 22f));

            hud.centerText = UIFactory.Text(theme, t, "Countdown", "", 120f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Display);
            UIFactory.Place(hud.centerText.rectTransform, Center, Center, new Vector2(0f, 120f), new Vector2(600f, 160f));
            hud.centerText.gameObject.SetActive(false);

            hud.fpsText = UIFactory.Text(theme, t, "Fps", "", theme.sizeCaption, Palette.TextFaint, TextAlignmentOptions.TopRight, TextWeight.Medium);
            UIFactory.Place(hud.fpsText.rectTransform, UIFactory.TopRight, UIFactory.TopRight, new Vector2(-32f, -28f), new Vector2(300f, 24f));
            return hud;
        }

        private static TextMeshProUGUI CounterPill(UITheme theme, Transform parent, string name, UIIcon? icon, Color iconColor)
        {
            Image pill = UIFactory.Rounded(theme, parent, name, Palette.BgElevated.WithAlpha(0.85f), theme.radiusSmall);
            RectTransform rt = pill.rectTransform;
            UIFactory.Layout(pill, 30f, icon.HasValue ? 64f : 70f);
            HorizontalLayoutGroup hl = UIFactory.HorizontalGroup(rt, 6f, TextAnchor.MiddleCenter);
            hl.padding = new RectOffset(10, 10, 0, 0);
            if (icon.HasValue)
            {
                Image ic = UIFactory.Icon(theme, rt, "Icon", icon.Value, 14f, iconColor);
                UIFactory.Layout(ic, 14f, 14f);
            }
            TextMeshProUGUI txt = UIFactory.Text(theme, rt, "Value", "0", theme.sizeCaption + 2f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Semibold);
            UIFactory.Layout(txt, 30f, icon.HasValue ? 26f : 50f);
            return txt;
        }

        private static ResultsPanel BuildResults(UITheme theme, Transform canvas)
        {
            var results = NewPanel<ResultsPanel>(canvas, "Results", theme);
            results.theme = theme;
            UIFactory.Stretch(UIFactory.Image(results.transform, "Overlay", Palette.Overlay, theme.white, true).rectTransform);
            // The card itself is built at runtime by ResultsPanel (ornate plate, stats, buttons).
            return results;
        }

        private static StatsPanel BuildStats(UITheme theme, Transform canvas)
        {
            var stats = NewPanel<StatsPanel>(canvas, "Stats", theme);
            stats.theme = theme;
            Transform t = stats.transform;
            UIFactory.Stretch(UIFactory.Image(t, "Shade", Palette.Bg.WithAlpha(0.78f), theme.white, true).rectTransform);

            Button back = UIFactory.IconButton(theme, t, "Back", UIIcon.Close, 48f, 18f, Palette.TextMuted, Palette.Text);
            UIFactory.Place((RectTransform)back.transform, UIFactory.TopRight, UIFactory.TopRight, new Vector2(-72f, -72f), new Vector2(48f, 48f));
            stats.backButton = back;

            // Left-aligned column: title, totals, tabs, tiles, then chart | latest side by side.
            RectTransform col = UIFactory.Rect("Column", t);
            col.anchorMin = new Vector2(0f, 0f);
            col.anchorMax = new Vector2(1f, 1f);
            col.offsetMin = new Vector2(140f, 80f);
            col.offsetMax = new Vector2(-140f, -72f);
            VerticalLayoutGroup v = UIFactory.VerticalGroup(col, 16f);
            v.childForceExpandWidth = true;

            TextMeshProUGUI title = UIFactory.Text(theme, col, "Title", "STATS", 52f, Palette.Text, TextAlignmentOptions.BottomLeft, TextWeight.Display);
            title.characterSpacing = 14f;
            UIFactory.Layout(title, 64f);

            stats.totalsText = UIFactory.Text(theme, col, "Totals", "", theme.sizeCaption, Palette.TextMuted, TextAlignmentOptions.Left, TextWeight.Semibold);
            stats.totalsText.characterSpacing = 6f;
            UIFactory.FitText(stats.totalsText, 10f);
            UIFactory.Layout(stats.totalsText, 22f);

            stats.tabRow = UIFactory.Rect("Tabs", col);
            UIFactory.Layout(stats.tabRow, 46f);
            UIFactory.HorizontalGroup(stats.tabRow, 10f, TextAnchor.MiddleLeft);

            stats.tiles = UIFactory.Rect("Tiles", col);
            UIFactory.Layout(stats.tiles, 100f);
            UIFactory.HorizontalGroup(stats.tiles, 16f, TextAnchor.MiddleLeft);

            RectTransform bottom = UIFactory.Rect("Bottom", col);
            LayoutElement be = UIFactory.Layout(bottom, 330f);
            be.flexibleHeight = 1f;
            HorizontalLayoutGroup bh = UIFactory.HorizontalGroup(bottom, 40f, TextAnchor.UpperLeft);
            bh.childForceExpandHeight = true;

            // Chart block
            RectTransform chartBlock = UIFactory.Rect("ChartBlock", bottom);
            UIFactory.Layout(chartBlock, -1f, 860f);
            VerticalLayoutGroup cv = UIFactory.VerticalGroup(chartBlock, 10f);
            cv.childForceExpandWidth = true;
            stats.chartCaption = UIFactory.Text(theme, chartBlock, "ChartCaption", "", theme.sizeCaption, Palette.TextMuted, TextAlignmentOptions.Left, TextWeight.Semibold);
            stats.chartCaption.characterSpacing = 6f;
            UIFactory.FitText(stats.chartCaption, 10f);
            UIFactory.Layout(stats.chartCaption, 22f);
            Image chartBg = UIFactory.Rounded(theme, chartBlock, "ChartBg", Palette.Surface.WithAlpha(0.45f), theme.radiusButton);
            UIFactory.Layout(chartBg, 240f);
            stats.chart = UIFactory.Rect("Chart", chartBg.transform);
            UIFactory.Stretch(stats.chart, 20f, 20f, 20f, 20f);
            UIFactory.HorizontalGroup(stats.chart, 12f, TextAnchor.LowerLeft);

            // Latest runs block
            RectTransform listBlock = UIFactory.Rect("ListBlock", bottom);
            LayoutElement le = UIFactory.Layout(listBlock, -1f, 520f);
            le.flexibleWidth = 1f;
            VerticalLayoutGroup lv = UIFactory.VerticalGroup(listBlock, 10f);
            lv.childForceExpandWidth = true;
            TextMeshProUGUI listCaption = UIFactory.Text(theme, listBlock, "ListCaption", "LATEST", theme.sizeCaption, Palette.TextMuted, TextAlignmentOptions.Left, TextWeight.Semibold);
            listCaption.characterSpacing = 6f;
            UIFactory.Layout(listCaption, 22f);
            stats.list = UIFactory.Rect("List", listBlock);
            UIFactory.Layout(stats.list, 240f);
            UIFactory.VerticalGroup(stats.list, 6f).childForceExpandWidth = true;
            return stats;
        }

        private static PausePanel BuildPause(UITheme theme, Transform canvas)
        {
            var pause = NewPanel<PausePanel>(canvas, "Pause", theme);
            Transform t = pause.transform;
            UIFactory.Stretch(UIFactory.Image(t, "Overlay", Palette.Overlay, theme.white, true).rectTransform);

            Image bar1 = UIFactory.Rounded(theme, t, "Bar1", Palette.Accent, 3f);
            UIFactory.Place(bar1.rectTransform, Center, Center, new Vector2(-9f, 150f), new Vector2(8f, 28f));
            Image bar2 = UIFactory.Rounded(theme, t, "Bar2", Palette.Accent, 3f);
            UIFactory.Place(bar2.rectTransform, Center, Center, new Vector2(9f, 150f), new Vector2(8f, 28f));

            RectTransform col = UIFactory.Rect("Buttons", t);
            UIFactory.Place(col, Center, new Vector2(0.5f, 1f), new Vector2(0f, 100f), new Vector2(280f, 240f));
            UIFactory.VerticalGroup(col, 8f);

            Button Make(string name, UIIcon ic, string label, ButtonStyle style)
            {
                Button b = UIFactory.IconLabelButton(theme, col, name, ic, label.ToUpperInvariant(), style, new Vector2(280f, 48f));
                TextMeshProUGUI lt = UIFactory.Label(b);
                lt.font = theme.Font(TextWeight.Heading);
                lt.characterSpacing = 8f;
                UIFactory.Layout(b, 48f);
                return b;
            }

            pause.resumeButton = Make("Resume", UIIcon.Play, "Resume", ButtonStyle.Primary);
            pause.restartButton = Make("Restart", UIIcon.Restart, "Restart", ButtonStyle.Ghost);
            pause.settingsButton = Make("Settings", UIIcon.Gear, "Settings", ButtonStyle.Ghost);
            pause.menuButton = Make("Menu", UIIcon.Home, "Menu", ButtonStyle.Danger);
            return pause;
        }

        /// <summary>Full-screen settings. Only the frame is built here; SettingsPanel fills in the categories, sections and rows at runtime.</summary>
        private static SettingsPanel BuildSettings(UITheme theme, Transform canvas)
        {
            const float left = 92f, column = 300f;
            var settings = NewPanel<SettingsPanel>(canvas, "Settings", theme);
            settings.theme = theme;
            Transform t = settings.transform;

            // Night-black backdrop with a breath of red and two faint rings. Opaque: the menu it opens over would shine through.
            UIFactory.Stretch(UIFactory.Image(t, "Backdrop", Palette.Bg, theme.white, true).rectTransform);
            Decor(t, "GlowTop", theme.glow, Palette.Accent.WithAlpha(0.07f), UIFactory.TopLeft, new Vector2(120f, 60f), 1500f);
            Decor(t, "GlowBottom", theme.glow, Palette.Accent.WithAlpha(0.05f), UIFactory.BottomRight, new Vector2(-140f, -40f), 1700f);
            Decor(t, "RingLarge", theme.ringThin, Palette.Text.WithAlpha(0.010f), UIFactory.BottomRight, new Vector2(-180f, 240f), 1180f);
            Decor(t, "RingDashed", theme.ringDashed, Palette.Text.WithAlpha(0.012f), UIFactory.BottomRight, new Vector2(-180f, 240f), 960f);

            Image emblem = UIFactory.Icon(theme, t, "Emblem", UIIcon.Gear, 34f, Palette.Accent);
            UIFactory.Place(emblem.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left, -66f), new Vector2(34f, 34f));
            TextMeshProUGUI name = UIFactory.Text(theme, t, "Name", "Settings", 24f, Palette.TextMuted, TextAlignmentOptions.Left, TextWeight.Heading);
            UIFactory.Place(name.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left + 48f, -64f), new Vector2(column - 48f, 38f));

            settings.search = UIFactory.InputField(theme, t, "Search", "Search", 18f, new Vector2(column, 42f));
            UIFactory.Place((RectTransform)settings.search.transform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left, -124f), new Vector2(column, 42f));
            UIFactory.Stretch(settings.search.textViewport, 18f, 46f, 2f, 2f);
            settings.search.placeholder.color = Palette.TextMuted.WithAlpha(0.6f);
            Image lens = UIFactory.Image(settings.search.transform, "Lens", Palette.TextMuted, theme.lens);
            UIFactory.Place(lens.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-14f, 0f), new Vector2(18f, 18f));

            RectTransform nav = UIFactory.Rect("Navigation", t);
            UIFactory.Place(nav, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(left, -194f), new Vector2(column, 700f));
            UIFactory.VerticalGroup(nav, 0f);
            settings.navigation = nav;

            settings.closeButton = BackButton(theme, t, new Vector2(left, 52f));

            settings.title = UIFactory.Text(theme, t, "Title", "Game", 54f, Palette.Accent, TextAlignmentOptions.Left, TextWeight.Display);
            UIFactory.Place(settings.title.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(484f, -56f), new Vector2(1100f, 72f));

            RectTransform scrollRoot = UIFactory.Rect("Scroll", t);
            UIFactory.Stretch(scrollRoot, 456f, 108f, 140f, 44f);
            var scroll = scrollRoot.gameObject.AddComponent<ScrollRect>();
            RectTransform viewport = UIFactory.Stretch(UIFactory.Rect("Viewport", scrollRoot), 0f, 24f, 0f, 0f);
            viewport.gameObject.AddComponent<RectMask2D>().softness = new Vector2Int(0, 26);   // rows fade out at the top and bottom edge
            Image hit = viewport.gameObject.AddComponent<Image>();
            hit.color = Color.clear;
            hit.raycastTarget = true;

            RectTransform content = UIFactory.Rect("Content", viewport);
            content.anchorMin = UIFactory.TopLeft;
            content.anchorMax = UIFactory.TopRight;
            content.pivot = UIFactory.TopCenter;
            content.anchoredPosition = Vector2.zero;
            content.sizeDelta = Vector2.zero;
            UIFactory.VerticalGroup(content, 6f, new RectOffset(0, 0, 14, 40));
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            Image rail = UIFactory.Rounded(theme, scrollRoot, "Scrollbar", Palette.Border, 2f, true);
            rail.rectTransform.anchorMin = UIFactory.BottomRight;
            rail.rectTransform.anchorMax = UIFactory.TopRight;
            rail.rectTransform.pivot = new Vector2(1f, 0.5f);
            rail.rectTransform.sizeDelta = new Vector2(5f, -52f);
            rail.rectTransform.anchoredPosition = Vector2.zero;
            Image grip = UIFactory.Rounded(theme, UIFactory.Stretch(UIFactory.Rect("Area", rail.transform)), "Grip", Palette.TextFaint, 2f, true);
            UIFactory.Stretch(grip.rectTransform);
            var bar = rail.gameObject.AddComponent<Scrollbar>();
            bar.handleRect = grip.rectTransform;
            bar.targetGraphic = grip;
            bar.direction = Scrollbar.Direction.BottomToTop;
            bar.navigation = new Navigation { mode = Navigation.Mode.None };

            scroll.content = content;
            scroll.viewport = viewport;
            scroll.horizontal = false;
            scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 40f;
            scroll.verticalScrollbar = bar;
            scroll.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHide;
            settings.content = content;
            settings.scrollRect = scroll;
            return settings;
        }

        /// <summary>"ESC  Back" in the bottom left corner.</summary>
        private static Button BackButton(UITheme theme, Transform parent, Vector2 pos)
        {
            Image hit = UIFactory.Image(parent, "Back", Color.clear, null, true);
            UIFactory.Place(hit.rectTransform, UIFactory.BottomLeft, UIFactory.BottomLeft, pos, new Vector2(200f, 40f));
            var b = hit.gameObject.AddComponent<Button>();
            b.targetGraphic = hit;
            b.transition = Selectable.Transition.None;
            b.navigation = new Navigation { mode = Navigation.Mode.None };
            hit.gameObject.AddComponent<UIButtonSounds>();

            Image cap = UIFactory.Rounded(theme, hit.transform, "Key", Palette.Surface, 6f);
            UIFactory.Place(cap.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(52f, 30f));
            UIFactory.Outline(theme, cap.transform, Palette.BorderStrong, 6f);
            UIFactory.Stretch(UIFactory.Text(theme, cap.transform, "Text", "ESC", 15f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Medium).rectTransform);
            TextMeshProUGUI label = UIFactory.Text(theme, hit.transform, "Label", "Back", 22f, Palette.TextMuted, TextAlignmentOptions.Left, TextWeight.Heading);
            UIFactory.Stretch(label.rectTransform, 66f, 0f, 0f, 0f);
            hit.gameObject.AddComponent<UIHoverTint>().Add(label, Palette.TextMuted, Palette.Text, Palette.Text);
            return b;
        }
    }
}
