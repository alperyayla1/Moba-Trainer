using MobaTrainer.ExtremeSurvivor;
using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Run-owned augment modifiers and explicit extra active buttons. No global player edits.</summary>
    public sealed partial class RiftAugmentRuntime
    {
        private readonly PlayerController player;
        private readonly SurvivorItemSystem items;
        private readonly RiftProgression progress;
        private readonly RiftPickupSystem pickups;
        private readonly float[] timers = new float[8];
        private float novaCooldown, gatherCooldown, shieldTimer;
        private int casts;
        public float PickupBonus => 0.8f * Strength(RiftEffect.Magnet) + .08f * RiftMetaStore.Data.insight;
        public float Luck => 0.03f * Strength(RiftEffect.Fortune);
        private int Rank(RiftEffect effect) => progress.Rank(effect);
        private float Strength(RiftEffect effect) => progress.Strength(effect);
        private Unit Self => player.Unit;
        private float Area => 1f + 0.12f * Strength(RiftEffect.Reach);
        private float Power => 1f + 0.18f * Strength(RiftEffect.Force);

        public RiftAugmentRuntime(PlayerController player, SurvivorItemSystem items, RiftProgression progress, RiftPickupSystem pickups, Transform root)
        {
            this.player = player; this.items = items; this.progress = progress; this.pickups = pickups;
            items.GroupDamageMultiplier = GroupDamage;
            items.GroupCooldownMultiplier = GroupCooldown;
            BuildWeapons(root);
        }

        private float GroupDamage(ItemGroup group) => group == ItemGroup.Spellblade ? 1f + 0.4f * Strength(RiftEffect.EdgePower) : 1f;
        private float GroupCooldown(ItemGroup group) => group == ItemGroup.Annul ? 1f - 0.18f * Strength(RiftEffect.VeilHaste) : 1f;

        /// <summary>Reapplies totals after a card or item pick; never accumulates previous bonuses.</summary>
        public void Recalculate()
        {
            bool ad = false, ap = false, hp = false;
            for (int i = 0; i < items.owned.Count; i++)
            {
                SurvivorItem it = items.owned[i].item;
                ad |= it.ad > 0f; ap |= it.ap > 0f; hp |= it.health > 0f;
            }
            float triad = ad && ap && hp ? Strength(RiftEffect.Triad) : 0;
            items.ItemCooldownMultiplier = (1f - 0.12f * Strength(RiftEffect.ItemHaste)) * (1f - 0.08f * triad);
            items.ItemDamageMultiplier = 1f + 0.25f * Strength(RiftEffect.ItemPower) + 0.2f * triad;
            items.ExtraAD = 12f * Strength(RiftEffect.Arsenal);
            items.ExtraAP = 20f * Strength(RiftEffect.Alchemy);
            items.ExtraHealth = 90f * Strength(RiftEffect.Vitality) + 12f * RiftMetaStore.Data.vitality;
            items.ExtraMoveSpeed = 12f * Strength(RiftEffect.Stride);
            items.ExtraCDR = 0.06f * Strength(RiftEffect.Focus);
            items.Recalculate(false);
        }

        public void OnPick(RiftAugment augment)
        {
            if (augment.effect == RiftEffect.Recovery) Self.Heal(80f);
            Recalculate();
        }

        public void OnCast(int slot)
        {
            if (slot < 0 || slot > 2 || Strength(RiftEffect.Battery) == 0) return;
            if (++casts >= 5) { casts = 0; items.RefundItemCooldowns(Strength(RiftEffect.Battery)); }
        }

        public void OnKill() => Self.Heal(1.5f * Strength(RiftEffect.Harvest));

        public void OnShieldBroken()
        {
            float rank = Strength(RiftEffect.VeilPulse);
            if (rank > 0) DamageArea(Self.Position, 3f, 65f * rank, new Color(0.85f, 0.45f, 1f));
        }

        public void Tick(float dt)
        {
            if (dt <= 0f || !Self.IsAlive) return;
            novaCooldown = Mathf.Max(0f, novaCooldown - dt);
            gatherCooldown = Mathf.Max(0f, gatherCooldown - dt);
            Self.Heal(1.5f * Strength(RiftEffect.Mending) * dt);
            if (Strength(RiftEffect.Plating) > 0)
            {
                shieldTimer -= dt;
                if (shieldTimer <= 0f) { shieldTimer = 9f; Self.AddShield(30f * Strength(RiftEffect.Plating), 4f); }
            }
            TickWeapons(dt);
        }

        public bool HasActive(int index) => Rank(index == 0 ? RiftEffect.NovaKey : RiftEffect.GatherKey) > 0;
        public float ActiveCooldown(int index) => index == 0 ? novaCooldown : gatherCooldown;

        /// <summary>UI buttons supply extra actives without taking Q/W/E/Flash or item bindings.</summary>
        public void Activate(int index)
        {
            if (!Self.IsAlive || !player.InputEnabled || items.InStasis || !HasActive(index) || ActiveCooldown(index) > 0f || Time.timeScale <= 0f) return;
            if (index == 0)
            {
                float rank = Strength(RiftEffect.NovaKey);
                DamageArea(Self.Position, 4f, 100f * rank, new Color(1f, 0.75f, 0.3f));
                Self.AddShield(40f * rank, 3f); novaCooldown = 18f;
            }
            else
            {
                pickups.AttractAll(); Self.Heal(35f * Strength(RiftEffect.GatherKey));
                gatherCooldown = 30f - 4f * Strength(RiftEffect.GatherKey);
            }
        }
    }
}
