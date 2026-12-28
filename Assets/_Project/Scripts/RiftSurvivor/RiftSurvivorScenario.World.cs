using System;
using System.Collections.Generic;
using MobaTrainer.Gameplay;
using UnityEngine;
using Random = UnityEngine.Random;

namespace MobaTrainer.RiftSurvivor
{
    public sealed partial class RiftSurvivorScenario
    {
        private sealed class Actor
        {
            public TargetDummy unit;
            public EnemyBrain brain;
            public RiftEnemyVisual visual;
            public RiftEnemyKind kind;
            public bool elite,fragment,boss,treasure,phase,spent;
            public float castTimer,lockLeft,utility,life,dashWind,dashLeft;
            public Vector3 dashDirection;
            public int cycle;
        }
        private Actor[] actors;
        private RiftDirector director;
        private RiftEnemySkills enemySkills;
        private RiftPlayerControl control;
        private Material accessoryMaterial;
        private int bossesSpawned, seed;
        private bool resolvingCustomDamage;
        private float spawnClock,eventClock,eventUntil;
        private string eventText;
        private readonly List<string> killedBosses=new List<string>();
        private int BossSlot => combat.maxAliveTotal;
        private int TreasureSlot => combat.maxAliveTotal+1;
        public string WorldStatus
        {
            get
            {
                if(actors==null) return "";
                Actor boss=actors[BossSlot];
                if(boss.unit.gameObject.activeSelf && boss.unit.IsAlive)
                    return $"GUARDIAN {bossesSpawned}/5: {RiftEncounters.BossNames[director.BossOrder[bossesSpawned-1]]}  {boss.unit.Health:0}/{boss.unit.maxHealth:0}";
                if(elapsed<eventUntil) return eventText;
                return bossesSpawned<5?$"NEXT GUARDIAN {Mathf.Max(0,RiftEncounters.BossTime(bossesSpawned,duration)-elapsed):0}s  /  {killedBosses.Count}/5 DEFEATED":"DEFEAT THE FINAL GUARDIAN";
            }
        }
        private void BuildWorld()
        {
            seed=rules.seed!=0?rules.seed:Random.Range(1,int.MaxValue);
            director=new RiftDirector(seed); bossesSpawned=0; killedBosses.Clear();
            eventClock=Random.Range(65,95); spawnClock=.75f; eventUntil=0; eventText="";
            control=runtimeRoot.AddComponent<RiftPlayerControl>(); control.Bind(player,this);
            var spellRoot=new GameObject("HostileSpells"); spellRoot.transform.SetParent(runtimeRoot.transform,false);
            enemySkills=new RiftEnemySkills(spellRoot.transform,player,control,DamagePlayer,OnEnemyShot);
            accessoryMaterial=new Material(Shader.Find("Universal Render Pipeline/Lit")); accessoryMaterial.enableInstancing=true;
            actors=new Actor[combat.maxAliveTotal+2]; corpseUntil=new float[actors.Length];
            for(int i=0;i<actors.Length;i++)
            {
                TargetDummy prefab=i%3==0?swarmPrefab:i%3==1?dummyPrefab:meleePrefab;
                TargetDummy d=Enemy(i,Vector3.forward*25,100,prefab);
                d.respawn=false; d.gameObject.SetActive(false);
                actors[i]=new Actor { unit=d,brain=d.GetComponent<EnemyBrain>(),visual=new RiftEnemyVisual(d,accessoryMaterial) };
            }
            HideEnemiesFrom(actors.Length);
        }
        private bool DamagePlayer(float damage,Unit source)
        {
            bool blocked=items.InStasis || items.SpellShieldUp || player.Unit.invulnerable;
            resolvingCustomDamage=true;
            try { player.Unit.TakeDamage(damage,source); }
            finally { resolvingCustomDamage=false; }
            return !blocked;
        }
        private Vector3 SpawnPoint()
        {
            float min=Mathf.Max(12,rules.spawnMinRadius), max=Mathf.Max(min+1,rules.spawnMaxRadius);
            // Reject clamped points; at the edge this naturally chooses the inward semicircle.
            for(int i=0;i<40;i++)
            {
                float angle=Random.value*Mathf.PI*2;
                Vector3 p=player.Unit.Position+new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle))*Random.Range(min,max);
                Vector3 c=Arena.ClampStatic(p,1.6f);
                if((c-p).sqrMagnitude<.01f) return c;
            }
            Vector3 inward=-player.Unit.Position.normalized; if(inward.sqrMagnitude<.1f) inward=Vector3.forward;
            return Arena.ClampStatic(player.Unit.Position+inward*min,1.6f);
        }
        private int FreeSlot()
        {
            for(int i=0;i<combat.maxAliveTotal;i++) if(!actors[i].unit.gameObject.activeSelf) return i;
            return -1;
        }
        private void SpawnActor(int slot,RiftEnemyKind kind,bool elite=false,bool fragment=false,Vector3? position=null)
        {
            Actor a=actors[slot]; RiftEnemySpec spec=RiftEncounters.Enemies[(int)kind];
            float hp=spec.hp*(1+elapsed/60f*.12f)*(elite?3:1)*(fragment?.4f:1);
            TargetDummy d=Enemy(slot,position??SpawnPoint(),hp);
            enemySkills.RegisterSpawn(d);
            d.respawn=false; d.transform.localScale=Vector3.one*spec.scale*(elite?1.25f:1)*(fragment?.7f:1);
            d.radius=.65f*spec.scale*(elite?1.25f:1)*(fragment?.7f:1);
            items.ForgetSlow(a.brain);
            a.kind=kind; a.elite=elite; a.fragment=fragment; a.boss=a.treasure=a.phase=a.spent=false;
            a.castTimer=Random.Range(1.3f,3.8f); a.utility=5; a.lockLeft=0; a.life=0; a.cycle=0; a.dashWind=a.dashLeft=0;
            a.brain.moveSpeed=spec.speed; a.brain.showLane=true;
            a.brain.chase=kind==RiftEnemyKind.Cinderling || kind==RiftEnemyKind.Pilgrim || kind==RiftEnemyKind.AshVessel;
            a.brain.move=kind!=RiftEnemyKind.CoilTotem;
            a.brain.meleeDamage=spec.damage*(elite?1.3f:1); a.brain.meleeCooldown=1.2f;
            a.brain.preferredRange=new Vector2(5,8);
            if(kind==RiftEnemyKind.Scribe)
            { a.brain.castLines=true; a.brain.lineDamage=spec.damage; a.brain.lineRange=12; a.brain.lineWidth=.7f; a.brain.lineSpeed=9; a.brain.lineWindup=.6f; a.brain.lineInterval=new Vector2(6,8); }
            if(kind==RiftEnemyKind.Pilgrim)
            { a.brain.lunge=true; a.brain.lungeWindup=.5f; a.brain.lungeRange=4; a.brain.lungeDistance=2.4f; a.brain.lungeSpeed=10; a.brain.lungeCooldown=7; }
            if(kind==RiftEnemyKind.Quillrunner) a.brain.preferredRange=new Vector2(6,10);
            if(kind==RiftEnemyKind.AnchorGuard) { a.brain.preferredRange=new Vector2(3,7); d.AddShield(hp*.35f,120); }
            a.brain.ResetBrain(); a.brain.Active=Running;
            a.visual.Set(kind,spec.color,elite,false); corpseUntil[slot]=0;
        }
        private static RiftSpell Spell(RiftEnemyKind kind)
        {
            switch(kind)
            {
                case RiftEnemyKind.Bindweaver:return RiftSpell.Binding;
                case RiftEnemyKind.AnchorGuard:return RiftSpell.Hook;
                case RiftEnemyKind.Quillrunner:return RiftSpell.Spear;
                case RiftEnemyKind.CoilTotem:return RiftSpell.Zap;
                case RiftEnemyKind.DawnMender:return RiftSpell.TwinBind;
                case RiftEnemyKind.VelvetShade:return RiftSpell.Charm;
                case RiftEnemyKind.AshVessel:return RiftSpell.Blast;
                default:return RiftSpell.Shock;
            }
        }
        private void TickWorld(float dt)
        {
            enemySkills.Tick(dt);
            for(int i=0;i<actors.Length;i++)
            {
                Actor a=actors[i];
                if(corpseUntil[i]>0 && elapsed>=corpseUntil[i]) { a.unit.gameObject.SetActive(false); corpseUntil[i]=0; }
                if(!a.unit.gameObject.activeSelf || !a.unit.IsAlive) continue;
                a.life+=dt;
                if(a.treasure) { TickTreasure(a,dt); continue; }
                if(a.boss) { TickBoss(a,dt); continue; }
                if((a.unit.Position-player.Unit.Position).sqrMagnitude>38*38 && a.life>20)
                { a.unit.gameObject.SetActive(false); continue; } // recycle abandoned stationary totems without rewards
                if((int)a.kind>=3) TickActor(a,dt);
            }
            Actor boss=actors[BossSlot];
            bool bossAlive=boss.unit.gameObject.activeSelf && boss.unit.IsAlive;
            if(!bossAlive && bossesSpawned<5 && elapsed>=RiftEncounters.BossTime(bossesSpawned,duration)) { SpawnBoss(); bossAlive=true; }
            director.Tick(dt,elapsed,progression.Level,items.owned.Count,bossAlive);
            spawnClock-=dt;
            if(spawnClock<=0 && elapsed<duration)
            {
                spawnClock=.35f;
                for(int n=0;n<4;n++) { int slot=FreeSlot(); if(slot<0) break; int kind=director.NextAffordable(); if(kind<0) break; SpawnActor(slot,(RiftEnemyKind)kind); }
            }
            eventClock-=dt;
            if(eventClock<=0 && elapsed<duration && !bossAlive) { eventClock=Random.Range(75,110); WorldEvent(); }
        }
        private void TickActor(Actor a,float dt)
        {
            if(a.unit.IsStunned) { a.lockLeft=0; a.brain.move=a.kind!=RiftEnemyKind.CoilTotem; return; }
            a.lockLeft=Mathf.Max(0,a.lockLeft-dt); a.brain.move=a.lockLeft<=0 && a.kind!=RiftEnemyKind.CoilTotem;
            a.brain.Active=a.lockLeft<=0;
            a.utility-=dt;
            if(a.kind==RiftEnemyKind.AshVessel && a.spent && a.utility<=0)
            { a.unit.TakeDamage(a.unit.maxHealth*10,a.unit); return; }
            if(a.kind==RiftEnemyKind.DawnMender && a.utility<=0)
            {
                a.utility=5;
                for(int i=0;i<combat.maxAliveTotal;i++)
                { Unit u=actors[i].unit; if(u.IsAlive && u.gameObject.activeSelf && (u.Position-a.unit.Position).sqrMagnitude<36) u.Heal(u.maxHealth*.08f); }
                FxSystem.Instance?.Burst(a.unit.Position,3,new Color(.2f,1,.5f),.35f);
            }
            if(a.kind==RiftEnemyKind.VelvetShade && a.utility<=0 && a.lockLeft<=0)
            {
                a.utility=12;
                Vector3 at=player.Unit.Position+(a.unit.Position-player.Unit.Position).normalized*6;
                FxSystem.Instance?.Burst(at,.8f,new Color(1,.3f,.7f),.6f);
                a.unit.transform.position=Arena.ClampStatic(at,a.unit.radius); a.castTimer=.8f;
            }
            a.castTimer-=dt;
            if(a.castTimer>0 || a.lockLeft>0 || a.spent) return;
            RiftSpell spell=Spell(a.kind);
            if(a.kind==RiftEnemyKind.StormWarden && a.cycle%3==2) spell=RiftSpell.Soil;
            RiftSpellSpec spec=RiftSpellBook.Get(spell);
            float distance=Vector3.Distance(player.Unit.Position,a.unit.Position);
            if(distance>spec.range || a.kind==RiftEnemyKind.AshVessel && distance>2.4f) return;
            if(enemySkills.Cast(spell,a.unit,player.Unit.Position,RiftEncounters.Enemies[(int)a.kind].damage*(a.elite?1.3f:1)))
            {
                a.cycle++; a.castTimer=spec.cooldown; a.lockLeft=spec.cast; a.brain.move=false; a.brain.Active=false;
                if(a.kind==RiftEnemyKind.AnchorGuard) a.lockLeft+=spec.range/spec.speed+.25f;
                if(a.kind==RiftEnemyKind.AshVessel) { a.spent=true; a.lockLeft=10; a.utility=spec.cast+spec.delay+.05f; }
            }
        }
        private void WorldEvent()
        {
            int choice=Random.Range(0,3); eventUntil=elapsed+8;
            if(choice==0)
            { int slot=FreeSlot(); if(slot>=0) SpawnActor(slot,(RiftEnemyKind)director.Wave[0],true); eventText="ELITE SIGNAL / crowned foe, triple XP"; }
            else if(choice==1)
            {
                Actor a=actors[TreasureSlot];
                if(!a.unit.gameObject.activeSelf)
                { SpawnActor(TreasureSlot,RiftEnemyKind.Quillrunner); a.treasure=true; a.life=0; a.brain.move=false; a.unit.ResetUnit(260+elapsed*.3f); a.visual.Set(a.kind,new Color(1,.85f,.15f),true,false); }
                eventText="GILDED COURIER / catch it within 22 seconds for a chest";
            }
            else { director.Burst(); eventText="WAVE SURGE / director threat burst"; }
        }
        private void TickTreasure(Actor a,float dt)
        {
            a.brain.move=false;
            if(a.life>22) { a.unit.gameObject.SetActive(false); return; }
            if(a.unit.IsStunned) return;
            Vector3 away=(a.unit.Position-player.Unit.Position).normalized;
            if(away.sqrMagnitude<.1f) away=Vector3.right;
            // Tangential bias stops the courier getting stuck against the arena edge.
            Vector3 tangent=Vector3.Cross(Vector3.up,a.unit.Position.normalized);
            Vector3 dir=(away+tangent*.8f).normalized;
            a.unit.transform.position=Arena.ClampStatic(a.unit.Position+dir*(3.1f*a.unit.MoveMultiplier*dt),a.unit.radius);
        }
        private void SpawnBoss()
        {
            int index=director.BossOrder[bossesSpawned++];
            SpawnActor(BossSlot,RiftEnemyKind.AnchorGuard);
            Actor a=actors[BossSlot]; a.boss=true; a.brain.chase=true; a.brain.moveSpeed=1.85f; a.brain.meleeDamage=65;
            a.unit.ResetUnit(2000+bossesSpawned*1400+progression.Level*70);
            a.unit.transform.localScale=Vector3.one*2.1f; a.unit.radius=1.35f;
            a.visual.Set((RiftEnemyKind)(index+3),RiftEncounters.Enemies[index+3].color,true,true);
            a.castTimer=2; a.utility=8; a.phase=false; a.cycle=0;
            eventText=RiftEncounters.BossNames[index]+" ARRIVES"; eventUntil=elapsed+8;
        }
        private void TickBoss(Actor a,float dt)
        {
            if(a.unit.IsStunned) { a.dashWind=a.dashLeft=0; a.brain.Active=false; a.brain.move=false; return; }
            if(!a.phase && a.unit.Health01<.5f)
            { a.phase=true; a.castTimer=1; a.unit.AddShield(a.unit.maxHealth*.08f,5); eventText="GUARDIAN PHASE II"; eventUntil=elapsed+5; }
            a.lockLeft=Mathf.Max(0,a.lockLeft-dt);
            a.brain.move=a.lockLeft<=0; a.brain.Active=a.lockLeft<=0;
            if(a.dashWind>0)
            {
                a.brain.move=false; a.brain.Active=false; a.dashWind-=dt;
                if(a.dashWind<=0) a.dashLeft=12;
                return;
            }
            if(a.dashLeft>0)
            {
                a.brain.move=false; a.brain.Active=false;
                Vector3 before=a.unit.Position;
                float step=Mathf.Min(a.dashLeft,18*dt); a.dashLeft-=step;
                a.unit.transform.position=Arena.ClampStatic(before+a.dashDirection*step,a.unit.radius);
                if(!a.spent && RiftEnemySkills.SegmentDistance(player.Unit.Position,before,a.unit.Position,out _)<=player.Unit.radius+a.unit.radius)
                { if(DamagePlayer(85,a.unit)) control.Stun(.8f); OnEnemyShot(player.Unit); a.spent=true; }
                return;
            }
            if(Vector3.Distance(a.unit.Position,player.Unit.Position)>29 && a.lockLeft<=0) a.unit.transform.position=SpawnPoint();
            a.castTimer-=dt; a.utility-=dt;
            if(a.castTimer>0 || a.lockLeft>0) return;
            int kind=director.BossOrder[bossesSpawned-1]; a.cycle++;
            Vector3 target=player.Unit.Position;
            if(kind==(int)RiftBossKind.EmberColossus)
            {
                enemySkills.Cast(RiftSpell.Blast,a.unit,target,55,1.6f);
                if(a.phase) { enemySkills.Cast(RiftSpell.Blast,a.unit,target+Vector3.right*3,55,1.6f); enemySkills.Cast(RiftSpell.Blast,a.unit,target-Vector3.right*3,55,1.6f); }
            }
            else if(kind==(int)RiftBossKind.ChoirEngine)
            {
                enemySkills.Cast(RiftSpell.Binding,a.unit,target,45,1.3f);
                if(a.utility<=0)
                { a.utility=10; for(int n=0;n<(a.phase?5:3);n++) { int slot=FreeSlot(); if(slot>=0) SpawnActor(slot,(RiftEnemyKind)director.Wave[n%3],false,true); } }
            }
            else if(kind==(int)RiftBossKind.IronComet)
            {
                if(a.cycle%2==0)
                {
                    a.dashDirection=(target-a.unit.Position).normalized; a.dashWind=.8f; a.spent=false;
                    for(int n=1;n<=7;n++) FxSystem.Instance?.Flash(a.unit.Position+a.dashDirection*n*1.7f,.55f,new Color(1,.35f,.2f),.8f);
                }
                else enemySkills.Cast(RiftSpell.Hook,a.unit,target,55,1.2f);
            }
            else if(kind==(int)RiftBossKind.PrismRegent)
            {
                enemySkills.Cast(RiftSpell.Beam,a.unit,target,85,a.phase?1.5f:1);
                if(a.phase) { enemySkills.Cast(RiftSpell.Beam,a.unit,target,65,1,-30); enemySkills.Cast(RiftSpell.Beam,a.unit,target,65,1,30); }
            }
            else
            {
                enemySkills.Cast(a.cycle%2==0?RiftSpell.Charm:RiftSpell.Shock,a.unit,target,50,1.4f);
                if(a.phase) enemySkills.Cast(RiftSpell.Soil,a.unit,target,12,1.2f);
            }
            a.lockLeft=kind==(int)RiftBossKind.PrismRegent?1:.3f;
            a.castTimer=a.phase?3.2f:4.5f; a.brain.move=false; a.brain.Active=false;
        }
        private void WorldDeath(int slot,Unit unit)
        {
            Actor a=actors[slot]; record.kills++;
            int xp=RiftEncounters.Enemies[(int)a.kind].xp*(a.elite?3:1);
            if(a.boss)
            {
                killedBosses.Add(RiftEncounters.BossNames[director.BossOrder[bossesSpawned-1]]);
                xp=100; AwardChest(); player.Unit.Heal(player.Unit.maxHealth*.25f); pickups.AttractAll();
                if(killedBosses.Count==5) won=true;
            }
            else if(a.treasure) { xp=50; AwardChest(); bonusStardust+=15; }
            else if(a.kind==RiftEnemyKind.Bindweaver && !a.fragment)
            {
                for(int n=0;n<2;n++) { int free=FreeSlot(); if(free>=0) SpawnActor(free,RiftEnemyKind.Bindweaver,false,true,unit.Position+new Vector3(n==0?-1:1,0,0)); }
            }
            pickups.Drop(unit.Position,xp); corpseUntil[slot]=elapsed+.5f;
            items.OnKill(unit); augments.OnKill();
        }
        private void AwardChest()
        {
            progression.AwardChest(); eventText="GUARDIAN CACHE / augment + tier upgrade"; eventUntil=elapsed+8;
        }
    }
}
