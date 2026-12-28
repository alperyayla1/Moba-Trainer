using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEngine;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// The Armorer (five-weapon marksman): a travelling weaponsmith with a rust leather apron over a green vest,
    /// rolled cream sleeves, brass goggles, a copper top-knot and a tool rack on the back. Same primitive style and
    /// joints as the Wayfarer. Both hands hold a weapon; ArsenalKit shows the right one of the five in each.
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        internal class ArmorerBuild
        {
            public CharacterBuild body;
            public GameObject[] main, off;
            public Transform[] sentries;
        }

        // ------------------------------------------------------------------ ability data

        /// <summary>Cooldowns are the level 3 reference values x0.4, shortened for drills like the other kits; the swap keeps its real 0.8 s.</summary>
        private static AbilityDefinition ArmorerAbility(string file, string name, AbilityShape shape, float cast, float cooldown, float range, float size,
            float speed, float damage, float survivorAD, string sound, bool selfCast = false, System.Action<AbilityDefinition> more = null)
        {
            return Ability(file, a =>
            {
                a.displayName = name; a.glyph = ""; a.shape = shape; a.castTime = cast; a.cooldown = cooldown;
                a.range = range; a.size = size; a.speed = speed; a.damage = damage; a.delay = 0f;
                a.survivorADRatio = survivorAD; a.survivorAPRatio = 0f; a.castSound = sound; a.ignoresCastMode = selfCast;
                a.marksTarget = false; a.detonatesMark = false; a.cooldownRefundOnHit = 0f;
                a.slowPct = 0f; a.stunMin = 0f; a.stunMax = 0f; a.centerRadius = 0f;
                a.castFromStart = false;
                more?.Invoke(a);
            });
        }

        private static AbilityDefinition[] BuildArmorerSkills() => new[]
        {
            ArmorerAbility("A_Q_Longsight", "Long Shot", AbilityShape.LinearSkillshot, 0.4f, 4f, 14.5f, 1.2f, 18.5f, 95f, 0.9f, "arm_longsight", false,
                a => a.projectileColor = ArsenalData.Colors[(int)ArsenalWeapon.Longsight]),
            ArmorerAbility("A_Q_Leech", "Barrage", AbilityShape.Barrage, 0f, 4f, ArsenalData.BarrageRange, 0f, 0f, 0f, 0.12f, "arm_leech", true),
            ArmorerAbility("A_Q_Anchor", "Shackle", AbilityShape.Shackle, 0.3f, 4.7f, 0f, 0f, 0f, 65f, 0.35f, "arm_anchor", true),
            ArmorerAbility("A_Q_Cinder", "Fan Fire", AbilityShape.ConeVolley, 0.4f, 3f, 6.5f, 0f, 0f, 35f, 0.5f, "arm_cinder", false,
                a => { a.coneAngle = 40f; a.castFromStart = true; }),
            ArmorerAbility("A_Q_Halo", "Sentry", AbilityShape.Sentry, 0.25f, 3.4f, 4.75f, 0.5f, 0f, 50f, 0.35f, "arm_halo"),
        };

        private static AbilityDefinition BuildSalvo() =>
            ArmorerAbility("A_R_Salvo", "Grand Salvo", AbilityShape.LinearSkillshot, 0.6f, 20f, 13f, 1.6f, 10f, 125f, 0.9f, "arm_salvo", false,
                a => { a.castFromStart = true; a.projectileColor = Palette.Hex(0xFFF0C8); });

        // ------------------------------------------------------------------ model

        private static Material GlowMat(string name, Shader lit, Color c, float glow)
        {
            Material m = LitMat(name, lit, 0xFFFFFF, 0.6f);
            m.SetColor("_BaseColor", c);
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", c * glow);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            EditorUtility.SetDirty(m);
            return m;
        }

        private static ArmorerBuild BuildArmorer(Transform parent, Transform world)
        {
            Shader lit = FindShader("Universal Render Pipeline/Lit");
            Material skin = LitMat("ArmorerSkin", lit, 0xB97F5A, 0.25f);
            Material shirt = LitMat("ArmorerShirt", lit, 0xD9CDB4, 0.15f);
            Material vest = LitMat("ArmorerVest", lit, 0x2F4A46, 0.2f);
            Material apron = LitMat("ArmorerApron", lit, 0x7A4028, 0.3f);
            Material trousers = LitMat("ArmorerTrousers", lit, 0x33363C, 0.15f);
            Material boots = LitMat("ArmorerBoots", lit, 0x2A2220, 0.3f);
            Material brass = LitMat("ArmorerBrass", lit, 0xB98B3E, 0.55f);
            Material steel = LitMat("ArmorerSteel", lit, 0x7C848C, 0.6f);
            Material hair = LitMat("ArmorerHair", lit, 0x9A4524, 0.15f);
            Material ink = LitMat("ArmorerInk", lit, 0x20232C, 0.1f);
            Material wood = LitMat("ArmorerWood", lit, 0x5B4030, 0.2f);
            var glow = new Material[ArsenalData.Count];
            for (int i = 0; i < glow.Length; i++) glow[i] = GlowMat("ArmorerGlow" + ArsenalData.Names[i], lit, ArsenalData.Colors[i], 1.6f);
            foreach (Material m in new[] { skin, shirt, vest, apron, trousers, boots, brass, steel, hair, ink, wood }) EditorUtility.SetDirty(m);

            var renderers = new List<Renderer>();
            GameObject Part(PrimitiveType type, string name, Transform p, Material mat, Vector3 pos, Vector3 scale, Vector3 euler = default, bool flash = true)
            {
                GameObject g = NewPrimitive(type, name, p, mat);
                g.transform.localPosition = pos;
                g.transform.localScale = scale;
                g.transform.localRotation = Quaternion.Euler(euler);
                if (flash) renderers.Add(g.GetComponent<MeshRenderer>());
                return g;
            }
            Transform Joint(string name, Transform p, Vector3 pos)
            {
                var j = new GameObject(name).transform;
                j.SetParent(p, false);
                j.localPosition = pos;
                return j;
            }

            Transform model = Joint("ArmorerModel", parent, Vector3.zero);
            model.localScale = Vector3.one * CharacterScale;
            Transform rig = Joint("Rig", model, Vector3.zero);
            Transform hips = Joint("Hips", rig, new Vector3(0f, 0.92f, 0f));
            Transform legL = Joint("LegL", hips, new Vector3(-0.1f, -0.03f, 0f)), kneeL = Joint("KneeL", legL, new Vector3(0f, -0.42f, 0f));
            Transform legR = Joint("LegR", hips, new Vector3(0.1f, -0.03f, 0f)), kneeR = Joint("KneeR", legR, new Vector3(0f, -0.42f, 0f));
            Transform spine = Joint("Spine", hips, new Vector3(0f, 0.06f, 0f));
            Transform neck = Joint("Neck", spine, new Vector3(0f, 0.54f, 0f));
            Transform armL = Joint("ArmL", spine, new Vector3(-0.27f, 0.47f, 0f)), elbowL = Joint("ElbowL", armL, new Vector3(0f, -0.29f, 0f));
            Transform armR = Joint("ArmR", spine, new Vector3(0.27f, 0.47f, 0f)), elbowR = Joint("ElbowR", armR, new Vector3(0f, -0.29f, 0f));

            // Legs and boots
            Part(PrimitiveType.Sphere, "Pelvis", hips, trousers, Vector3.zero, new Vector3(0.36f, 0.22f, 0.26f));
            foreach ((Transform leg, Transform knee, string s) in new[] { (legL, kneeL, "L"), (legR, kneeR, "R") })
            {
                Part(PrimitiveType.Capsule, "Thigh" + s, leg, trousers, new Vector3(0f, -0.21f, 0f), new Vector3(0.17f, 0.22f, 0.17f));
                Part(PrimitiveType.Capsule, "Shin" + s, knee, boots, new Vector3(0f, -0.2f, 0f), new Vector3(0.15f, 0.2f, 0.15f));
                Part(PrimitiveType.Capsule, "Boot" + s, knee, boots, new Vector3(0f, -0.43f, 0.04f), new Vector3(0.16f, 0.14f, 0.14f), new Vector3(90f, 0f, 0f));
                Part(PrimitiveType.Cylinder, "BootStrap" + s, knee, brass, new Vector3(0f, -0.1f, 0f), new Vector3(0.165f, 0.015f, 0.165f));
            }

            // Torso: vest, apron, tool belt
            Part(PrimitiveType.Capsule, "Torso", spine, vest, new Vector3(0f, 0.27f, 0f), new Vector3(0.43f, 0.27f, 0.29f));
            Part(PrimitiveType.Cube, "ApronBib", spine, apron, new Vector3(0f, 0.27f, 0.135f), new Vector3(0.26f, 0.3f, 0.05f));
            Part(PrimitiveType.Cube, "ApronSkirt", spine, apron, new Vector3(0f, -0.16f, 0.15f), new Vector3(0.36f, 0.42f, 0.045f), new Vector3(-6f, 0f, 0f));
            Part(PrimitiveType.Cube, "ApronPocket", spine, wood, new Vector3(0.05f, -0.13f, 0.18f), new Vector3(0.15f, 0.12f, 0.03f), new Vector3(-6f, 0f, 0f));
            Part(PrimitiveType.Cylinder, "Belt", spine, boots, new Vector3(0f, 0.04f, 0f), new Vector3(0.45f, 0.035f, 0.32f));
            Part(PrimitiveType.Cube, "Buckle", spine, brass, new Vector3(0f, 0.04f, 0.17f), new Vector3(0.085f, 0.075f, 0.03f));
            Part(PrimitiveType.Cube, "PouchL", spine, wood, new Vector3(-0.23f, -0.02f, 0.03f), new Vector3(0.09f, 0.13f, 0.13f));
            Part(PrimitiveType.Cylinder, "Hammer", spine, wood, new Vector3(0.245f, -0.09f, 0.02f), new Vector3(0.03f, 0.13f, 0.03f));
            Part(PrimitiveType.Cube, "HammerHead", spine, steel, new Vector3(0.245f, 0.045f, 0.02f), new Vector3(0.05f, 0.055f, 0.13f));

            // Tool rack on the back
            Part(PrimitiveType.Cube, "RackFrame", spine, wood, new Vector3(0f, 0.33f, -0.19f), new Vector3(0.36f, 0.4f, 0.06f));
            Part(PrimitiveType.Cylinder, "RackRodA", spine, steel, new Vector3(-0.09f, 0.45f, -0.245f), new Vector3(0.045f, 0.36f, 0.045f), new Vector3(0f, 0f, 24f));
            Part(PrimitiveType.Cylinder, "RackRodB", spine, brass, new Vector3(0.09f, 0.45f, -0.245f), new Vector3(0.045f, 0.36f, 0.045f), new Vector3(0f, 0f, -24f));
            Part(PrimitiveType.Cylinder, "RackRoll", spine, apron, new Vector3(0f, 0.1f, -0.22f), new Vector3(0.13f, 0.21f, 0.13f), new Vector3(0f, 0f, 90f));

            // Head: goggles and top-knot
            Part(PrimitiveType.Sphere, "Head", neck, skin, new Vector3(0f, 0.15f, 0f), new Vector3(0.25f, 0.27f, 0.25f));
            Part(PrimitiveType.Sphere, "EyeL", neck, ink, new Vector3(-0.05f, 0.15f, 0.115f), Vector3.one * 0.034f);
            Part(PrimitiveType.Sphere, "EyeR", neck, ink, new Vector3(0.05f, 0.15f, 0.115f), Vector3.one * 0.034f);
            Part(PrimitiveType.Sphere, "Hair", neck, hair, new Vector3(0f, 0.2f, -0.03f), new Vector3(0.275f, 0.22f, 0.265f));
            Part(PrimitiveType.Sphere, "TopKnot", neck, hair, new Vector3(0f, 0.35f, -0.05f), new Vector3(0.13f, 0.12f, 0.13f));
            Part(PrimitiveType.Cylinder, "KnotBand", neck, brass, new Vector3(0f, 0.3f, -0.045f), new Vector3(0.085f, 0.012f, 0.085f));
            Part(PrimitiveType.Cylinder, "GoggleStrap", neck, boots, new Vector3(0f, 0.225f, 0f), new Vector3(0.272f, 0.018f, 0.272f), new Vector3(-8f, 0f, 0f));
            foreach (float x in new[] { -0.055f, 0.055f })
            {
                Part(PrimitiveType.Cylinder, "GoggleRim", neck, brass, new Vector3(x, 0.235f, 0.125f), new Vector3(0.09f, 0.02f, 0.09f), new Vector3(78f, 0f, 0f));
                Part(PrimitiveType.Cylinder, "GoggleGlass", neck, glow[(int)ArsenalWeapon.Halo], new Vector3(x, 0.237f, 0.137f), new Vector3(0.064f, 0.016f, 0.064f), new Vector3(78f, 0f, 0f), false);
            }

            // Arms: rolled sleeves, work gloves
            foreach ((Transform arm, Transform elbow, string s) in new[] { (armL, elbowL, "L"), (armR, elbowR, "R") })
            {
                Part(PrimitiveType.Sphere, "Shoulder" + s, arm, shirt, new Vector3(0f, 0.01f, 0f), new Vector3(0.18f, 0.16f, 0.18f));
                Part(PrimitiveType.Capsule, "Upper" + s, arm, shirt, new Vector3(0f, -0.14f, 0f), new Vector3(0.135f, 0.15f, 0.135f));
                Part(PrimitiveType.Cylinder, "Roll" + s, elbow, shirt, new Vector3(0f, -0.02f, 0f), new Vector3(0.15f, 0.03f, 0.15f));
                Part(PrimitiveType.Capsule, "Fore" + s, elbow, skin, new Vector3(0f, -0.13f, 0f), new Vector3(0.105f, 0.14f, 0.105f));
                Part(PrimitiveType.Cylinder, "Glove" + s, elbow, apron, new Vector3(0f, -0.23f, 0f), new Vector3(0.125f, 0.045f, 0.125f));
                Part(PrimitiveType.Sphere, "Hand" + s, elbow, apron, new Vector3(0f, -0.3f, 0f), new Vector3(0.11f, 0.12f, 0.11f));
            }

            // Weapons: built along the forearm (-Y), so a raised arm aims them forward.
            GameObject[] Weapons(Transform hand, float scale)
            {
                var set = new GameObject[ArsenalData.Count];
                Transform New(ArsenalWeapon w)
                {
                    Transform t = Joint(ArsenalData.Names[(int)w], hand, new Vector3(0f, -0.31f, 0.03f));
                    t.localScale = Vector3.one * scale;
                    set[(int)w] = t.gameObject;
                    return t;
                }
                Transform g = New(ArsenalWeapon.Longsight);
                Material c = glow[(int)ArsenalWeapon.Longsight];
                Part(PrimitiveType.Cube, "Stock", g, wood, new Vector3(0f, 0.16f, 0.01f), new Vector3(0.06f, 0.3f, 0.09f), default, false);
                Part(PrimitiveType.Cube, "Body", g, steel, new Vector3(0f, -0.08f, 0.02f), new Vector3(0.065f, 0.26f, 0.085f), default, false);
                Part(PrimitiveType.Cylinder, "Barrel", g, brass, new Vector3(0f, -0.52f, 0.03f), new Vector3(0.042f, 0.34f, 0.042f), default, false);
                Part(PrimitiveType.Cylinder, "Scope", g, brass, new Vector3(0f, -0.1f, 0.095f), new Vector3(0.05f, 0.11f, 0.05f), default, false);
                Part(PrimitiveType.Sphere, "Lens", g, c, new Vector3(0f, -0.215f, 0.095f), Vector3.one * 0.05f, default, false);

                g = New(ArsenalWeapon.Leech);
                c = glow[(int)ArsenalWeapon.Leech];
                Part(PrimitiveType.Cube, "Body", g, steel, new Vector3(0f, -0.06f, 0.02f), new Vector3(0.09f, 0.2f, 0.08f), default, false);
                Part(PrimitiveType.Capsule, "Vial", g, c, new Vector3(0f, -0.06f, 0.09f), new Vector3(0.065f, 0.085f, 0.065f), default, false);
                Part(PrimitiveType.Cylinder, "NeedleA", g, brass, new Vector3(-0.03f, -0.29f, 0.02f), new Vector3(0.016f, 0.15f, 0.016f), default, false);
                Part(PrimitiveType.Cylinder, "NeedleB", g, brass, new Vector3(0.03f, -0.29f, 0.02f), new Vector3(0.016f, 0.15f, 0.016f), default, false);

                g = New(ArsenalWeapon.Anchor);
                c = glow[(int)ArsenalWeapon.Anchor];
                Part(PrimitiveType.Cylinder, "Tube", g, steel, new Vector3(0f, -0.16f, 0.02f), new Vector3(0.15f, 0.22f, 0.15f), default, false);
                Part(PrimitiveType.Cylinder, "RimA", g, brass, new Vector3(0f, -0.36f, 0.02f), new Vector3(0.19f, 0.03f, 0.19f), default, false);
                Part(PrimitiveType.Cylinder, "RimB", g, brass, new Vector3(0f, 0.02f, 0.02f), new Vector3(0.17f, 0.03f, 0.17f), default, false);
                Part(PrimitiveType.Sphere, "Weight", g, c, new Vector3(0f, -0.4f, 0.02f), Vector3.one * 0.14f, default, false);

                g = New(ArsenalWeapon.Cinder);
                c = glow[(int)ArsenalWeapon.Cinder];
                Part(PrimitiveType.Cylinder, "Tank", g, brass, new Vector3(0f, -0.02f, 0.03f), new Vector3(0.12f, 0.11f, 0.12f), default, false);
                Part(PrimitiveType.Cylinder, "Pipe", g, steel, new Vector3(0f, -0.23f, 0.03f), new Vector3(0.055f, 0.13f, 0.055f), default, false);
                Part(PrimitiveType.Cylinder, "Nozzle", g, steel, new Vector3(0f, -0.38f, 0.03f), new Vector3(0.13f, 0.035f, 0.13f), default, false);
                Part(PrimitiveType.Sphere, "Ember", g, c, new Vector3(0f, -0.42f, 0.03f), new Vector3(0.1f, 0.08f, 0.1f), default, false);

                g = New(ArsenalWeapon.Halo);
                c = glow[(int)ArsenalWeapon.Halo];
                Part(PrimitiveType.Cylinder, "Edge", g, c, new Vector3(0f, -0.2f, 0.02f), new Vector3(0.46f, 0.012f, 0.46f), new Vector3(0f, 0f, 90f), false);
                Part(PrimitiveType.Cylinder, "Plate", g, steel, new Vector3(0f, -0.2f, 0.02f), new Vector3(0.38f, 0.02f, 0.38f), new Vector3(0f, 0f, 90f), false);
                Part(PrimitiveType.Cylinder, "Hub", g, brass, new Vector3(0f, -0.2f, 0.02f), new Vector3(0.13f, 0.035f, 0.13f), new Vector3(0f, 0f, 90f), false);
                return set;
            }

            var build = new ArmorerBuild { main = Weapons(elbowR, 1f), off = Weapons(elbowL, 0.8f), sentries = new Transform[3] };
            for (int i = 0; i < ArsenalData.Count; i++)
            {
                build.main[i].SetActive(i == (int)ArsenalWeapon.Longsight);
                build.off[i].SetActive(i == (int)ArsenalWeapon.Leech);
            }

            // Sentries: a small tripod with a lamp head, kept hidden in the arena until one is deployed.
            for (int i = 0; i < build.sentries.Length; i++)
            {
                Transform t = Joint("ArmorerSentry" + i, world, Vector3.zero);
                for (int k = 0; k < 3; k++)
                    Part(PrimitiveType.Cylinder, "Leg" + k, Joint("LegPivot" + k, t, new Vector3(0f, 0.75f, 0f)), wood, new Vector3(0f, -0.36f, 0.16f), new Vector3(0.05f, 0.4f, 0.05f), new Vector3(-24f, 0f, 0f), false).transform.parent.localRotation = Quaternion.Euler(0f, k * 120f, 0f);
                Part(PrimitiveType.Cylinder, "Base", t, brass, new Vector3(0f, 0.78f, 0f), new Vector3(0.3f, 0.05f, 0.3f), default, false);
                Part(PrimitiveType.Sphere, "Lamp", t, glow[(int)ArsenalWeapon.Halo], new Vector3(0f, 1f, 0f), Vector3.one * 0.32f, default, false);
                Part(PrimitiveType.Cylinder, "Barrel", t, steel, new Vector3(0f, 1f, 0.28f), new Vector3(0.1f, 0.2f, 0.1f), new Vector3(90f, 0f, 0f), false);
                t.gameObject.SetActive(false);
                build.sentries[i] = t;
            }

            var anim = model.gameObject.AddComponent<CharacterAnimator>();
            anim.rigRoot = rig;
            anim.hips = hips; anim.spine = spine; anim.neck = neck;
            anim.legL = legL; anim.kneeL = kneeL; anim.legR = legR; anim.kneeR = kneeR;
            anim.armL = armL; anim.elbowL = elbowL; anim.armR = armR; anim.elbowR = elbowR;
            build.body = new CharacterBuild { model = model, animator = anim, flashRenderers = renderers.ToArray() };
            return build;
        }
    }
}
