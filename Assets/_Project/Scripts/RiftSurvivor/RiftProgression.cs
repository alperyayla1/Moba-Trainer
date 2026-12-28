using MobaTrainer.ExtremeSurvivor;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Run-local XP, unique offers, slot limits, upgrades, bans and evolution gates.</summary>
    public sealed class RiftProgression
    {
        private readonly RiftConfig config;
        private readonly SurvivorItemSystem items;
        private readonly int[] levels = new int[(int)RiftEffect.Recovery + 1];
        private readonly bool[] banned = new bool[(int)RiftEffect.Recovery + 1];
        private readonly RiftAugment[] candidates = new RiftAugment[RiftAugmentCatalog.All.Length];
        public readonly RiftAugment[] Offers = new RiftAugment[3];
        public int Level { get; private set; } = 1;
        public float Xp { get; private set; }
        public int Required => RiftConfig.XpRequired(Level);
        public bool AtLevelCap => Level >= Mathf.Max(1, config.maxLevel);
        public bool IsStarter => starter;
        public int Pending { get; private set; } = 1;
        public int Rerolls { get; private set; }
        public int Banishes { get; private set; }
        private bool starter = true;
        private readonly int[] tierSteps = new int[(int)RiftEffect.Recovery + 1];
        public int UpgradePending { get; private set; }
        public bool UpgradeOffer { get; private set; }
        public RiftRarity Tier(RiftAugment a) => (RiftRarity)Mathf.Clamp((int)a.rarity + tierSteps[(int)a.effect], 0, 2);
        public float Strength(RiftEffect effect) => Rank(effect) * (1f + .4f * tierSteps[(int)effect]);
        public float TierPower(RiftEffect effect) => 1f + .4f * tierSteps[(int)effect];
        public bool CanUpgrade(RiftAugment a) => a != null && Rank(a.effect) > 0 && !a.Evolution && (int)Tier(a) < 2;
        public void RollUpgrades()
        {
            UpgradeOffer = true;
            int count = 0;
            foreach (RiftAugment a in RiftAugmentCatalog.All) if (CanUpgrade(a)) candidates[count++] = a;
            for (int i = 0; i < Offers.Length; i++)
            {
                if (count == 0) { Offers[i] = i == 0 ? RiftAugmentCatalog.Recovery : null; continue; }
                int pick = Mathf.Clamp((int)(Random.value * count), 0, count - 1);
                Offers[i] = candidates[pick]; candidates[pick] = candidates[--count];
            }
        }

        public RiftProgression(RiftConfig config, SurvivorItemSystem items)
        {
            this.config = config; this.items = items;
            Rerolls = Mathf.Max(0, config.rerolls); Banishes = Mathf.Max(0, config.banishes);
            Rerolls += RiftMetaStore.Data.supply;
        }

        public void AwardChest() { Pending++; UpgradePending++; }

        public int Rank(RiftEffect effect) => levels[(int)effect];

        public void AddXp(float amount)
        {
            if (AtLevelCap) return;
            Xp += Mathf.Max(0f, amount) * (1f + 0.15f * Strength(RiftEffect.Scholar));
            while (Level < config.maxLevel && Xp >= Required)
            {
                Xp -= Required; Level++; Pending++;
                if (Level % 5 == 0) UpgradePending++;
            }
            if (AtLevelCap) Xp = 0f;
        }

        private bool HasItemStat(bool ap, bool hp)
        {
            for (int i = 0; i < items.owned.Count; i++)
            {
                SurvivorItem it = items.owned[i].item;
                if (hp ? it.health >= 200f : ap ? it.ap > 0f : it.ad > 0f) return true;
            }
            return false;
        }

        public bool Eligible(RiftAugment augment)
        {
            if (augment == null || banned[(int)augment.effect] || Rank(augment.effect) >= augment.maxLevel) return false;
            if (starter) return augment.Weapon;
            bool edge = items.GroupTaken(ItemGroup.Spellblade), veil = items.GroupTaken(ItemGroup.Annul);
            switch (augment.effect)
            {
                case RiftEffect.EdgePower: if (!edge) return false; break;
                case RiftEffect.VeilHaste:
                case RiftEffect.VeilPulse: if (!veil) return false; break;
                case RiftEffect.ReturnerEvolution: return Rank(RiftEffect.Returner) == 5 && edge;
                case RiftEffect.SatelliteEvolution: return Rank(RiftEffect.Satellites) == 5 && veil;
                case RiftEffect.HaloEvolution: return Rank(RiftEffect.Halo) == 5 && HasItemStat(false, true);
                case RiftEffect.LightningEvolution: return Rank(RiftEffect.Lightning) == 5 && HasItemStat(true, false);
            }
            if (Rank(augment.effect) > 0) return true;
            int weapons = 0, supports = 0;
            foreach (RiftAugment a in RiftAugmentCatalog.All)
            {
                if (Rank(a.effect) <= 0 || a.Evolution) continue;
                if (a.Weapon) weapons++; else supports++;
            }
            return augment.Weapon ? weapons < Mathf.Max(1, config.weaponSlots) : supports < Mathf.Max(1, config.supportSlots);
        }

        /// <summary>Three different eligible effects; exhausted slots show repeatable recovery.</summary>
        public void Roll()
        {
            UpgradeOffer = false;
            int count = 0;
            foreach (RiftAugment a in RiftAugmentCatalog.All) if (Eligible(a)) candidates[count++] = a;
            for (int slot = 0; slot < Offers.Length; slot++)
            {
                if (count == 0) { Offers[slot] = RiftAugmentCatalog.Recovery; continue; }
                float total = 0f;
                for (int i = 0; i < count; i++) total += Weight(candidates[i]);
                float roll = Random.value * total;
                int pick = count - 1;
                for (int i = 0; i < count; i++) { roll -= Weight(candidates[i]); if (roll <= 0f) { pick = i; break; } }
                Offers[slot] = candidates[pick];
                candidates[pick] = candidates[--count];
            }
        }

        private float Weight(RiftAugment a)
        {
            if (a.Evolution) return 8f; // a completed recipe is deliberately easy to find
            float w = a.rarity == RiftRarity.Silver ? 6f : a.rarity == RiftRarity.Gold ? 3f : 1f;
            return w * (Rank(a.effect) > 0 ? 1.8f : 1f);
        }

        public bool Reroll()
        {
            if (UpgradeOffer || Rerolls <= 0 || Pending <= 0) return false;
            Rerolls--; Roll(); return true;
        }

        public bool Banish(int slot)
        {
            if (UpgradeOffer || starter || Banishes <= 0 || Pending <= 0 || slot < 0 || slot >= Offers.Length) return false;
            RiftAugment a = Offers[slot];
            if (a == null || a.effect == RiftEffect.Recovery) return false;
            banned[(int)a.effect] = true; Banishes--; Roll(); return true;
        }

        public RiftAugment Choose(int slot)
        {
            if (UpgradeOffer)
            {
                if (UpgradePending <= 0 || slot < 0 || slot >= Offers.Length || Offers[slot] == null) return null;
                RiftAugment upgrade = Offers[slot];
                if (upgrade.effect != RiftEffect.Recovery && !CanUpgrade(upgrade)) return null;
                if (upgrade.effect != RiftEffect.Recovery) tierSteps[(int)upgrade.effect]++;
                if (upgrade.effect == RiftEffect.Reserve) { Rerolls++; Banishes++; }
                UpgradePending--; return upgrade;
            }
            if (Pending <= 0 || slot < 0 || slot >= Offers.Length || Offers[slot] == null) return null;
            RiftAugment a = Offers[slot];
            if (a.effect != RiftEffect.Recovery && !Eligible(a)) return null;
            if (a.effect != RiftEffect.Recovery) levels[(int)a.effect]++;
            if (a.effect == RiftEffect.Reserve) { Rerolls += 2; Banishes++; }
            starter = false; Pending--;
            return a;
        }
    }
}
