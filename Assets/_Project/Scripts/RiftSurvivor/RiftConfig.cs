using System;
using System.Collections.Generic;
using MobaTrainer.ExtremeSurvivor;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Independent pacing and reward rules; never edits the Extreme Survivor asset.</summary>
    [CreateAssetMenu(menuName = "MOBA Trainer/Starfall Circuit Config", fileName = "RiftConfig")]
    public sealed class RiftConfig : ScriptableObject
    {
        public float runSeconds = 1080f;
        public int enemyCapacity = 72;
        public int gemCapacity = 512;
        public int weaponSlots = 4;
        public int supportSlots = 8;
        public int rerolls = 3;
        public int banishes = 3;
        public float pickupRadius = 1.6f;
        public float itemInterval = 90f;
        public int maxLevel = 50;
        public float spawnMinRadius = 14f, spawnMaxRadius = 19f;
        public int seed; // 0 = a fresh seed on every run; nonzero = reproducible encounter deck.
        public List<SurvivorEnemyTier> encounters = DefaultEncounters();
        public RiftXpReward[] xpRewards =
        {
            new RiftXpReward { kind = SurvivorEnemyKind.Swarm, xp = 1 },
            new RiftXpReward { kind = SurvivorEnemyKind.RedOrb, xp = 4 },
            new RiftXpReward { kind = SurvivorEnemyKind.Melee, xp = 8 }
        };

        /// <summary>Configurable drop values, with a safe default for future enemy kinds.</summary>
        public int XpFor(SurvivorEnemyKind kind)
        {
            if (xpRewards != null)
                foreach (RiftXpReward reward in xpRewards) if (reward != null && reward.kind == kind) return Mathf.Max(1, reward.xp);
            return 4;
        }

        /// <summary>XP to leave the current level. Overflow is retained across choices.</summary>
        public static int XpRequired(int level) => 8 + 3 * level + level * level / 8;

        /// <summary>Creates run-owned combat data, including a deliberately denser R1 swarm.</summary>
        public SurvivorConfig CreateCombatConfig()
        {
            var c = CreateInstance<SurvivorConfig>();
            c.dataVersion = SurvivorConfig.CurrentDataVersion;
            c.runLength = Mathf.Max(60f, runSeconds);
            c.itemSlots = 4;
            c.maxAliveTotal = Mathf.Clamp(enemyCapacity, 8, 128);
            c.playerRegenPerSecond = 1.5f;
            c.healthRampPerMinute = 0.12f;
            c.spawnRampPerMinute = 0.12f;
            c.tiers.Clear();
            if (encounters != null)
                foreach (SurvivorEnemyTier tier in encounters) if (tier != null && tier.maxAlive > 0) c.tiers.Add(tier);
            if (c.tiers.Count == 0) c.tiers = DefaultEncounters();
            return c;
        }

        private static List<SurvivorEnemyTier> DefaultEncounters() => new List<SurvivorEnemyTier>
        {
            new SurvivorEnemyTier { name = "Cinderling", kind = SurvivorEnemyKind.Swarm, health = 55f, damage = 18f, moveSpeed = 2.35f, scale = 0.7f, spawnInterval = 1.8f, groupSize = 2f, groupPerMinute = 0.3f, maxAlive = 60 },
            new SurvivorEnemyTier { name = "Shard Scribe", kind = SurvivorEnemyKind.RedOrb, unlockTime = 75f, health = 160f, damage = 45f, moveSpeed = 2.4f, spawnInterval = 9f, maxAlive = 8 },
            new SurvivorEnemyTier { name = "Iron Pilgrim", kind = SurvivorEnemyKind.Melee, unlockTime = 180f, health = 320f, damage = 55f, moveSpeed = 2.5f, spawnInterval = 14f, maxAlive = 4 }
        };
    }

    /// <summary>R2 encounter rewards can change independently from health, damage and visuals.</summary>
    [Serializable]
    public sealed class RiftXpReward
    {
        public SurvivorEnemyKind kind;
        public int xp = 1;
    }

    /// <summary>Shared presentation and time-based item rarity, separate from augment level.</summary>
    public enum RiftRarity { Silver, Gold, Prismatic }

    /// <summary>Pure reward math, also usable by the R2 chest and event directors.</summary>
    public static class RiftRewards
    {
        public static float StatMultiplier(RiftRarity rarity) => rarity == RiftRarity.Prismatic ? 1.9f : rarity == RiftRarity.Gold ? 1.4f : 1f;
        public static Color Color(RiftRarity rarity) => rarity == RiftRarity.Prismatic ? new Color(0.77f, 0.5f, 1f) : rarity == RiftRarity.Gold ? new Color(1f, 0.76f, 0.3f) : new Color(0.7f, 0.81f, 0.88f);
        public static void Chances(float seconds, float luck, out float gold, out float prismatic)
        {
            float t = Mathf.Clamp01(seconds / 600f);
            gold = Mathf.Lerp(0.22f, 0.42f, t);
            prismatic = Mathf.Clamp(0.03f + 0.15f * t + luck, 0f, 0.35f);
        }
        public static RiftRarity Roll(float seconds, float luck)
        {
            Chances(seconds, luck, out float gold, out float prism);
            float roll = UnityEngine.Random.value;
            return roll < prism ? RiftRarity.Prismatic : roll < prism + gold ? RiftRarity.Gold : RiftRarity.Silver;
        }
    }
}
