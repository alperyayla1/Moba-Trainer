using System;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// Animation of the Blender heroes. Every attack and skill has its own clip, and its hit frame is timed to the real
    /// windup or cast time. The Animator has two layers: the whole body, and an upper body layer that carries an action
    /// on while the legs run (barrage, charging, moving right after a shot). A cancelled attack drops its clip at once.
    /// The model also carries weight: it swings into turns, leans into a start, brakes when it stops. Looks only; the
    /// motor turns and moves the unit as instantly as before. From clip to clip <see cref="PoseBlend"/> carries the momentum.
    /// </summary>
    public class HeroAnimator : MonoBehaviour
    {
        [Serializable]
        public class Clip
        {
            public string name;
            public float length;
            [Tooltip("Seconds into the clip when the shot or spell leaves.")]
            public float hit;
        }

        public Animator animator;
        public Clip[] clips = new Clip[0];
        [Tooltip("Clip of the Q, W and E skill. Armorer skills are picked by their shape.")]
        public string[] slotClips = new string[0];
        [Tooltip("World distance covered by one second of the Walk clip at speed 1.")]
        public float walkClipSpeed = 3f;
        [Tooltip("Length of the Walk clip in seconds. Every other start begins with the other foot.")]
        public float walkLength = 0.8f;
        [Tooltip("Looping clip for standing still, one per weapon in the main hand (Armorer). Empty: the hero stays in Idle.")]
        public string[] stances = new string[0];
        [Tooltip("Walk clip for every weapon in the main hand (Armorer): the same steps, another way to carry it. Empty: Walk.")]
        public string[] walks = new string[0];
        [Tooltip("Seconds in the ready stance (Idle) after an attack or skill before the body straightens into the stance of its weapon.")]
        public float stanceDelay = 0.6f;

        [Header("Weight (looks only)")]
        [Tooltip("Seconds the body needs to swing into a new direction.")]
        public float turnTime = 0.065f;
        [Tooltip("Degrees: forward when starting, back when braking.")]
        public float leanAngle = 11f;
        [Tooltip("Degrees: into a turn while running.")]
        public float bankAngle = 10f;

        public const string WalkSpeed = "WalkSpeed", ActionSpeed = "ActionSpeed";
        private const float MoveThreshold = 0.25f, HitGap = 0.6f;

        private Unit unit;
        private PlayerAttack attack;
        private PlayerAbilities abilities;
        private ArsenalKit kit;
        private PoseBlend body;

        private Vector3 lastPos;
        private float speed, hitCooldown, upperWeight, time, lead;
        private bool wasWindup, attackCommitted, looping, dead, restart, alert;
        private Clip action;
        private string baseState = "", walkState = "";

        private Quaternion baseRotation;
        private float viewYaw, yawVelocity, slowSpeed, lean, bank, settle, still;
        private bool otherFoot;

        /// <summary>The attack, skill, blink or hit clip playing now, or null (idle / walking).</summary>
        public string CurrentAction => action?.name;
        /// <summary>State of the whole-body layer: Idle, a stance, Walk, Stop or the current action.</summary>
        public string BaseState => baseState;
        public float ActionTime => time;
        /// <summary>The walk clip playing now.</summary>
        public string WalkState => walkState;
        /// <summary>How this hero stands with the weapon it holds, or null.</summary>
        public string Stance => kit != null && (int)kit.Main < stances.Length ? stances[(int)kit.Main] : null;

        private void Awake()
        {
            unit = GetComponentInParent<Unit>();
            attack = GetComponentInParent<PlayerAttack>();
            abilities = GetComponentInParent<PlayerAbilities>();
            kit = GetComponentInParent<ArsenalKit>();
            baseRotation = transform.localRotation;
            if (animator != null && !animator.TryGetComponent(out body)) body = animator.gameObject.AddComponent<PoseBlend>();
        }

        private void OnEnable()
        {
            lastPos = transform.position;
            speed = upperWeight = 0f;
            action = null;
            baseState = "";
            wasWindup = dead = restart = alert = false;
            yawVelocity = slowSpeed = lean = bank = settle = still = 0f;
            if (transform.parent != null) viewYaw = transform.parent.eulerAngles.y;
            if (abilities != null) abilities.AbilityCast += OnAbilityCast;
            if (attack != null) attack.AttackCommitted += OnAttackCommitted;
            if (unit != null) unit.Damaged += OnDamaged;
        }

        private void OnDisable()
        {
            if (abilities != null) abilities.AbilityCast -= OnAbilityCast;
            if (attack != null) attack.AttackCommitted -= OnAttackCommitted;
            if (unit != null) unit.Damaged -= OnDamaged;
        }

        private void OnAttackCommitted(Unit target) => attackCommitted = true;

        private void OnAbilityCast(int slot, AbilityDefinition ability, Vector3 point)
        {
            string clip = ClipFor(slot, ability);
            if (clip == null) return;
            // The swap interrupts nothing, so it never covers a shot that is still coming.
            if (ability.shape == AbilityShape.WeaponSwap && action != null && (looping || time < action.hit)) return;
            Play(clip, ability.shape == AbilityShape.ChargedBeam ? ability.releaseLock : ability.castTime, false);
        }

        private void OnDamaged(Unit u, float amount, Unit source)
        {
            if (action != null || hitCooldown > 0f || amount <= 0f || !u.IsAlive) return;
            hitCooldown = HitGap;
            Play("Hit", 0f, false);
        }

        /// <summary>Clip of an ability, or null when it has none of its own (the barrage loops while it fires).</summary>
        public string ClipFor(int slot, AbilityDefinition ability)
        {
            if (ability == null) return null;
            switch (ability.shape)
            {
                case AbilityShape.Blink: return "Blink";
                case AbilityShape.WeaponSwap: return "Swap";
                case AbilityShape.ConeVolley: return "FanFire";
                case AbilityShape.Shackle: return "Shackle";
                case AbilityShape.Sentry: return "Sentry";
                case AbilityShape.Barrage: return null;
            }
            return slot >= 0 && slot < slotClips.Length ? slotClips[slot] : null;
        }

        private Clip Find(string name)
        {
            foreach (Clip c in clips) if (c.name == name) return c;
            return null;
        }

        private void Play(string name, float hitIn, bool loop)
        {
            Clip c = Find(name);
            if (c == null) return;
            action = c;
            time = 0f;
            looping = loop;
            // Before the hit frame the clip runs at the speed that makes it land on time, afterwards at its own.
            lead = c.hit > 0f && hitIn > 0.01f ? Mathf.Clamp(c.hit / hitIn, 0.5f, 5f) : 1f;
            restart = true;                                    // on the whole body too if it stands, even if it is the same clip again
            alert = true;
            animator.Play(name, 1, 0f);
            // Quick shots arrive quickly: the body has to be in the clip by the time it leaves.
            Flow(hitIn > 0.01f ? Mathf.Clamp(hitIn * 0.8f, 0.06f, 0.16f) : name == "Hit" ? 0.08f : name == "Blink" ? 0.10f : 0.14f);
        }

        private void Flow(float seconds) { if (body != null) body.Flow(seconds); }

        private void Stop() { action = null; looping = false; }

        private void Update()
        {
            float dt = Time.deltaTime;
            if (animator == null || dt <= 0f) return;

            Vector3 pos = transform.position, d = pos - lastPos;
            d.y = 0f;
            lastPos = pos;
            float inst = d.magnitude > 1.2f ? 0f : d.magnitude / dt;   // ignore blink teleports
            speed = Mathf.Lerp(speed, inst, 1f - Mathf.Exp(-18f * dt));
            bool moving = speed > MoveThreshold;
            hitCooldown -= dt;

            if (unit != null && !unit.IsAlive)
            {
                Stop();
                animator.SetFloat(ActionSpeed, 1f);
                if (!dead) { dead = true; Base("Death", 0.12f, 0f); }
                Upper(false);
                return;
            }
            dead = false;

            UpdateAction(dt, moving);

            string stance = Stance;
            if (stance != null && baseState != stance && Array.IndexOf(stances, baseState) >= 0) Base(stance, 0.35f, 0f);   // another weapon
            still = action == null && !moving && (baseState == "Idle" || baseState == stance) ? still + dt : 0f;
            if (action != null && !moving)
            {
                if (restart) baseState = "";
                Base(action.name, 0.10f, time);
            }
            else if (moving) Walk();                               // a shot on the move leaves the legs alone: they keep their step
            else if (baseState == "Walk" && (stance == null || alert) && Find("Stop") is Clip stop)      // brake: the weight goes back, then settles
            {
                settle = stop.length;
                animator.SetFloat(ActionSpeed, 1f);
                Base("Stop", 0.20f, 0f);
            }
            else if (baseState == "Stop" && settle > 0.12f) settle -= dt;
            else if (stance != null && (!alert || still > stanceDelay)) { alert = false; Base(stance, baseState == "Walk" ? 0.38f : 0.45f, 0f); }   // nothing going on: stand tall
            else Base("Idle", 0.28f, 0f);
            restart = false;
            animator.SetFloat(WalkSpeed, Mathf.Clamp(speed / Mathf.Max(0.1f, walkClipSpeed), 0.55f, 2.4f));
            Upper(action != null && moving);
        }

        /// <summary>After the motor has turned the unit: the body follows a moment later and leans with its own weight.</summary>
        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f || transform.parent == null) return;
            float yaw = transform.parent.eulerAngles.y;
            // An attack or spell turns the body at once: the shot leaves straight at the target.
            bool aiming = action != null && !(looping && upperWeight > 0.5f);
            if (aiming) { viewYaw = Mathf.MoveTowardsAngle(viewYaw, yaw, 5400f * dt); yawVelocity = 0f; }
            else viewYaw = Mathf.SmoothDampAngle(viewYaw, yaw, ref yawVelocity, turnTime, Mathf.Infinity, dt);
            slowSpeed = Mathf.Lerp(slowSpeed, dead ? 0f : speed, 1f - Mathf.Exp(-5f * dt));
            float top = Mathf.Max(0.1f, walkClipSpeed), ease = 1f - Mathf.Exp(-13f * dt);
            lean = Mathf.Lerp(lean, dead || aiming ? 0f : Mathf.Clamp((speed - slowSpeed) / top, -0.45f, 1f) * leanAngle, ease);
            bank = Mathf.Lerp(bank, dead || aiming ? 0f : -Mathf.Clamp(yawVelocity / 420f, -1f, 1f) * Mathf.Clamp01(speed / top) * bankAngle, ease);
            transform.localRotation = Quaternion.Euler(0f, Mathf.DeltaAngle(yaw, viewYaw), 0f) * Quaternion.Euler(lean, 0f, bank) * baseRotation;
        }

        private void UpdateAction(float dt, bool moving)
        {
            bool windup = attack != null && attack.CurrentState == PlayerAttack.State.Windup;
            if (windup && !wasWindup) { attackCommitted = false; Play("Attack", attack.WindupTotal, false); }
            else if (!windup && wasWindup && !attackCommitted && action != null && action.name == "Attack") Stop();   // cancelled
            wasWindup = windup;

            string hold = kit != null && kit.BarrageActive ? "Barrage" : abilities != null && abilities.IsCharging ? "Charge" : null;
            if (hold != null)
            {
                bool swapping = action != null && action.name == "Swap";
                if (!swapping && (action == null || action.name != hold)) Play(hold, 0f, true);
            }
            else if (looping) Stop();

            if (action == null) return;
            float rate = time < action.hit ? lead : 1f;
            time += dt * rate;
            animator.SetFloat(ActionSpeed, rate);
            if (looping) return;
            // Moving on after the shot cuts the follow-through short, so orb-walking looks crisp.
            if (time >= action.length || (moving && time > action.hit + 0.16f && action.name != "Swap")) Stop();
        }

        private void Base(string state, float flow, float at)
        {
            if (baseState == state) return;
            baseState = state;
            animator.PlayInFixedTime(state, 0, at);
            Flow(flow);
        }

        private void Walk()
        {
            string want = kit != null && (int)kit.Main < walks.Length ? walks[(int)kit.Main] : "Walk";
            if (baseState == "Walk" && walkState == want) return;
            float at;
            if (baseState == "Walk") at = Mathf.Repeat(animator.GetCurrentAnimatorStateInfo(0).normalizedTime, 1f) * walkLength;      // another weapon: the steps go on
            else { otherFoot = !otherFoot; at = otherFoot ? walkLength * 0.5f : 0f; }
            Flow(baseState == "Walk" ? 0.32f : 0.20f);
            baseState = "Walk";
            walkState = want;
            animator.PlayInFixedTime(want, 0, at);
        }

        private void Upper(bool on)
        {
            float weight = on ? 1f : 0f;
            if (weight == upperWeight) return;
            upperWeight = weight;
            animator.SetLayerWeight(1, weight);
            Flow(on ? 0.12f : 0.22f);
        }
    }
}
