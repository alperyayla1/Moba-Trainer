using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    public readonly struct RiftSpellSpec
    {
        public readonly float range, width, speed, cast, delay, control, slow, cooldown;
        public readonly int targets;
        public RiftSpellSpec(float range, float width, float speed, float cast, float delay, float control, float slow, float cooldown, int targets = 1)
        { this.range=range; this.width=width; this.speed=speed; this.cast=cast; this.delay=delay; this.control=control; this.slow=slow; this.cooldown=cooldown; this.targets=targets; }
    }

    /// <summary>PC Summoner's Rift rank-one geometry, seconds unchanged; game units / 100.
    /// Widths are FULL widths, not collision radii. Original names only in the playable presentation.</summary>
    public static class RiftSpellBook
    {
        public static RiftSpellSpec Get(RiftSpell spell)
        {
            switch (spell)
            {
                // Morgana Q: 1300 range, 140 width, 1200 speed, .25 cast, 2s root (ranks 2..5: 2.25..3).
                // https://wiki.leagueoflegends.com/en-us/Morgana
                case RiftSpell.Binding: return new RiftSpellSpec(13,1.4f,12,.25f,0,2,0,10);
                // Blitzcrank Q: champion missile 1115/140; secondary minion missile 1020/60.
                // 1800 speed, .25 cast, .65 stun; destination 75 in front of cast origin.
                // https://wiki.leagueoflegends.com/en-us/Blitzcrank
                case RiftSpell.Hook: return new RiftSpellSpec(11.15f,1.4f,18,.25f,0,.65f,0,20);
                // Nidalee Q: 1500/80/1300/.25; +0..225% distance damage, maximum at 1300.
                // https://wiki.leagueoflegends.com/en-us/Nidalee
                case RiftSpell.Spear: return new RiftSpellSpec(15,.8f,13,.25f,0,0,0,6);
                // Jinx W: 1500/120/3300; .6.. .4 cast based on bonus AS (this totem has none).
                // 40% slow for 2s at rank 1. https://wiki.leagueoflegends.com/en-us/Jinx
                case RiftSpell.Zap: return new RiftSpellSpec(15,1.2f,33,.6f,0,2,.4f,8);
                // Lux Q: 1300 (1240 secondary missile)/140/1200/.25; first TWO targets, 2s root.
                // https://wiki.leagueoflegends.com/en-us/Lux
                case RiftSpell.TwinBind: return new RiftSpellSpec(13,1.4f,12,.25f,0,2,0,10,2);
                // Ahri E: 1000/120/1550/.25; rank-one 1.2s charm +65% slow (rank 5:1.8s).
                // https://wiki.leagueoflegends.com/en-us/Ahri
                case RiftSpell.Charm: return new RiftSpellSpec(10,1.2f,15.5f,.25f,0,1.2f,.65f,12);
                // Karthus Q: 875 target range, 160 RADIUS, .25 cast; .528.. .759 detonation delay.
                // Wiki describes inconsistent live delay; use stable .628, visible after cast. Isolated hit x2.
                // https://wiki.leagueoflegends.com/en-us/Karthus
                case RiftSpell.Blast: return new RiftSpellSpec(8.75f,3.2f,0,.25f,.628f,0,0,1);
                // Xerath E: 1125/120/1400/.25; stun .75..2.25 by travelled distance (PC, not Arena).
                // https://wiki.leagueoflegends.com/en-us/Xerath
                case RiftSpell.Shock: return new RiftSpellSpec(11.25f,1.2f,14,.25f,0,.75f,0,13);
                // Morgana W: 900 target range, 280 RADIUS, .25 cast; 5s soil, .5s ticks,
                // +0..100% missing-health damage. https://wiki.leagueoflegends.com/en-us/Morgana
                case RiftSpell.Soil: return new RiftSpellSpec(9,5.6f,0,.25f,0,0,0,12);
                // Boss adaptation of the existing finale-beam exercise: enlarged width, 1s tell.
                default: return new RiftSpellSpec(26,2.4f,0,1,0,0,0,9);
            }
        }
        public static float DistanceBonus(float distance) => 1f + 2.25f * Mathf.Clamp01(distance / 13f);
        public static float ShockStun(float distance) => Mathf.Lerp(.75f,2.25f,Mathf.Clamp01(distance / 11.25f));
    }
}
