using System;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    public enum RiftEnemyKind { Cinderling, Scribe, Pilgrim, Bindweaver, AnchorGuard, Quillrunner, CoilTotem, DawnMender, VelvetShade, AshVessel, StormWarden }
    public enum RiftBossKind { EmberColossus, ChoirEngine, IronComet, PrismRegent, HollowMatriarch }
    public enum RiftSpell { Binding, Hook, Spear, Zap, TwinBind, Charm, Blast, Shock, Soil, Beam }

    public sealed class RiftEnemySpec
    {
        public readonly string name;
        public readonly float hp, damage, speed, scale, cost;
        public readonly int xp;
        public readonly Color color;
        public RiftEnemySpec(string name, float hp, float damage, float speed, float scale, float cost, int xp, Color color)
        { this.name = name; this.hp = hp; this.damage = damage; this.speed = speed; this.scale = scale; this.cost = cost; this.xp = xp; this.color = color; }
    }

    /// <summary>Original identities. The training geometry is specified separately from PvE damage.</summary>
    public static class RiftEncounters
    {
        public static readonly RiftEnemySpec[] Enemies =
        {
            new RiftEnemySpec("Cinderling", 55, 18, 2.35f, .7f, 1, 1, new Color(1,.35f,.12f)),
            new RiftEnemySpec("Shard Scribe", 160, 36, 2.4f, 1, 3, 4, new Color(.4f,.65f,1)),
            new RiftEnemySpec("Iron Pilgrim", 320, 42, 2.5f, 1.15f, 5, 8, new Color(.6f,.62f,.65f)),
            new RiftEnemySpec("Bindweaver", 155, 30, 2.25f, .95f, 4, 6, new Color(.6f,.25f,.9f)),
            new RiftEnemySpec("Anchor Guard", 510, 40, 1.65f, 1.3f, 7, 12, new Color(.2f,.6f,.7f)),
            new RiftEnemySpec("Quillrunner", 70, 22, 3.1f, .65f, 2, 3, new Color(.75f,.9f,.25f)),
            new RiftEnemySpec("Coil Totem", 240, 38, 0, 1.1f, 5, 8, new Color(1,.6f,.1f)),
            new RiftEnemySpec("Dawn Mender", 190, 28, 2.2f, 1, 6, 10, new Color(.3f,1,.6f)),
            new RiftEnemySpec("Velvet Shade", 180, 34, 2.8f, .9f, 6, 10, new Color(1,.35f,.65f)),
            new RiftEnemySpec("Ash Vessel", 100, 32, 2.9f, .85f, 3, 5, new Color(1,.85f,.35f)),
            new RiftEnemySpec("Storm Warden", 260, 35, 2.1f, 1.15f, 6, 10, new Color(.25f,.9f,1))
        };
        public static readonly string[] BossNames = { "Ember Colossus", "Choir Engine", "Iron Comet", "Prism Regent", "Hollow Matriarch" };
        public static float BossTime(int index, float finalTime) => finalTime * (index + 1) / 5f;
    }

    /// <summary>Seeded unlock deck, changing three-kind waves, and bounded threat credit.</summary>
    public sealed class RiftDirector
    {
        private readonly System.Random random;
        public readonly int[] UnlockOrder = new int[RiftEncounters.Enemies.Length];
        public readonly int[] BossOrder = new int[5];
        public readonly int[] Wave = new int[3];
        private int waveIndex = -1;
        public float Budget { get; private set; }
        public int Unlocked { get; private set; }
        public RiftDirector(int seed)
        {
            random = new System.Random(seed);
            for (int i = 0; i < UnlockOrder.Length; i++) UnlockOrder[i] = i;
            Shuffle(UnlockOrder);
            for (int i = 0; i < BossOrder.Length; i++) BossOrder[i] = i;
            Shuffle(BossOrder);
        }
        private void Shuffle(int[] deck)
        {
            for (int i = deck.Length - 1; i > 0; i--) { int j = random.Next(i + 1); int a = deck[i]; deck[i] = deck[j]; deck[j] = a; }
        }
        public void Tick(float dt, float seconds, int level, int itemCount, bool boss)
        {
            int previousUnlocked = Unlocked;
            Unlocked = Math.Min(UnlockOrder.Length, 2 + (int)(seconds / 65f));
            int index = (int)(seconds / 30f);
            if (index != waveIndex || previousUnlocked != Unlocked)
            {
                waveIndex = index;
                // Sample without replacement until the available deck is exhausted.
                int a = random.Next(Unlocked), b = random.Next(Unlocked - 1);
                if (b >= a) b++;
                Wave[0] = UnlockOrder[a]; Wave[1] = UnlockOrder[b];
                int c = Unlocked > 2 ? random.Next(Unlocked - 2) : a;
                if (Unlocked > 2) { int low = Math.Min(a,b), high = Math.Max(a,b); if (c >= low) c++; if (c >= high) c++; }
                Wave[2] = UnlockOrder[c];
            }
            float power = Math.Min(2f, level * .025f + itemCount * .12f);
            Budget = Math.Min(32f, Budget + Math.Max(0,dt) * (1.8f + seconds / 300f + power) * (boss ? .3f : 1f));
        }
        public int NextAffordable()
        {
            int start = random.Next(Wave.Length);
            for (int i = 0; i < Wave.Length; i++)
            {
                int kind = Wave[(start + i) % Wave.Length];
                float cost = RiftEncounters.Enemies[kind].cost;
                if (Budget < cost) continue;
                Budget -= cost; return kind;
            }
            return -1;
        }
        public void Burst() { Budget = Math.Min(32f, Budget + 22f); }
    }
}
