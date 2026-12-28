using System;
using System.Collections.Generic;
using MobaTrainer.Audio;
using MobaTrainer.Core;
using UnityEngine;
using D = MobaTrainer.Gameplay.ArsenalData;
using W = MobaTrainer.Gameplay.ArsenalWeapon;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// The Armorer: two weapons in hand, three on the rack, 50 charges each.
    /// <list type="bullet">
    /// <item>Attacks use the main weapon (1 charge); Q is the main weapon's skill (10 charges).</item>
    /// <item>W swaps the hands without interrupting anything. An empty weapon goes to the back of the rack and
    ///   the next one takes its hand.</item>
    /// <item>Skills that attack on their own use the weapons too, with their full on-hit effect.</item>
    /// </list>
    /// Runs on top of PlayerAttack (through <see cref="IAttackKit"/>) and PlayerAbilities; does nothing for the
    /// other heroes. Numbers live in <see cref="ArsenalData"/> and on the ability assets.
    /// </summary>
    [RequireComponent(typeof(PlayerAbilities), typeof(PlayerAttack))]
    public class ArsenalKit : MonoBehaviour, IAttackKit
    {
        [Header("Skills")]
        [Tooltip("Q for each weapon, in ArsenalWeapon order.")]
        public AbilityDefinition[] weaponSkills = new AbilityDefinition[D.Count];
        public AbilityDefinition salvo;

        [Header("Models (ArsenalWeapon order)")]
        public GameObject[] mainModels = new GameObject[0];
        public GameObject[] offModels = new GameObject[0];
        public CharacterAnimator bodyAnimator;
        [Tooltip("Hidden sentry models in the scene, reused.")]
        public Transform[] sentryModels = new Transform[0];

        public bool Active { get; private set; }
        public W Main { get; private set; } = W.Longsight;
        public W Off { get; private set; } = W.Leech;
        public int Charge(W w) => charge[(int)w];
        /// <summary>Weapon on the rack: 0 = next.</summary>
        public W Rack(int i) => (W)rack[i];
        public int Discs => stacks;
        public float DiscTime01 => stacks > 0 ? Mathf.Clamp01(stackTimer / D.HaloStackTime) : 0f;
        public bool Assembling => assembleTimer > 0f;
        public bool BarrageActive => barrageShotsLeft > 0;
        public bool DiscOut => discOut;
        public int SentryCount => sentryCount;
        public float SkillCooldown(W w) => w == Main && qSlot != null ? Mathf.Max(0f, qSlot.cooldown) : Mathf.Max(0f, skillCd[(int)w]);

        /// <summary>Hands, rack or models changed.</summary>
        public event Action HandsChanged;
        /// <summary>The weapon rack key was pressed.</summary>
        public event Action NextShown;
        /// <summary>A known combo was completed: (name).</summary>
        public event Action<string> ComboLanded;

        private readonly int[] charge = new int[D.Count];
        private readonly float[] skillCd = new float[D.Count];
        private readonly int[] rack = new int[D.Count - 2];
        private float assembleTimer;

        private Unit self;
        private PlayerAttack attack;
        private PlayerAbilities abilities;
        private PlayerMotor motor;
        private PlayerAbilities.Slot qSlot;
        private PlayerSkillSystem skills;

        private void Awake()
        {
            self = GetComponent<Unit>();
            attack = GetComponent<PlayerAttack>();
            abilities = GetComponent<PlayerAbilities>();
            motor = GetComponent<PlayerMotor>();
        }

        private void OnDestroy()
        {
            if (skills == null) return;
            skills.AbilityHit -= OnAbilityHit;
            skills.SkillshotResolved -= OnSkillshotResolved;
        }

        /// <summary>Called by HeroRoster when a hero is applied.</summary>
        public void SetActive(bool on)
        {
            if (self == null) Awake();
            Active = on;
            attack.kit = on ? this : null;
            abilities.kit = on ? this : null;
            qSlot = abilities.slots.Length > 0 ? abilities.slots[0] : null;
            ResetKit();
        }

        /// <summary>Is this one of the Armorer's abilities (whichever weapon is in hand)?</summary>
        public bool Owns(AbilityDefinition a) => Active && a != null && (a == salvo || Array.IndexOf(weaponSkills, a) >= 0);

        /// <summary>Full ammo, starting weapons, nothing in flight.</summary>
        public void ResetKit()
        {
            ClearWorld();
            for (int i = 0; i < D.Count; i++) { charge[i] = D.MaxCharge; skillCd[i] = 0f; }
            for (int i = 0; i < rack.Length; i++) rack[i] = i + 2;
            assembleTimer = 0f;
            Main = W.Longsight;
            Off = W.Leech;
            foreach (ComboState c in combos) c.step = 0;
            if (Active && qSlot != null) { qSlot.ability = weaponSkills[(int)Main]; qSlot.cooldown = 0f; }
            RefreshHands();
        }

        private void ClearWorld()
        {
            EndBarrage();
            discOut = false;
            stacks = 0;
            stackTimer = 0f;
            volleyTimer = salvoTimer = 0f;
            volleyTargets.Clear();
            salvoTargets.Clear();
            while (shotCount > 0) RemoveShot(shotCount - 1);
            while (discCount > 0) RemoveDisc(discCount - 1);
            while (streakCount > 0) RemoveStreak(streakCount - 1);
            while (sentryCount > 0) RemoveSentry(sentryCount - 1);
            for (int i = tags.Count - 1; i >= 0; i--) RemoveTag(i);
            delayedCount = 0;
            if (coneMarker != null) coneMarker.gameObject.SetActive(false);
            if (orbit != null) foreach (GroundMarker m in orbit) m.gameObject.SetActive(false);
        }

        // ------------------------------------------------------------------ hands and ammo

        private void RefreshHands()
        {
            for (int i = 0; i < mainModels.Length; i++) if (mainModels[i] != null) mainModels[i].SetActive(i == (int)Main);
            for (int i = 0; i < offModels.Length; i++) if (offModels[i] != null) offModels[i].SetActive(i == (int)Off);
            HandsChanged?.Invoke();
        }

        /// <summary>Every weapon keeps its own Q cooldown; the held one's runs on the Q slot.</summary>
        private void SetHands(W main, W off)
        {
            if (main != Main && qSlot != null)
            {
                skillCd[(int)Main] = qSlot.cooldown;
                qSlot.ability = weaponSkills[(int)main];
                qSlot.cooldown = skillCd[(int)main];
            }
            Main = main;
            Off = off;
            RefreshHands();
        }

        private void Spend(W w, int amount)
        {
            charge[(int)w] -= Mathf.Min(amount, charge[(int)w]);
            if (charge[(int)w] > 0) return;

            // Empty: to the back of the rack; the next weapon is assembled into the same hand.
            var next = (W)rack[0];
            for (int i = 1; i < rack.Length; i++) rack[i - 1] = rack[i];
            rack[rack.Length - 1] = (int)w;
            charge[(int)w] = D.MaxCharge;
            if (w == W.Halo) { stacks = 0; stackTimer = 0f; }
            skillCd[(int)next] = Mathf.Max(skillCd[(int)next], D.FreshSkillCooldown);
            assembleTimer = D.AssembleTime;
            if (w == Main) SetHands(next, Off);
            else SetHands(Main, next);
        }

        /// <summary>Practice Tool: puts a full weapon in the main hand (the old one moves to the off-hand), everything ready.</summary>
        public void EquipForPractice(W w)
        {
            if (!Active || BarrageActive || abilities.IsCasting) return;
            if (w == Off) SetHands(Off, Main);
            else if (w != Main)
            {
                int at = Array.IndexOf(rack, (int)w);
                if (at < 0) return;
                rack[at] = (int)Off;
                SetHands(w, Main);
            }
            for (int i = 0; i < D.Count; i++) { charge[i] = D.MaxCharge; skillCd[i] = 0f; }
            foreach (PlayerAbilities.Slot s in abilities.slots) if (s.action != Input.GameAction.Blink) s.cooldown = 0f;
            assembleTimer = 0f;
            HandsChanged?.Invoke();
        }

        public void ShowNext() => NextShown?.Invoke();

        // ------------------------------------------------------------------ attack rules (IAttackKit)

        private W attackWeapon;
        private bool attackIsMarkShot;
        private bool discOut;

        public float RangeFor(Unit target, float baseRange)
        {
            if (BarrageActive) return D.BarrageOrderRange;           // attack orders walk you in instead
            if (target != null && MarkOn(target) > 0f) return D.MarkRange;
            return Main == W.Longsight ? baseRange + D.LongsightBonusRange : baseRange;
        }

        public bool CanStartAttack(Unit target)
        {
            if (BarrageActive || volleyTimer > 0f) return false;
            return !(discOut && Main == W.Halo && MarkOn(target) <= 0f);   // the disc has to come back first
        }

        public float BeginAttack(Unit target, float baseWindup, out bool uncancellable)
        {
            attackIsMarkShot = MarkOn(target) > 0f;
            // Locked in now: a swap during the windup doesn't change this shot.
            attackWeapon = attackIsMarkShot ? (Off == W.Longsight ? Main : Off) : Main;
            uncancellable = attackWeapon == W.Leech;
            if (attackIsMarkShot)
            {
                float dist = Flat(target.Position - self.Position).magnitude;
                return baseWindup * Mathf.Lerp(0.5f, 1f, dist / D.MarkRange);
            }
            return attackWeapon == W.Halo ? baseWindup * D.HaloWindupScale : baseWindup;
        }

        public void FinishAttack(Unit target, float damage)
        {
            W w = attackWeapon;
            Track('A');
            if (attackIsMarkShot)
            {
                // Uses up every mark on the map; each one adds damage to this target. On-hit, but not an
                // "on-attack", so it costs no charge.
                float bonus = 0f;
                for (int i = 0; i < tags.Count; i++)
                {
                    if (tags[i].mark <= 0f) continue;
                    bonus += tags[i].markBonus;
                    tags[i].mark = 0f;
                }
                Fire(w, Kind.MarkShot, null, target, damage + bonus, MuzzleFrom(self.Position));
                return;
            }
            if (w == W.Halo) ThrowDisc(target, damage);
            else Fire(w, Kind.Attack, null, target, damage, MuzzleFrom(self.Position));
            Spend(w, 1);
        }

        // ------------------------------------------------------------------ casting rules

        public bool CanCast(AbilityDefinition a)
        {
            switch (a.shape)
            {
                case AbilityShape.WeaponSwap: return !Assembling && !BarrageActive;
                case AbilityShape.Shackle: return ShackleHasTarget();
                case AbilityShape.WeaponRack: return false;
                default: return a != salvo || !BarrageActive;
            }
        }

        private W salvoWeapon;

        /// <summary>A Q or R cast began. The skill that is being cast stays the same even if this empties the weapon.</summary>
        public void OnCastStarted(AbilityDefinition a)
        {
            if (a == salvo) { salvoWeapon = Main; Track('R'); return; }
            if (Array.IndexOf(weaponSkills, a) < 0) return;
            Track('Q');
            if (a.shape == AbilityShape.Sentry) sentryWeapon = Off;
            Spend(Main, D.SkillCost);
        }

        public void Execute(AbilityDefinition a, Vector3 origin, Vector3 dir, float dist, Vector3 point)
        {
            switch (a.shape)
            {
                case AbilityShape.WeaponSwap:
                    Track('W');
                    SetHands(Off, Main);
                    break;
                case AbilityShape.ConeVolley: CastCone(a, origin, dir); break;
                case AbilityShape.Barrage: StartBarrage(a); break;
                case AbilityShape.Shackle: CastShackle(a); break;
                case AbilityShape.Sentry: PlaceSentry(a, Arena.ClampStatic(origin + dir * Mathf.Min(dist, a.range), 0.5f)); break;
            }
        }

        private void OnAbilityHit(AbilityDefinition a, Unit hit, float baseDamage)
        {
            // Longsight's own Q flies in PlayerSkillSystem; everything else marks through Resolve.
            if (Active && a == weaponSkills[(int)W.Longsight]) Mark(hit, D.MarkBonus);
        }

        private void OnSkillshotResolved(AbilityDefinition a, Unit hit)
        {
            if (Active && a == salvo && hit != null) SalvoLands(hit);
        }

        // ------------------------------------------------------------------ hits

        private enum Kind : byte { Attack, MarkShot, Barrage, Volley, Sentry, Salvo }

        /// <summary>One weapon attack from any source: a shot in flight, or an instant hit for Leech.</summary>
        private void Fire(W w, Kind kind, AbilityDefinition skill, Unit target, float damage, Vector3 from)
        {
            if (target == null || !target.IsAlive) return;
            if (w == W.Halo) { ThrowSpectral(target, damage, kind, skill, from); return; }
            if (w == W.Leech)
            {
                Vector3 to = target.Position + Vector3.up * ShotHeight;
                Streak(from, (to - from).normalized, 90f, Vector3.Distance(from, to), D.Colors[(int)w], 0.2f);
                Resolve(w, kind, skill, target, damage, from);
                return;
            }
            if (shotCount >= shots.Length) return;
            Transform v = projectilePool.Get();
            Color c = D.Colors[(int)w];
            skills.Style(v, from, kind == Kind.Attack || kind == Kind.MarkShot ? 0.3f : 0.24f, c * CoreGlow, Trail(c), w == W.Cinder ? 0.4f : 0.26f);
            shots[shotCount++] = new Shot
            {
                visual = v, position = from, target = target, damage = damage, weapon = w, kind = kind, skill = skill,
                speed = kind == Kind.MarkShot ? D.MarkShotSpeed : D.ShotSpeed[(int)w],
            };
        }

        private void Resolve(W w, Kind kind, AbilityDefinition skill, Unit target, float damage, Vector3 from)
        {
            if (target == null || !target.IsAlive) return;
            bool auto = kind >= Kind.Barrage;          // attacked by a skill, not by an attack order
            if (w == W.Cinder) Splash(from, target, damage, kind, skill);
            float dealt = target.TakeDamage(w == W.Cinder ? damage * D.CinderPrimary : damage, self);

            switch (w)
            {
                case W.Longsight:
                    if (auto) Mark(target, kind == Kind.Salvo ? D.SalvoMarkBonus : D.MarkBonus);
                    break;
                case W.Leech:
                    HealSelf(dealt * (auto ? D.LeechHealSkill : D.LeechHealAttack));
                    break;
                case W.Anchor:
                    if (!target.IsAlive) break;
                    if (kind == Kind.Salvo) target.ApplySlow(D.SalvoSlow, D.AnchorSlowTime, D.AnchorSlowEnd, D.AnchorSlowDecay);
                    else target.ApplySlow(D.AnchorSlow, D.AnchorSlowTime, D.AnchorSlowEnd, D.AnchorSlowDecay);
                    Tag t = TagFor(target);
                    t.heavyStrong = kind == Kind.Salvo || (t.heavyStrong && t.heavy > 0f);
                    t.heavy = D.AnchorSlowTime;
                    break;
            }
            FxSystem.Instance?.Flash(target.Position, target.radius + 0.35f, D.Colors[(int)w].WithAlpha(0.8f), 0.22f);
            // Volleys and the salvo are full attacks (on-hit effects); barrage and sentry shots are skill hits.
            if (kind == Kind.Barrage || kind == Kind.Sentry) skills.NotifyAbilityHit(skill, target, damage);
            else skills.NotifyAttackLanded(target, dealt);
        }

        private void HealSelf(float amount)
        {
            if (amount <= 0f || !self.IsAlive) return;
            float over = amount - self.Heal(amount);
            if (over <= 0f) return;
            float cap = D.LeechShieldBase + self.maxHealth * D.LeechShieldMaxHp;
            if (self.Shield < cap) self.AddShield(Mathf.Min(cap, self.Shield + over), D.LeechShieldTime);
        }

        /// <summary>Cinder: bolts fan out behind the target; everyone else in the fan is hit once.</summary>
        private void Splash(Vector3 from, Unit primary, float damage, Kind kind, AbilityDefinition skill)
        {
            Color c = D.Colors[(int)W.Cinder];
            Vector3 at = primary.Position;
            if (kind == Kind.Salvo)
            {
                for (int i = 0; i < 8; i++)
                    Streak(at + Vector3.up * 0.8f, Quaternion.Euler(0f, i * 45f, 0f) * Vector3.forward, 17f, D.SalvoCinderRadius, c, 0.24f);
                var all = UnitRegistry.All;
                for (int i = 0; i < all.Count; i++)
                {
                    Unit u = all[i];
                    if (u == primary || !Hostile(u)) continue;
                    float d = Flat(u.Position - at).magnitude;
                    if (d <= D.SalvoCinderRadius + u.radius) Delay(u, d / 17f, damage * D.SalvoCinderSplash, skill);
                }
                return;
            }
            Vector3 dir = Flat(at - from);
            dir = dir.sqrMagnitude > 1e-4f ? dir.normalized : transform.forward;
            for (int i = 0; i < D.SplashBolts; i++)
            {
                float a = Mathf.Lerp(-0.5f, 0.5f, i / (D.SplashBolts - 1f)) * D.SplashAngle;
                Streak(at + Vector3.up * 0.8f, Quaternion.Euler(0f, a, 0f) * dir, 17f, D.SplashLength, c, 0.22f);
            }
            var units = UnitRegistry.All;
            for (int i = 0; i < units.Count; i++)
            {
                Unit u = units[i];
                if (u == primary || !Hostile(u) || !InCone(u, at, dir, D.SplashLength, D.SplashAngle)) continue;
                Delay(u, Flat(u.Position - at).magnitude / 17f, damage * D.CinderSplash, kind == Kind.Attack || kind == Kind.MarkShot ? null : skill);
            }
        }

        private bool Hostile(Unit u) => u.IsAlive && UnitRegistry.IsHostile(self.team, u.team);
        private static Vector3 Flat(Vector3 v) { v.y = 0f; return v; }
        private const float ShotHeight = 1.35f;
        /// <summary>The projectile material is HDR and blooms: stronger than this and every weapon looks white.</summary>
        private const float CoreGlow = 1.3f;
        /// <summary>The trail shader adds a white core as strong as the alpha: low alpha and squared colours keep the weapon's hue.</summary>
        private static Color Trail(Color c) => new Color(c.r * c.r, c.g * c.g, c.b * c.b, 0.3f);
        private static Vector3 MuzzleFrom(Vector3 p) => new Vector3(p.x, ShotHeight, p.z);

        /// <summary>Does the unit's circle touch the cone?</summary>
        private static bool InCone(Unit u, Vector3 origin, Vector3 dir, float length, float angle)
        {
            Vector3 to = Flat(u.Position - origin);
            float d = to.magnitude;
            if (d > length + u.radius) return false;
            if (d <= u.radius) return true;
            float slack = Mathf.Asin(Mathf.Clamp01(u.radius / d)) * Mathf.Rad2Deg;
            return Vector3.Angle(dir, to) <= angle * 0.5f + slack;
        }

        // ------------------------------------------------------------------ marks and weights on enemies

        private sealed class Tag
        {
            public Unit unit;
            public float mark, markBonus;
            public float heavy;
            public bool heavyStrong;
            public float rooted;
            public GroundMarker feet, sight;
        }

        private readonly List<Tag> tags = new List<Tag>(32);
        private readonly Stack<Tag> freeTags = new Stack<Tag>();

        private Tag FindTag(Unit u)
        {
            for (int i = 0; i < tags.Count; i++) if (tags[i].unit == u) return tags[i];
            return null;
        }

        private Tag TagFor(Unit u)
        {
            Tag t = FindTag(u);
            if (t != null) return t;
            t = freeTags.Count > 0 ? freeTags.Pop() : new Tag();
            t.unit = u;
            t.mark = t.markBonus = t.heavy = t.rooted = 0f;
            t.heavyStrong = false;
            t.feet = NewMarker();
            t.sight = NewMarker();
            tags.Add(t);
            return t;
        }

        private void RemoveTag(int i)
        {
            Tag t = tags[i];
            markerPool.Release(t.feet);
            markerPool.Release(t.sight);
            t.unit = null;
            freeTags.Push(t);
            tags.RemoveAt(i);
        }

        private float MarkOn(Unit u) { Tag t = u != null ? FindTag(u) : null; return t != null ? t.mark : 0f; }
        public bool IsMarked(Unit u) => MarkOn(u) > 0f;
        public bool IsWeighted(Unit u) { Tag t = u != null ? FindTag(u) : null; return t != null && t.heavy > 0f; }

        private void Mark(Unit u, float bonus)
        {
            if (u == null || !u.IsAlive) return;
            Tag t = TagFor(u);
            t.markBonus = t.mark > 0f ? Mathf.Max(t.markBonus, bonus) : bonus;
            t.mark = D.MarkDuration;
        }

        private void UpdateTags(float dt)
        {
            for (int i = tags.Count - 1; i >= 0; i--)
            {
                Tag t = tags[i];
                t.mark -= dt; t.heavy -= dt; t.rooted -= dt;
                if (t.unit == null || !t.unit.isActiveAndEnabled || !t.unit.IsAlive || (t.mark <= 0f && t.heavy <= 0f && t.rooted <= 0f)) { RemoveTag(i); continue; }
                Vector3 p = t.unit.Position;
                bool feet = t.heavy > 0f || t.rooted > 0f;
                if (t.feet.gameObject.activeSelf != feet) t.feet.gameObject.SetActive(feet);
                if (feet)
                {
                    float r = t.unit.radius + (t.rooted > 0f ? 0.45f : 0.28f);
                    t.feet.Set(t.rooted > 0f ? thickRing : thinRing, p, Quaternion.identity, new Vector3(r, 1f, r), D.Colors[(int)W.Anchor].WithAlpha(t.rooted > 0f ? 1f : 0.65f), 0.042f);
                }
                bool sight = t.mark > 0f;
                if (t.sight.gameObject.activeSelf != sight) t.sight.gameObject.SetActive(sight);
                if (sight)
                {
                    float r = 0.42f + Mathf.Sin(Time.time * 8f) * 0.04f;
                    t.sight.Set(thickRing, p, Quaternion.identity, new Vector3(r, 1f, r), D.Colors[(int)W.Longsight].WithAlpha(Mathf.Clamp01(t.mark / 0.5f)), t.unit.height + 0.75f);
                }
            }
        }

        // ------------------------------------------------------------------ Halo discs

        private struct Disc
        {
            public GroundMarker visual;
            public Vector3 position;
            public Unit target;
            public Vector3 lastTarget;
            public float damage, linger;
            public byte phase;              // 0 out, 1 lingering, 2 coming back
            public bool real;               // the thrown weapon itself (false = a spectral copy)
            public Kind kind;
            public AbilityDefinition skill;
        }

        private readonly Disc[] discs = new Disc[48];
        private int discCount;
        private int stacks;
        private float stackTimer;
        private GroundMarker[] orbit;

        private void ThrowDisc(Unit target, float damage)
        {
            damage *= 1f + D.HaloBonus[Mathf.Clamp(stacks, 0, D.HaloMaxStacks)];
            discOut = AddDisc(target, damage, Kind.Attack, null, MuzzleFrom(self.Position), true, 0);
        }

        private void ThrowSpectral(Unit target, float damage, Kind kind, AbilityDefinition skill, Vector3 from) =>
            AddDisc(target, damage, kind, skill, from, false, 0);

        private bool AddDisc(Unit target, float damage, Kind kind, AbilityDefinition skill, Vector3 from, bool real, byte phase)
        {
            if (discCount >= discs.Length) return false;
            discs[discCount++] = new Disc
            {
                visual = NewMarker(), position = from, target = target, lastTarget = target.Position, damage = damage,
                kind = kind, skill = skill, real = real, phase = phase, linger = D.HaloLinger,
            };
            return true;
        }

        private void RemoveDisc(int i)
        {
            markerPool.Release(discs[i].visual);
            discs[i] = discs[--discCount];
            discs[discCount] = default;
        }

        private void UpdateDiscs(float dt)
        {
            float back = D.HaloReturn + D.HaloReturnPerBonusAS * D.BonusAttackSpeed(attack.attacksPerSecond);
            for (int i = discCount - 1; i >= 0; i--)
            {
                Disc d = discs[i];
                if (d.phase == 0)
                {
                    bool valid = d.target != null && d.target.IsAlive;
                    if (valid) d.lastTarget = d.target.Position;
                    Vector3 to = Flat(d.lastTarget - d.position);
                    float dist = to.magnitude;
                    float step = Mathf.Lerp(D.HaloSpeedNear, D.HaloSpeedFar, dist / 6.5f) * dt;
                    if (dist <= step + (valid ? d.target.radius * 0.5f : 0f))
                    {
                        if (dist > 1e-3f) d.position += to.normalized * Mathf.Min(step, dist);
                        d.phase = 1;
                        if (valid)
                        {
                            Resolve(W.Halo, d.kind, d.skill, d.target, d.damage, d.position);
                            if (d.real && stacks > 0) stackTimer = D.HaloStackTime;
                        }
                    }
                    else d.position += to / dist * step;
                }
                else if (d.phase == 1)
                {
                    d.linger -= dt;
                    if (d.linger <= 0f) d.phase = 2;
                }
                else
                {
                    Vector3 to = Flat(self.Position - d.position);
                    float dist = to.magnitude;
                    if (dist <= self.radius + back * dt)
                    {
                        bool real = d.real;
                        RemoveDisc(i);
                        Catch(real);
                        continue;
                    }
                    d.position += to / dist * (back * dt);
                }
                float size = d.real ? 0.46f : 0.32f;
                d.visual.Set(thickRing, d.position, Quaternion.Euler(18f, Time.time * 900f, 0f), new Vector3(size, 1f, size),
                    D.Colors[(int)W.Halo].WithAlpha(d.real ? 1f : 0.6f), ShotHeight);
                discs[i] = d;
            }
        }

        private void Catch(bool real)
        {
            if (real)
            {
                discOut = false;
                if (Main == W.Halo) attack.ResetTimer();      // walk or Blink into the disc to attack sooner
                GameSfx.Play("arm_catch", 0.35f);
                return;
            }
            stacks = Mathf.Min(D.HaloMaxStacks, stacks + 1);
            stackTimer = D.HaloStackTime;
        }

        // ------------------------------------------------------------------ Leech Q: barrage

        private AbilityDefinition barrageSkill;
        private int barrageShotsLeft;
        private bool barrageOffHand;
        private float barrageTimer, barrageInterval;

        private void StartBarrage(AbilityDefinition a)
        {
            barrageSkill = a;
            barrageShotsLeft = D.BarrageShots + Mathf.FloorToInt(D.BarrageShotsPerBonusAS * D.BonusAttackSpeed(attack.attacksPerSecond) + 0.01f);
            barrageInterval = D.BarrageTime / barrageShotsLeft;
            barrageTimer = 0f;
            barrageOffHand = true;                              // the off-hand shoots first
            motor.SpeedMultiplier = D.BarrageMoveSpeed;
        }

        private void UpdateBarrage(float dt)
        {
            if (!BarrageActive) return;
            if (!self.IsAlive) { EndBarrage(); return; }
            barrageTimer -= dt;
            while (barrageTimer <= 0f && BarrageActive)
            {
                barrageTimer += barrageInterval;
                Unit t = UnitRegistry.NearestHostile(self.team, self.Position, D.BarrageRange + self.radius);
                if (t != null)
                {
                    motor.Face(t.Position);
                    Fire(barrageOffHand ? Off : barrageWeapon, Kind.Barrage, barrageSkill, t, attack.damage * D.BarrageDamage, MuzzleFrom(self.Position));
                    Aim(barrageInterval + 0.05f);
                }
                barrageOffHand = !barrageOffHand;
                if (--barrageShotsLeft == 0) EndBarrage();
            }
        }

        /// <summary>The barrage keeps firing Leech even if its own cost just emptied it.</summary>
        private const W barrageWeapon = W.Leech;

        private void EndBarrage()
        {
            if (barrageShotsLeft > 0 || barrageSkill != null) { if (motor != null) motor.SpeedMultiplier = 1f; }
            barrageShotsLeft = 0;
            barrageSkill = null;
        }

        // ------------------------------------------------------------------ Anchor Q: shackle

        private bool ShackleHasTarget()
        {
            for (int i = 0; i < tags.Count; i++) if (tags[i].heavy > 0f && tags[i].unit.IsAlive) return true;
            for (int i = 0; i < shotCount; i++) if (shots[i].weapon == W.Anchor) return true;   // also with the shot still in the air
            return false;
        }

        private void CastShackle(AbilityDefinition a)
        {
            for (int i = tags.Count - 1; i >= 0; i--) if (tags[i].heavy > 0f) ShackleUnit(tags[i], a);
            for (int i = 0; i < shotCount; i++) if (shots[i].weapon == W.Anchor) shots[i].shackle = a;
        }

        private void ShackleUnit(Tag t, AbilityDefinition a)
        {
            float seconds = t.heavyStrong ? D.SalvoShackleTime : D.ShackleTime;
            t.heavy = 0f;
            t.heavyStrong = false;
            t.rooted = seconds;
            Unit u = t.unit;
            u.ApplyRoot(seconds);
            FxSystem.Instance?.Burst(u.Position, u.radius + 0.9f, D.Colors[(int)W.Anchor], 0.35f);
            u.TakeDamage(a.damage, self);
            skills.NotifyAbilityHit(a, u, a.damage);
        }

        // ------------------------------------------------------------------ Cinder Q: cone, then an off-hand volley

        private readonly List<Unit> volleyTargets = new List<Unit>(32);
        private AbilityDefinition volleySkill;
        private float volleyTimer;
        private GroundMarker coneMarker;
        private float coneTimer;

        private void CastCone(AbilityDefinition a, Vector3 origin, Vector3 dir)
        {
            volleyTargets.Clear();
            var units = UnitRegistry.All;
            for (int i = 0; i < units.Count; i++)
                if (Hostile(units[i]) && InCone(units[i], origin, dir, a.range, a.coneAngle)) volleyTargets.Add(units[i]);
            foreach (Unit u in volleyTargets)
            {
                u.TakeDamage(a.damage, self);
                skills.NotifyAbilityHit(a, u, a.damage);
            }
            skills.NotifyResolved(a, volleyTargets.Count > 0 ? volleyTargets[0] : null);
            volleySkill = a;
            volleyTimer = volleyTargets.Count > 0 ? D.VolleyDelay : 0f;

            Color c = D.Colors[(int)W.Cinder];
            coneTimer = 0.3f;
            coneMarker.gameObject.SetActive(true);
            coneMarker.Set(MeshFactory.Sector(a.range, a.coneAngle, 0.05f), origin, Quaternion.LookRotation(dir, Vector3.up), Vector3.one, c.WithAlpha(0.55f), 0.03f);
            for (int i = 0; i < 6; i++)
                Streak(MuzzleFrom(origin), Quaternion.Euler(0f, Mathf.Lerp(-0.45f, 0.45f, i / 5f) * a.coneAngle, 0f) * dir, 26f, a.range, c, 0.3f);
        }

        private void UpdateVolley(float dt)
        {
            if (coneTimer > 0f)
            {
                coneTimer -= dt;
                if (coneTimer <= 0f) coneMarker.gameObject.SetActive(false);
                else coneMarker.SetColor(D.Colors[(int)W.Cinder].WithAlpha(0.55f * coneTimer / 0.3f));
            }
            if (volleyTimer <= 0f) return;
            volleyTimer -= dt;
            if (volleyTimer > 0f) return;
            // The off-hand of THIS moment fires: a swap during the cast or right after it changes the volley.
            foreach (Unit u in volleyTargets)
                if (u != null) Fire(Off, Kind.Volley, volleySkill, u, attack.damage, MuzzleFrom(self.Position));
            Aim(0.2f);
            volleyTargets.Clear();
        }

        // ------------------------------------------------------------------ Halo Q: sentry

        private struct Turret
        {
            public Transform model;
            public GroundMarker ring;
            public Vector3 position;
            public W weapon;
            public AbilityDefinition skill;
            public float arm, life, reload;
            public bool awake;
        }

        private readonly Turret[] sentries = new Turret[4];
        private int sentryCount;
        private W sentryWeapon;

        private void PlaceSentry(AbilityDefinition a, Vector3 at)
        {
            if (sentryCount >= Mathf.Min(sentries.Length, sentryModels.Length)) RemoveSentry(0);
            Transform model = null;
            foreach (Transform m in sentryModels) if (m != null && !m.gameObject.activeSelf) { model = m; break; }
            if (model != null)
            {
                model.position = at;
                model.gameObject.SetActive(true);
            }
            sentries[sentryCount++] = new Turret
            {
                model = model, ring = NewMarker(), position = at, weapon = sentryWeapon, skill = a, arm = D.SentryArm, life = D.SentryIdle,
            };
            FxSystem.Instance?.Burst(at, 0.9f, D.Colors[(int)sentryWeapon], 0.3f);
        }

        private void RemoveSentry(int i)
        {
            if (sentries[i].model != null) sentries[i].model.gameObject.SetActive(false);
            markerPool.Release(sentries[i].ring);
            sentryCount--;
            for (int k = i; k < sentryCount; k++) sentries[k] = sentries[k + 1];   // keeps the oldest first
            sentries[sentryCount] = default;
        }

        private void UpdateSentries(float dt)
        {
            float rate = D.SentryAttackSpeed * (1f + D.BonusAttackSpeed(attack.attacksPerSecond));
            for (int i = sentryCount - 1; i >= 0; i--)
            {
                ref Turret s = ref sentries[i];
                s.ring.Set(rangeRing, s.position, Quaternion.identity, new Vector3(D.SentryRange, 1f, D.SentryRange), D.Colors[(int)s.weapon].WithAlpha(s.awake ? 0.4f : 0.18f), 0.03f);
                if (s.arm > 0f) { s.arm -= dt; continue; }
                Unit t = UnitRegistry.NearestHostile(self.team, s.position, D.SentryRange);
                if (t != null && !s.awake) { s.awake = true; s.life = D.SentryActive; }
                s.life -= dt;
                s.reload -= dt;
                if (t != null)
                {
                    Vector3 look = Flat(t.Position - s.position);
                    if (s.model != null && look.sqrMagnitude > 0.01f) s.model.rotation = Quaternion.LookRotation(look, Vector3.up);
                    if (s.reload <= 0f)
                    {
                        s.reload = 1f / rate;
                        Fire(s.weapon, Kind.Sentry, s.skill, t, s.skill.damage, s.position + Vector3.up * 1.1f);
                    }
                }
                if (s.life <= 0f) RemoveSentry(i);
            }
        }

        // ------------------------------------------------------------------ R: salvo

        private readonly List<Unit> salvoTargets = new List<Unit>(32);
        private float salvoTimer;

        /// <summary>The flare stopped on an enemy (who already took its damage): blast around them, then every target is attacked.</summary>
        private void SalvoLands(Unit first)
        {
            Vector3 center = first.Position;
            float extra = salvoWeapon == W.Cinder ? D.SalvoCinderBlast : 0f;
            salvoTargets.Clear();
            salvoTargets.Add(first);
            var units = UnitRegistry.All;
            for (int i = 0; i < units.Count; i++)
                if (units[i] != first && Hostile(units[i]) && Flat(units[i].Position - center).magnitude <= D.SalvoRadius + units[i].radius) salvoTargets.Add(units[i]);
            for (int i = 0; i < salvoTargets.Count; i++)
            {
                Unit u = salvoTargets[i];
                float dmg = (i == 0 ? 0f : salvo.damage) + extra;
                if (dmg > 0f) u.TakeDamage(dmg, self);
                if (i > 0) skills.NotifyAbilityHit(salvo, u, salvo.damage);
            }
            FxSystem.Instance?.Burst(center, D.SalvoRadius, D.Colors[(int)salvoWeapon], 0.45f);
            salvoTimer = D.SalvoDelay;
        }

        private void UpdateSalvo(float dt)
        {
            if (salvoTimer <= 0f) return;
            salvoTimer -= dt;
            if (salvoTimer > 0f) return;
            Color c = D.Colors[(int)salvoWeapon];
            if (salvoWeapon == W.Leech) HealSelf(D.SalvoHeal);
            for (int i = 0; i < salvoTargets.Count; i++)
            {
                Unit u = salvoTargets[i];
                if (u == null) continue;
                Vector3 p = u.Position;
                Streak(p + Vector3.up * 9f, Vector3.down, 60f, 8.5f, c, 0.5f);
                if (salvoWeapon == W.Halo)
                {
                    int n = i == 0 ? 1 + D.SalvoHaloDiscs : 1;
                    for (int k = 0; k < n; k++)
                        AddDisc(u, 0f, Kind.Salvo, salvo, MuzzleFrom(p + Quaternion.Euler(0f, k * 60f, 0f) * Vector3.forward * (k * 0.25f)), false, 2);
                }
                Resolve(salvoWeapon, Kind.Salvo, salvo, u, attack.damage, p + Vector3.up * 9f);
            }
            salvoTargets.Clear();
        }

        // ------------------------------------------------------------------ shots, streaks, delayed splash

        private struct Shot
        {
            public Transform visual;
            public Vector3 position;
            public Unit target;
            public float speed, damage;
            public W weapon;
            public Kind kind;
            public AbilityDefinition skill;
            public AbilityDefinition shackle;    // Anchor shot that a shackle caught in the air: roots on arrival
        }

        private struct StreakFx { public Transform visual; public Vector3 position, direction; public float speed, left; }
        private struct DelayedHit { public Unit target; public float time, damage; public AbilityDefinition skill; }

        private readonly Shot[] shots = new Shot[96];
        private int shotCount;
        private readonly StreakFx[] streaks = new StreakFx[128];
        private int streakCount;
        private readonly DelayedHit[] delayed = new DelayedHit[128];
        private int delayedCount;

        private void RemoveShot(int i)
        {
            projectilePool.Release(shots[i].visual);
            shots[i] = shots[--shotCount];
            shots[shotCount] = default;
        }

        private void UpdateShots(float dt)
        {
            for (int i = shotCount - 1; i >= 0; i--)
            {
                Shot s = shots[i];
                if (s.target == null || !s.target.IsAlive) { RemoveShot(i); continue; }
                Vector3 to = s.target.Position + Vector3.up * ShotHeight - s.position;
                float step = s.speed * dt;
                if (to.magnitude <= step + s.target.radius * 0.5f)
                {
                    RemoveShot(i);
                    Resolve(s.weapon, s.kind, s.skill, s.target, s.damage, s.position);
                    if (s.shackle != null && s.target.IsAlive) ShackleUnit(TagFor(s.target), s.shackle);
                    continue;
                }
                s.position += to.normalized * step;
                s.visual.SetPositionAndRotation(s.position, Quaternion.LookRotation(to));
                shots[i] = s;
            }
        }

        private void Streak(Vector3 from, Vector3 dir, float speed, float length, Color c, float width)
        {
            if (streakCount >= streaks.Length || dir.sqrMagnitude < 1e-4f) return;
            Transform v = projectilePool.Get();
            skills.Style(v, from, width * 0.8f, c * CoreGlow, Trail(c), width);
            v.rotation = Quaternion.LookRotation(dir);
            streaks[streakCount++] = new StreakFx { visual = v, position = from, direction = dir, speed = speed, left = length };
        }

        private void RemoveStreak(int i)
        {
            projectilePool.Release(streaks[i].visual);
            streaks[i] = streaks[--streakCount];
            streaks[streakCount] = default;
        }

        private void Delay(Unit u, float time, float damage, AbilityDefinition skill)
        {
            if (delayedCount < delayed.Length) delayed[delayedCount++] = new DelayedHit { target = u, time = time, damage = damage, skill = skill };
        }

        private void UpdateFxAndSplash(float dt)
        {
            for (int i = streakCount - 1; i >= 0; i--)
            {
                ref StreakFx s = ref streaks[i];
                float step = Mathf.Min(s.speed * dt, s.left);
                s.position += s.direction * step;
                s.left -= step;
                s.visual.position = s.position;
                if (s.left <= 0f) RemoveStreak(i);
            }
            for (int i = delayedCount - 1; i >= 0; i--)
            {
                delayed[i].time -= dt;
                if (delayed[i].time > 0f) continue;
                DelayedHit h = delayed[i];
                delayed[i] = delayed[--delayedCount];
                if (h.target == null || !h.target.IsAlive) continue;
                h.target.TakeDamage(h.damage, self);
                if (h.skill != null) skills.NotifyAbilityHit(h.skill, h.target, h.damage);
            }
        }

        // ------------------------------------------------------------------ combos

        private sealed class ComboState { public int step; public float lastTime; }
        private readonly ComboState[] combos = NewComboStates();

        private static ComboState[] NewComboStates()
        {
            var s = new ComboState[D.Combos.Length];
            for (int i = 0; i < s.Length; i++) s[i] = new ComboState();
            return s;
        }

        /// <summary>Follows your last actions (Q W R keys, A = attack that fired) and names a finished weapon combo.</summary>
        private void Track(char action)
        {
            float now = Time.time;
            for (int i = 0; i < combos.Length; i++)
            {
                D.Combo def = D.Combos[i];
                ComboState st = combos[i];
                if (st.step > 0 && now - st.lastTime > D.ComboStepTime) st.step = 0;
                if (def.steps[st.step] != action)
                {
                    if (action == 'A' && st.step > 0) { st.lastTime = now; continue; }    // weaving extra attacks is fine
                    st.step = 0;
                    if (def.steps[0] != action) continue;
                }
                if (st.step == 0 && (Main != def.main || (def.off >= 0 && (int)Off != def.off))) continue;
                st.lastTime = now;
                if (++st.step < def.steps.Length) continue;
                st.step = 0;
                ComboLanded?.Invoke(def.name);
            }
        }

        // ------------------------------------------------------------------ update

        private ComponentPool<Transform> projectilePool;
        private ComponentPool<GroundMarker> markerPool;
        private Mesh thinRing, thickRing, rangeRing;
        private float aimTimer;

        private void Aim(float seconds) => aimTimer = Mathf.Max(aimTimer, seconds);

        private GroundMarker NewMarker()
        {
            GroundMarker m = markerPool.Get();
            m.SetMaterial(skills.transparentMaterial);
            return m;
        }

        /// <summary>Pools are made on first use, so the other heroes pay nothing for this kit.</summary>
        private bool Ready()
        {
            if (skills != null) return true;
            if (PlayerSkillSystem.Instance == null) return false;
            skills = PlayerSkillSystem.Instance;
            skills.AbilityHit += OnAbilityHit;
            skills.SkillshotResolved += OnSkillshotResolved;
            var root = new GameObject("ArsenalFx").transform;
            root.SetParent(skills.transform, false);
            projectilePool = new ComponentPool<Transform>(skills.projectilePrefab, root, 48);
            markerPool = new ComponentPool<GroundMarker>(skills.markerPrefab, root, 48);
            thinRing = MeshFactory.Ring(1f, 0.05f, 0.03f, 64);
            rangeRing = MeshFactory.Ring(1f, 0.008f, 0.004f, 96);
            thickRing = MeshFactory.Ring(1f, 0.24f, 0.05f, 48);
            coneMarker = NewMarker();
            coneMarker.gameObject.SetActive(false);
            orbit = new GroundMarker[10];
            for (int i = 0; i < orbit.Length; i++) { orbit[i] = NewMarker(); orbit[i].gameObject.SetActive(false); }
            return true;
        }

        private void Update()
        {
            if (!Active || !Ready()) return;
            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            for (int i = 0; i < D.Count; i++) if (i != (int)Main && skillCd[i] > 0f) skillCd[i] -= dt;
            if (assembleTimer > 0f) assembleTimer -= dt;
            if (stacks > 0 && (stackTimer -= dt) <= 0f) stacks = 0;

            UpdateBarrage(dt);
            UpdateVolley(dt);
            UpdateSalvo(dt);
            UpdateSentries(dt);
            UpdateShots(dt);
            UpdateDiscs(dt);
            UpdateFxAndSplash(dt);
            UpdateTags(dt);
            UpdateOrbit();

            aimTimer -= dt;
            if (bodyAnimator != null) bodyAnimator.extraAim = aimTimer > 0f ? 1f : 0f;
        }

        /// <summary>Held extra discs circle the hero (up to ten are drawn; the HUD shows the exact number).</summary>
        private void UpdateOrbit()
        {
            int show = Mathf.Min(stacks, orbit.Length);
            for (int i = 0; i < orbit.Length; i++)
            {
                bool on = i < show;
                if (orbit[i].gameObject.activeSelf != on) orbit[i].gameObject.SetActive(on);
                if (!on) continue;
                float a = Time.time * 2.4f + i * Mathf.PI * 2f / show;
                orbit[i].Set(thickRing, self.Position + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * 1.05f, Quaternion.identity, new Vector3(0.17f, 1f, 0.17f), D.Colors[(int)W.Halo].WithAlpha(0.8f), 1.1f);
            }
        }
    }
}
