using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Opt-in crowd control gate. Roots allow attacks/casts; charm walks at 35% speed.</summary>
    [DefaultExecutionOrder(-100)]
    public sealed class RiftPlayerControl : MonoBehaviour
    {
        private PlayerController player;
        private RiftSurvivorScenario scenario;
        private float root, stun, charm, pull;
        private Vector3 charmAt, pullAt;
        private Unit charmSource;
        public bool BlocksInput => stun > 0 || charm > 0 || pull > 0;
        public void Bind(PlayerController player, RiftSurvivorScenario scenario) { this.player=player; this.scenario=scenario; }
        public void Root(float seconds) { root=Mathf.Max(root,seconds); player.Motor.CancelScenarioDash(); player.Motor.ScenarioMobilityBlocked=true; player.Motor.ScenarioMovementMultiplier=0; }
        public void Stun(float seconds) { stun=Mathf.Max(stun,seconds); Interrupt(); }
        public void Charm(Unit source, Vector3 at, float seconds) { charmSource=source; charmAt=at; charm=Mathf.Max(charm,seconds); Interrupt(); }
        public void Pull(Vector3 at) { pullAt=Arena.ClampStatic(at,player.Unit.radius); pull=.65f; Interrupt(); }
        private void Interrupt()
        {
            player.ScenarioControlLocked=true; player.InputEnabled=false; player.Motor.ScenarioMobilityBlocked=true; player.Motor.ScenarioMovementMultiplier=0; player.Motor.CancelScenarioDash(); player.Motor.Stop();
            player.Attack.ClearOrders(); player.Abilities.InterruptScenarioCast();
        }
        private void Update()
        {
            if (player == null || scenario == null || !scenario.Running) return;
            float dt=Time.deltaTime;
            bool hard=BlocksInput;
            player.ScenarioControlLocked=hard;
            player.Motor.ScenarioMobilityBlocked=root>0 || hard;
            player.Motor.ScenarioMovementMultiplier=root>0 || hard ? 0 : 1f-player.Unit.CurrentSlow;
            if (hard) { player.InputEnabled=false; player.Motor.Stop(); player.Attack.ClearOrders(); }
            if (charmSource != null)
            {
                if (charmSource.IsAlive && charmSource.gameObject.activeInHierarchy) charmAt=charmSource.Position;
                else charmSource=null;
            }
            if (pull>0)
                player.transform.position=Arena.ClampStatic(Vector3.MoveTowards(player.Unit.Position,pullAt,Mathf.Max(18f,Vector3.Distance(player.Unit.Position,pullAt)/Mathf.Max(.01f,pull))*dt),player.Unit.radius);
            else if (charm>0 && stun<=0 && root<=0)
                player.transform.position=Arena.ClampStatic(Vector3.MoveTowards(player.Unit.Position,charmAt,player.Motor.moveSpeed*.35f*dt),player.Unit.radius);
            root=Mathf.Max(0,root-dt); stun=Mathf.Max(0,stun-dt); charm=Mathf.Max(0,charm-dt); pull=Mathf.Max(0,pull-dt);
        }
        public void Clear()
        {
            root=stun=charm=pull=0; charmSource=null;
            if (player == null) return;
            player.ScenarioControlLocked=false; player.Motor.ScenarioMovementMultiplier=1; player.Motor.ScenarioMobilityBlocked=false;
        }
        private void OnDisable() => Clear();
    }
}
