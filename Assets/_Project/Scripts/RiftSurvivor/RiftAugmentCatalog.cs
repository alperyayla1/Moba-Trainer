namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Stable effect IDs; append new powers before Recovery to preserve existing power IDs.</summary>
    public enum RiftEffect
    {
        Returner, Satellites, Halo, Lightning, Mines, Needle, Rain, Pulse,
        Magnet, Scholar, Haste, Force, Reach, Vitality, Mending, Stride, Focus, Harvest, Fortune, Reserve,
        ItemHaste, ItemPower, EdgePower, VeilHaste, VeilPulse, Arsenal, Plating, Alchemy, Battery, Triad,
        NovaKey, GatherKey,
        ReturnerEvolution, SatelliteEvolution, HaloEvolution, LightningEvolution,
        Recovery
    }

    /// <summary>Immutable code-defined augment data; no per-frame ScriptableObject creation.</summary>
    public sealed class RiftAugment
    {
        public readonly RiftEffect effect;
        public readonly string name, glyph, description;
        public readonly RiftRarity rarity;
        public readonly int maxLevel;
        public bool Weapon => effect <= RiftEffect.Pulse;
        public bool Evolution => effect >= RiftEffect.ReturnerEvolution && effect <= RiftEffect.LightningEvolution;

        public RiftAugment(RiftEffect effect, string name, string glyph, RiftRarity rarity, int maxLevel, string description)
        {
            this.effect = effect; this.name = name; this.glyph = glyph;
            this.rarity = rarity; this.maxLevel = maxLevel; this.description = description;
        }
    }

    /// <summary>Numeric weapon data, indexed by the eight stable weapon effect IDs.</summary>
    public readonly struct RiftWeaponStats
    {
        public readonly float interval, baseDamage, damagePerLevel, radius, radiusPerLevel;
        public RiftWeaponStats(float interval, float baseDamage, float damagePerLevel, float radius, float radiusPerLevel = 0f)
        {
            this.interval = interval; this.baseDamage = baseDamage; this.damagePerLevel = damagePerLevel;
            this.radius = radius; this.radiusPerLevel = radiusPerLevel;
        }
        public float Damage(int level) => baseDamage + damagePerLevel * level;
        public float Radius(int level) => radius + radiusPerLevel * level;
    }

    /// <summary>All original powers and recipes. Level-specific numbers are shown on offer tooltips.</summary>
    public static class RiftAugmentCatalog
    {
        private const RiftRarity S = RiftRarity.Silver, G = RiftRarity.Gold, P = RiftRarity.Prismatic;
        public static readonly RiftWeaponStats[] Weapons =
        {
            new RiftWeaponStats(3.2f, 24f, 12f, 0.28f),
            new RiftWeaponStats(0.65f, 10f, 6f, 0.35f),
            new RiftWeaponStats(0.8f, 8f, 5f, 1.8f, 0.15f),
            new RiftWeaponStats(3f, 22f, 10f, 4f),
            new RiftWeaponStats(2.5f, 35f, 15f, 1.7f),
            new RiftWeaponStats(1.4f, 18f, 9f, 0.28f),
            new RiftWeaponStats(3.8f, 40f, 20f, 1.6f),
            new RiftWeaponStats(4f, 30f, 15f, 3f)
        };
        public static readonly RiftAugment[] All =
        {
            new RiftAugment(RiftEffect.Returner, "Foldwing", "FW", S, 5, "A blade flies 6 units out and returns to you. One hit per enemy on each leg. Every 3.2 s: 24 + 12 per level damage. Evolution: level 5 + a Spellblade item."),
            new RiftAugment(RiftEffect.Satellites, "Glass Moons", "GM", S, 5, "1 + level moons orbit at radius 2.1. Contact every 0.65 s deals 10 + 6 per level damage per moon. Evolution: level 5 + an Annul item."),
            new RiftAugment(RiftEffect.Halo, "Warm Horizon", "WH", S, 5, "Every 0.8 s, damage enemies in radius 1.8 + 0.15 per level for 8 + 5 per level. Evolution: level 5 + an item with at least 200 base HP."),
            new RiftAugment(RiftEffect.Lightning, "Copper Thread", "CT", G, 5, "Every 3 s, chain through 2 + level different enemies within 4 units per hop. Each takes 22 + 10 per level. Evolution: level 5 + an AP item."),
            new RiftAugment(RiftEffect.Mines, "Seed Charges", "SC", S, 5, "Every 2.5 s leave a mine. Arms in 0.6 s, triggers within 1 unit, expires after 8 s. Blast radius 1.7: 35 + 15 per level damage."),
            new RiftAugment(RiftEffect.Needle, "Northpin", "NP", S, 5, "Every 1.4 s fire a piercing needle at the nearest enemy within 9 units. 18 + 9 per level damage; each target is hit once."),
            new RiftAugment(RiftEffect.Rain, "Falling Script", "FS", G, 5, "Every 3.8 s mark the nearest enemy within 9 units. After 0.7 s the radius 1.6 impact deals 40 + 20 per level damage."),
            new RiftAugment(RiftEffect.Pulse, "Tidal Dial", "TD", G, 5, "Every 4 s a radius 3 pulse deals 30 + 15 per level damage and slows enemies by 35% for 1 s."),
            new RiftAugment(RiftEffect.Magnet, "Pocket Gravity", "PG", S, 3, "+0.8 units XP attraction radius per level."),
            new RiftAugment(RiftEffect.Scholar, "Bright Ledger", "BL", S, 3, "+15% XP per level. Existing XP is retained."),
            new RiftAugment(RiftEffect.Haste, "Quick Pendulum", "QP", G, 3, "Automatic weapon intervals are 10% shorter per level, additive. Does not change Q/W/E."),
            new RiftAugment(RiftEffect.Force, "Dense Starlight", "DS", S, 3, "+18% automatic weapon damage per level."),
            new RiftAugment(RiftEffect.Reach, "Wide Margins", "WM", S, 3, "+12% automatic weapon area and projectile contact radius per level."),
            new RiftAugment(RiftEffect.Vitality, "Living Lattice", "LL", S, 3, "+90 max HP per level, healing the added amount."),
            new RiftAugment(RiftEffect.Mending, "Green Interval", "GI", S, 3, "+1.5 HP regeneration per second per level."),
            new RiftAugment(RiftEffect.Stride, "Light Soles", "LS", S, 3, "+12 game units movement speed per level (+0.12 world units/s)."),
            new RiftAugment(RiftEffect.Focus, "Clear Cadence", "CC", G, 3, "+6% ability cooldown reduction per level, including Flash; shares the existing 40% cap."),
            new RiftAugment(RiftEffect.Harvest, "Kindling Feast", "KF", S, 3, "Heal 1.5 HP per kill per level."),
            new RiftAugment(RiftEffect.Fortune, "Violet Odds", "VO", G, 3, "+3 percentage points Prismatic item chance per level. Does not change augment tiers."),
            new RiftAugment(RiftEffect.Reserve, "Second Draft", "SD", G, 1, "Gain 2 rerolls and 1 banish for this run."),
            new RiftAugment(RiftEffect.ItemHaste, "Clockwork Pact", "CP", G, 3, "Item active and passive cooldowns are 12% shorter per level. Stacks multiplicatively with group bonuses; minimum 25%."),
            new RiftAugment(RiftEffect.ItemPower, "Relic Furnace", "RF", G, 3, "+25% item proc damage per level. Does not multiply Q/W/E base damage or their AD/AP ratios."),
            new RiftAugment(RiftEffect.EdgePower, "Edge Resonance", "ER", G, 3, "+40% Spellblade proc damage per level. Requires a Spellblade item."),
            new RiftAugment(RiftEffect.VeilHaste, "Veil Reweaver", "VR", G, 3, "Annul item cooldowns are 18% shorter per level. Requires an Annul item."),
            new RiftAugment(RiftEffect.VeilPulse, "Broken Shell", "BS", G, 3, "When an Annul spell shield blocks a hit, pulse for 65 damage per level in radius 3. Requires Annul."),
            new RiftAugment(RiftEffect.Arsenal, "Heavy Inscriptions", "HI", S, 3, "+12 AD per level. Improves normal attacks and existing AD skill ratios."),
            new RiftAugment(RiftEffect.Plating, "Shelter Engine", "SE", G, 3, "Every 9 s gain a 30 shield per level for 4 s. Does not stack with a stronger shield."),
            new RiftAugment(RiftEffect.Alchemy, "Azure Crucible", "AC", S, 3, "+20 AP per level. Improves existing AP skill ratios."),
            new RiftAugment(RiftEffect.Battery, "Stored Thunder", "ST", P, 3, "Every 5 Q/W/E casts refund 1 s per level from all item cooldowns."),
            new RiftAugment(RiftEffect.Triad, "Threefold Accord", "TA", P, 3, "With an AD item, AP item and HP item (may overlap), gain +20% item damage and 8% item cooldown reduction per level."),
            new RiftAugment(RiftEffect.NovaKey, "Sunbreak Switch", "SS", P, 3, "Extra active button: radius 4 blast for 100 damage per level, then gain a 40 shield per level for 3 s. 18 s cooldown."),
            new RiftAugment(RiftEffect.GatherKey, "Homeward Signal", "HS", G, 3, "Extra active button: attract all XP gems and heal 35 HP per level. Cooldown 30 - 4 per level seconds."),
            new RiftAugment(RiftEffect.ReturnerEvolution, "Endless Fold", "EF", P, 1, "Evolve Foldwing: three returning blades per cast, +70% damage. Requires Foldwing 5 and Spellblade. Uses the existing weapon slot."),
            new RiftAugment(RiftEffect.SatelliteEvolution, "Prism Orrery", "PO", P, 1, "Evolve Glass Moons: +2 moons, +70% damage. Requires Glass Moons 5 and Annul. Uses the existing weapon slot."),
            new RiftAugment(RiftEffect.HaloEvolution, "Dawn Mantle", "DM", P, 1, "Evolve Warm Horizon: +60% radius and +70% damage. Requires Warm Horizon 5 and an item with at least 200 base HP."),
            new RiftAugment(RiftEffect.LightningEvolution, "Sky Seam", "SK", P, 1, "Evolve Copper Thread: +3 chain targets and +70% damage. Requires Copper Thread 5 and an AP item.")
        };
        public static readonly RiftAugment Recovery = new RiftAugment(RiftEffect.Recovery, "Quiet Resupply", "+", S, 0, "Restore 80 HP. Repeatable when no further upgrades remain.");
    }
}
