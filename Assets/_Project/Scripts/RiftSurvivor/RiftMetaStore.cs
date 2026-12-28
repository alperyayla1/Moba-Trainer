using System;
using MobaTrainer.Persistence;

namespace MobaTrainer.RiftSurvivor
{
    [Serializable]
    public sealed class RiftMetaData
    {
        public int version = 1, currency, runs, wins, bossKills, vitality, insight, supply;
        public float bestSeconds;
        public bool classicUnlocked, arcanistUnlocked;
        public string lastRunId;
    }

    /// <summary>Mode-local JSON; never changes shared hero availability or settings.</summary>
    public static class RiftMetaStore
    {
        public const string FileName = "starfall-meta.json";
        private static RiftMetaData data;
        public static RiftMetaData Data
        {
            get
            {
                if (data != null) return data;
                if (!SaveSystem.TryLoad(FileName, out data) || data == null) data = new RiftMetaData();
                data.currency = Math.Max(0, data.currency);
                data.vitality = Math.Max(0, Math.Min(5, data.vitality));
                data.insight = Math.Max(0, Math.Min(5, data.insight));
                data.supply = Math.Max(0, Math.Min(3, data.supply));
                return data;
            }
        }
        public static bool HeroUnlocked(int index) => index == 0 || index == 1 && Data.classicUnlocked || index == 2 && Data.arcanistUnlocked;
        public static string HeroCondition(int index) => index == 1 ? "Defeat one guardian OR spend 80 Stardust." : "Survive 10 minutes OR spend 160 Stardust.";
        public static bool BuyHero(int index)
        {
            if (index < 1 || index > 2 || HeroUnlocked(index)) return false;
            int cost = index == 1 ? 80 : 160;
            if (Data.currency < cost) return false;
            Data.currency -= cost;
            if (index == 1) Data.classicUnlocked = true; else Data.arcanistUnlocked = true;
            Save(); return true;
        }
        public static int UpgradeRank(int track) => track == 0 ? Data.vitality : track == 1 ? Data.insight : Data.supply;
        public static int UpgradeCap(int track) => track == 2 ? 3 : 5;
        public static int UpgradeCost(int track) => 30 + 25 * UpgradeRank(track);
        public static bool BuyUpgrade(int track)
        {
            if (track < 0 || track > 2 || UpgradeRank(track) >= UpgradeCap(track) || Data.currency < UpgradeCost(track)) return false;
            Data.currency -= UpgradeCost(track);
            if (track == 0) Data.vitality++; else if (track == 1) Data.insight++; else Data.supply++;
            Save(); return true;
        }
        public static int Reward(float seconds, int kills, int bosses, bool won) =>
            Math.Max(0, (int)(seconds / 30f)) + Math.Max(0,kills) / 25 + Math.Max(0,bosses) * 20 + (won ? 80 : 0);
        public static int Complete(string runId, float seconds, int kills, int bosses, bool won, int bonus = 0)
        {
            if (string.IsNullOrEmpty(runId) || Data.lastRunId == runId) return 0;
            int reward = Reward(seconds,kills,bosses,won) + Math.Max(0,bonus);
            Data.lastRunId = runId; Data.runs++; Data.currency += reward;
            Data.bossKills += bosses; if (won) Data.wins++;
            Data.bestSeconds = Math.Max(Data.bestSeconds,seconds);
            Data.classicUnlocked |= bosses > 0;
            Data.arcanistUnlocked |= seconds >= 600f;
            Save(); return reward;
        }
        public static void Save() => SaveSystem.Save(FileName, Data);
    }
}
