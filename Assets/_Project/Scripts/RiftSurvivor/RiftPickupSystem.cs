using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Fixed-capacity XP gems: pooled markers, magnetic travel, lossless overflow merging.</summary>
    public sealed class RiftPickupSystem
    {
        private struct Gem { public GroundMarker marker; public Vector3 position; public int xp; public bool attracted; }
        private readonly Gem[] gems;
        private readonly ComponentPool<GroundMarker> pool;
        private readonly Mesh mesh;
        private int count;
        private float time;
        private static readonly Color Low = new Color(0.3f, 0.95f, 0.85f, 0.95f);
        private static readonly Color High = new Color(0.85f, 0.5f, 1f, 1f);

        public RiftPickupSystem(Transform parent, int capacity)
        {
            gems = new Gem[Mathf.Clamp(capacity, 32, 2048)];
            mesh = MeshFactory.Disc(1f, 1f, 0.85f, 0.02f, 4);
            pool = new ComponentPool<GroundMarker>(FxSystem.Instance.markerPrefab, parent, gems.Length);
            foreach (GroundMarker m in parent.GetComponentsInChildren<GroundMarker>(true)) m.SetMaterial(FxSystem.Instance.transparentMaterial);
        }

        public void Drop(Vector3 position, int xp)
        {
            if (xp <= 0) return;
            if (count == gems.Length)
            {
                int nearest = 0; float best = float.MaxValue;
                for (int i = 0; i < count; i++)
                {
                    float d = (gems[i].position - position).sqrMagnitude;
                    if (d < best) { nearest = i; best = d; }
                }
                gems[nearest].xp += xp; return;
            }
            position.y = 0f;
            GroundMarker m = pool.Get();
            gems[count++] = new Gem { marker = m, position = position, xp = xp };
            m.Set(mesh, position, Quaternion.Euler(0f, 45f, 0f), Vector3.one * 0.18f, Low, 0.12f);
        }

        public void AttractAll() { for (int i = 0; i < count; i++) gems[i].attracted = true; }

        /// <summary>Returns raw XP collected this tick without callbacks or temporary collections.</summary>
        public int Tick(float dt, Vector3 player, float radius)
        {
            if (dt <= 0f) return 0;
            time += dt; int collected = 0;
            for (int i = count - 1; i >= 0; i--)
            {
                Gem g = gems[i];
                Vector3 delta = player - g.position; delta.y = 0f;
                if (delta.sqrMagnitude <= radius * radius) g.attracted = true;
                if (g.attracted)
                {
                    Vector3 destination = player; destination.y = 0f;
                    g.position = Vector3.MoveTowards(g.position, destination, 10f * dt);
                    delta = destination - g.position;
                    if (delta.sqrMagnitude <= 0.16f)
                    {
                        collected += g.xp;
                        pool.Release(g.marker);
                        gems[i] = gems[--count]; gems[count] = default;
                        continue;
                    }
                }
                float pulse = 1f + 0.18f * Mathf.Sin(time * 4f + i);
                g.marker.Set(mesh, g.position, Quaternion.Euler(0f, time * 35f, 0f), Vector3.one * (g.xp >= 8 ? 0.27f : 0.18f) * pulse, g.xp >= 8 ? High : Low, 0.12f);
                gems[i] = g;
            }
            return collected;
        }

        public void Clear()
        {
            pool.ReleaseAll(); count = 0;
            System.Array.Clear(gems, 0, gems.Length);
        }

        // MeshFactory owns the cached mesh; destroying it would affect other consumers.
        public void Dispose() => Clear();
    }
}
