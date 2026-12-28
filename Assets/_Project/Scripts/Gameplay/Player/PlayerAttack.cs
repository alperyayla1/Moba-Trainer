using MobaTrainer.Persistence;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// A hero whose attacks follow their own rules (the Armorer's weapons). Without one,
    /// <see cref="PlayerAttack"/> works exactly as described there.
    /// </summary>
    public interface IAttackKit
    {
        /// <summary>Edge-to-edge range against this target (null = the general attack range).</summary>
        float RangeFor(Unit target, float baseRange);
        /// <summary>False = in range but not allowed to start an attack yet.</summary>
        bool CanStartAttack(Unit target);
        /// <summary>A windup starts: lock in the weapon and return its length.</summary>
        float BeginAttack(Unit target, float baseWindup, out bool uncancellable);
        /// <summary>The windup finished.</summary>
        void FinishAttack(Unit target, float damage);
    }

    /// <summary>
    /// Auto-attack state machine built for orb-walking:
    /// <list type="bullet">
    /// <item>The attack timer starts when the windup starts (interval = 1 / attacksPerSecond).</item>
    /// <item>Any move order during the windup cancels the attack and refunds the timer.</item>
    /// <item>Once the windup completes the hit is committed (projectile launched) and the
    ///   player is free to move for the rest of the interval — that's the orb-walk window.</item>
    /// </list>
    /// </summary>
    [RequireComponent(typeof(Unit), typeof(PlayerMotor))]
    public class PlayerAttack : MonoBehaviour
    {
        [Header("Attack")]
        [Tooltip("Edge-to-edge range, like most MOBAs.")]
        public float attackRange = 5.5f;
        public float attacksPerSecond = 1.25f; // doubled for intense training
        [Tooltip("Fraction of the attack interval spent winding up (can't move without cancelling).")]
        [Range(0.05f, 0.6f)] public float windupFraction = 0.18839f;
        public float damage = 40f;

        [Header("Projectile")]
        public bool ranged = true;
        public float projectileSpeed = 20f;

        [Header("Targeting")]
        [Tooltip("Extra acquisition radius around the attack-move point / player.")]
        public float acquisitionBonus = 1.5f;

        public enum State { Idle, Windup }

        public State CurrentState { get; private set; }
        public Unit Target { get; private set; }
        public bool AttackMoveActive { get; private set; }
        public bool Holding { get; private set; }
        public float WindupTime => windupFraction / Mathf.Max(0.01f, attacksPerSecond);
        public float Interval => 1f / Mathf.Max(0.01f, attacksPerSecond);
        /// <summary>Length of the current (or last) windup; kits may change it per shot.</summary>
        public float WindupTotal => windupTotal;
        public float WindupProgress => CurrentState == State.Windup ? 1f - windupRemaining / Mathf.Max(0.0001f, windupTotal) : 0f;

        /// <summary>Set by HeroRoster / ArsenalKit for heroes with their own attack rules, else null.</summary>
        [System.NonSerialized] public IAttackKit kit;
        /// <summary>With a kit: orders this close to the end of a windup no longer cancel it (one 30 Hz tick).</summary>
        public const float CancelGrace = 1f / 30f;
        /// <summary>The current windup will finish whatever you order now; the order runs right after it.</summary>
        public bool IsLockedIn => CurrentState == State.Windup && kit != null && (windupUncancellable || windupRemaining <= CancelGrace);
        /// <summary>General attack range right now (the held weapon can change it).</summary>
        public float CurrentRange => RangeTo(null);
        private float RangeTo(Unit target) => kit != null ? kit.RangeFor(target, attackRange) : attackRange;
        private Unit windupTarget;
        private bool windupUncancellable;
        private float windupTotal;
        public float CooldownRemaining => cooldownRemaining;

        // --- metrics (read by scenarios / stats) ---
        public int AttacksStarted { get; private set; }
        public int AttacksCompleted { get; private set; }
        public int AttacksCancelled { get; private set; }
        public float DamageDealt { get; set; }

        public event System.Action<Unit> AttackCommitted;
        public event System.Action AttackCancelled;

        private Unit self;
        private PlayerMotor motor;
        private float cooldownRemaining;
        private float windupRemaining;
        private Vector3 attackMovePoint;

        private PlayerAbilities abilities;

        private void Awake()
        {
            self = GetComponent<Unit>();
            motor = GetComponent<PlayerMotor>();
            abilities = GetComponent<PlayerAbilities>();
        }

        public void ResetAttack()
        {
            CurrentState = State.Idle;
            Target = null;
            windupTarget = null;
            motor.Held = false;
            AttackMoveActive = false;
            Holding = false;
            cooldownRemaining = 0f;
            windupRemaining = 0f;
            AttacksStarted = AttacksCompleted = AttacksCancelled = 0;
            DamageDealt = 0f;
        }

        public bool InRange(Unit target)
        {
            if (target == null) return false;
            Vector3 d = target.Position - self.Position;
            d.y = 0f;
            float reach = RangeTo(target) + self.radius + target.radius;
            return d.sqrMagnitude <= reach * reach;
        }

        // ------------------------------------------------------------------ orders

        public void OrderAttack(Unit target)
        {
            stopped = false;
            Holding = false;
            AttackMoveActive = false;
            if (target == Target) return; // re-clicking the same target never resets a windup
            CancelWindup();
            Target = target;
        }

        public void OrderAttackMove(Vector3 point)
        {
            stopped = false;
            Holding = false;
            CancelWindup();
            Target = null;
            AttackMoveActive = true;
            attackMovePoint = Arena.ClampStatic(point, self.radius);
            float reach = CurrentRange + self.radius + acquisitionBonus;
            if (SettingsManager.Current.attackMoveOnCursor)
            {
                // "Attack move on cursor": of the enemies you can reach, hit the one closest to the CURSOR.
                Target = ClosestTo(point, self.Position, reach)
                         ?? UnitRegistry.NearestHostile(self.team, point, acquisitionBonus + 1f);
            }
            else
            {
                // Default: the enemy closest to your CHAMPION, else one right at the clicked point.
                Target = UnitRegistry.NearestHostile(self.team, self.Position, CurrentRange + self.radius)
                         ?? UnitRegistry.NearestHostile(self.team, point, acquisitionBonus + 1f);
            }
            if (Target == null) motor.MoveTo(point);
        }

        /// <summary>Hostile within <paramref name="reach"/> of <paramref name="from"/> that is closest to <paramref name="point"/>.</summary>
        private Unit ClosestTo(Vector3 point, Vector3 from, float reach)
        {
            Unit best = null;
            float bestSq = float.MaxValue;
            var all = UnitRegistry.All;
            for (int i = 0; i < all.Count; i++)
            {
                Unit u = all[i];
                if (!u.IsAlive || !UnitRegistry.IsHostile(self.team, u.team)) continue;
                Vector3 d = u.Position - from;
                d.y = 0f;
                float r = reach + u.radius;
                if (d.sqrMagnitude > r * r) continue;
                Vector3 c = u.Position - point;
                c.y = 0f;
                if (c.sqrMagnitude < bestSq) { bestSq = c.sqrMagnitude; best = u; }
            }
            return best;
        }

        /// <summary>Called for plain move orders.</summary>
        public void ClearOrders()
        {
            stopped = false;
            Holding = false;
            AttackMoveActive = false;
            Target = null;
            CancelWindup();
        }

        public void OrderStop()
        {
            ClearOrders();
            stopped = true;     // like the classic MOBA Stop: stand still, don't auto-attack until the next order
        }

        /// <summary>True after Stop until the next move / attack order: idle auto-attacks stay off.</summary>
        private bool stopped;

        public void OrderHold()
        {
            ClearOrders();
            Holding = true;
        }

        /// <summary>Makes the next attack available now (catching the returning disc).</summary>
        public void ResetTimer()
        {
            if (CurrentState != State.Windup) cooldownRemaining = 0f;
        }

        /// <param name="force">Also ends a windup that orders can't cancel (death, instant abilities, menus).</param>
        public void CancelWindup(bool force = false)
        {
            if (CurrentState != State.Windup || (!force && IsLockedIn)) return;
            CurrentState = State.Idle;
            motor.Held = false;
            cooldownRemaining = 0f; // cancelled attacks refund the timer
            AttacksCancelled++;
            AttackCancelled?.Invoke();
        }

        // ------------------------------------------------------------------ update

        /// <summary>While true the unit never starts attacks on its own (countdown, results, menus).</summary>
        public bool Suspended
        {
            get => suspended;
            set
            {
                suspended = value;
                if (value)
                {
                    CancelWindup(true);
                    ClearOrders();
                }
            }
        }
        private bool suspended;

        private void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            if (cooldownRemaining > 0f) cooldownRemaining -= dt;
            if (suspended) return;

            if (CurrentState == State.Windup && (windupTarget == null || !windupTarget.IsAlive))
            {
                CurrentState = State.Idle;
                motor.Held = false;
                cooldownRemaining = 0f;
            }
            if (Target != null && !Target.IsAlive) Target = null;

            if (CurrentState == State.Windup)
            {
                motor.Held = IsLockedIn;      // a move order given now waits for the shot, then runs
                motor.Face(windupTarget.Position);
                windupRemaining -= dt;
                if (windupRemaining <= 0f) Commit();
                return;
            }

            if (motor.IsDashing || motor.Paused) return; // no attacks or chasing during a cast time
            if (abilities != null && abilities.IsCharging) return; // no attacks while charging a beam

            if (Target == null) AcquireAutomatically();

            if (Target == null)
            {
                if (AttackMoveActive && !motor.HasDestination)
                {
                    // Resume walking to the attack-move point after a kill; finish when arrived.
                    Vector3 d = attackMovePoint - self.Position;
                    d.y = 0f;
                    if (d.sqrMagnitude > 0.09f) motor.MoveTo(attackMovePoint);
                    else AttackMoveActive = false;
                }
                return;
            }

            if (InRange(Target))
            {
                motor.Stop();
                motor.Face(Target.Position);
                if (cooldownRemaining <= 0f && (kit == null || kit.CanStartAttack(Target))) StartWindup();
            }
            else if (Holding)
            {
                Target = null;
            }
            else
            {
                motor.MoveTo(Target.Position);
            }
        }

        private void AcquireAutomatically()
        {
            if (AttackMoveActive)
            {
                float reach = CurrentRange + self.radius + acquisitionBonus;
                Target = SettingsManager.Current.attackMoveOnCursor
                    ? ClosestTo(attackMovePoint, self.Position, reach)
                    : UnitRegistry.NearestHostile(self.team, self.Position, reach);
                return;
            }
            bool idle = !motor.HasDestination;
            if (Holding || (idle && !stopped && SettingsManager.Current.autoAttackWhenIdle))
            {
                Target = UnitRegistry.NearestHostile(self.team, self.Position, CurrentRange + self.radius);
            }
        }

        private void StartWindup()
        {
            CurrentState = State.Windup;
            windupTarget = Target;
            windupUncancellable = false;
            windupTotal = kit != null ? kit.BeginAttack(Target, WindupTime, out windupUncancellable) : WindupTime;
            windupRemaining = windupTotal;
            cooldownRemaining = Interval;
            AttacksStarted++;
        }

        private void Commit()
        {
            CurrentState = State.Idle;
            AttacksCompleted++;
            motor.Held = false;
            Unit t = windupTarget;
            if (kit != null) kit.FinishAttack(t, damage);
            else if (ranged && PlayerSkillSystem.Instance != null)
            {
                PlayerSkillSystem.Instance.FireHoming(self, t, projectileSpeed, damage);
            }
            else
            {
                DamageDealt += t.TakeDamage(damage, self);
            }
            AttackCommitted?.Invoke(t);

            if (AttackMoveActive && !t.IsAlive && Target == t) Target = null;
        }
    }
}
