using MobaTrainer.Core;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// Short-lived effects (click markers, blink flashes, impacts, beams, fire columns) animated from a
    /// fixed-size array, plus one shared particle system for sparks — no allocations, no coroutines.
    /// </summary>
    public class FxSystem : MonoBehaviour
    {
        public static FxSystem Instance { get; private set; }

        [Header("Pooling")]
        public GroundMarker markerPrefab;
        public Material transparentMaterial;
        [Tooltip("MobaTrainer/SpellFx: rings, bursts, beams, columns.")]
        public Material spellMaterial;
        public ParticleSystem sparks;
        public int capacity = 96;

        private struct Fx
        {
            public GroundMarker marker;
            public float age;
            public float duration;
            public Vector3 scaleFrom;
            public Vector3 scaleTo;
            public Color color;
            public Transform follow;
            public bool spell;      // the shader animates it from its age; else it just fades
        }

        private ComponentPool<GroundMarker> pool;
        private Fx[] fx;
        private int count;
        private Mesh flashRing;
        private Mesh quad;
        private Mesh upright;

        private void Awake()
        {
            Instance = this;
            pool = new ComponentPool<GroundMarker>(markerPrefab, transform, capacity);
            fx = new Fx[capacity];
            flashRing = MeshFactory.Ring(1f, 0.12f, 0.08f, 64);
            quad = MeshFactory.Quad();
            upright = MeshFactory.UprightQuad();
        }

        /// <summary>Right-click / attack-move acknowledgement: arrows closing in on the ground point.</summary>
        public void ClickIndicator(Vector3 position, Color color)
        {
            Spawn(quad, position, Quaternion.identity, color, 0.42f, Flat(1.7f), Flat(1.7f), 0.05f, SpellLook.Click);
        }

        /// <summary>Pulse ring attached to a unit (attack order acknowledgement).</summary>
        public void UnitPulse(Transform unit, float radius, Color color)
        {
            int i = Add(flashRing, transparentMaterial, unit.position, Quaternion.identity, color, 0.3f, Flat(radius * 1.4f), Flat(radius * 0.9f), 0.03f);
            fx[i].follow = unit;
        }

        /// <summary>Expanding shock ring with a few sparks, e.g. a blink or a skillshot impact.</summary>
        public void Flash(Vector3 position, float radius, Color color, float duration = 0.35f)
        {
            float size = radius * 2f / 0.8f;
            Spawn(quad, position, Quaternion.identity, color, duration * 1.15f, Flat(size * 0.45f), Flat(size), 0.06f, SpellLook.Shock);
            Sparks(position + Vector3.up * 0.6f, Mathf.Clamp(Mathf.RoundToInt(radius * 6f), 3, 12), color, 2.5f + radius * 2f);
        }

        /// <summary>Area blast that fills its circle exactly to <paramref name="radius"/>.</summary>
        public void Burst(Vector3 position, float radius, Color color, float duration = 0.25f)
        {
            float size = radius * 2f / 0.87f;
            Spawn(quad, position, Quaternion.identity, color, duration * 1.4f, Flat(size), Flat(size), 0.055f, SpellLook.Burst);
            Sparks(position + Vector3.up * 0.4f, Mathf.Clamp(Mathf.RoundToInt(radius * 6f), 4, 18), color, 3f + radius * 1.5f);
        }

        /// <summary>Hit confirmation at body height: a white-hot pop, a shock ring and sparks along the shot.</summary>
        public void Impact(Vector3 position, float radius, Color color)
        {
            Spawn(quad, position, Quaternion.identity, color, 0.20f, Flat(radius * 1.6f), Flat(radius * 3.4f), 1.25f, SpellLook.Glow);
            Spawn(quad, position, Quaternion.identity, color, 0.30f, Flat(radius * 1.2f), Flat(radius * 2.6f), 1.2f, SpellLook.Shock);
            Sparks(position + Vector3.up * 1.2f, 14, color, 7f);
        }

        /// <summary>A beam of the given hit width from <paramref name="origin"/> along <paramref name="direction"/>.</summary>
        public void Beam(Vector3 origin, Vector3 direction, float length, float width, Color color, float duration = 0.45f)
        {
            Quaternion rot = Quaternion.LookRotation(direction);
            Vector3 mid = origin + direction * (length * 0.5f);
            var size = new Vector3(width / 0.62f, 1f, length);
            Spawn(quad, mid, rot, color, duration, size, size, 0.07f, SpellLook.Beam);
            for (float d = 0.5f; d < length; d += 0.7f) Sparks(origin + direction * d + Vector3.up * 0.5f, 1, color, 4f);
        }

        /// <summary>Column of fire (or light) standing on the ground, turned to the camera.</summary>
        public void Pillar(Vector3 position, float radius, float height, Color color, float duration = 0.5f)
        {
            Camera cam = Camera.main;
            float yaw = cam != null ? cam.transform.eulerAngles.y : 0f;
            var size = new Vector3(radius * 2.4f, height, 1f);
            Spawn(upright, position, Quaternion.Euler(0f, yaw, 0f), color, duration, size, size, 0.02f, SpellLook.Pillar);
        }

        /// <summary>Blink in or out: ring, light column and a shower of sparks.</summary>
        public void Blink(Vector3 position, float radius, Color color)
        {
            Flash(position, radius, color, 0.4f);
            Pillar(position, radius * 0.55f, 2.8f, color, 0.35f);
            Sparks(position + Vector3.up * 0.9f, 22, color, 5f);
        }

        private void Sparks(Vector3 position, int amount, Color color, float speed)
        {
            for (int i = 0; i < amount; i++)
            {
                Vector3 v = Random.onUnitSphere;
                v.y = Mathf.Abs(v.y) * 0.8f;
                Spark(position, v * (speed * Random.Range(0.35f, 1f)), color, Random.Range(0.05f, 0.12f), Random.Range(0.18f, 0.42f));
            }
        }

        public void Spark(Vector3 position, Vector3 velocity, Color color, float size, float life)
        {
            if (sparks == null) return;
            var e = new ParticleSystem.EmitParams
            {
                position = position, velocity = velocity, startSize = size, startLifetime = life,
                startColor = Color.Lerp(color, Color.white, 0.35f).WithAlpha(1f),
            };
            sparks.Emit(e, 1);
        }

        private static Vector3 Flat(float s) => new Vector3(s, 1f, s);

        private void Spawn(Mesh mesh, Vector3 position, Quaternion rotation, Color color, float duration, Vector3 from, Vector3 to, float height, SpellLook look)
        {
            int i = Add(mesh, spellMaterial, position, rotation, color, duration, from, to, height);
            fx[i].spell = look != SpellLook.Glow;
            fx[i].marker.SetMode((float)look);
            if (fx[i].spell) fx[i].marker.SetFill(0f);
        }

        private int Add(Mesh mesh, Material material, Vector3 position, Quaternion rotation, Color color, float duration, Vector3 from, Vector3 to, float height)
        {
            if (count >= fx.Length) Kill(0);     // recycle
            GroundMarker m = pool.Get();
            m.SetMaterial(material);
            m.Set(mesh, position, rotation, from, color, height);
            fx[count] = new Fx { marker = m, duration = duration, scaleFrom = from, scaleTo = to, color = color };
            return count++;
        }

        private void Kill(int index)
        {
            pool.Release(fx[index].marker);
            fx[index] = fx[count - 1];
            fx[count - 1] = default;
            count--;
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            for (int i = count - 1; i >= 0; i--)
            {
                ref Fx f = ref fx[i];
                f.age += dt;
                float t = f.age / f.duration;
                if (t >= 1f)
                {
                    Kill(i);
                    continue;
                }
                float ease = 1f - (1f - t) * (1f - t);
                Transform tr = f.marker.transform;
                tr.localScale = Vector3.Lerp(f.scaleFrom, f.scaleTo, ease);
                if (f.follow != null)
                {
                    Vector3 p = f.follow.position;
                    p.y = 0.03f;
                    tr.position = p;
                }
                if (f.spell) f.marker.SetFill(t);
                else f.marker.SetColor(f.color.WithAlpha(f.color.a * (1f - t)));
            }
        }

        public void ClearAll()
        {
            while (count > 0) Kill(count - 1);
            if (sparks != null) sparks.Clear();
        }
    }
}
