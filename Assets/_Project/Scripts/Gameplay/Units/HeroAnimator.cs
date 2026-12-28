using System;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// Animation of the Blender heroes. Every attack and skill has its own clip, and its hit frame is timed to the real
    /// windup or cast time. The Animator has two layers: the whole body, and an upper body layer that carries an action
    /// on while the legs run (barrage, charging, moving right after a shot). A cancelled attack drops its clip at once.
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

        public const string WalkSpeed = "WalkSpeed", ActionSpeed = "ActionSpeed";
        private const float MoveThreshold = 0.25f, HitGap = 0.6f;

        private Unit unit;
        private PlayerAttack attack;
        private PlayerAbilities abilities;
        private ArsenalKit kit;

        private Vector3 lastPos;
        private float speed, hitCooldown, upperWeight, time, lead;
        private bool wasWindup, attackCommitted, looping, dead;
        private Clip action;
        private string baseState = "";

        /// <summary>The attack, skill, blink or hit clip playing now, or null (idle / walking).</summary>
        public string CurrentAction => action?.name;
        /// <summary>State of the whole-body layer: Idle, Walk or the current action.</summary>
        public string BaseState => baseState;
        public float ActionTime => time;

        private void Awake()
        {
            unit = GetComponentInParent<Unit>();
            attack = GetComponentInParent<PlayerAttack>();
            abilities = GetComponentInParent<PlayerAbilities>();
            kit = GetComponentInParent<ArsenalKit>();
        }

        private void OnEnable()
        {
            lastPos = transform.position;
            speed = upperWeight = 0f;
            action = null;
            baseState = "";
            wasWindup = dead = false;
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
            baseState = "";                                    // restart even if the same clip is still fading out
            animator.CrossFadeInFixedTime(name, 0.05f, 1, 0f);
        }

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
                if (!dead) { dead = true; Base("Death", 0.08f, 0f); }
                Upper(0f, dt);
                return;
            }
            dead = false;

            UpdateAction(dt, moving);

            if (action != null && !moving) Base(action.name, 0.06f, time);
            else if (moving) Base("Walk", 0.12f, 0f);
            else Base("Idle", 0.18f, 0f);
            animator.SetFloat(WalkSpeed, Mathf.Clamp(speed / Mathf.Max(0.1f, walkClipSpeed), 0.55f, 2.4f));
            Upper(action != null && moving ? 1f : 0f, dt);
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

        private void Base(string state, float fade, float at)
        {
            if (baseState == state) return;
            baseState = state;
            animator.CrossFadeInFixedTime(state, fade, 0, at);
        }

        private void Upper(float target, float dt)
        {
            upperWeight = Mathf.MoveTowards(upperWeight, target, dt * (target > 0f ? 14f : 7f));
            animator.SetLayerWeight(1, upperWeight);
        }
    }
}
