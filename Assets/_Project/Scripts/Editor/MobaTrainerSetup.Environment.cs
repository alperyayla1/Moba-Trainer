using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// Arena dressing: overgrown rock walls with stone braziers, a river pool with tall brush behind each
    /// long wall, and a rocky rim with forest around the play area. Meshes and the painted ground come from
    /// MobaTrainerSetup.EnvArt.cs; all layout is seeded so every rebuild gives the same map. Walls, pillars and pocket trees
    /// register blocking circles in <see cref="ObstacleField"/>.
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        private const string PropDir = GenDir + "/Props";

        private class EnvMaterials
        {
            public Material rock, ruin, metal, foliage, grass, coal, flame, fire, floorGlow;
        }

        private class EnvMeshes
        {
            public Mesh[] rocks, blocks, conifers, leafy, bushes, brush, tufts, flowers;
            public Mesh plinth, bowl, coals, column, glowQuad, upright;
        }

        // Wall polylines (x, z). The SE set mirrors the NW set through the centre so both sides play the same.
        private static readonly Vector2[][] WallLines =
        {
            // Long curved outcrops across the middle ring (they make lanes and give cover to dodge behind).
            new[] { new Vector2(-14f, 2.5f), new Vector2(-11f, 6f), new Vector2(-7f, 8.6f), new Vector2(-3.2f, 9.6f) },
            new[] { new Vector2(14f, -2.5f), new Vector2(11f, -6f), new Vector2(7f, -8.6f), new Vector2(3.2f, -9.6f) },
            // Short outcrops toward the open corners.
            new[] { new Vector2(6.5f, 11.5f), new Vector2(10.5f, 8.5f) },
            new[] { new Vector2(-6.5f, -11.5f), new Vector2(-10.5f, -8.5f) },
            // Two small rocks near the middle to juke around.
            new[] { new Vector2(-6.2f, -1.2f), new Vector2(-4.6f, -3.4f) },
            new[] { new Vector2(6.2f, 1.2f), new Vector2(4.6f, 3.4f) },
        };

        private static void BuildEnvironment(Transform arenaRoot, Material particleTemplate, Material floor)
        {
            if (!AssetDatabase.IsValidFolder(PropDir)) AssetDatabase.CreateFolder(GenDir, "Props");
            EnvMaterials mat = BuildEnvMaterials();
            EnvMeshes mesh = BuildEnvMeshes();

            var root = new GameObject("Environment");
            root.transform.SetParent(arenaRoot, false);
            var obstacles = new List<Vector4>();
            var rng = new System.Random(1337);

            // Collision comes from its own random stream, so changing the art never moves a wall.
            var layout = new System.Random(1337);

            // Walls: chunky rock outcrops with mossy, overgrown tops and braziers at the tips ------------
            var walls = new GameObject("Walls").transform;
            walls.SetParent(root.transform, false);
            wallCircles.Clear();
            wallMeshIndex = 0;
            int lightCount = 0;
            for (int w = 0; w < WallLines.Length; w++)
            {
                Vector2[] line = WallLines[w];
                bool smallRock = w >= 4;
                float maxHalfWidth = line.Length > 2 ? 1.35f : (smallRock ? 0.95f : 1.05f);
                BuildCliffWall(walls, line, maxHalfWidth, mat, mesh, layout, rng, obstacles, out Vector2 tipA, out Vector2 tipB);
                if (smallRock) continue; // no braziers on the small middle rocks
                foreach (Vector2 tip in new[] { tipA, tipB })
                {
                    bool withLight = lightCount < 8;
                    if (withLight) lightCount++;
                    BuildBrazier(walls, mesh, mat, tip, withLight, rng);
                    layout.NextDouble();
                    obstacles.Add(new Vector4(tip.x, 0f, tip.y, 0.75f));
                }
            }

            // River brush along the pools behind the long walls, lawn tufts and flowers elsewhere -------------
            var grass = new GameObject("Grass").transform;
            grass.SetParent(root.transform, false);
            ScatterBrush(grass, mesh, mat, WallLines[0], rng, 105);
            ScatterBrush(grass, mesh, mat, WallLines[1], rng, 105);
            for (int i = 0; i < 330; i++)
            {
                float ang = Rand(rng, 0f, Mathf.PI * 2f), r = Mathf.Lerp(8.5f, 27f, Mathf.Sqrt((float)rng.NextDouble()));
                var p = new Vector2(Mathf.Cos(ang) * r, Mathf.Sin(ang) * r);
                if (NearWall(p, 0.25f) || InPool(p, 0.3f) || LaneDistance(p) < 3.4f) continue;
                if (Mathf.PerlinNoise(p.x * 0.23f + 50f, p.y * 0.23f + 50f) < 0.42f && r < 20f) continue;
                bool flower = i % 15 == 0;
                PlaceGrass(grass, flower ? mesh.flowers[i % mesh.flowers.Length] : mesh.tufts[i % mesh.tufts.Length], mat.grass, new Vector3(p.x, 0f, p.y), rng, flower ? 1.1f : 1f);
            }

            // Trees: a few inside the pockets (blocking); outside, a rocky rim and then the forest ------------
            var trees = new GameObject("Trees").transform;
            trees.SetParent(root.transform, false);
            var placed = new List<Vector2>();
            foreach (Vector2 p in new[] { new Vector2(-15.5f, 9.5f), new Vector2(-10.5f, 14.5f), new Vector2(15.5f, -9.5f), new Vector2(10.5f, -14.5f) })
            {
                PlaceTree(trees, mesh.leafy[placed.Count % mesh.leafy.Length], mat.foliage, p, rng, 1.0f);
                placed.Add(p);
                obstacles.Add(new Vector4(p.x, 0f, p.y, 0.45f));
            }
            for (int i = 0; i < 74; i++)
            {
                float ang = (i + Rand(rng, -0.35f, 0.35f)) / 74f * Mathf.PI * 2f, big = Rand(rng, 1.5f, 3.4f);
                float r = 20.7f + big * 0.62f + Rand(rng, 0f, 0.9f);
                GameObject rock = NewMeshObject("RimRock", trees, mesh.rocks[rng.Next(mesh.rocks.Length)], mat.rock);
                rock.transform.localPosition = new Vector3(Mathf.Cos(ang) * r, -0.15f, Mathf.Sin(ang) * r);
                rock.transform.localRotation = Quaternion.Euler(Rand(rng, -7f, 7f), Rand(rng, 0f, 360f), Rand(rng, -7f, 7f));
                rock.transform.localScale = new Vector3(big, big * Rand(rng, 0.55f, 1.0f), big * Rand(rng, 0.8f, 1.1f));
                if (i % 3 == 0) PlaceTree(trees, mesh.bushes[i % mesh.bushes.Length], mat.foliage, new Vector2(Mathf.Cos(ang + 0.04f), Mathf.Sin(ang + 0.04f)) * (r - big * 0.4f), rng, Rand(rng, 1.2f, 1.9f));
            }
            int attempts = 0;
            while (placed.Count < 150 && attempts++ < 6000)
            {
                float ang = Rand(rng, 0f, Mathf.PI * 2f);
                float r = Mathf.Lerp(23.6f, 36f, Mathf.Pow((float)rng.NextDouble(), 1.3f));
                var p = new Vector2(Mathf.Cos(ang) * r, Mathf.Sin(ang) * r);
                bool clear = true;
                foreach (Vector2 q in placed)
                {
                    if ((q - p).sqrMagnitude < 2.1f * 2.1f) { clear = false; break; }
                }
                if (!clear) continue;
                bool leafy = Mathf.PerlinNoise(p.x * 0.12f + 9f, p.y * 0.12f + 9f) > 0.52f;
                Mesh[] set = leafy ? mesh.leafy : mesh.conifers;
                PlaceTree(trees, set[rng.Next(set.Length)], mat.foliage, p, rng, Rand(rng, 1.05f, 1.75f));
                placed.Add(p);
            }

            BakeGround(floor, "GroundRift", obstacles, false);

            var field = root.AddComponent<ObstacleField>();
            field.circles = obstacles.ToArray();
            lastEnvMaterials = mat;
            lastEnvMeshes = mesh;
        }

        private static EnvMaterials lastEnvMaterials;
        private static EnvMeshes lastEnvMeshes;

        /// <summary>
        /// Extreme Survivor's own map, "Ember Wastes": broken obsidian ruins in a ring, glowing lava
        /// cracks, drifting embers and a dark red-orange light. Same arena size; built hidden and only
        /// shown while that mode runs (see <see cref="MapVariant"/>).
        /// </summary>
        private static MapVariant BuildSurvivalMap(Transform arenaRoot, Material particleTemplate, Light sun, MeshRenderer floor)
        {
            EnvMaterials mat = lastEnvMaterials;
            EnvMeshes mesh = lastEnvMeshes;
            Material obsidian = EnvMat("EnvObsidian", 0x4A4048, 0f, 0f, 0.30f, 0.55f, 1.4f, 0.2f, 0.35f);
            Material ash = EnvMat("EnvAshRock", 0x665852, 0.55f, 0f, 0.35f, 0.5f, 1.2f, 0.3f, 0.15f, false, 0x8A7B72);   // ash settles on top
            Material ember = EnvMat("EnvEmberStone", 0x5A2A1A, 0f, 0f, 0.5f, 0.1f);
            ember.SetColor("_Emission", new Color(2.6f, 0.62f, 0.10f));
            foreach (Material x in new[] { obsidian, ash })
            {
                x.SetColor("_ShadowColor", new Color(0.34f, 0.24f, 0.26f));
                x.SetColor("_TopColor", new Color(1.15f, 0.98f, 0.88f));
            }
            foreach (Material x in new[] { obsidian, ash, ember }) EditorUtility.SetDirty(x);

            var root = new GameObject("SurvivalMap");
            root.transform.SetParent(arenaRoot, false);
            var rng = new System.Random(4242);
            var circles = new List<Vector4>();

            // Ruins: seven broken obsidian clusters on a ring (cover to juke around), two small inner rocks.
            for (int k = 0; k < 7; k++)
            {
                float a = (15f + k * 360f / 7f) * Mathf.Deg2Rad;
                var c = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 9.5f;
                var cluster = new GameObject("Ruin" + k).transform;
                cluster.SetParent(root.transform, false);
                cluster.localPosition = new Vector3(c.x, 0f, c.y);
                cluster.localRotation = Quaternion.Euler(0f, Rand(rng, 0f, 360f), 0f);
                for (int r = 0; r < 4; r++)
                {
                    GameObject rock = NewMeshObject("Rock", cluster, mesh.rocks[rng.Next(mesh.rocks.Length)], r == 0 ? obsidian : ash);
                    rock.transform.localPosition = new Vector3(Rand(rng, -0.5f, 0.5f), 0f, Rand(rng, -0.5f, 0.5f));
                    rock.transform.localRotation = Quaternion.Euler(Rand(rng, -8f, 8f), Rand(rng, 0f, 360f), Rand(rng, -8f, 8f));
                    rock.transform.localScale = new Vector3(Rand(rng, 1.3f, 1.9f), Rand(rng, 1.1f, 2.4f), Rand(rng, 1.3f, 1.9f));
                }
                GameObject pillar = NewMeshObject("BrokenPillar", cluster, mesh.column, ash);
                pillar.transform.localPosition = new Vector3(0.3f, 0f, -0.2f);
                pillar.transform.localRotation = Quaternion.Euler(Rand(rng, -12f, 12f), 0f, Rand(rng, -12f, 12f));
                pillar.transform.localScale = new Vector3(1f, Rand(rng, 0.8f, 1.25f), 1f);
                GameObject crack = NewMeshObject("EmberCore", cluster, mesh.rocks[0], ember);
                crack.transform.localPosition = new Vector3(-0.3f, 0f, 0.35f);
                crack.transform.localScale = new Vector3(0.75f, 0.5f, 0.75f);
                circles.Add(new Vector4(c.x, 0f, c.y, 1.25f));
            }
            foreach (Vector2 p in new[] { new Vector2(-4.6f, 3.2f), new Vector2(4.6f, -3.2f) })
            {
                GameObject rock = NewMeshObject("SmallRock", root.transform, mesh.rocks[1], obsidian);
                rock.transform.localPosition = new Vector3(p.x, 0f, p.y);
                rock.transform.localScale = new Vector3(1.35f, 1.1f, 1.35f);
                circles.Add(new Vector4(p.x, 0f, p.y, 0.7f));
            }

            // Lava cracks: glowing pools on the floor with a few orange lights (no blocking).
            int lights = 0;
            foreach (Vector2 p in new[] { new Vector2(0f, 6.5f), new Vector2(-7f, -5f), new Vector2(7.5f, -4.5f), new Vector2(-13f, 4f), new Vector2(13f, 6f), new Vector2(2f, -14f) })
            {
                GameObject glow = NewMeshObject("LavaGlow", root.transform, mesh.glowQuad, mat.floorGlow);
                glow.transform.localPosition = new Vector3(p.x, 0.03f, p.y);
                glow.transform.localScale = Vector3.one * Rand(rng, 4.5f, 7f);
                glow.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                if (lights++ < 4)
                {
                    var lg = new GameObject("LavaLight");
                    lg.transform.SetParent(root.transform, false);
                    lg.transform.localPosition = new Vector3(p.x, 1.2f, p.y);
                    var l = lg.AddComponent<Light>();
                    l.type = LightType.Point;
                    l.color = Palette.Hex(0xFF6A2A);
                    l.range = 6f;
                    l.intensity = 2.4f;
                    l.shadows = LightShadows.None;
                }
            }

            // Outer ring of jagged dark rocks instead of the pine forest.
            for (int i = 0; i < 120; i++)
            {
                float a = Rand(rng, 0f, Mathf.PI * 2f);
                float r = i < 60 ? Rand(rng, 21.8f, 24f) : Rand(rng, 23f, 34f);
                GameObject rock = NewMeshObject("OuterRock", root.transform, mesh.rocks[rng.Next(mesh.rocks.Length)], i % 3 == 0 ? obsidian : ash);
                rock.transform.localPosition = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                rock.transform.localRotation = Quaternion.Euler(0f, Rand(rng, 0f, 360f), 0f);
                rock.transform.localScale = new Vector3(Rand(rng, 1.7f, 3.4f), Rand(rng, 1.4f, 5.0f), Rand(rng, 1.7f, 3.4f));
            }

            MakeParticles(root.transform, "Embers", particleTemplate, 22f, 220, new Vector2(4f, 7f), new Vector2(0.05f, 0.12f),
                Palette.Hex(0xFF7A2A, 0.8f), Palette.Hex(0xFFC060, 0.5f), new Vector2(0.4f, 1.0f), 0.45f);

            // The switch lives on its own always-active holder (so its OnDisable can restore everything);
            // the map content itself starts hidden.
            var holder = new GameObject("SurvivalMapSwitch");
            holder.transform.SetParent(arenaRoot, false);
            var variant = holder.AddComponent<MapVariant>();
            variant.root = root;
            variant.circles = circles.ToArray();
            var hide = new List<GameObject>();
            foreach (string path in new[] { "Environment/Walls", "Environment/Grass", "Environment/Trees", "Motes" })
            {
                Transform t = arenaRoot.Find(path);
                if (t != null) hide.Add(t.gameObject);
            }
            variant.hide = hide.ToArray();
            Material emberFloor = MakeMaterial("EmberFloor", FindShader("MobaTrainer/StylizedGround"));
            BakeGround(emberFloor, "GroundEmber", circles, true);
            variant.floor = floor;
            variant.floorMaterial = emberFloor;
            variant.sun = sun;
            variant.sunColor = Palette.Hex(0xFFC09A);
            variant.sunIntensity = 1.15f;
            variant.ambientSky = Palette.Hex(0x5A3A44);
            variant.ambientEquator = Palette.Hex(0x4A2A22);
            variant.ambientGround = Palette.Hex(0x1A0E0C);
            variant.fogColor = Palette.Hex(0x1C0D09);
            variant.fogDensity = 0.012f;
            variant.cameraBackground = Palette.Hex(0x120807);
            root.SetActive(false);
            return variant;
        }

        /// <summary>Starfall's Astral Foundry: 52 radius, 14 blockers and shared instanced primitives.</summary>
        private static MapVariant BuildStarfallMap(Transform arenaRoot, Light sun)
        {
            var root = new GameObject("AstralFoundry"); root.transform.SetParent(arenaRoot, false);
            Shader lit = FindShader("Universal Render Pipeline/Lit");
            Material stone = LitMat("AstralStone", lit, 0x29354A, .2f);
            Material metal = LitMat("AstralMetal", lit, 0x51627B, .45f);
            Material glow = LitMat("AstralCrystal", lit, 0x38BFC5, .35f);
            glow.EnableKeyword("_EMISSION"); glow.SetColor("_EmissionColor", Palette.Hex(0x38BFC5) * 1.2f);
            EditorUtility.SetDirty(glow);
            NewMeshObject("FoundryFloor", root.transform, SaveMesh("AstralFloor", MeshFactory.FloorDisc(68f)), stone);
            var circles = new List<Vector4>();
            for (int i = 0; i < 14; i++)
            {
                float angle = i * Mathf.PI * 2f / 14f;
                float radius = i % 2 == 0 ? 20f : 35f;
                Vector3 at = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle)) * radius;
                var plinth = NewPrimitive(PrimitiveType.Cylinder, "RelayPlinth", root.transform, metal);
                plinth.transform.localPosition = at + Vector3.up * .35f;
                plinth.transform.localScale = new Vector3(3, .35f, 3);
                var crystal = NewPrimitive(PrimitiveType.Cube, "RelayCrystal", root.transform, glow);
                crystal.transform.localPosition = at + Vector3.up * 1.6f;
                crystal.transform.localRotation = Quaternion.Euler(0, angle * Mathf.Rad2Deg, 25);
                crystal.transform.localScale = new Vector3(.7f, 2.4f, .7f);
                circles.Add(new Vector4(at.x, 0, at.z, 1.5f));
            }
            for (int i = 0; i < 40; i++)
            {
                float angle = i * Mathf.PI * 2 / 40;
                var rim = NewPrimitive(PrimitiveType.Cube, "BoundaryBeacon", root.transform, i % 5 == 0 ? glow : metal);
                rim.transform.localPosition = new Vector3(Mathf.Cos(angle) * 52.5f, .3f, Mathf.Sin(angle) * 52.5f);
                rim.transform.localRotation = Quaternion.Euler(0, -angle * Mathf.Rad2Deg, 0);
                rim.transform.localScale = new Vector3(.35f, .6f, 3f);
            }
            var holder = new GameObject("StarfallMapSwitch"); holder.transform.SetParent(arenaRoot,false);
            var variant = holder.AddComponent<MapVariant>(); variant.root = root; variant.circles = circles.ToArray();
            variant.arenaRadiusOverride = 52f; variant.pathCellSizeOverride = .8f;
            var hide = new List<GameObject>();
            foreach (string path in new[] { "Floor", "Environment", "Motes" })
            { Transform child = arenaRoot.Find(path); if (child != null) hide.Add(child.gameObject); }
            variant.hide = hide.ToArray(); variant.sun = sun; variant.sunColor = Palette.Hex(0xC1DBFF); variant.sunIntensity = 1.05f;
            variant.ambientSky = Palette.Hex(0x657DA4); variant.ambientEquator = Palette.Hex(0x354357); variant.ambientGround = Palette.Hex(0x172130);
            variant.fogColor = variant.cameraBackground = Palette.Hex(0x101B2B); variant.fogDensity = .005f;
            root.SetActive(false); return variant;
        }

        // ------------------------------------------------------------------ pieces

        private static void BuildBrazier(Transform parent, EnvMeshes mesh, EnvMaterials mat, Vector2 at, bool withLight, System.Random rng)
        {
            var root = new GameObject("Brazier").transform;
            root.SetParent(parent, false);
            root.localPosition = new Vector3(at.x, 0f, at.y);
            root.localRotation = Quaternion.Euler(0f, Rand(rng, 0f, 90f), 0f);

            NewMeshObject("Plinth", root, mesh.plinth, mat.ruin);
            NewMeshObject("Bowl", root, mesh.bowl, mat.metal).transform.localPosition = new Vector3(0f, 1.42f, 0f);
            GameObject coals = NewMeshObject("Coals", root, mesh.coals, mat.coal);
            coals.transform.localPosition = new Vector3(0f, 1.66f, 0f);
            coals.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            BuildFlame(root, mat.flame, new Vector3(0f, 1.72f, 0f));
            // Body of the fire: upright, always facing the fixed camera; the particles above are its embers.
            GameObject fire = NewMeshObject("Fire", root, mesh.upright, mat.fire);
            fire.transform.rotation = Quaternion.Euler(20f, 0f, 0f);
            fire.transform.localPosition = new Vector3(0f, 1.60f, 0f);
            fire.transform.localScale = new Vector3(0.95f, 1.35f, 1f);
            fire.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

            // Fallen masonry around the foot.
            for (int i = 0; i < 2; i++)
            {
                float a = Rand(rng, 0f, 6.28f);
                GameObject block = NewMeshObject("Block", root, mesh.blocks[rng.Next(mesh.blocks.Length)], mat.ruin);
                block.transform.localPosition = new Vector3(Mathf.Cos(a) * 0.62f, -0.05f, Mathf.Sin(a) * 0.62f);
                block.transform.localRotation = Quaternion.Euler(Rand(rng, -14f, 14f), Rand(rng, 0f, 360f), Rand(rng, -14f, 14f));
                block.transform.localScale = Vector3.one * Rand(rng, 0.38f, 0.58f);
            }

            var glow = NewMeshObject("FloorGlow", root, mesh.glowQuad, mat.floorGlow);
            glow.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            glow.transform.localScale = Vector3.one * 5.5f;
            glow.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

            if (!withLight) return;
            var lightGo = new GameObject("Light");
            lightGo.transform.SetParent(root, false);
            lightGo.transform.localPosition = new Vector3(0f, 2.5f, 0f);
            var l = lightGo.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = Palette.Hex(0xFF9A45);
            l.range = 6f;
            l.intensity = 3.2f;
            l.shadows = LightShadows.None;
        }

        private static void BuildFlame(Transform parent, Material mat, Vector3 localPos)
        {
            var go = new GameObject("Flame");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            ParticleSystem.MainModule main = ps.main;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.65f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 1.2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.22f, 0.4f);
            main.startColor = new ParticleSystem.MinMaxGradient(Palette.Hex(0xFF6A1F), Palette.Hex(0xFFC04A));
            main.maxParticles = 60;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.playOnAwake = true;

            ParticleSystem.EmissionModule em = ps.emission;
            em.rateOverTime = 34f;

            ParticleSystem.ShapeModule sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Cone;
            sh.angle = 8f;
            sh.radius = 0.12f;

            ParticleSystem.SizeOverLifetimeModule size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 1f, 1f, 0.15f));

            ParticleSystem.ColorOverLifetimeModule col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Palette.Hex(0xFF5A1A), 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.15f), new GradientAlphaKey(0f, 1f) });
            col.color = new ParticleSystem.MinMaxGradient(g);

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Billboard;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
        }

        private static void PlaceTree(Transform parent, Mesh treeMesh, Material mat, Vector2 p, System.Random rng, float scale, float y = -0.05f)
        {
            var go = NewMeshObject("Tree", parent, treeMesh, mat);
            go.transform.localPosition = new Vector3(p.x, y, p.y);
            go.transform.localRotation = Quaternion.Euler(Rand(rng, -3f, 3f), Rand(rng, 0f, 360f), Rand(rng, -3f, 3f));
            float s = scale * Rand(rng, 0.9f, 1.1f);
            go.transform.localScale = new Vector3(s, s * Rand(rng, 0.92f, 1.15f), s);
        }

        private static void PlaceGrass(Transform parent, Mesh grassMesh, Material grassMat, Vector3 p, System.Random rng, float scale)
        {
            var go = NewMeshObject("Grass", parent, grassMesh, grassMat);
            go.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            go.transform.localPosition = p;
            go.transform.localRotation = Quaternion.Euler(0f, Rand(rng, 0f, 360f), 0f);
            float s = scale * Rand(rng, 0.8f, 1.25f);
            go.transform.localScale = new Vector3(s, s * Rand(rng, 0.85f, 1.2f), s);
        }

        /// <summary>Same shape as the painted river pool (see GroundBake.waterMask), without its wobble.</summary>
        private static bool InPool(Vector2 p, float margin)
        {
            if (p.x > 0f) p = -p;
            float arc = Mathf.Abs(Mathf.Atan2(p.y, p.x) - 2.426f) * 16f;
            return Mathf.Abs(p.magnitude - 16.1f) < 1.25f + margin && arc < 5.1f + margin;
        }

        /// <summary>Distance to the nearest worn lane (same lines as the painted ones).</summary>
        private static float LaneDistance(Vector2 p)
        {
            float best = 99f;
            foreach (Vector2 e in new[] { new Vector2(2.2f, 24f), new Vector2(-2.2f, -24f), new Vector2(24f, 4.5f), new Vector2(-24f, -4.5f) })
                best = Mathf.Min(best, (p - e * Mathf.Clamp01(Vector2.Dot(p, e) / e.sqrMagnitude)).magnitude);
            return best;
        }

        /// <summary>Tall brush in dense patches on both banks of the pool behind a curved wall.</summary>
        private static void ScatterBrush(Transform parent, EnvMeshes mesh, EnvMaterials mat, Vector2[] line, System.Random rng, int count)
        {
            float a0 = Mathf.Atan2(line[0].y, line[0].x);
            float a1 = Mathf.Atan2(line[line.Length - 1].y, line[line.Length - 1].x);
            if (a1 < a0) { float t = a0; a0 = a1; a1 = t; }
            int placed = 0, attempts = 0;
            while (placed < count && attempts++ < count * 60)
            {
                float ang = Rand(rng, a0, a1);
                var dir = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang));
                Vector2 p = dir * Rand(rng, RadiusOfLine(line, dir) + 1.7f, 20.4f);
                if (NearWall(p, 0.15f) || InPool(p, -0.35f)) continue;
                if (Mathf.PerlinNoise(p.x * 0.42f + 20f, p.y * 0.42f + 20f) < 0.46f) continue;
                PlaceGrass(parent, mesh.brush[rng.Next(mesh.brush.Length)], mat.grass, new Vector3(p.x, 0f, p.y), rng, 1f);
                placed++;
            }
        }

        private static float RadiusOfLine(Vector2[] line, Vector2 dir)
        {
            // Intersection of the ray from the centre with the polyline (largest hit).
            float best = 0f;
            for (int i = 0; i < line.Length - 1; i++)
            {
                Vector2 a = line[i], b = line[i + 1], e = b - a;
                float den = dir.x * e.y - dir.y * e.x;
                if (Mathf.Abs(den) < 1e-5f) continue;
                float t = (a.x * e.y - a.y * e.x) / den;
                float u = (a.x * dir.y - a.y * dir.x) / den;
                if (t > 0f && u >= 0f && u <= 1f) best = Mathf.Max(best, t);
            }
            return best > 0f ? best : 17f;
        }

        /// <summary>Spine circles of every cliff wall (x, z, radius), filled while the walls are built.</summary>
        private static readonly List<Vector3> wallCircles = new List<Vector3>();

        private static bool NearWall(Vector2 p, float clearance)
        {
            foreach (Vector3 c in wallCircles)
            {
                float r = c.z + clearance;
                if ((new Vector2(c.x, c.y) - p).sqrMagnitude < r * r) return true;
            }
            return false;
        }

        // ------------------------------------------------------------------ cliff walls

        /// <summary>
        /// Builds one rock outcrop along a polyline: smoothed spine, bulging width profile, a three-tier
        /// flat-shaded cliff (wide foot, rough ledge, mossy top) plus small pines and grass on top.
        /// Adds blocking circles and returns the two tip positions for braziers.
        /// </summary>
        private static void BuildCliffWall(Transform parent, Vector2[] line, float maxHalfWidth, EnvMaterials mat, EnvMeshes mesh,
            System.Random layout, System.Random rng, List<Vector4> obstacles, out Vector2 tipA, out Vector2 tipB)
        {
            // Spine: Catmull-Rom through the control points, sampled every ~0.45 units.
            var spine = new List<Vector2>();
            for (int i = 0; i < line.Length - 1; i++)
            {
                Vector2 p0 = line[Mathf.Max(0, i - 1)], p1 = line[i], p2 = line[i + 1], p3 = line[Mathf.Min(line.Length - 1, i + 2)];
                int steps = Mathf.Max(2, Mathf.CeilToInt((p2 - p1).magnitude / 0.45f));
                for (int k = 0; k < steps; k++) spine.Add(CatmullRom(p0, p1, p2, p3, k / (float)steps));
            }
            spine.Add(line[line.Length - 1]);
            int n = spine.Count;

            var dirs = new Vector2[n];
            var half = new float[n];
            for (int i = 0; i < n; i++)
            {
                Vector2 d = spine[Mathf.Min(n - 1, i + 1)] - spine[Mathf.Max(0, i - 1)];
                dirs[i] = d.sqrMagnitude > 1e-6f ? d.normalized : Vector2.up;
                float t = i / (float)(n - 1);
                half[i] = maxHalfWidth * (0.55f + 0.45f * Mathf.Sin(t * Mathf.PI)) * Rand(layout, 0.9f, 1.08f);
            }
            // Keeps the wall widths the drills were tuned on: the original art drew this many numbers per wall.
            int drawn = 5 * (2 * n + 8) + n + 4 * Mathf.Max(1, n / 7) + 4 * n;
            for (int i = 0; i < drawn; i++) layout.NextDouble();

            // Closed outline: left side forward, end cap, right side back, start cap.
            var outline = new List<Vector2>();
            var outward = new List<Vector2>();
            for (int i = 0; i < n; i++)
            {
                Vector2 left = new Vector2(-dirs[i].y, dirs[i].x);
                outline.Add(spine[i] + left * half[i]);
                outward.Add(left);
            }
            AddCap(outline, outward, spine[n - 1], dirs[n - 1], half[n - 1], true);
            for (int i = n - 1; i >= 0; i--)
            {
                Vector2 right = new Vector2(dirs[i].y, -dirs[i].x);
                outline.Add(spine[i] + right * half[i]);
                outward.Add(right);
            }
            AddCap(outline, outward, spine[0], -dirs[0], half[0], true);

            // Body: five uneven strata from a wide foot to an overgrown, domed top.
            int m = outline.Count;
            float[] height = { 0f, 0.42f, 0.86f, 1.22f, 1.5f };
            float[] push = { 0.32f, 0.20f, 0.12f, -0.04f, -0.26f };
            var ring = new Vector3[height.Length, m];
            for (int k = 0; k < height.Length; k++)
                for (int i = 0; i < m; i++)
                {
                    Vector2 q = outline[i] + outward[i] * (push[k] + Rand(rng, -0.10f, 0.10f));
                    ring[k, i] = new Vector3(q.x, height[k] + (k == 0 ? 0f : Rand(rng, -0.09f, 0.09f)), q.y);
                }
            var body = new PaintBuilder();
            for (int k = 0; k < height.Length - 1; k++)
                for (int i = 0; i < m; i++)
                {
                    int j = (i + 1) % m;
                    Vector2 wo = (outward[i] + outward[j]).normalized;
                    Vector3 face = new Vector3(wo.x, 0.25f, wo.y);
                    float tone = Rand(rng, 0.86f, 1.08f);
                    Color c0 = Shade(Color.white, tone * (0.72f + 0.10f * k)), c1 = Shade(Color.white, tone * (0.80f + 0.10f * k));
                    body.FlatFacing(ring[k, i], ring[k + 1, i], ring[k + 1, j], c0, c1, c1, face);
                    body.FlatFacing(ring[k, i], ring[k + 1, j], ring[k, j], c0, c1, c0, face);
                }
            int last = height.Length - 1;
            const int capPts = 4;
            int Right(int i) => n + capPts + (n - 1 - i);
            var spineTop = new Vector3[n];
            for (int i = 0; i < n; i++) spineTop[i] = new Vector3(spine[i].x, Rand(rng, 1.68f, 1.88f), spine[i].y);
            Color cap = Shade(Color.white, 0.95f);
            for (int i = 0; i < n - 1; i++)
            {
                Vector3 l0 = ring[last, i], l1 = ring[last, i + 1], r0 = ring[last, Right(i)], r1 = ring[last, Right(i + 1)], s0 = spineTop[i], s1 = spineTop[i + 1];
                body.FlatFacing(l0, l1, s1, cap, cap, cap, Vector3.up);
                body.FlatFacing(l0, s1, s0, cap, cap, cap, Vector3.up);
                body.FlatFacing(s0, s1, r1, cap, cap, cap, Vector3.up);
                body.FlatFacing(s0, r1, r0, cap, cap, cap, Vector3.up);
            }
            Vector3 prev = ring[last, n - 1];
            for (int k = 0; k <= capPts; k++)
            {
                Vector3 next = k < capPts ? ring[last, n + k] : ring[last, Right(n - 1)];
                body.FlatFacing(spineTop[n - 1], prev, next, cap, cap, cap, Vector3.up);
                prev = next;
            }
            prev = ring[last, Right(0)];
            for (int k = 0; k <= capPts; k++)
            {
                Vector3 next = k < capPts ? ring[last, 2 * n + capPts + k] : ring[last, 0];
                body.FlatFacing(spineTop[0], prev, next, cap, cap, cap, Vector3.up);
                prev = next;
            }
            Mesh wallMesh = SaveMesh("Cliff_" + wallMeshIndex++, body.ToMesh());
            GameObject go = NewMeshObject("Cliff", parent, wallMesh, mat.rock);

            // Boulders leaning against the body all the way round break up its outline.
            float walked = 0.5f;
            for (int i = 0; i < m; i++)
            {
                walked += (outline[(i + 1) % m] - outline[i]).magnitude;
                if (walked < 0.62f) continue;
                walked = Rand(rng, -0.25f, 0.1f);
                float size = Rand(rng, 0.95f, 1.45f);
                Vector2 q = outline[i] - outward[i] * (size * 0.62f - 0.40f);
                GameObject rock = NewMeshObject("Boulder", go.transform, mesh.rocks[rng.Next(mesh.rocks.Length)], mat.rock);
                rock.transform.localPosition = new Vector3(q.x, -0.1f, q.y);
                rock.transform.localRotation = Quaternion.Euler(Rand(rng, -9f, 9f), Rand(rng, 0f, 360f), Rand(rng, -9f, 9f));
                rock.transform.localScale = new Vector3(size, size * Rand(rng, 0.9f, 1.75f), size);
            }

            // Overgrowth on top: rocks poking out, bushes, a few small trees and grass.
            for (int k = 0; k < n; k += 2)
            {
                Vector2 across = new Vector2(-dirs[k].y, dirs[k].x);
                Vector2 q = spine[k] + across * Rand(rng, -half[k] * 0.55f, half[k] * 0.55f);
                double roll = rng.NextDouble();
                if (roll < 0.26)
                {
                    GameObject rock = NewMeshObject("TopRock", go.transform, mesh.rocks[rng.Next(mesh.rocks.Length)], mat.rock);
                    rock.transform.localPosition = new Vector3(q.x, 1.35f, q.y);
                    rock.transform.localRotation = Quaternion.Euler(Rand(rng, -15f, 15f), Rand(rng, 0f, 360f), Rand(rng, -15f, 15f));
                    rock.transform.localScale = Vector3.one * Rand(rng, 0.8f, 1.35f);
                }
                else if (roll < 0.66) PlaceTree(go.transform, mesh.bushes[rng.Next(mesh.bushes.Length)], mat.foliage, q, rng, Rand(rng, 0.8f, 1.25f), 1.55f);
                else if (roll < 0.80 && maxHalfWidth > 1f) PlaceTree(go.transform, mesh.conifers[rng.Next(mesh.conifers.Length)], mat.foliage, q, rng, Rand(rng, 0.42f, 0.6f), 1.55f);
                q = spine[k] - across * Rand(rng, -half[k] * 0.7f, half[k] * 0.7f);
                PlaceGrass(go.transform, mesh.tufts[rng.Next(mesh.tufts.Length)], mat.grass, new Vector3(q.x, 1.58f, q.y), rng, 1.1f);
            }

            // Collision follows the foot of the cliff.
            for (int i = 0; i < n; i++)
            {
                float r = half[i] + 0.3f;
                obstacles.Add(new Vector4(spine[i].x, 0f, spine[i].y, r));
                wallCircles.Add(new Vector3(spine[i].x, spine[i].y, r));
            }

            tipA = spine[0] - dirs[0] * (half[0] + 0.75f);
            tipB = spine[n - 1] + dirs[n - 1] * (half[n - 1] + 0.75f);
        }

        private static int wallMeshIndex;

        private static void AddCap(List<Vector2> outline, List<Vector2> outward, Vector2 center, Vector2 forward, float radius, bool skipEnds)
        {
            Vector2 left = new Vector2(-forward.y, forward.x);
            const int segs = 5;
            for (int k = 1; k < segs; k++)
            {
                float a = k / (float)segs * Mathf.PI;          // left -> forward -> right
                Vector2 w = left * Mathf.Cos(a) + forward * Mathf.Sin(a);
                outline.Add(center + w * radius);
                outward.Add(w);
            }
        }

        private static Vector2 CatmullRom(Vector2 p0, Vector2 p1, Vector2 p2, Vector2 p3, float t)
        {
            float t2 = t * t, t3 = t2 * t;
            return 0.5f * (2f * p1 + (-p0 + p2) * t + (2f * p0 - 5f * p1 + 4f * p2 - p3) * t2 + (-p0 + 3f * p1 - 3f * p2 + p3) * t3);
        }

        private static GameObject NewMeshObject(string name, Transform parent, Mesh m, Material mat)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = m;
            if (mat != null) go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            go.isStatic = true;
            return go;
        }

        private static float Rand(System.Random rng, float min, float max) => min + (float)rng.NextDouble() * (max - min);

        // ------------------------------------------------------------------ materials

        private static EnvMaterials BuildEnvMaterials()
        {
            Shader glow = FindShader("MobaTrainer/ParticleGlow");
            var m = new EnvMaterials
            {
                rock = EnvMat("EnvRock", 0x8E9290, 0.85f, 0f, 0.38f, 0.45f, 1.3f),
                ruin = EnvMat("EnvRuin", 0xA9A596, 0.35f, 0f, 0.30f, 0.40f, 1.0f),
                metal = EnvMat("EnvMetal", 0x57504C, 0f, 0f, 0.35f, 0f, 1f, 0.2f, 0.5f),
                foliage = EnvMat("EnvFoliage", 0xFFFFFF, 0f, 0.10f, 0.28f, 0.30f, 1.4f, 0.45f, 0.10f, true),
                grass = EnvMat("EnvGrass", 0xFFFFFF, 0f, 0.16f, 0.25f, 0.30f, 0.35f, 0.6f, 0f, true),
                coal = EnvMat("EnvCoal", 0x3A1A10, 0f, 0f, 0.6f, 0f),
                flame = MakeMaterial("EnvFlame", glow),
                fire = MakeMaterial("EnvFire", FindShader("MobaTrainer/SpellFx")),
                floorGlow = MakeMaterial("EnvFloorGlow", glow),
            };
            m.coal.SetColor("_Emission", new Color(1.5f, 0.32f, 0.05f));
            m.fire.SetFloat("_Mode", 8f);
            m.fire.SetFloat("_Intensity", 1.7f);
            m.fire.SetColor("_Color", Palette.Hex(0xFF8A2A));
            EditorUtility.SetDirty(m.fire);
            m.flame.SetColor("_Color", new Color(1f, 1f, 1f, 1f));
            m.flame.SetFloat("_Softness", 1.4f);
            m.floorGlow.SetColor("_Color", Palette.Hex(0xFF8A3A, 0.30f));
            m.floorGlow.SetFloat("_Softness", 1.8f);
            foreach (Material x in new[] { m.coal, m.flame, m.floorGlow }) EditorUtility.SetDirty(x);
            return m;
        }

        private static Material LitMat(string name, Shader lit, int hex, float smoothness)
        {
            Material m = MakeMaterial(name, lit);
            m.SetColor("_BaseColor", Palette.Hex(hex));
            m.SetFloat("_Smoothness", smoothness);
            m.enableInstancing = true;
            return m;
        }

        // ------------------------------------------------------------------ meshes (see MobaTrainerSetup.EnvArt.cs)

        private static EnvMeshes BuildEnvMeshes()
        {
            var rng = new System.Random(7);
            Mesh[] Set(string name, int count, System.Func<int, Mesh> make)
            {
                var set = new Mesh[count];
                for (int i = 0; i < count; i++) set[i] = SaveMesh(name + i, make(i));
                return set;
            }
            Color pineDark = Palette.Hex(0x234A3E).linear, pineLight = Palette.Hex(0x6B9A55).linear, tealDark = Palette.Hex(0x1E4848).linear, tealLight = Palette.Hex(0x4F9479).linear;
            Color leafDark = Palette.Hex(0x2B5236).linear, leafLight = Palette.Hex(0x6F8C46).linear;
            var stone = new Color(0.98f, 0.97f, 0.94f);
            return new EnvMeshes
            {
                rocks = Set("Rock", 8, i => ChippedRock(rng, 2, 9 + i % 4)),
                blocks = Set("Block", 3, i => ChippedRock(rng, 3, 5, true)),
                conifers = Set("Conifer", 4, i => i % 2 == 0 ? ConiferMesh(rng, pineDark, pineLight) : ConiferMesh(rng, tealDark, tealLight)),
                leafy = Set("Leafy", 3, i => i == 1 ? LeafyTreeMesh(rng, tealDark, Palette.Hex(0x5B8F70).linear) : LeafyTreeMesh(rng, leafDark, leafLight)),
                bushes = Set("Bush", 3, i => i == 1 ? BushMesh(rng, tealDark, tealLight) : BushMesh(rng, leafDark, leafLight)),
                brush = Set("Brush", 3, i => BladesMesh(rng, 34, 0.52f, 0.65f, 1.15f, 0.038f, Palette.Hex(0x24402A).linear, Palette.Hex(0x7D9150).linear)),
                tufts = Set("Tuft", 3, i => BladesMesh(rng, 15, 0.24f, 0.14f, 0.34f, 0.026f, Palette.Hex(0x35522B).linear, Palette.Hex(0x75904A).linear)),
                flowers = Set("Flowers", 2, i => FlowersMesh(rng, i == 0 ? Palette.Hex(0x9CC7F2).linear : Palette.Hex(0xF2E6C4).linear)),
                plinth = SaveMesh("Plinth", Lathe(8, rng, 0.02f, stone, new Vector3(0.66f, 0f, 0.7f), new Vector3(0.66f, 0.22f, 1.05f), new Vector3(0.52f, 0.30f, 1.15f), new Vector3(0.42f, 0.38f, 0.75f),
                    new Vector3(0.38f, 1.02f, 1f), new Vector3(0.52f, 1.14f, 0.85f), new Vector3(0.58f, 1.20f, 1.15f), new Vector3(0.58f, 1.38f, 1.1f), new Vector3(0.50f, 1.44f, 1.2f))),
                bowl = SaveMesh("Bowl", Lathe(10, rng, 0f, Color.white, new Vector3(0.24f, 0f, 0.6f), new Vector3(0.44f, 0.16f, 0.9f), new Vector3(0.52f, 0.30f, 1.4f), new Vector3(0.44f, 0.30f, 1.3f), new Vector3(0.40f, 0.18f, 0.4f))),
                coals = SaveMesh("Coals", ChippedCoals(rng)),
                column = SaveMesh("Column", Lathe(9, rng, 0.05f, stone, new Vector3(0.52f, 0f, 0.6f), new Vector3(0.52f, 0.25f, 1f), new Vector3(0.40f, 0.32f, 0.8f), new Vector3(0.37f, 1.1f, 0.95f), new Vector3(0.36f, 1.7f, 1.05f), new Vector3(0.24f, 1.95f, 1.2f))),
                upright = SaveMesh("FireQuad", AssetCopy(MeshFactory.UprightQuad())),
                glowQuad = SaveMesh("GlowQuad", GlowQuadMesh()),
            };
        }

        /// <summary>A handful of glowing embers for the brazier bowls (vertex colour drives the glow).</summary>
        private static Mesh ChippedCoals(System.Random rng)
        {
            var b = new PaintBuilder();
            Ico(1, out List<Vector3> v, out List<int> t);
            for (int k = 0; k < 9; k++)
            {
                float a = k * 2.4f, r = k == 0 ? 0f : Rand(rng, 0.16f, 0.32f), s = Rand(rng, 0.10f, 0.16f), heat = Rand(rng, 0.25f, 1.25f);
                var at = new Vector3(Mathf.Cos(a) * r, Rand(rng, -0.03f, 0.05f), Mathf.Sin(a) * r);
                for (int i = 0; i < t.Count; i += 3)
                {
                    Color c = Shade(Color.white, heat * Rand(rng, 0.7f, 1.2f));
                    b.Flat(at + v[t[i]] * s, at + v[t[i + 1]] * s, at + v[t[i + 2]] * s, c, c, c);
                }
            }
            return b.ToMesh();
        }

        /// <summary>Runtime meshes are cached and never saved; assets need their own copy.</summary>
        private static Mesh AssetCopy(Mesh mesh)
        {
            Mesh copy = Object.Instantiate(mesh);
            copy.hideFlags = HideFlags.None;
            return copy;
        }

        private static Mesh SaveMesh(string name, Mesh mesh)
        {
            string path = PropDir + "/" + name + ".asset";
            if (AssetDatabase.LoadAssetAtPath<Mesh>(path) != null) AssetDatabase.DeleteAsset(path);
            mesh.name = name;
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        private static Mesh GlowQuadMesh()
        {
            var mesh = new Mesh();
            mesh.SetVertices(new[] { new Vector3(-0.5f, 0f, -0.5f), new Vector3(0.5f, 0f, -0.5f), new Vector3(-0.5f, 0f, 0.5f), new Vector3(0.5f, 0f, 0.5f) });
            mesh.SetUVs(0, new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(0, 1), new Vector2(1, 1) });
            mesh.SetColors(new[] { Color.white, Color.white, Color.white, Color.white });
            mesh.SetNormals(new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up });
            mesh.SetTriangles(new[] { 0, 2, 1, 2, 3, 1 }, 0);
            return mesh;
        }
    }
}
