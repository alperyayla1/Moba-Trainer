using System.Collections.Generic;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// The heroes modelled and animated in Blender (sources: Design Preview/Heroes). Each is one rigged FBX with a clip
    /// per action and one baked atlas. Builds the Animator controller (whole body + upper body) and the
    /// <see cref="HeroAnimator"/>. Returns null when the files are missing.
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        private const string HeroArtDir = ArtDir + "/Characters/";
        /// <summary>Height of the heroes in Blender; they are scaled to <see cref="HeroHeight"/>.</summary>
        private const float BlenderHeroHeight = 2f;

        /// <summary>Frame (30 fps) on which the shot or spell of a clip leaves the hand.</summary>
        private static readonly Dictionary<string, int> HitFrames = new Dictionary<string, int>
        {
            { "Attack", 6 }, { "LongShot", 10 }, { "Shackle", 7 }, { "FanFire", 6 }, { "Sentry", 8 },
            { "Bolt", 7 }, { "Wave", 8 }, { "Shift", 7 }, { "Beam", 16 }, { "RuneBlast", 8 }, { "ShockOrb", 8 },
        };

        /// <summary>Clips named Stand + weapon: how the hero stands with that weapon in the main hand.</summary>
        private const string StancePrefix = "Stand", WalkPrefix = "Walk";

        private static bool IsLoop(string clip) => clip == "Idle" || clip.StartsWith(StancePrefix) || clip.StartsWith(WalkPrefix) || clip == "Barrage" || clip == "Charge" || clip == "Dance";

        private static ModelImporter ImportModel(string path, bool animated, ModelImporter like = null)
        {
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null) return null;
            bool dirty = false;
            var type = animated ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            if (importer.animationType != type) { importer.animationType = type; dirty = true; }
            if (importer.materialImportMode != ModelImporterMaterialImportMode.None) { importer.materialImportMode = ModelImporterMaterialImportMode.None; dirty = true; }
            bool bake = like == null || like.bakeAxisConversion;
            if (importer.bakeAxisConversion != bake) { importer.bakeAxisConversion = bake; dirty = true; }
            // Without a mesh the armature is the only root and would be left out of the bone paths.
            if (like != null && !importer.preserveHierarchy) { importer.preserveHierarchy = true; dirty = true; }
            if (like != null && (importer.globalScale != like.globalScale || importer.useFileScale != like.useFileScale))
            {
                importer.globalScale = like.globalScale;
                importer.useFileScale = like.useFileScale;
                dirty = true;
            }
            if (animated)
            {
                // Every key as it was made: leaving keys out saves a little memory, but makes slow movement tremble.
                if (importer.animationCompression != ModelImporterAnimationCompression.Off) { importer.animationCompression = ModelImporterAnimationCompression.Off; dirty = true; }
                // The importer remembers names and frame ranges: after a new export, start again from what the file holds.
                ModelImporterClipAnimation[] clips = importer.clipAnimations, inFile = importer.defaultClipAnimations;
                bool same = clips != null && clips.Length == inFile.Length;
                for (int i = 0; same && i < inFile.Length; i++)
                    same = System.Array.Exists(clips, c => c.takeName == inFile[i].takeName
                        && Mathf.Abs(c.firstFrame - inFile[i].firstFrame) < 0.01f && Mathf.Abs(c.lastFrame - inFile[i].lastFrame) < 0.01f);
                if (!same) { clips = inFile; dirty = true; }
                foreach (ModelImporterClipAnimation c in clips)
                {
                    string want = c.takeName.Substring(c.takeName.LastIndexOf('|') + 1);
                    if (c.name == want && c.loopTime == IsLoop(want)) continue;
                    c.name = want;
                    c.loopTime = IsLoop(want);
                    dirty = true;
                }
                if (dirty) importer.clipAnimations = clips;
            }
            if (dirty) importer.SaveAndReimport();
            return importer;
        }

        /// <summary>
        /// Clips added later live next to the model in "&lt;name&gt;_Moves.fbx" (only the skeleton, made by
        /// Design Preview/Heroes/dances.py): the dance, and the Armorer's leap when he swaps weapons.
        /// </summary>
        private static List<AnimationClip> MoveClips(string dir, string name)
        {
            var found = new List<AnimationClip>();
            string path = dir + name + "_Moves.fbx";
            if (ImportModel(path, true, AssetImporter.GetAtPath(dir + name + ".fbx") as ModelImporter) == null) return found;
            var body = AssetDatabase.LoadAssetAtPath<GameObject>(dir + name + ".fbx");
            foreach (Object o in AssetDatabase.LoadAllAssetsAtPath(path))
            {
                if (!(o is AnimationClip c) || c.name.StartsWith("__preview__")) continue;
                found.Add(c);
                int lost = 0;
                string first = null;
                foreach (EditorCurveBinding b in AnimationUtility.GetCurveBindings(c))
                    if (body != null && body.transform.Find(b.path) == null) { lost++; first = first ?? b.path; }
                if (lost > 0) Debug.LogWarning($"[MOBA Trainer] {path}, {c.name}: {lost} curves find no bone in {name}, first \"{first}\".");
            }
            return found;
        }

        /// <summary>URP Lit material from a baked atlas: BaseColor, MetallicSmoothness, Emission.</summary>
        private static Material AtlasMaterial(string name, string dir, string baseFile, string maps, float glow)
        {
            Texture2D Tex(string file, bool linear)
            {
                var imp = AssetImporter.GetAtPath(dir + file) as TextureImporter;
                if (imp != null && linear && imp.sRGBTexture) { imp.sRGBTexture = false; imp.SaveAndReimport(); }
                return AssetDatabase.LoadAssetAtPath<Texture2D>(dir + file);
            }
            Material mat = MakeMaterial(name, FindShader("Universal Render Pipeline/Lit"));
            mat.SetTexture("_BaseMap", Tex(baseFile, false));
            mat.SetColor("_BaseColor", Color.white);
            mat.SetTexture("_MetallicGlossMap", Tex(maps + "_MetallicSmoothness.png", true));
            mat.EnableKeyword("_METALLICSPECGLOSSMAP");
            mat.SetFloat("_Smoothness", 0.85f);
            // Optional: stitches, seams and creases of the cloth.
            string bump = dir + maps + "_Normal.png";
            if (AssetImporter.GetAtPath(bump) is TextureImporter ni)
            {
                if (ni.textureType != TextureImporterType.NormalMap) { ni.textureType = TextureImporterType.NormalMap; ni.SaveAndReimport(); }
                mat.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(bump));
                mat.SetFloat("_BumpScale", 1f);
                mat.EnableKeyword("_NORMALMAP");
            }
            mat.SetTexture("_EmissionMap", Tex(maps + "_Emission.png", false));
            mat.SetColor("_EmissionColor", Color.white * glow);
            mat.EnableKeyword("_EMISSION");
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <param name="hero">Folder and file name under Art/Characters.</param>
        /// <param name="size">1 = as tall as the other heroes. Looks only: hitbox and ranges stay the same.</param>
        private static CharacterBuild BuildBlenderHero(Transform parent, string hero, float blenderWalkSpeed, string[] slotClips, float size = 1f)
        {
            string dir = HeroArtDir + hero + "/", fbx = dir + hero + ".fbx";
            if (ImportModel(fbx, true) == null) return null;
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
            var clips = new Dictionary<string, AnimationClip>();
            foreach (Object o in AssetDatabase.LoadAllAssetsAtPath(fbx))
                if (o is AnimationClip c && !c.name.StartsWith("__preview__")) clips[c.name] = c;
            List<AnimationClip> moves = MoveClips(dir, hero);
            foreach (AnimationClip c in moves) clips[c.name] = c;
            if (asset == null || !clips.ContainsKey("Idle") || !clips.ContainsKey("Walk") || !clips.ContainsKey("Attack"))
            {
                Debug.LogWarning($"[MOBA Trainer] {fbx} has no Idle/Walk/Attack clips: using the simple model.");
                return null;
            }

            var model = new GameObject(hero + "Model").transform;
            model.SetParent(parent, false);
            var inst = (GameObject)Object.Instantiate(asset);
            inst.name = hero;
            inst.transform.SetParent(model, false);
            float scale = HeroHeight / BlenderHeroHeight * size;
            inst.transform.localScale *= scale;
            // Face +Z: in the attack clip the right hand points forward.
            clips["Attack"].SampleAnimation(inst, 0.2f);
            Transform hips = FindDeep(inst.transform, "Hips"), hand = FindDeep(inst.transform, "Hand.R");
            if (hips != null && hand != null && model.InverseTransformPoint(hand.position).z < model.InverseTransformPoint(hips.position).z)
                inst.transform.localRotation = Quaternion.Euler(0f, 180f, 0f) * inst.transform.localRotation;
            clips["Idle"].SampleAnimation(inst, 0f);

            Material mat = AtlasMaterial("Hero" + hero, dir, hero + "_BaseColor.png", hero, 1.8f);
            var renderers = inst.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            foreach (SkinnedMeshRenderer r in renderers)
            {
                r.sharedMaterial = mat;
                // Generous fixed bounds (staff, coat tails, falling over) instead of measuring the mesh every frame.
                r.updateWhenOffscreen = false;
                r.localBounds = new Bounds(r.localBounds.center, Vector3.one * (r.localBounds.size.magnitude * 1.3f));
                r.shadowCastingMode = ShadowCastingMode.On;
            }

            if (!inst.TryGetComponent(out Animator animator)) animator = inst.AddComponent<Animator>();
            animator.runtimeAnimatorController = HeroController(hero, inst, clips);
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            var driver = model.gameObject.AddComponent<HeroAnimator>();
            driver.animator = animator;
            driver.walkClipSpeed = blenderWalkSpeed * scale;
            driver.walkLength = clips["Walk"].length;
            driver.slotClips = slotClips;
            if (moves.Exists(c => c.name == "Swap")) { driver.swapHands = 10f / 30f; driver.swapLanded = 20f / 30f; }
            string[] stances = System.Array.ConvertAll(ArsenalData.Names, n => StancePrefix + n);
            if (System.Array.TrueForAll(stances, clips.ContainsKey)) driver.stances = stances;
            string[] walks = System.Array.ConvertAll(ArsenalData.Names, n => WalkPrefix + n);
            if (System.Array.TrueForAll(walks, clips.ContainsKey)) driver.walks = walks;
            var list = new List<HeroAnimator.Clip>();
            foreach (AnimationClip c in clips.Values)
                if (c.name != "Idle" && !c.name.StartsWith(WalkPrefix) && !c.name.StartsWith(StancePrefix))
                    list.Add(new HeroAnimator.Clip { name = c.name, length = c.length, hit = HitFrames.TryGetValue(c.name, out int f) ? f / 30f : 0f });
            driver.clips = list.ToArray();
            return new CharacterBuild { model = model, animator = null, flashRenderers = System.Array.ConvertAll(renderers, r => (Renderer)r) };
        }

        /// <summary>Layer 0 plays every clip on the whole body, layer 1 repeats the actions from the spine up.</summary>
        private static AnimatorController HeroController(string look, GameObject inst, Dictionary<string, AnimationClip> clips)
        {
            string path = GenDir + "/Hero" + look + ".controller", maskPath = GenDir + "/Hero" + look + "Upper.mask";
            var mask = AssetDatabase.LoadAssetAtPath<AvatarMask>(maskPath);
            if (mask == null) { mask = new AvatarMask(); AssetDatabase.CreateAsset(mask, maskPath); }
            Transform[] all = inst.GetComponentsInChildren<Transform>(true);
            mask.transformCount = all.Length;
            for (int i = 0; i < all.Length; i++)
            {
                string p = AnimationUtility.CalculateTransformPath(all[i], inst.transform);
                mask.SetTransformPath(i, p);
                mask.SetTransformActive(i, p.Contains("/Spine") || p.Contains("/Float"));
            }
            EditorUtility.SetDirty(mask);

            if (AssetDatabase.LoadAssetAtPath<Object>(path) != null) AssetDatabase.DeleteAsset(path);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(path);
            ctrl.AddParameter(new AnimatorControllerParameter { name = HeroAnimator.WalkSpeed, type = AnimatorControllerParameterType.Float, defaultFloat = 1f });
            ctrl.AddParameter(new AnimatorControllerParameter { name = HeroAnimator.ActionSpeed, type = AnimatorControllerParameterType.Float, defaultFloat = 1f });
            ctrl.AddLayer("Upper");
            AnimatorControllerLayer[] layers = ctrl.layers;
            layers[1].avatarMask = mask;
            layers[1].defaultWeight = 0f;
            ctrl.layers = layers;
            for (int layer = 0; layer < 2; layer++)
            {
                AnimatorStateMachine sm = ctrl.layers[layer].stateMachine;
                foreach (KeyValuePair<string, AnimationClip> c in clips)
                {
                    bool stance = c.Key.StartsWith(StancePrefix), walk = c.Key.StartsWith(WalkPrefix), action = c.Key != "Idle" && !walk && !stance;
                    bool toRun = c.Key.Contains("ToRun"), wait = action && c.Key.StartsWith("Idle");       // only over walking legs / only on the whole body
                    if (layer == 1 ? walk || stance || wait : toRun) continue;
                    AnimatorState s = sm.AddState(c.Key);
                    s.motion = c.Value;
                    if (action || walk)
                    {
                        s.speedParameterActive = true;
                        s.speedParameter = action && !toRun ? HeroAnimator.ActionSpeed : HeroAnimator.WalkSpeed;
                    }
                    if (c.Key == "Idle") sm.defaultState = s;
                }
            }
            EditorUtility.SetDirty(ctrl);
            return ctrl;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }
    }
}
