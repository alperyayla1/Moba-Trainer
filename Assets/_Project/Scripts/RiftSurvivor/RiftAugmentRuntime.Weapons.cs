using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Bounded, prewarmed automatic weapons with swept contacts and per-leg hit memory.</summary>
    public sealed partial class RiftAugmentRuntime
    {
        private const int ShotCapacity = 96, HitCapacity = 128;
        private struct Shot
        {
            public GroundMarker marker;
            public RiftEffect kind;
            public Vector3 position, direction;
            public float age, damage, radius;
            public bool returning;
            public int hits;
        }
        private readonly Shot[] shots = new Shot[ShotCapacity];
        private readonly Unit[,] hitMemory = new Unit[ShotCapacity, HitCapacity];
        private readonly Unit[] areaTargets = new Unit[256];
        private readonly Unit[] chainTargets = new Unit[16];
        private readonly GroundMarker[] moons = new GroundMarker[8];
        private ComponentPool<GroundMarker> markers;
        private Mesh disc, ring;
        private float weaponTime;
        private static readonly Color WeaponColor = new Color(0.4f, 0.9f, 1f, 0.85f);

        private void BuildWeapons(Transform root)
        {
            markers = new ComponentPool<GroundMarker>(FxSystem.Instance.markerPrefab, root, ShotCapacity + moons.Length);
            foreach (GroundMarker m in root.GetComponentsInChildren<GroundMarker>(true)) m.SetMaterial(FxSystem.Instance.transparentMaterial);
            disc = MeshFactory.Disc(1f, 1f, 0.85f, 0.02f, 12);
            ring = MeshFactory.Ring(1f, 0.07f, 0.02f, 32);
        }

        private bool Hostile(Unit u) => u != null && u.IsAlive && u.gameObject.activeInHierarchy && UnitRegistry.IsHostile(Self.team, u.team);
        private static float FlatDistance(Vector3 a, Vector3 b) { Vector3 d = a - b; d.y = 0f; return d.sqrMagnitude; }

        private Unit Nearest(Vector3 point, float radius, int chainCount = 0)
        {
            Unit best = null; float distance = radius * radius;
            var all = UnitRegistry.All;
            for (int i = 0; i < all.Count; i++)
            {
                Unit u = all[i]; if (!Hostile(u)) continue;
                bool seen = false;
                for (int c = 0; c < chainCount; c++) if (chainTargets[c] == u) { seen = true; break; }
                if (seen) continue;
                float d = FlatDistance(point, u.Position);
                if (d <= distance) { distance = d; best = u; }
            }
            return best;
        }

        private void DamageArea(Vector3 position, float radius, float damage, Color color, bool slow = false)
        {
            int count = 0; var all = UnitRegistry.All;
            for (int i = 0; i < all.Count && count < areaTargets.Length; i++)
            {
                Unit u = all[i];
                if (Hostile(u) && FlatDistance(position, u.Position) <= (radius + u.radius) * (radius + u.radius)) areaTargets[count++] = u;
            }
            for (int i = 0; i < count; i++)
            {
                Unit u = areaTargets[i]; areaTargets[i] = null;
                if (!Hostile(u)) continue;
                u.TakeDamage(damage, Self);
                if (slow) u.ApplySlow(0.35f, 1f);
            }
            FxSystem.Instance?.Burst(position, radius, color, 0.3f);
        }

        private void TickWeapons(float dt)
        {
            weaponTime += dt;
            for (int w = 0; w < timers.Length; w++)
            {
                RiftEffect kind = (RiftEffect)w; int level = Rank(kind);
                if (level == 0) continue;
                timers[w] -= dt;
                if (timers[w] > 0f) continue;
                float interval = RiftAugmentCatalog.Weapons[w].interval;
                timers[w] = interval * Mathf.Max(.25f, 1f - 0.1f * Strength(RiftEffect.Haste)) / Mathf.Sqrt(progress.TierPower(kind));
                Fire(kind, level);
            }
            DrawMoons(false);
            for (int s = 0; s < shots.Length; s++) if (shots[s].marker != null) TickShot(s, dt);
        }

        private void Fire(RiftEffect kind, int level)
        {
            Vector3 origin = Self.Position;
            RiftWeaponStats spec = RiftAugmentCatalog.Weapons[(int)kind];
            if (kind == RiftEffect.Satellites) { DrawMoons(true); return; }
            if (kind == RiftEffect.Halo)
            {
                bool evolved = Rank(RiftEffect.HaloEvolution) > 0;
                DamageArea(origin, spec.Radius(level) * Area * (evolved ? 1.6f : 1f), spec.Damage(level) * Power * progress.TierPower(kind) * (evolved ? 1.7f : 1f), WeaponColor);
                return;
            }
            if (kind == RiftEffect.Pulse) { DamageArea(origin, spec.Radius(level) * Area, spec.Damage(level) * Power * progress.TierPower(kind), WeaponColor, true); return; }
            if (kind == RiftEffect.Lightning)
            {
                bool evolved = Rank(RiftEffect.LightningEvolution) > 0;
                int count = Mathf.Min(chainTargets.Length, 2 + level + (evolved ? 3 : 0));
                Vector3 point = origin;
                for (int c = 0; c < count; c++)
                {
                    Unit target = Nearest(point, c == 0 ? 8f : spec.radius, c);
                    if (target == null) break;
                    chainTargets[c] = target;
                    // Dotted original lightning path reuses the existing bounded FX pool.
                    for (int p = 1; p <= 4; p++) FxSystem.Instance?.Flash(Vector3.Lerp(point, target.Position, p / 4f), 0.22f, WeaponColor, 0.18f);
                    point = target.Position;
                    target.TakeDamage(spec.Damage(level) * Power * progress.TierPower(kind) * (evolved ? 1.7f : 1f), Self);
                }
                System.Array.Clear(chainTargets, 0, chainTargets.Length);
                return;
            }
            Unit nearest = Nearest(origin, 9f);
            if (kind != RiftEffect.Mines && nearest == null) return;
            Vector3 direction = nearest != null ? nearest.Position - origin : Vector3.forward;
            direction.y = 0f; direction.Normalize();
            bool fold = kind == RiftEffect.Returner && Rank(RiftEffect.ReturnerEvolution) > 0;
            int projectiles = fold ? 3 : progress.TierPower(kind) >= 1.8f && kind == RiftEffect.Needle ? 3 : 1;
            for (int p = 0; p < projectiles; p++)
            {
                Vector3 dir = Quaternion.Euler(0f, projectiles == 1 ? 0f : (p - 1) * 30f, 0f) * direction;
                float damage = spec.Damage(level) * progress.TierPower(kind);
                SpawnShot(kind, kind == RiftEffect.Rain ? nearest.Position : origin, dir, damage * Power * (fold ? 1.7f : 1f));
            }
        }

        private void DrawMoons(bool dealDamage)
        {
            int level = Rank(RiftEffect.Satellites);
            int count = level == 0 ? 0 : 1 + level + (Rank(RiftEffect.SatelliteEvolution) > 0 ? 2 : 0);
            for (int i = 0; i < moons.Length; i++)
            {
                if (i >= count) continue;
                if (moons[i] == null) moons[i] = markers.Get();
                float angle = weaponTime * 2.2f + i * Mathf.PI * 2f / count;
                Vector3 point = Self.Position + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * 2.1f;
                moons[i].Set(disc, point, Quaternion.identity, Vector3.one * 0.3f * Area, WeaponColor, 0.65f);
                RiftWeaponStats spec = RiftAugmentCatalog.Weapons[(int)RiftEffect.Satellites];
                if (dealDamage) DamageArea(point, spec.radius * Area, spec.Damage(level) * Power * progress.TierPower(RiftEffect.Satellites) * (Rank(RiftEffect.SatelliteEvolution) > 0 ? 1.7f : 1f), WeaponColor);
            }
        }

        private void SpawnShot(RiftEffect kind, Vector3 position, Vector3 direction, float damage)
        {
            for (int s = 0; s < shots.Length; s++)
            {
                if (shots[s].marker != null) continue;
                float radius = RiftAugmentCatalog.Weapons[(int)kind].Radius(Rank(kind)) * Area;
                shots[s] = new Shot { kind = kind, position = position, direction = direction, damage = damage, radius = radius, marker = markers.Get() };
                return;
            }
        }

        private void TickShot(int index, float dt)
        {
            Shot shot = shots[index]; shot.age += dt;
            bool done = false;
            Vector3 previous = shot.position;
            bool stationary = shot.kind == RiftEffect.Mines || shot.kind == RiftEffect.Rain;
            if (stationary)
            {
                bool rain = shot.kind == RiftEffect.Rain;
                done = rain ? shot.age >= 0.7f : shot.age >= 8f || (shot.age >= 0.6f && Nearest(shot.position, 1f) != null);
                if (done) DamageArea(shot.position, shot.radius, shot.damage, WeaponColor);
            }
            else
            {
                if (shot.kind == RiftEffect.Returner)
                {
                    if (!shot.returning && shot.age >= 0.5f) { shot.returning = true; shot.hits = 0; ClearHits(index); }
                    if (shot.returning)
                    {
                        Vector3 destination = Self.Position; destination.y = 0f;
                        shot.position = Vector3.MoveTowards(shot.position, destination, 14f * dt);
                        done = FlatDistance(shot.position, destination) < 0.09f;
                    }
                    else shot.position += shot.direction * (12f * dt);
                    done |= shot.age >= 3f;
                }
                else { shot.position += shot.direction * (16f * dt); done = shot.age >= 0.8f; }
                var all = UnitRegistry.All;
                for (int i = 0; i < all.Count && shot.hits < HitCapacity; i++)
                {
                    Unit u = all[i]; if (!Hostile(u)) continue;
                    bool hit = false;
                    for (int h = 0; h < shot.hits; h++) if (hitMemory[index, h] == u) { hit = true; break; }
                    if (hit) continue;
                    Vector3 segment = shot.position - previous; segment.y = 0f;
                    Vector3 to = u.Position - previous; to.y = 0f;
                    float t = segment.sqrMagnitude > 0f ? Mathf.Clamp01(Vector3.Dot(to, segment) / segment.sqrMagnitude) : 0f;
                    float radius = shot.radius + u.radius;
                    if ((to - segment * t).sqrMagnitude > radius * radius) continue;
                    hitMemory[index, shot.hits++] = u;
                    u.TakeDamage(shot.damage, Self);
                }
            }
            if (done)
            {
                markers.Release(shot.marker); shots[index] = default; ClearHits(index); return;
            }
            shot.marker.Set(stationary ? ring : disc, shot.position, Quaternion.Euler(0f, shot.age * 500f, 0f), Vector3.one * shot.radius, WeaponColor, stationary ? 0.04f : 0.65f);
            shots[index] = shot;
        }

        private void ClearHits(int index) { for (int i = 0; i < HitCapacity; i++) hitMemory[index, i] = null; }
        // MeshFactory owns shared cached meshes; only return this run's markers.
        public void Dispose() => markers.ReleaseAll();
    }
}
