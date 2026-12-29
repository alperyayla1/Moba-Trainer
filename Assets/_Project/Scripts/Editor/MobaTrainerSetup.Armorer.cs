using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEngine;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// The Armorer (five-weapon marksman): black hair, white skin, choker and headphones, a black tank top under a slim
    /// slate jacket, baggy cargos; the weapons are moonstone blades. The body is
    /// the owner's Tripo Studio character, reworked in Blender like the weapons and the sentry (Design Preview/Heroes). Both
    /// hands hold a weapon; ArsenalKit shows the right one of the five in each.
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

        // ------------------------------------------------------------------ model

        /// <summary>Ground speed of the Walk clip in Blender units (printed by build_armorer.py). Any other value makes the feet slide.</summary>
        private const float ArmorerWalkSpeed = 2.3454f;

        /// <summary>Drawn larger than the other heroes so the dark outfit stays readable from the game camera.</summary>
        private const float ArmorerSize = 1.25f;
        private const float MainWeaponScale = 1.15f, OffWeaponScale = 0.95f, SentryScale = 1.5f;

        private static ArmorerBuild BuildArmorer(Transform parent, Transform world)
        {
            var build = new ArmorerBuild { main = new GameObject[0], off = new GameObject[0], sentries = new Transform[0] };
            build.body = BuildBlenderHero(parent, "Armorer", ArmorerWalkSpeed, new[] { "LongShot" }, null, ArmorerSize);
            string dir = HeroArtDir + "Armorer/";
            var gear = ImportModel(dir + "ArmorerWeapons.fbx", false) != null ? AssetDatabase.LoadAssetAtPath<GameObject>(dir + "ArmorerWeapons.fbx") : null;
            if (build.body == null || gear == null)
            {
                Debug.LogWarning("[MOBA Trainer] The Armorer's model files are missing: using the simple Wayfarer model.");
                if (build.body == null) build.body = BuildCharacter(parent, PlayerLook, false);
                return build;
            }
            Material mat = AtlasMaterial("HeroArmorerWeapons", dir, "ArmorerWeapons_BaseColor.png", "ArmorerWeapons", 2f);

            // The rifle's barrel is its long side: tells which way the weapons point after the import.
            Transform rifle = FindDeep(gear.transform, ArsenalData.Names[(int)ArsenalWeapon.Longsight]);
            bool backwards = gear.transform.InverseTransformPoint(rifle.TransformPoint(rifle.GetComponent<MeshFilter>().sharedMesh.bounds.center)).z < 0f;
            Transform Gear(string name, Transform holder)
            {
                var g = (GameObject)Object.Instantiate(FindDeep(gear.transform, name).gameObject);
                g.name = name + "Mesh";
                g.transform.SetParent(holder, false);
                if (backwards) g.transform.localRotation = Quaternion.Euler(0f, 180f, 0f) * g.transform.localRotation;
                g.GetComponent<MeshRenderer>().sharedMaterial = mat;
                return g.transform;
            }

            // Hold the weapons in the barrage pose, where both hands point forward (0.09 inwards), so they line up with the hands.
            Transform model = build.body.model, body = FindDeep(model, "Armorer");
            AnimationClip barrage = null, idle = null;
            foreach (Object o in AssetDatabase.LoadAllAssetsAtPath(dir + "Armorer.fbx"))
                if (o is AnimationClip c) { if (c.name == "Barrage") barrage = c; else if (c.name == "Idle") idle = c; }
            barrage.SampleAnimation(body.gameObject, 0f);
            GameObject[] Weapons(string socketName, float inwards, float size)
            {
                Transform socket = FindDeep(body, socketName);
                var set = new GameObject[ArsenalData.Count];
                for (int i = 0; i < set.Length; i++)
                {
                    var holder = new GameObject(ArsenalData.Names[i]).transform;
                    holder.SetParent(socket, false);
                    holder.rotation = model.rotation * Quaternion.LookRotation(new Vector3(inwards, 0.02f, 1f), Vector3.up);
                    holder.localScale = Vector3.one * (size * ArmorerSize * HeroHeight / BlenderHeroHeight * model.lossyScale.x / socket.lossyScale.x);
                    Gear(ArsenalData.Names[i], holder);
                    set[i] = holder.gameObject;
                }
                return set;
            }
            build.main = Weapons("Socket.R", -0.09f, MainWeaponScale);
            build.off = Weapons("Socket.L", 0.09f, OffWeaponScale);
            idle.SampleAnimation(body.gameObject, 0f);
            for (int i = 0; i < ArsenalData.Count; i++)
            {
                build.main[i].SetActive(i == (int)ArsenalWeapon.Longsight);
                build.off[i].SetActive(i == (int)ArsenalWeapon.Leech);
            }

            // Sentries stay hidden in the arena until one is deployed.
            build.sentries = new Transform[3];
            for (int i = 0; i < build.sentries.Length; i++)
            {
                Transform t = new GameObject("ArmorerSentry" + i).transform;
                t.SetParent(world, false);
                t.localScale = Vector3.one * SentryScale;
                Gear("Sentry", t);
                t.gameObject.SetActive(false);
                build.sentries[i] = t;
            }
            return build;
        }
    }
}
