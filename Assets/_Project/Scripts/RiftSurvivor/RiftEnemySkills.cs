using System;
using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Fixed spell pool. Windup, projectile travel, delayed areas and persistent soil share a clock.</summary>
    public sealed class RiftEnemySkills : IDisposable
    {
        private struct Shot
        {
            public GroundMarker marker;
            public RiftSpell spell;
            public Unit source, hit1, hit2;
            public Vector3 origin, position, direction;
            public float age, damage, size, travel, tick;
            public bool resolved;
            public int sourceGeneration;
        }
        private readonly Shot[] shots = new Shot[160];
        private readonly Dictionary<Unit,int> generations=new Dictionary<Unit,int>(130);
        public void RegisterSpawn(Unit source) { generations.TryGetValue(source,out int generation); generations[source]=generation+1; }
        private readonly ComponentPool<GroundMarker> markers;
        private readonly PlayerController player;
        private readonly RiftPlayerControl control;
        private readonly Func<float,Unit,bool> damagePlayer;
        private readonly Action<Unit> resolved;
        private readonly Mesh disc, ring, rectangle;
        private static readonly Color Warning = new Color(1,.35f,.22f,.65f);
        private static readonly Color Live = new Color(1,.65f,.25f,.9f);
        public RiftEnemySkills(Transform root, PlayerController player, RiftPlayerControl control, Func<float,Unit,bool> damagePlayer, Action<Unit> resolved)
        {
            this.player=player; this.control=control; this.damagePlayer=damagePlayer; this.resolved=resolved;
            markers=new ComponentPool<GroundMarker>(FxSystem.Instance.markerPrefab,root,shots.Length);
            foreach (GroundMarker m in root.GetComponentsInChildren<GroundMarker>(true)) m.SetMaterial(FxSystem.Instance.transparentMaterial);
            disc=MeshFactory.Disc(1,1,.7f,.02f,24); ring=MeshFactory.Ring(1,.05f,.01f,32); rectangle=MeshFactory.Rect(1,1,.01f);
        }
        public bool Cast(RiftSpell spell, Unit source, Vector3 target, float damage, float size=1f, float angle=0)
        {
            if (source==null || !source.IsAlive) return false;
            RiftSpellSpec spec=RiftSpellBook.Get(spell);
            Vector3 origin=source.Position; origin.y=0; target.y=0;
            Vector3 delta=target-origin;
            if (delta.magnitude>spec.range) target=origin+delta.normalized*spec.range;
            Vector3 dir=target-origin; if (dir.sqrMagnitude<.001f) dir=Vector3.forward;
            dir=Quaternion.Euler(0,angle,0)*dir.normalized;
            for (int i=0;i<shots.Length;i++)
            {
                if (shots[i].marker!=null) continue;
                generations.TryGetValue(source,out int generation);
                shots[i]=new Shot { sourceGeneration=generation, marker=markers.Get(),spell=spell,source=source,origin=origin,position=spec.speed>0 || spell==RiftSpell.Beam ? origin : target,direction=dir,age=-spec.cast,damage=damage,size=size };
                Draw(ref shots[i]); return true;
            }
            return false; // capacity never grows in combat
        }
        public void Tick(float dt)
        {
            for(int i=0;i<shots.Length;i++)
            {
                if(shots[i].marker==null) continue;
                Shot s=shots[i]; RiftSpellSpec spec=RiftSpellBook.Get(s.spell);
                float previousAge=s.age; s.age+=dt;
                // Killing/stunning a caster during the windup interrupts it. Launched shots persist.
                bool cancelled=previousAge<0 && (s.source==null || !s.source.IsAlive || !s.source.gameObject.activeInHierarchy || s.source.IsStunned);
                bool done=cancelled;
                if(!done && s.age>=0)
                {
                    float liveDt=s.age-Mathf.Max(0,previousAge);
                    if(spec.speed>0) done=MoveProjectile(ref s,spec,liveDt);
                    else if(s.spell==RiftSpell.Soil)
                    {
                        s.tick-=liveDt;
                        if(s.tick<=0 && s.age<5f)
                        { s.tick+=.5f; if(InArea(s.position,spec.width*.5f*s.size)) Hit(ref s, s.damage*(1f+1f-player.Unit.Health01),0,false); }
                        done=s.age>=5;
                    }
                    else if(s.age>=spec.delay)
                    {
                        bool hit=s.spell==RiftSpell.Beam ? SegmentDistance(player.Unit.Position,s.origin,s.origin+s.direction*spec.range,out _)<=spec.width*.5f*s.size+player.Unit.radius : InArea(s.position,spec.width*.5f*s.size);
                        if(hit) Hit(ref s,s.damage*(s.spell==RiftSpell.Blast?2:1),0,false);
                        done=true;
                    }
                }
                if(done) { if(!s.resolved && !cancelled) resolved?.Invoke(null); markers.Release(s.marker); shots[i]=default; }
                else { Draw(ref s); shots[i]=s; }
            }
        }
        private bool MoveProjectile(ref Shot s,RiftSpellSpec spec,float dt)
        {
            Vector3 before=s.position;
            float step=Mathf.Min(spec.speed*dt,Mathf.Max(0,spec.range-s.travel));
            s.position+=s.direction*step;
            // Test closest contact first, up to the two-target limit. A single-player run has one hostile body.
            for(int hit=0;hit<spec.targets;hit++)
            {
                Unit nearest=null; float nearestT=2;
                var all=UnitRegistry.All;
                for(int u=0;u<all.Count;u++)
                {
                    Unit target=all[u];
                    if(target==s.source || target==s.hit1 || target==s.hit2 || !target.IsAlive || !target.gameObject.activeInHierarchy || target.team==s.source.team) continue;
                    float d=SegmentDistance(target.Position,before,s.position,out float t);
                    if(d<=spec.width*.5f*s.size+target.radius && t<nearestT) { nearest=target; nearestT=t; }
                }
                if(nearest==null) break;
                float distance=s.travel+step*nearestT;
                if(nearest==player.Unit) Hit(ref s,s.damage*(s.spell==RiftSpell.Spear?RiftSpellBook.DistanceBonus(distance):1),distance,true);
                else nearest.TakeDamage(s.damage,s.source);
                if(s.hit1==null) s.hit1=nearest; else s.hit2=nearest;
                if(spec.targets==1 || s.hit2!=null) return true;
            }
            s.travel+=step; return s.travel>=spec.range;
        }
        private bool InArea(Vector3 point,float radius) => (player.Unit.Position-point).sqrMagnitude<=(radius+player.Unit.radius)*(radius+player.Unit.radius);
        private void Hit(ref Shot s,float damage,float distance,bool projectile)
        {
            bool accepted=damagePlayer(damage,s.source);
            s.resolved=true; resolved?.Invoke(player.Unit);
            if(!accepted || !player.Unit.IsAlive) return;
            RiftSpellSpec spec=RiftSpellBook.Get(s.spell);
            if(s.spell==RiftSpell.Binding || s.spell==RiftSpell.TwinBind) control.Root(spec.control);
            else if(s.spell==RiftSpell.Hook) { control.Stun(spec.control); control.Pull(s.origin+s.direction*.75f); }
            else if(s.spell==RiftSpell.Zap) player.Unit.ApplySlow(spec.slow,spec.control);
            else if(s.spell==RiftSpell.Charm)
            {
                generations.TryGetValue(s.source,out int generation);
                control.Charm(generation==s.sourceGeneration?s.source:null,s.origin,spec.control);
            }
            else if(s.spell==RiftSpell.Shock) control.Stun(RiftSpellBook.ShockStun(distance));
        }
        private void Draw(ref Shot s)
        {
            RiftSpellSpec spec=RiftSpellBook.Get(s.spell);
            bool lane=spec.speed>0 && s.age<0 || s.spell==RiftSpell.Beam;
            if(lane) s.marker.Set(rectangle,s.origin,Quaternion.LookRotation(s.direction),new Vector3(spec.width*s.size,1,spec.range),Warning);
            else if(spec.speed>0) s.marker.Set(disc,s.position,Quaternion.identity,Vector3.one*(spec.width*.5f*s.size),Live,.65f);
            else s.marker.Set(s.age<spec.delay?ring:disc,s.position,Quaternion.identity,Vector3.one*(spec.width*.5f*s.size),s.age<spec.delay?Warning:Live);
        }
        public static float SegmentDistance(Vector3 point,Vector3 from,Vector3 to,out float t)
        {
            Vector3 line=to-from; line.y=0; Vector3 d=point-from; d.y=0;
            t=line.sqrMagnitude>0?Mathf.Clamp01(Vector3.Dot(d,line)/line.sqrMagnitude):0;
            return (d-line*t).magnitude;
        }
        public void Clear() { markers.ReleaseAll(); Array.Clear(shots,0,shots.Length); }
        public void Dispose() => Clear();
    }
}
