using MobaTrainer.Core;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>The Armorer's five weapons. The order is also the starting order: main, off-hand, then the rack.</summary>
    public enum ArsenalWeapon { Longsight = 0, Leech = 1, Anchor = 2, Cinder = 3, Halo = 4 }

    /// <summary>
    /// Every name, colour and number of the Armorer's weapons that is not on an ability asset.
    /// Scale: 1 unit = 100 MOBA units. Level-scaled reference values use the level 3 step (second rank), the
    /// same stage as the other heroes' kits. The drills run at 2x attack speed, which counts as +100% bonus
    /// attack speed wherever a rule scales with it (barrage shots, disc return, sentry rate).
    /// Damage is tuned so that a full rotation on one target does about as much as the Wayfarer's.
    /// </summary>
    public static class ArsenalData
    {
        public const int Count = 5;

        /// <summary>Soft sound of each weapon's basic attack (Resources/SFX).</summary>
        public static readonly string[] AttackSounds = { "atk_longsight", "atk_leech", "atk_anchor", "atk_cinder", "atk_halo" };
        public static readonly string[] Names = { "Longsight", "Leech", "Anchor", "Cinder", "Halo" };
        public static readonly Color[] Colors =
        {
            Palette.Hex(0x4E9C8A),   // Longsight: soft green
            Palette.Hex(0xD6404F),   // Leech: blood red
            Palette.Hex(0x8C72D6),   // Anchor: violet
            Palette.Hex(0x5FA8E6),   // Cinder: blue fire
            Palette.Hex(0xE6EAF2),   // Halo: moon white
        };

        // --- ammo ---------------------------------------------------------------
        public const int MaxCharge = 20, SkillCost = 10, LowCharge = 5;
        public const float AssembleTime = 1f, FreshSkillCooldown = 1.5f;

        // --- attacks ------------------------------------------------------------
        public const float ReferenceAttackSpeed = 0.665f;
        public static readonly float[] ShotSpeed = { 30f, 0f, 15f, 17f, 0f };   // 0: instant / disc
        public const float LongsightBonusRange = 1f;

        public const float MarkDuration = 4.5f, MarkBonus = 30f, MarkRange = 18f, MarkShotSpeed = 45f;

        public const float LeechHealAttack = 0.08f, LeechHealSkill = 0.20f, LeechShieldBase = 25f, LeechShieldMaxHp = 0.06f, LeechShieldTime = 30f;

        public const float AnchorSlow = 0.30f, AnchorSlowEnd = 0.15f, AnchorSlowTime = 2.5f, AnchorSlowDecay = 0.7f;

        public const float CinderPrimary = 1.10f, CinderSplash = 0.81f, SplashLength = 4f, SplashAngle = 40f;
        public const int SplashBolts = 4;

        // The disc has to come back before the next throw: next to the target that is almost three times the normal
        // attack rate, at full range it is slower than normal.
        public const float HaloWindupScale = 10.67f / 15.333f, HaloLinger = 0.08f, HaloSpeedNear = 50f, HaloSpeedFar = 17f;
        public const float HaloReturn = 4.5f, HaloReturnPerBonusAS = 7.5f, HaloStackTime = 5f;
        public const int HaloMaxStacks = 20;
        /// <summary>Bonus damage of a Halo attack by number of extra discs held.</summary>
        public static readonly float[] HaloBonus =
        {
            0f, 0.16f, 0.305f, 0.435f, 0.55f, 0.65f, 0.735f, 0.805f, 0.86f, 0.91f, 0.96f,
            1.01f, 1.06f, 1.11f, 1.16f, 1.21f, 1.26f, 1.31f, 1.36f, 1.41f, 1.46f,
        };

        // --- skills -------------------------------------------------------------
        public const float BarrageTime = 1.75f, BarrageMoveSpeed = 1.25f, BarrageRange = 5.5f, BarrageOrderRange = 4.1f, BarrageDamage = 0.45f;
        /// <summary>Barrage shots trigger on-hit effects (items) at this strength.</summary>
        public const float BarrageOnHit = 0.25f;
        public const int BarrageShots = 6, BarrageShotsPerBonusAS = 2;
        public const float ShackleTime = 1f;
        public const float VolleyDelay = 0.25f;
        public const float SentryArm = 0.35f, SentryIdle = 20f, SentryActive = 4f, SentryRange = 5f, SentryAttackSpeed = 0.64f;

        public static float BonusAttackSpeed(float attacksPerSecond) => Mathf.Max(0f, attacksPerSecond / ReferenceAttackSpeed - 1f);

        // --- combos -------------------------------------------------------------
        public struct Combo
        {
            public string name;
            public ArsenalWeapon main;
            public int off;          // -1 = any off-hand
            public string steps;     // Q W = keys, A = attack; extra attacks in between are fine
        }

        /// <summary>Weapon-pair combos the kit recognises (the HUD names them when you finish one).</summary>
        public static readonly Combo[] Combos =
        {
            new Combo { name = "Ember Draw",    main = ArsenalWeapon.Cinder,    off = (int)ArsenalWeapon.Leech,     steps = "QWQ" },
            new Combo { name = "Crowd Lock",    main = ArsenalWeapon.Cinder,    off = (int)ArsenalWeapon.Anchor,    steps = "QWQWA" },
            new Combo { name = "Sentry Kite",   main = ArsenalWeapon.Halo,      off = (int)ArsenalWeapon.Longsight, steps = "QAWAAAQ" },
            new Combo { name = "Disc Storm",    main = ArsenalWeapon.Halo,      off = (int)ArsenalWeapon.Leech,     steps = "QWQWA" },
            new Combo { name = "Falling Chain", main = ArsenalWeapon.Anchor,    off = (int)ArsenalWeapon.Longsight, steps = "AQWQAA" },
            new Combo { name = "Long Hook",     main = ArsenalWeapon.Longsight, off = (int)ArsenalWeapon.Anchor,    steps = "QWAQWA" },
            new Combo { name = "Spotter",       main = ArsenalWeapon.Longsight, off = -1,                           steps = "QAA" },
        };
        public const float ComboStepTime = 4f;
    }
}
