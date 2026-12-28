using MobaTrainer.Core;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>The pictures MobaTrainer/SpellFx can draw (its _Mode).</summary>
    public enum SpellLook { Glow = 0, Comet = 1, Shock = 2, Beam = 3, Burst = 4, Rune = 5, Click = 6, Pillar = 7, Flame = 8, Orb = 9 }

    /// <summary>
    /// A flying skillshot: a flat comet or orb whose solid core is exactly as wide as the hit area, light
    /// on the ground under it, a trail and sparks. The skill systems move the root; this only draws.
    /// </summary>
    public class SpellVisual : MonoBehaviour
    {
        public MeshRenderer body;
        public MeshRenderer tail;
        public MeshRenderer groundLight;
        public TrailRenderer trail;

        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static readonly int ModeId = Shader.PropertyToID("_Mode");
        private MaterialPropertyBlock mpb;
        private SpellLook look;
        private Color color;
        private float width, length, age, sparkRate, sparkDebt;

        /// <param name="hitWidth">Full width of the hit area: the bright core is drawn this wide.</param>
        /// <param name="tailLength">Length of the comet tail in units.</param>
        public void Show(SpellLook spellLook, Vector3 position, Vector3 direction, float hitWidth, float tailLength, Color tint, float sparksPerSecond)
        {
            if (mpb == null) mpb = new MaterialPropertyBlock();
            look = spellLook; color = tint; age = 0f; sparkDebt = 0f; sparkRate = sparksPerSecond;
            width = hitWidth * 2f;      // the core fills half of the quad, the rest is glow
            length = tailLength;
            transform.localScale = Vector3.one;
            transform.position = position;
            if (direction.sqrMagnitude > 1e-6f) transform.rotation = Quaternion.LookRotation(direction);

            Paint(body, look, color);
            tail.enabled = look == SpellLook.Orb;
            if (tail.enabled) Paint(tail, SpellLook.Comet, color.WithAlpha(color.a * 0.55f));
            Paint(groundLight, SpellLook.Glow, color.WithAlpha(color.a * 0.32f));
            if (trail != null)
            {
                trail.Clear();
                trail.time = 0.22f;
                trail.widthMultiplier = hitWidth * 0.45f;
                trail.startColor = color.WithAlpha(0.45f);
                trail.endColor = color.WithAlpha(0f);
                trail.emitting = true;
            }
            Layout();
        }

        private void Paint(MeshRenderer r, SpellLook mode, Color tint)
        {
            r.GetPropertyBlock(mpb);
            mpb.SetColor(ColorId, tint);
            mpb.SetFloat(ModeId, (float)mode);
            r.SetPropertyBlock(mpb);
        }

        private void Layout()
        {
            // The tail grows out of the caster instead of appearing behind them.
            float grown = Mathf.Max(width * 1.2f, Mathf.Min(1f, age / 0.14f) * length + width);
            if (look == SpellLook.Orb)
            {
                body.transform.localScale = new Vector3(width, 1f, width);
                body.transform.localPosition = Vector3.zero;
                Lay(tail.transform, width * 0.8f, grown);
            }
            else Lay(body.transform, width, grown);
            Vector3 p = transform.position;
            groundLight.transform.SetPositionAndRotation(new Vector3(p.x, 0.045f, p.z), Quaternion.identity);
            float s = width * 1.9f + 0.8f;
            groundLight.transform.localScale = new Vector3(s, 1f, s);
        }

        /// <summary>Quad whose comet head (half a width behind its front end) sits on the projectile.</summary>
        private static void Lay(Transform t, float w, float l)
        {
            t.localScale = new Vector3(w, 1f, l);
            t.localPosition = new Vector3(0f, -0.01f, w * 0.5f - l * 0.5f);
        }

        private void LateUpdate()
        {
            age += Time.deltaTime;
            Layout();
            if (sparkRate <= 0f || FxSystem.Instance == null) return;
            sparkDebt += sparkRate * Time.deltaTime;
            while (sparkDebt >= 1f)
            {
                sparkDebt -= 1f;
                Vector3 side = Random.insideUnitSphere * width * 0.22f;
                FxSystem.Instance.Spark(transform.position + side, -transform.forward * Random.Range(0.5f, 2.5f) + side * 3f, color, Random.Range(0.05f, 0.11f), Random.Range(0.2f, 0.45f));
            }
        }
    }
}
