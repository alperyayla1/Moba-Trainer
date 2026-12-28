using System.Collections.Generic;
using MobaTrainer.ExtremeSurvivor;
using MobaTrainer.Flow;
using MobaTrainer.Gameplay;
using MobaTrainer.Input;
using MobaTrainer.Persistence;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Starfall Circuit: independent world, encounter director and run progression.</summary>
    public sealed partial class RiftSurvivorScenario : Scenario
    {
        public RiftConfig config;
        public TargetDummy swarmPrefab;
        [Tooltip("Astral Foundry, built by the scene setup.")]
        public MapVariant map;
        public int HeroIndex = -1;
        private string runId;
        private int bonusStardust;
        public RiftProgression Progression => progression;
        /// <summary>R2 unlock/event listeners can observe choices without polling the UI.</summary>
        public event System.Action<RiftAugment> AugmentPicked;
        public override string Id => "rift";
        public override string Title => "Starfall Circuit";
        public override bool UsesDifficulty => false;
        public override int Hits => record.kills;
        public override int Misses => record.hitsTaken;

        private RiftConfig rules;
        private SurvivorConfig combat;
        private SurvivorItemSystem items;
        private List<SurvivorItem> catalog;
        private RiftProgression progression;
        private RiftPickupSystem pickups;
        private RiftAugmentRuntime augments;
        private RiftUI ui;
        private GameFlowController flow;
        private GameObject runtimeRoot;
        private float[] corpseUntil;
        private float nextItem, hudTimer;
        private bool subscribed, won;
        private PlayerSkillSystem skillSource;
        private readonly SurvivorItem[] itemOffers = new SurvivorItem[3];
        private readonly RiftRarity[] itemRarities = new RiftRarity[3];
        private readonly List<SurvivorItem> itemBag = new List<SurvivorItem>(32);
        private readonly Dictionary<SurvivorItem, RiftRarity> rarities = new Dictionary<SurvivorItem, RiftRarity>();

        protected override void OnBegin()
        {
            rules = config != null ? config : ScriptableObject.CreateInstance<RiftConfig>();
            combat = rules.CreateCombatConfig();
            runId = System.Guid.NewGuid().ToString("N"); bonusStardust = 0;
            HeroRoster roster = player.GetComponent<HeroRoster>();
            int chosenHero = HeroIndex >= 0 ? HeroIndex : SettingsManager.Current.hero;
            if (!RiftMetaStore.HeroUnlocked(chosenHero)) chosenHero = 0;
            if (roster != null) roster.Apply(chosenHero);
            duration = combat.runLength; Endless = false; won = false;
            player.Unit.ResetUnit(combat.playerHealth);
            items = new SurvivorItemSystem(combat, player);
            // Respect the selected hero's health scale from the shared item stat calculation.
            player.Unit.ResetUnit(items.MaxHealth);
            catalog = RiftItemCatalog.Create();
            progression = new RiftProgression(rules, items);
            runtimeRoot = new GameObject("StarfallRuntime");
            runtimeRoot.transform.SetParent(transform, false);
            var gemRoot = new GameObject("XpPool"); gemRoot.transform.SetParent(runtimeRoot.transform, false);
            var weaponRoot = new GameObject("WeaponPool"); weaponRoot.transform.SetParent(runtimeRoot.transform, false);
            pickups = new RiftPickupSystem(gemRoot.transform, rules.gemCapacity);
            augments = new RiftAugmentRuntime(player, items, progression, pickups, weaponRoot.transform);
            flow = FindAnyObjectByType<GameFlowController>(FindObjectsInactive.Include);
            ui = RiftUI.Create(this, player, items, progression, augments, rarities);
            nextItem = Mathf.Max(15f, rules.itemInterval); hudTimer = 0f; rarities.Clear();
            if (map != null) map.Apply(true);
            BuildWorld(); SubscribeItems(true); augments.Recalculate();
            player.Unit.Heal(player.Unit.maxHealth);
        }

        protected override void OnStart()
        {
            runDuration = 0f;
            progression.Roll(); ui.ShowAugments();
        }

        protected override void OnTick(float dt)
        {
            if (!player.Unit.IsAlive) { Finish(); return; }
            if (ui.OfferOpen || (flow != null && flow.CurrentState != GameFlowController.State.Playing)) { elapsed -= dt; return; }
            if (dt <= 0f) return;
            if (won) { Finish(); return; }
            player.Unit.Heal(combat.playerRegenPerSecond * dt);
            items.OnTick(dt);
            player.InputEnabled = !items.InStasis && !control.BlocksInput;
            TickItemKeys();
            augments.Tick(dt);
            if (won) { Finish(); return; }
            progression.AddXp(pickups.Tick(dt, player.Unit.Position, Mathf.Max(0.4f, rules.pickupRadius) + augments.PickupBonus));
            TickWorld(dt);
            if (won || !player.Unit.IsAlive) { Finish(); return; }
            if (progression.Pending > 0) { progression.Roll(); ui.ShowAugments(); }
            else if (progression.UpgradePending > 0) { progression.RollUpgrades(); ui.ShowAugments(); }
            else if (elapsed >= nextItem && items.owned.Count < combat.itemSlots) OpenItemOffer();
            hudTimer -= dt;
            if (hudTimer <= 0f) { hudTimer = 0.1f; ui.Refresh(elapsed, duration, nextItem); }
        }

        private void TickItemKeys()
        {
            InputManager input = InputManager.Instance;
            if (input == null || input.SuppressShortcuts || !player.InputEnabled) return;
            for (int i = 0; i < items.slots.Length && i < 5; i++)
                if (input.Pressed(GameAction.Item1 + i)) items.Activate(i);
        }

        public void PickAugment(int slot)
        {
            if (!ui.OfferOpen || ui.ItemOffer) return;
            RiftAugment chosen = progression.Choose(slot);
            if (chosen == null) return;
            augments.OnPick(chosen);
            AugmentPicked?.Invoke(chosen);
            MobaTrainer.Audio.GameSfx.Play("item_pick", 0.65f, 0f);
            if (progression.Pending > 0) { progression.Roll(); ui.ShowAugments(); }
            else if (progression.UpgradePending > 0) { progression.RollUpgrades(); ui.ShowAugments(); }
            else ui.CloseOffer();
        }

        private void OpenItemOffer()
        {
            itemBag.Clear();
            foreach (SurvivorItem it in catalog) if (items.CanTake(it)) itemBag.Add(it);
            if (itemBag.Count == 0) { nextItem = float.PositiveInfinity; return; }
            for (int i = 0; i < itemOffers.Length; i++)
            {
                itemOffers[i] = null;
                if (itemBag.Count == 0) continue;
                int pick = Random.Range(0, itemBag.Count);
                itemOffers[i] = itemBag[pick]; itemBag.RemoveAt(pick);
                itemRarities[i] = RiftRewards.Roll(elapsed, augments.Luck);
            }
            ui.ShowItems(itemOffers, itemRarities);
        }

        public void PickItem(int slot)
        {
            if (!ui.OfferOpen || !ui.ItemOffer || slot < 0 || slot >= itemOffers.Length) return;
            SurvivorItem item = itemOffers[slot];
            if (item == null || !items.CanTake(item)) return;
            items.Add(item, RiftRewards.StatMultiplier(itemRarities[slot]), false);
            rarities[item] = itemRarities[slot];
            augments.Recalculate();
            nextItem += Mathf.Max(15f, rules.itemInterval);
            MobaTrainer.Audio.GameSfx.Play("item_pick", 0.8f, 0f);
            ui.CloseOffer();
        }

        private void SubscribeItems(bool on)
        {
            if (on == subscribed) return;
            if (on)
            {
                skillSource = PlayerSkillSystem.Instance;
                if (skillSource != null) { skillSource.AbilityHit += AbilityHit; skillSource.AttackLanded += AttackHit; }
            }
            else if (skillSource != null) { skillSource.AbilityHit -= AbilityHit; skillSource.AttackLanded -= AttackHit; }
            subscribed = on;
        }

        private void AbilityHit(AbilityDefinition ability, Unit target, float damage)
        {
            if (!Running || ui.OfferOpen || target == null || !UnitRegistry.IsHostile(player.Unit.team, target.team)) return;
            var slots = player.Abilities.slots;
            for (int i = 0; i < slots.Length && i < 3; i++)
                if (slots[i].ability == ability) { items.OnSkillHit(ability.marksTarget ? -1 : i, target, damage, ability); break; }
        }

        private void AttackHit(Unit target, float dealt) { if (Running) items.OnAttackHit(target, dealt); }
        protected override void OnAbilityCast(int slot, AbilityDefinition ability, Vector3 point)
        {
            if (IsSkillshot(ability)) record.casts++;
            items?.OnSkillCast(slot); augments?.OnCast(slot);
        }
        private static bool IsSkillshot(AbilityDefinition a) => a != null && (a.shape == AbilityShape.LinearSkillshot || a.shape == AbilityShape.ChargedBeam || a.shape == AbilityShape.CircleSkillshot);
        protected override void OnSkillshotResolved(AbilityDefinition ability, Unit hit) { if (hit != null && IsSkillshot(ability)) record.hits++; }
        protected override void OnMarkDetonated(Unit target, float burst) { record.procs++; items?.OnMarkBurst(target, burst); }
        protected override void OnEnemyDamaged(Unit unit, float amount, Unit source) => record.damageDealt += amount;
        protected override void OnEnemyDied(Unit unit, Unit killer)
        {
            int slot = unit is TargetDummy d ? enemies.IndexOf(d) : -1;
            if (slot < 0 || actors == null || slot >= actors.Length || corpseUntil[slot] > 0f) return;
            WorldDeath(slot, unit);
        }
        protected override void OnEnemyShot(Unit hit) { if (hit == player.Unit) record.hitsTaken++; else if (hit == null) record.dodged++; }
        protected override void OnPlayerDamaged(Unit unit, float amount, Unit source)
        {
            record.damageTaken += amount;
            bool shield = items.SpellShieldUp && !items.InStasis && amount <= 0f;
            items.OnTakeDamage(amount, source);
            if (shield && !items.SpellShieldUp) augments.OnShieldBroken();
            EnemyBrain brain = source != null ? source.GetComponent<EnemyBrain>() : null;
            if (!resolvingCustomDamage && brain != null && brain.chase) record.hitsTaken++;
        }
        protected override void FillRecord(RunRecord r)
        {
            ui.CloseOffer(false);
            enemySkills?.Clear(); control?.Clear();
            r.won = won && player.Unit.IsAlive;
            r.riftSeed = seed; r.riftLevel = progression.Level;
            var roster = player.GetComponent<HeroRoster>();
            r.riftHero = roster != null && roster.CurrentHero != null ? roster.CurrentHero.displayName : "Wayfarer";
            r.riftBosses = killedBosses.ToArray();
            var build = new List<string>();
            foreach (RiftAugment a in RiftAugmentCatalog.All)
                if (progression.Rank(a.effect) > 0) build.Add(a.name + " " + progression.Rank(a.effect) + "/" + a.maxLevel + " [" + progression.Tier(a) + "]");
            r.riftAugments = build.ToArray();
            r.riftStardust = RiftMetaStore.Complete(runId,elapsed,record.kills,killedBosses.Count,r.won,bonusStardust);
            r.score = Mathf.FloorToInt(elapsed) * 10 + record.kills * 25 + progression.Level * 100 + (r.won ? 5000 : 0);
        }

        protected override void OnDisable()
        {
            SubscribeItems(false);
            enemySkills?.Dispose(); enemySkills = null; control?.Clear();
            if (accessoryMaterial != null) Destroy(accessoryMaterial);
            actors = null;
            if (ui != null) { ui.CloseOffer(false); ui.gameObject.SetActive(false); Destroy(ui.gameObject); ui = null; }
            items?.Restore(); items = null;
            augments?.Dispose(); augments = null;
            pickups?.Dispose(); pickups = null;
            if (runtimeRoot != null) { runtimeRoot.SetActive(false); Destroy(runtimeRoot); runtimeRoot = null; }
            if (catalog != null) { foreach (SurvivorItem it in catalog) if (it != null) Destroy(it); catalog = null; }
            if (combat != null) Destroy(combat);
            if (rules != null && rules != config) Destroy(rules);
            rarities.Clear();
            if (map != null) map.Apply(false);
            base.OnDisable();
        }
    }
}
