using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// Anime-style Wayfarer (experimental): rigged FBX with Idle / Walk / Cast takes, one painted atlas
    /// material (BaseColor, Normal, MetallicSmoothness, Emission for the arcane gauntlet). Driven by
    /// <see cref="HeroAnimDriver"/>. Only used when Wayfarer.fbx (MobaTrainerSetup.Heroes.cs) is missing.
    /// Returns null when the files are missing (the classic model is used instead).
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        /// <summary>Import contract of a rigged hero FBX (Idle / Walk / Cast takes + one atlas material).</summary>
        internal class RiggedHeroSpec
        {
            public string dir;            // Assets/... folder
            public string baseName;       // <baseName>.fbx, <baseName>_BaseColor.png, _Normal, _MetallicSmoothness, (_Emission)
            public float sourceHeight;    // rest height of the source model (native units)
            public float nativeRunSpeed;  // Walk clip ground speed at sourceHeight (units/s)
            public float yaw;             // rotation so the model faces +Z in Unity
            public float bumpScale = 0.5f;
            public float emission = 2.4f;
            public int maxTextureSize = 4096;
            public string modelName;      // root object name under Visual
        }

        internal static readonly RiggedHeroSpec AnimeHeroSpec = new RiggedHeroSpec
        {
            dir = ArtDir + "/Characters/AnimeHero", baseName = "AnimeHero", modelName = "AnimeModel",
            // The FBX imports facing -Z (seen in game: it walked backwards), so turn it to face +Z.
            sourceHeight = 2.158407f, nativeRunSpeed = 3.25f, yaw = 180f, bumpScale = 0.5f, emission = 2.4f, maxTextureSize = 4096,
        };

        private static CharacterBuild BuildAnimeHero(Transform parent) => BuildRiggedHeroFromSpec(parent, AnimeHeroSpec);

        /// <summary>Builds any rigged hero that follows <see cref="RiggedHeroSpec"/>; null if its files are missing.</summary>
        private static CharacterBuild BuildRiggedHeroFromSpec(Transform parent, RiggedHeroSpec spec)
        {
            string fbxPath = spec.dir + "/" + spec.baseName + ".fbx";
            var importer = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
            if (importer == null) return null;

            bool dirty = false;
            if (importer.animationType != ModelImporterAnimationType.Generic) { importer.animationType = ModelImporterAnimationType.Generic; dirty = true; }
            if (importer.materialImportMode != ModelImporterMaterialImportMode.None) { importer.materialImportMode = ModelImporterMaterialImportMode.None; dirty = true; }
            if (!importer.bakeAxisConversion) { importer.bakeAxisConversion = true; dirty = true; }
            // Clip settings saved in the .meta can point at takes the current FBX no longer has (the file was
            // re-exported with other take names): then start again from the takes really in the file.
            ModelImporterClipAnimation[] defaults = importer.defaultClipAnimations;
            ModelImporterClipAnimation[] clips = importer.clipAnimations;
            bool stale = clips == null || clips.Length == 0;
            if (!stale)
            {
                foreach (ModelImporterClipAnimation c in clips)
                {
                    bool found = false;
                    foreach (ModelImporterClipAnimation d in defaults) if (d.takeName == c.takeName) { found = true; break; }
                    if (!found) { stale = true; break; }
                }
            }
            if (stale) { clips = defaults; dirty = true; }
            foreach (ModelImporterClipAnimation c in clips)
            {
                string n = c.takeName.ToLowerInvariant();
                string want = n.Contains("walk") ? "Walk" : n.Contains("idle") ? "Idle" : n.Contains("cast") ? "Cast" : c.name;
                bool loop = want == "Walk" || want == "Idle";
                if (c.name != want || c.loopTime != loop) { c.name = want; c.loopTime = loop; dirty = true; }
            }
            if (dirty)
            {
                importer.clipAnimations = clips;
                importer.SaveAndReimport();
            }

            var modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>(fbxPath);
            if (modelAsset == null) return null;
            AnimationClip idle = null, walk = null, cast = null;
            foreach (Object o in AssetDatabase.LoadAllAssetsAtPath(fbxPath))
            {
                if (!(o is AnimationClip clip) || clip.name.StartsWith("__preview__")) continue;
                if (clip.name == "Idle") idle = clip;
                else if (clip.name == "Walk") walk = clip;
                else if (clip.name == "Cast") cast = clip;
            }
            if (walk == null || cast == null)
            {
                Debug.LogWarning("[MOBA Trainer] " + spec.baseName + ".fbx has no Walk/Cast clips: skipped.");
                return null;
            }

            string ctrlPath = GenDir + "/" + spec.baseName + ".controller";
            if (AssetDatabase.LoadAssetAtPath<Object>(ctrlPath) != null) AssetDatabase.DeleteAsset(ctrlPath);
            var ctrl = UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(ctrlPath);
            var sm = ctrl.layers[0].stateMachine;
            var sIdle = sm.AddState("Idle"); sIdle.motion = idle != null ? idle : walk;
            if (idle == null) sIdle.speed = 0f;
            var sWalk = sm.AddState("Walk"); sWalk.motion = walk;
            var sCast = sm.AddState("Cast"); sCast.motion = cast;
            AnimationClip dance = MoveClips(spec.dir + "/", spec.baseName).Find(c => c.name == "Dance");
            if (dance != null) sm.AddState("Dance").motion = dance;
            sm.defaultState = sIdle;
            EditorUtility.SetDirty(ctrl);

            Texture2D Tex(string file, bool normal, bool linear)
            {
                string path = spec.dir + "/" + spec.baseName + "_" + file;
                var imp = AssetImporter.GetAtPath(path) as TextureImporter;
                if (imp != null)
                {
                    bool d = false;
                    if (normal && imp.textureType != TextureImporterType.NormalMap) { imp.textureType = TextureImporterType.NormalMap; d = true; }
                    if (!normal && linear && imp.sRGBTexture) { imp.sRGBTexture = false; d = true; }
                    if (imp.maxTextureSize != spec.maxTextureSize) { imp.maxTextureSize = spec.maxTextureSize; d = true; }
                    if (d) imp.SaveAndReimport();
                }
                return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }

            Shader lit = FindShader("Universal Render Pipeline/Lit");
            Material mat = MakeMaterial("Char" + spec.baseName, lit);
            mat.SetTexture("_BaseMap", Tex("BaseColor.png", false, false));
            mat.SetColor("_BaseColor", Color.white);
            Texture2D nrm = Tex("Normal.png", true, true);
            if (nrm != null) { mat.SetTexture("_BumpMap", nrm); mat.SetFloat("_BumpScale", spec.bumpScale); mat.EnableKeyword("_NORMALMAP"); }
            Texture2D msk = Tex("MetallicSmoothness.png", false, true);
            if (msk != null) { mat.SetTexture("_MetallicGlossMap", msk); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1f); }
            Texture2D emi = Tex("Emission.png", false, false);
            if (emi != null && spec.emission > 0f)
            {
                mat.SetTexture("_EmissionMap", emi);
                mat.SetColor("_EmissionColor", Color.white * spec.emission);
                mat.EnableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            EditorUtility.SetDirty(mat);

            var model = new GameObject(spec.modelName).transform;
            model.SetParent(parent, false);
            var inst = (GameObject)Object.Instantiate(modelAsset);
            inst.name = spec.baseName;
            inst.transform.SetParent(model, false);
            inst.transform.localRotation = Quaternion.Euler(0f, spec.yaw, 0f);

            var renderers = inst.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            if (renderers.Length == 0) { Object.DestroyImmediate(model.gameObject); return null; }
            float h = 0f;
            foreach (SkinnedMeshRenderer r in renderers)
            {
                r.sharedMaterial = mat;
                r.updateWhenOffscreen = true;
                r.shadowCastingMode = ShadowCastingMode.On;
                h = Mathf.Max(h, r.bounds.size.y / Mathf.Max(1e-4f, model.lossyScale.y));
            }
            if (h > 0.01f) inst.transform.localScale *= HeroHeight / h;

            var animator = inst.GetComponent<Animator>();
            if (animator == null) animator = inst.AddComponent<Animator>();
            animator.runtimeAnimatorController = ctrl;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            var driver = model.gameObject.AddComponent<HeroAnimDriver>();
            driver.animator = animator;
            driver.walkClipSpeed = spec.nativeRunSpeed * (HeroHeight / spec.sourceHeight);
            driver.castClipLength = cast.length;
            driver.hasDance = dance != null;

            var flash = new Renderer[renderers.Length];
            for (int i = 0; i < renderers.Length; i++) flash[i] = renderers[i];
            return new CharacterBuild { model = model, animator = null, flashRenderers = flash };
        }
    }
}
