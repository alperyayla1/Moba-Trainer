using System.Collections.Generic;
using MobaTrainer.ExtremeSurvivor;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Run-owned item data with original presentation; shared item assets stay untouched.</summary>
    public static class RiftItemCatalog
    {
        public static List<SurvivorItem> Create()
        {
            List<SurvivorItem> items = SurvivorItemDefaults.Create();
            foreach (SurvivorItem item in items)
            {
                switch (item.id)
                {
                    case "threefold_edge": Rename(item, "Vector Loom", "VL"); break;
                    case "rime_gauntlet": Rename(item, "Winter Relay", "WR"); break;
                    case "grave_hex": Rename(item, "Violet Fulcrum", "VF"); break;
                    case "ward_veil": Rename(item, "Quiet Canopy", "QC"); break;
                    case "dusk_ward": Rename(item, "Nightglass Seal", "NS"); break;
                    case "frostweave_scepter": Rename(item, "Pale Filament", "PF"); break;
                    case "cinder_veil": Rename(item, "Ember Thesis", "ET"); break;
                    case "crown_of_ascendance": Rename(item, "Azure Apex", "AA"); break;
                    case "hollow_rod": Rename(item, "Colossus Measure", "CM"); break;
                    case "gnawing_fang": Rename(item, "Thirst Compass", "TC"); break;
                    case "bramble_plate": Rename(item, "Briar Dynamo", "BD"); break;
                    case "sanguine_blade": Rename(item, "Redwake Spindle", "RS"); break;
                    case "stillsand_hourglass": Rename(item, "Amber Pause", "AP"); break;
                }
                item.icon = null; // Native glyphs, never third-party icon art.
            }
            return items;
        }

        private static void Rename(SurvivorItem item, string name, string glyph)
        {
            item.displayName = name; item.glyph = glyph;
        }
    }
}
