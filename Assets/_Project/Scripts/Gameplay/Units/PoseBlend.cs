using System.Collections.Generic;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// Carries the momentum of the body from one clip into the next. The Animator jumps to the new clip at once (so hit
    /// frames stay exact); this keeps every joint where it was and how fast it was turning, and lets that difference run
    /// out along a smooth curve. Unlike a cross-fade, nothing slows down half way, slides or changes speed with a jerk.
    /// Looks only.
    /// </summary>
    [DefaultExecutionOrder(-50)]                                  // before everything that reads hands or weapons in LateUpdate
    public class PoseBlend : MonoBehaviour
    {
        /// <summary>How far the momentum may carry a joint past where it was (radians / metres).</summary>
        private const float MaxSwing = 0.35f, MaxSlide = 0.10f;
        /// <summary>Largest value of the speed part of the curve below, for speed 1 and time 1.</summary>
        private const float SpeedPeak = 0.18f;

        private class Joint
        {
            public Transform t;
            public bool moves;                                    // also slides (hips, floating parts), not only turns
            public Quaternion last, before, clip;                 // shown in the last two frames; what the clip alone wanted
            public Vector3 lastPos, beforePos, clipPos;
            public Vector3 turn, turnSpeed, slide, slideSpeed;    // difference to the clip when the flow began
        }

        private enum Phase { Rest, Coast, Flow }

        private readonly List<Joint> joints = new List<Joint>();
        private Phase phase;
        private float wanted, length, clock, lastDt;
        private int poses;                                        // how many poses in a row are known

        /// <summary>The Animator changes its clip in this frame: let the body flow into it over this many seconds.</summary>
        public void Flow(float seconds) => wanted = Mathf.Max(wanted, seconds);

        private void Awake()
        {
            var seen = new HashSet<Transform>();
            foreach (SkinnedMeshRenderer r in GetComponentsInChildren<SkinnedMeshRenderer>(true))
                foreach (Transform bone in r.bones)
                    for (Transform t = bone; t != null && t != transform && seen.Add(t); t = t.parent)
                        joints.Add(new Joint { t = t, moves = t.name == "Hips" || t.name.StartsWith("Float") });
            foreach (Transform t in GetComponentsInChildren<Transform>(true))                      // a weapon turning in the fingers has no skin of its own
                if (t.name.StartsWith("Socket") && seen.Add(t)) joints.Add(new Joint { t = t });
        }

        private void OnEnable()
        {
            poses = 0;
            wanted = 0f;
            phase = Phase.Rest;
        }

        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)                                         // paused: stay as we are
            {
                if (poses > 0) foreach (Joint j in joints) { j.t.localRotation = j.last; if (j.moves) j.t.localPosition = j.lastPos; }
                return;
            }
            // First frame of a new clip: only its first pose is known, not yet how fast it moves. The body simply swings on.
            // From the next frame on the difference to the clip (place and speed) runs out.
            bool coast = wanted > 0f && poses > 1, begin = !coast && phase == Phase.Coast;
            if (coast) { phase = Phase.Coast; length = wanted; }
            else if (begin) { phase = Phase.Flow; clock = dt; }
            else if (phase == Phase.Flow && (clock += dt) >= length) phase = Phase.Rest;
            float s = length > 0f ? Mathf.Clamp01(clock / length) : 1f, s3 = s * s * s;
            float place = 1f - s3 * (10f - s * (15f - 6f * s)), speed = (s - s3 * (6f - s * (8f - 3f * s))) * length;       // both end at rest

            foreach (Joint j in joints)
            {
                Quaternion clip = j.t.localRotation, to = clip;
                Vector3 clipPos = j.moves ? j.t.localPosition : Vector3.zero, at = clipPos;
                if (phase == Phase.Coast)
                {
                    float k = dt / lastDt;
                    Vector3 swing = Vector3.ClampMagnitude(Turn(j.before, j.last) * k, MaxSwing * 0.5f);
                    to = Turned(swing) * j.last;
                    if (j.moves) at = j.lastPos + Vector3.ClampMagnitude((j.lastPos - j.beforePos) * k, MaxSlide * 0.5f);
                    j.clip = clip;
                    j.clipPos = clipPos;
                }
                else if (phase == Phase.Flow)
                {
                    if (begin)
                    {
                        float swingLimit = MaxSwing / (SpeedPeak * length), slideLimit = MaxSlide / (SpeedPeak * length);
                        j.turn = Turn(j.clip, j.last);
                        j.turnSpeed = Vector3.ClampMagnitude((Turn(j.before, j.last) / lastDt) - Turn(j.clip, clip) / dt, swingLimit);
                        if (j.moves)
                        {
                            j.slide = j.lastPos - j.clipPos;
                            j.slideSpeed = Vector3.ClampMagnitude((j.lastPos - j.beforePos) / lastDt - (clipPos - j.clipPos) / dt, slideLimit);
                        }
                    }
                    to = Turned(j.turn * place + j.turnSpeed * speed) * clip;
                    if (j.moves) at = clipPos + j.slide * place + j.slideSpeed * speed;
                }
                j.before = j.last;
                j.last = to;
                j.t.localRotation = to;
                if (!j.moves) continue;
                j.beforePos = j.lastPos;
                j.lastPos = at;
                j.t.localPosition = at;
            }
            if (poses < 2) poses++;
            wanted = 0f;
            lastDt = dt;
        }

        /// <summary>The turn from a to b as axis times angle (radians), the short way round.</summary>
        private static Vector3 Turn(Quaternion a, Quaternion b)
        {
            Quaternion q = b * Quaternion.Inverse(a);
            if (q.w < 0f) q = new Quaternion(-q.x, -q.y, -q.z, -q.w);
            var v = new Vector3(q.x, q.y, q.z);
            float sin = v.magnitude;
            return sin < 1e-6f ? v * 2f : v * (2f * Mathf.Atan2(sin, q.w) / sin);
        }

        private static Quaternion Turned(Vector3 turn)
        {
            float angle = turn.magnitude;
            return angle < 1e-6f ? Quaternion.identity : Quaternion.AngleAxis(angle * Mathf.Rad2Deg, turn / angle);
        }
    }
}
