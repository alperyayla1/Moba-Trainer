using UnityEngine;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// The "classic" Wayfarer slot's model: a rigged anime character (Tripo source, Mixamo skeleton) with
    /// Idle / Walk / Cast takes retargeted from the anime Wayfarer. Same import contract as
    /// <see cref="AnimeHeroSpec"/>; returns null when the files are missing (the primitive Wayfarer is used).
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        internal static readonly RiggedHeroSpec TripoHeroSpec = new RiggedHeroSpec
        {
            dir = ArtDir + "/Characters/TripoHero", baseName = "TripoHero", modelName = "TripoModel",
            // T5 rebuild (hands out of the pockets, A-pose rest, rebuilt sleeves): rest height 2.25, Walk ground
            // speed 1.9 units/s, 2048 textures. Re-exported with stock Blender settings (the patched export was
            // rejected by Unity as corrupted), same axes as the anime Wayfarer, so it gets the same 180 degree turn.
            sourceHeight = 2.25f, nativeRunSpeed = 1.9f, yaw = 180f, bumpScale = 1f, emission = 0f, maxTextureSize = 2048,
        };

        private static CharacterBuild BuildTripoHero(Transform parent) => BuildRiggedHeroFromSpec(parent, TripoHeroSpec);
    }
}
