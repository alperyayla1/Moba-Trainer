using System.Collections.Generic;
using System.IO;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using MobaTrainer.UI;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.TextCore.LowLevel;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// One-click project setup: import settings, generated textures, materials, theme, ability data,
    /// prefabs and the Main scene. Safe to re-run (it rebuilds generated assets and the scene).
    /// Menu: Tools ▸ MOBA Trainer ▸ Build Main Scene
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        public const string Root = "Assets/_Project";
        public const string ArtDir = Root + "/Art";
        public const string GenDir = Root + "/Generated";
        public const string DataDir = Root + "/Data";
        public const string AbilityDir = DataDir + "/Abilities";
        public const string MatDir = Root + "/Materials";
        public const string PrefabDir = Root + "/Prefabs";
        public const string SceneDir = Root + "/Scenes";
        public const string ScenePath = SceneDir + "/Main.unity";

        public const float ArenaRadius = 20f; // ~4000 game units across

        internal class Materials
        {
            public Material floor, playerBody, playerAccent, dummyBody, transparent, healthBar, telegraph, projectile, particle, spell;
        }

        internal class Abilities
        {
            public AbilityDefinition q, w, e, blink;
            public AbilityDefinition mageQ, mageW, mageE;   // Arcanist kit
            public AbilityDefinition[] weapons;                // Armorer: one Q per weapon (ArsenalWeapon order)
            public AbilityDefinition swap;
        }

        internal class Prefabs
        {
            public GroundMarker marker;
            public Transform projectile;
            public TargetDummy dummy, dummyBlue, dummyMelee, dummyFire, dummySwarm, dummyCards;
        }

        /// <summary>Bump whenever the builder output changes; the editor rebuilds the scene automatically.</summary>
        public const int SceneVersion = 61;

        /// <summary>
        /// Starfall Circuit (experimental roguelike mode, Scripts/RiftSurvivor) is switched off for now:
        /// no drill, no map and no menu banner are built. Set true (and bump SceneVersion) to bring it back.
        /// </summary>
        public const bool EnableStarfallCircuit = false;
        public const string SceneVersionKey = "MobaTrainer.SceneVersion";

        [MenuItem("Tools/MOBA Trainer/Build Main Scene", priority = 0)]
        public static void BuildAll()
        {
            if (!CheckTextMeshPro()) return;
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

            try
            {
                // Open the fresh scene FIRST: NewScene unloads unused assets, which would invalidate
                // any material/prefab references created before it.
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Folders & import settings", 0.1f);
                EnsureFolders();
                ConfigureImports();

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Theme & font", 0.25f);
                UITheme theme = BuildTheme();

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Materials", 0.4f);
                Materials mats = BuildMaterials();

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Ability data", 0.5f);
                Abilities abilities = BuildAbilities();

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Prefabs", 0.6f);
                Prefabs prefabs = BuildPrefabs(mats);

                EditorUtility.DisplayProgressBar("MOBA Trainer", "Scene", 0.8f);
                BuildScene(theme, mats, abilities, prefabs);

                ConfigureProject();
                AssetDatabase.SaveAssets();
                EditorPrefs.SetInt(SceneVersionKey, SceneVersion);
                Debug.Log("[MOBA Trainer] Main scene built (v" + SceneVersion + "): " + ScenePath);
            }
            finally
            {
                EditorUtility.ClearProgressBar();
            }
        }

        // ------------------------------------------------------------------ checks & folders

        private static bool CheckTextMeshPro()
        {
            bool hasSettings = Resources.Load<TMP_Settings>("TMP Settings") != null;
            bool hasShader = Shader.Find("TextMeshPro/Distance Field") != null;
            if (hasSettings && hasShader) return true;
            EditorUtility.DisplayDialog("MOBA Trainer",
                "TextMeshPro essentials are missing.\n\nRun Window > TextMeshPro > Import TMP Essential Resources, then run Tools > MOBA Trainer > Build Main Scene again.",
                "OK");
            return false;
        }

        private static void EnsureFolders()
        {
            foreach (string dir in new[] { GenDir, DataDir, AbilityDir, MatDir, PrefabDir, SceneDir })
            {
                if (!AssetDatabase.IsValidFolder(dir))
                {
                    string parent = Path.GetDirectoryName(dir).Replace('\\', '/');
                    AssetDatabase.CreateFolder(parent, Path.GetFileName(dir));
                }
            }
        }

        // ------------------------------------------------------------------ import settings

        private static void ConfigureImports()
        {
            string gauntlet = ArtDir + "/Cursors/Gauntlet.png";
            ConfigureCursorTexture(gauntlet);

            if (AssetDatabase.IsValidFolder(Root + "/Sound/Music"))
            {
                foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { Root + "/Sound/Music" }))
                    ConfigureAudio(AssetDatabase.GUIDToAssetPath(guid), AudioClipLoadType.Streaming);
            }
            ConfigureAudioLatency();
            if (AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Sound/UIClick.wav") != null)
                ConfigureAudio(Root + "/Sound/UIClick.wav", AudioClipLoadType.DecompressOnLoad);
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { Root + "/Audio/Music" }))
            {
                ConfigureAudio(AssetDatabase.GUIDToAssetPath(guid), AudioClipLoadType.Streaming);
            }
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { Root + "/Audio/SFX" }))
            {
                ConfigureAudio(AssetDatabase.GUIDToAssetPath(guid), AudioClipLoadType.DecompressOnLoad);
            }

            // Line icons + decorative rings (pre-rendered PNGs, downscaled at runtime -> mipmaps on).
            foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[] { ArtDir + "/UI/Icons" }))
            {
                ConfigureSprite(AssetDatabase.GUIDToAssetPath(guid), Vector4.zero, true);
            }

            GenerateTexture(GenDir + "/White.png", 8, 8, (x, y) => Color.white, true, Vector4.zero);
            GenerateTexture(GenDir + "/Rounded.png", 64, 64, RoundedPixel, true, new Vector4(20, 20, 20, 20));
            GenerateTexture(GenDir + "/RoundedOutline.png", 64, 64, RoundedOutlinePixel, true, new Vector4(20, 20, 20, 20));
            GenerateTexture(GenDir + "/Circle.png", 64, 64, CirclePixel, true, Vector4.zero);
            GenerateTexture(GenDir + "/Glow.png", 256, 256, GlowPixel, true, Vector4.zero);
            GenerateTexture(GenDir + "/GradientLeft.png", 256, 4, (x, y) =>
            {
                float t = Mathf.Clamp01(1f - x / 255f);
                return new Color(0f, 0f, 0f, t * t * (3f - 2f * t));
            }, true, Vector4.zero);
            GenerateTexture(GenDir + "/ArrowCursor.png", 64, 64, ArrowPixel, false, Vector4.zero);
        }

        private static void ConfigureSprite(string path, Vector4 border = default, bool mipmaps = false)
        {
            if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) return;
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Single;
            ti.spriteBorder = border;
            ti.spritePixelsPerUnit = 100f;
            ti.mipmapEnabled = mipmaps;
            ti.alphaIsTransparency = true;
            ti.filterMode = FilterMode.Bilinear;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.SaveAndReimport();
        }

        private static void ConfigureCursorTexture(string path)
        {
            if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) return;
            ti.textureType = TextureImporterType.Default;
            ti.mipmapEnabled = true;
            ti.alphaIsTransparency = true;
            ti.filterMode = FilterMode.Trilinear;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.SaveAndReimport();
        }

        /// <summary>Smallest audio buffer ("Best latency"): UI clicks play right away.</summary>
        private static void ConfigureAudioLatency()
        {
            Object[] objs = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/AudioManager.asset");
            if (objs == null || objs.Length == 0) return;
            var so = new SerializedObject(objs[0]);
            SerializedProperty dsp = so.FindProperty("m_DSPBufferSize");
            if (dsp != null && dsp.intValue != 256)
            {
                dsp.intValue = 256;
                so.ApplyModifiedPropertiesWithoutUndo();
            }
        }

        private static void ConfigureAudio(string path, AudioClipLoadType loadType)
        {
            if (!(AssetImporter.GetAtPath(path) is AudioImporter ai)) return;
            AudioImporterSampleSettings s = ai.defaultSampleSettings;
            s.loadType = loadType;
            if (loadType == AudioClipLoadType.DecompressOnLoad)
            {
                // Short UI/SFX: uncompressed PCM + preloaded so the first play has no decode / load delay.
                s.compressionFormat = AudioCompressionFormat.PCM;
                s.preloadAudioData = true;
            }
            ai.defaultSampleSettings = s;
            ai.loadInBackground = loadType == AudioClipLoadType.Streaming;
            ai.SaveAndReimport();
        }

        private static void GenerateTexture(string path, int w, int h, System.Func<int, int, Color> pixel, bool sprite, Vector4 border)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            var px = new Color[w * h];
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
                px[y * w + x] = pixel(x, y);
            tex.SetPixels(px);
            tex.Apply();
            File.WriteAllBytes(path, tex.EncodeToPNG());
            Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);

            if (sprite) ConfigureSprite(path, border);
            else ConfigureCursorTexture(path);
        }

        // Signed distance to a 64x64 rounded rect with 16 px corners (negative inside).
        private static float RoundedSdf(float x, float y)
        {
            const float half = 32f, r = 16f;
            float qx = Mathf.Abs(x - half) - (half - r);
            float qy = Mathf.Abs(y - half) - (half - r);
            float outside = new Vector2(Mathf.Max(qx, 0f), Mathf.Max(qy, 0f)).magnitude;
            return outside + Mathf.Min(Mathf.Max(qx, qy), 0f) - r;
        }

        private static Color RoundedPixel(int x, int y)
        {
            float d = RoundedSdf(x + 0.5f, y + 0.5f);
            return new Color(1f, 1f, 1f, Mathf.Clamp01(0.5f - d));
        }

        private static Color RoundedOutlinePixel(int x, int y)
        {
            float d = RoundedSdf(x + 0.5f, y + 0.5f);
            const float width = 1.5f;
            float a = Mathf.Clamp01(0.5f - d) * Mathf.Clamp01(d + width + 0.5f);
            return new Color(1f, 1f, 1f, a);
        }

        private static Color CirclePixel(int x, int y)
        {
            float d = new Vector2(x + 0.5f - 32f, y + 0.5f - 32f).magnitude - 31f;
            return new Color(1f, 1f, 1f, Mathf.Clamp01(0.5f - d));
        }

        private static Color GlowPixel(int x, int y)
        {
            float r = new Vector2(x + 0.5f - 128f, y + 0.5f - 128f).magnitude / 128f;
            float a = Mathf.Clamp01(1f - r);
            a = a * a * (3f - 2f * a);
            return new Color(1f, 1f, 1f, a * a);
        }

        // Modern pointer, 64 px space, origin top-left, tip at (4,3).
        private static readonly Vector2[] ArrowPoly =
        {
            new Vector2(4, 3), new Vector2(4, 44), new Vector2(14.5f, 34.5f), new Vector2(21.5f, 51f),
            new Vector2(28.5f, 48f), new Vector2(21.5f, 31.5f), new Vector2(35f, 31.5f),
        };

        private static Color ArrowPixel(int x, int y)
        {
            // 4x4 supersampling; texture rows go bottom-up, polygon is top-down.
            float fill = 0f, outline = 0f, shadow = 0f;
            for (int sy = 0; sy < 4; sy++)
            for (int sx = 0; sx < 4; sx++)
            {
                var p = new Vector2(x + (sx + 0.5f) / 4f, 64f - (y + (sy + 0.5f) / 4f));
                bool inside = PointInPoly(p, ArrowPoly);
                float d = DistanceToPoly(p, ArrowPoly);
                if (inside && d > 1.6f) fill += 1f / 16f;
                else if (inside || d <= 0.6f) outline += 1f / 16f;
                else
                {
                    Vector2 sp = p - new Vector2(1.5f, 2.5f);
                    bool sIn = PointInPoly(sp, ArrowPoly);
                    float sd = DistanceToPoly(sp, ArrowPoly);
                    shadow += (sIn ? 1f : Mathf.Clamp01(1f - sd / 3f)) / 16f;
                }
            }
            Color white = Palette.Hex(0xF7F7FA);
            Color dark = Palette.Bg;
            float a = Mathf.Clamp01(fill + outline);
            if (a <= 0f) return new Color(0f, 0f, 0f, shadow * 0.35f);
            Color c = Color.Lerp(dark, white, fill / a);
            c.a = Mathf.Clamp01(a + shadow * 0.35f * (1f - a));
            return c;
        }

        private static bool PointInPoly(Vector2 p, Vector2[] poly)
        {
            bool inside = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            {
                if ((poly[i].y > p.y) != (poly[j].y > p.y) &&
                    p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)
                    inside = !inside;
            }
            return inside;
        }

        private static float DistanceToPoly(Vector2 p, Vector2[] poly)
        {
            float best = float.MaxValue;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            {
                Vector2 a = poly[j], b = poly[i], ab = b - a;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
                best = Mathf.Min(best, Vector2.Distance(p, a + ab * t));
            }
            return best;
        }

        // ------------------------------------------------------------------ theme & font

        private static UITheme BuildTheme()
        {
            string path = DataDir + "/UITheme.asset";
            var theme = AssetDatabase.LoadAssetAtPath<UITheme>(path);
            if (theme == null)
            {
                theme = ScriptableObject.CreateInstance<UITheme>();
                AssetDatabase.CreateAsset(theme, path);
            }

            theme.white = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/White.png");
            theme.rounded = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/Rounded.png");
            theme.roundedOutline = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/RoundedOutline.png");
            theme.circle = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/Circle.png");
            theme.glow = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/Glow.png");
            theme.ringThin = AssetDatabase.LoadAssetAtPath<Sprite>(ArtDir + "/UI/Icons/RingThin.png");
            theme.ringDashed = AssetDatabase.LoadAssetAtPath<Sprite>(ArtDir + "/UI/Icons/RingDashed.png");
            string[] iconNames = System.Enum.GetNames(typeof(UIIcon));
            theme.icons = new Sprite[iconNames.Length];
            for (int i = 0; i < iconNames.Length; i++)
            {
                theme.icons[i] = AssetDatabase.LoadAssetAtPath<Sprite>(ArtDir + "/UI/Icons/" + iconNames[i] + ".png");
                if (theme.icons[i] == null) Debug.LogWarning("[MOBA Trainer] Missing icon: " + iconNames[i]);
            }
            // One typeface everywhere. It is an old, fine and small-looking face, so body text is set a little larger
            // and its strokes a little heavier; otherwise 13-17 pt text would break up on a 1080p screen.
            theme.fontRegular = theme.fontMedium = BuildFont("IMFellEnglishSC-Regular", "IMFellEnglishSC Text", 1.18f, 0.12f);
            theme.fontSemibold = BuildFont("IMFellEnglishSC-Regular", "IMFellEnglishSC Strong", 1.18f, 0.22f);
            theme.fontHeading = theme.fontDisplay = BuildFont("IMFellEnglishSC-Regular", "IMFellEnglishSC Display", 1.08f, 0.06f);
            theme.fontTitle = BuildFont("PirataOne-Regular");
            theme.bannerFill = OrnateSprite("banner_fill", 0);
            theme.bannerTrim = OrnateSprite("banner_trim", 0);
            theme.bannerRod = OrnateSprite("banner_rod", 0);
            theme.medallionFill = OrnateSprite("medallion_fill", 0);
            theme.medallionRing = OrnateSprite("medallion_ring", 0);
            theme.diamond = OrnateSprite("diamond", 0);
            theme.diamondRing = OrnateSprite("diamond_ring", 0);
            theme.plaqueFill = OrnateSprite("plaque_fill", 22);
            theme.plaqueTrim = OrnateSprite("plaque_trim", 22);
            theme.tornStrip = OrnateSprite("torn_strip", 0);
            theme.tornPanel = OrnateSprite("torn_panel", 40);
            theme.dotOn = OrnateSprite("dot_on", 0);
            theme.dotOff = OrnateSprite("dot_off", 0);
            theme.knobOff = OrnateSprite("knob_off", 0);
            theme.knobRing = OrnateSprite("knob_ring", 0);
            theme.lens = OrnateSprite("lens", 0);
            AddKoreanFallback(theme);
            theme.gradientLeft = AssetDatabase.LoadAssetAtPath<Sprite>(GenDir + "/GradientLeft.png");
            EditorUtility.SetDirty(theme);
            return theme;
        }

        /// <summary>
        /// Korean (Hangul) glyphs come from Noto Sans KR (SIL Open Font License, see Art/Fonts/OFL-NotoSansKR.txt):
        /// added as a dynamic fallback to every theme font and to TMP's global fallback list.
        /// </summary>
        private static void AddKoreanFallback(UITheme theme)
        {
            if (AssetDatabase.LoadAssetAtPath<Font>(ArtDir + "/Fonts/NotoSansKR-Medium.ttf") == null)
            {
                Debug.LogWarning("[MOBA Trainer] Art/Fonts/NotoSansKR-Medium.ttf missing: Korean text will show as boxes.");
                return;
            }
            TMP_FontAsset kr = BuildFont("NotoSansKR-Medium");
            if (kr == null || kr == TMP_Settings.defaultFontAsset) return;
            foreach (TMP_FontAsset f in new[] { theme.fontRegular, theme.fontMedium, theme.fontSemibold, theme.fontHeading, theme.fontDisplay })
            {
                if (f == null || f == kr) continue;
                if (f.fallbackFontAssetTable == null) f.fallbackFontAssetTable = new List<TMP_FontAsset>();
                if (!f.fallbackFontAssetTable.Contains(kr)) f.fallbackFontAssetTable.Add(kr);
                EditorUtility.SetDirty(f);
            }
            TMP_Settings settings = TMP_Settings.instance;
            if (settings != null)
            {
                var global = TMP_Settings.fallbackFontAssets;
                if (global != null && !global.Contains(kr))
                {
                    global.Add(kr);
                    EditorUtility.SetDirty(settings);
                }
            }
        }

        /// <summary>Loads Art/UI/Ornate/&lt;file&gt;.png as a UI sprite (border &gt; 0 = 9-sliced).</summary>
        private static Sprite OrnateSprite(string file, int border)
        {
            string path = ArtDir + "/UI/Ornate/" + file + ".png";
            if (AssetImporter.GetAtPath(path) is TextureImporter ti)
            {
                var b = new Vector4(border, border, border, border);
                if (ti.textureType != TextureImporterType.Sprite || ti.spriteBorder != b || ti.mipmapEnabled || !ti.alphaIsTransparency)
                {
                    ti.textureType = TextureImporterType.Sprite;
                    ti.spriteImportMode = SpriteImportMode.Single;
                    ti.spriteBorder = b;
                    ti.mipmapEnabled = false;
                    ti.alphaIsTransparency = true;
                    ti.wrapMode = TextureWrapMode.Clamp;
                    ti.SaveAndReimport();
                }
            }
            var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (sprite == null) Debug.LogWarning("[MOBA Trainer] Missing ornate sprite: " + path);
            return sprite;
        }

        /// <summary>
        /// A font asset of its own (<paramref name="variant"/>) for one use of a typeface: size factor and stroke weight.
        /// It holds every Latin letter the game needs and is then frozen (static), because Unity empties dynamic font assets
        /// when it builds the player and the digit size below would be lost. The typeface only has old-style figures, which
        /// are as small as lower-case letters; charges, timers and key numbers need more than that.
        /// </summary>
        private static TMP_FontAsset BuildFont(string file, string variant, float scale, float weight)
        {
            TMP_FontAsset fa = BuildFont(file, variant);
            if (fa == null || fa == TMP_Settings.defaultFontAsset) return fa;
            UnityEngine.TextCore.FaceInfo face = fa.faceInfo;
            if (!Mathf.Approximately(face.scale, scale))
            {
                face.scale = scale;
                fa.faceInfo = face;
                EditorUtility.SetDirty(fa);
            }
            if (fa.atlasPopulationMode != AtlasPopulationMode.Static)
            {
                var letters = new System.Text.StringBuilder("ĞğİıŞşŒœ‘’“”•–—‹›…·×");
                for (char c = '\u00A1'; c <= '\u00FF'; c++) letters.Append(c);
                fa.TryAddCharacters(letters.ToString(), out _);
                foreach (TMP_Character c in fa.characterTable) if (c.unicode >= '0' && c.unicode <= '9') c.scale = 1.24f;
                fa.atlasPopulationMode = AtlasPopulationMode.Static;
                EditorUtility.SetDirty(fa);
            }
            if (fa.material != null && !Mathf.Approximately(fa.material.GetFloat(ShaderUtilities.ID_FaceDilate), weight))
            {
                fa.material.SetFloat(ShaderUtilities.ID_FaceDilate, weight);
                EditorUtility.SetDirty(fa.material);
            }
            return fa;
        }

        /// <summary>Creates (once) a dynamic SDF font asset from Art/Fonts/&lt;file&gt;.ttf.</summary>
        private static TMP_FontAsset BuildFont(string file, string variant = null)
        {
            if (variant == null) variant = file;
            int atlas = variant == file ? 1024 : 2048;   // a frozen asset keeps all its letters on one page
            string assetPath = ArtDir + "/Fonts/" + variant + " SDF.asset";
            var existing = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(assetPath);
            if (existing != null) return existing;

            var source = AssetDatabase.LoadAssetAtPath<Font>(ArtDir + "/Fonts/" + file + ".ttf");
            if (source == null)
            {
                Debug.LogError("[MOBA Trainer] Missing font file: " + file + ".ttf");
                return TMP_Settings.defaultFontAsset;
            }

            TMP_FontAsset fa = TMP_FontAsset.CreateFontAsset(source, 90, 9, GlyphRenderMode.SDFAA, atlas, atlas, AtlasPopulationMode.Dynamic, true);
            if (fa == null)
            {
                Debug.LogError("[MOBA Trainer] Could not create font asset for " + file);
                return TMP_Settings.defaultFontAsset;
            }

            fa.name = variant + " SDF";
            AssetDatabase.CreateAsset(fa, assetPath);
            fa.atlasTexture.name = variant + " Atlas";
            AssetDatabase.AddObjectToAsset(fa.atlasTexture, fa);
            fa.material.name = variant + " Material";
            AssetDatabase.AddObjectToAsset(fa.material, fa);
            fa.TryAddCharacters(" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~·×‹›–…", out _);
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssets();
            return fa;
        }

        // ------------------------------------------------------------------ materials

        private static Material MakeMaterial(string name, Shader shader)
        {
            string path = MatDir + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(m, path);
            }
            else if (m.shader != shader)
            {
                m.shader = shader;
            }
            return m;
        }

        private static Shader FindShader(string name)
        {
            Shader s = Shader.Find(name);
            if (s == null) Debug.LogError("[MOBA Trainer] Shader not found: " + name);
            return s;
        }

        private static Materials BuildMaterials()
        {
            Shader lit = FindShader("Universal Render Pipeline/Lit");
            Shader unlit = FindShader("Universal Render Pipeline/Unlit");
            Shader transparent = FindShader("MobaTrainer/UnlitTransparent");
            Shader telegraph = FindShader("MobaTrainer/Telegraph");
            Shader floor = FindShader("MobaTrainer/StylizedGround");

            var m = new Materials
            {
                floor = MakeMaterial("ArenaFloor", floor),
                playerBody = MakeMaterial("PlayerBody", lit),
                playerAccent = MakeMaterial("PlayerAccent", unlit),
                dummyBody = MakeMaterial("DummyBody", lit),
                transparent = MakeMaterial("GroundIndicator", transparent),
                healthBar = MakeMaterial("HealthBar", FindShader("MobaTrainer/HealthBar")),
                telegraph = MakeMaterial("Telegraph", telegraph),
                spell = MakeMaterial("SpellFx", FindShader("MobaTrainer/SpellFx")),
                projectile = MakeMaterial("PlayerProjectile", unlit),
                particle = MakeMaterial("ParticleGlow", FindShader("MobaTrainer/ParticleGlow")),
            };

            m.floor.SetFloat("_Radius", ArenaRadius);
            m.floor.SetFloat("_TileSize", 1.15f);
            m.floor.SetFloat("_MossAmount", 0.5f);
            m.floor.SetColor("_StoneA", new Color(0.60f, 0.63f, 0.62f, 1f));
            m.floor.SetColor("_StoneB", new Color(0.50f, 0.54f, 0.54f, 1f));
            m.floor.SetColor("_Grout", new Color(0.28f, 0.31f, 0.28f, 1f));
            m.floor.SetColor("_Moss", new Color(0.36f, 0.50f, 0.22f, 1f));
            m.floor.SetColor("_Dirt", new Color(0.38f, 0.33f, 0.24f, 1f));
            m.floor.SetColor("_Outer", Palette.Hex(0x121715));

            m.playerBody.SetColor("_BaseColor", Palette.Player);
            m.playerBody.SetFloat("_Smoothness", 0.45f);
            m.playerBody.EnableKeyword("_EMISSION");
            m.playerBody.SetColor("_EmissionColor", Palette.PlayerDark * 0.12f);
            m.playerBody.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;

            m.playerAccent.SetColor("_BaseColor", Palette.Text);

            m.dummyBody.SetColor("_BaseColor", Palette.Hex(0x9C5140)); // clay-red training dummies
            m.dummyBody.SetFloat("_Smoothness", 0.25f);

            m.transparent.SetColor("_Color", Color.white);
            m.healthBar.SetColor("_Color", Color.white);
            m.healthBar.SetFloat("_ZTest", (float)CompareFunction.Always);
            m.healthBar.renderQueue = 3100;

            m.telegraph.SetColor("_Color", Palette.Accent.WithAlpha(0.4f));

            m.projectile.SetColor("_BaseColor", new Color(2.2f, 2.0f, 1.4f)); // HDR white-gold, blooms

            m.spell.SetFloat("_Intensity", 1.6f);
            m.particle.SetColor("_Color", Color.white);
            m.particle.SetFloat("_Softness", 1.8f);

            foreach (Material mat in new[] { m.floor, m.playerBody, m.playerAccent, m.dummyBody, m.transparent, m.healthBar, m.telegraph, m.projectile, m.particle, m.spell })
            {
                EditorUtility.SetDirty(mat);
            }
            return m;
        }

        // ------------------------------------------------------------------ ability data

        /// <summary>Loads or creates the asset and (re)applies the kit numbers every build so the tuning stays canonical.</summary>
        private static AbilityDefinition Ability(string file, System.Action<AbilityDefinition> setup)
        {
            string path = AbilityDir + "/" + file + ".asset";
            var a = AssetDatabase.LoadAssetAtPath<AbilityDefinition>(path);
            if (a == null)
            {
                a = ScriptableObject.CreateInstance<AbilityDefinition>();
                setup(a);
                AssetDatabase.CreateAsset(a, path);
            }
            else
            {
                setup(a);
                EditorUtility.SetDirty(a);
            }
            return a;
        }

        // Scale: 1 Unity unit = 100 game units of a typical MOBA. Numbers follow a classic
        // ranged marksman kit: two quarter-second skillshots and a short blink that fires a homing bolt.
        private static Abilities BuildAbilities()
        {
            return new Abilities
            {
                q = Ability("Q_Bolt", a =>
                {
                    a.displayName = "Bolt"; a.glyph = ""; a.shape = AbilityShape.LinearSkillshot;
                    a.castTime = 0.25f; a.cooldown = 2.5f; a.range = 12f; a.size = 1.2f; a.speed = 20f; a.damage = 80f;
                    a.ignoresCastMode = false;
                    a.marksTarget = false; a.detonatesMark = true; a.cooldownRefundOnHit = 1.5f;
                }),
                w = Ability("W_Wave", a =>
                {
                    a.displayName = "Wave"; a.glyph = ""; a.shape = AbilityShape.LinearSkillshot;
                    a.castTime = 0.25f; a.cooldown = 3f; a.range = 12f; a.size = 1.6f; a.speed = 17f; a.damage = 80f; // damage = mark burst
                    a.ignoresCastMode = false;
                    a.marksTarget = true; a.markDuration = 4f; a.detonatesMark = false; a.cooldownRefundOnHit = 0f;
                }),
                e = Ability("E_Shift", a =>
                {
                    a.displayName = "Shift"; a.glyph = ""; a.shape = AbilityShape.ShiftBolt;
                    a.castTime = 0.25f; a.cooldown = 5f; a.range = 4.75f; a.boltRange = 7.5f; a.speed = 20f; a.damage = 80f;
                    a.ignoresCastMode = false;
                    a.marksTarget = false; a.detonatesMark = true; a.cooldownRefundOnHit = 0f;
                }),
                blink = Ability("D_Blink", a =>
                {
                    a.displayName = "Blink"; a.glyph = ""; a.shape = AbilityShape.Blink;
                    a.castTime = 0f; a.cooldown = 6f; a.range = 4f; a.damage = 0f;
                    a.ignoresCastMode = false;
                }),

                // ---- Arcanist: a classic artillery mage kit (same 1 unit = 100 game units scale; numbers from
                // the MOBA wiki reference, cooldowns shortened like the Wayfarer's for drills).
                // Q: hold to charge (7 -> 14.5 range over 1.5 s, slowed up to 40%, max 3 s), release = 0.528 s
                // lockout (no move / cast / Blink), the beam lands at its end.
                mageQ = Ability("M_Q_ArcBeam", a =>
                {
                    a.displayName = "Arc Beam"; a.glyph = ""; a.shape = AbilityShape.ChargedBeam;
                    a.castTime = 0f; a.cooldown = 3f; a.range = 14.5f; a.size = 1.45f; a.delay = 0.528f; a.damage = 110f;
                    a.chargeMinRange = 7f; a.chargeTime = 1.5f; a.chargeMaxHold = 3f; a.chargeSelfSlow = 0.4f; a.releaseLock = 0.528f;
                    a.survivorADRatio = 0f; a.survivorAPRatio = 0.9f;
                    a.marksTarget = false; a.detonatesMark = false; a.cooldownRefundOnHit = 0f;
                    a.slowPct = 0f; a.stunMax = 0f; a.centerRadius = 0f;
                    a.castSound = "mage_q"; a.chargeSound = "mage_q_charge";
                }),
                // W: 0.25 s cast, lands 0.528 s after the press; radius 2.75, bullseye 1.25: +66.7% damage and a
                // 60% slow decaying to 25% (outer: 25%) over 2.5 s.
                mageW = Ability("M_W_RuneBlast", a =>
                {
                    a.displayName = "Rune Blast"; a.glyph = ""; a.shape = AbilityShape.CircleSkillshot;
                    a.castTime = 0.25f; a.cooldown = 5.5f; a.range = 10f; a.size = 2.75f; a.delay = 0.278f; a.damage = 90f;
                    a.centerRadius = 1.25f; a.centerDamageMult = 1.667f; a.slowPct = 0.25f; a.centerSlowPct = 0.6f; a.centerSlowDecayTo = 0.25f; a.slowDuration = 2.5f;
                    a.survivorADRatio = 0f; a.survivorAPRatio = 0.65f;
                    a.marksTarget = false; a.detonatesMark = false; a.cooldownRefundOnHit = 0f; a.stunMax = 0f;
                    a.castSound = "mage_w";
                }),
                // E: 0.25 s cast, slow orb that stuns the first enemy hit (longer the further it flew).
                mageE = Ability("M_E_ShockOrb", a =>
                {
                    a.displayName = "Shock Orb"; a.glyph = ""; a.shape = AbilityShape.LinearSkillshot;
                    a.castTime = 0.25f; a.cooldown = 6f; a.range = 11.25f; a.size = 1.2f; a.speed = 14f; a.damage = 90f;
                    a.stunMin = 0.75f; a.stunMax = 2.25f; a.slowPct = 0f; a.centerRadius = 0f;
                    a.survivorADRatio = 0f; a.survivorAPRatio = 0.45f;
                    a.marksTarget = false; a.detonatesMark = false; a.cooldownRefundOnHit = 0f;
                    a.castSound = "mage_e";
                }),

                weapons = BuildArmorerSkills(),
                swap = ArmorerAbility("A_W_Swap", "Swap", AbilityShape.WeaponSwap, 0f, 0.8f, 0f, 0f, 0f, 0f, 0f, "arm_swap", true),
            };
        }

        // ------------------------------------------------------------------ project settings

        private static void ConfigureProject()
        {
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };

            PlayerSettings.companyName = "Marmotsoft";

            // Lowest audio latency ("Best latency" = 256-sample DSP buffer) so UI clicks feel instant.
            Object[] audioManager = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/AudioManager.asset");
            if (audioManager != null && audioManager.Length > 0)
            {
                var so = new SerializedObject(audioManager[0]);
                SerializedProperty dsp = so.FindProperty("m_DSPBufferSize");
                if (dsp != null) { dsp.intValue = 256; so.ApplyModifiedPropertiesWithoutUndo(); }
            }
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.runInBackground = true;
            PlayerSettings.resizableWindow = false;

            // Crisper edges on the placeholder geometry.
            var rp = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
            if (rp != null)
            {
                rp.msaaSampleCount = 4;
                rp.shadowDistance = 60f;
                EditorUtility.SetDirty(rp);
            }
            var qrp = QualitySettings.renderPipeline as UniversalRenderPipelineAsset;
            if (qrp != null && qrp != rp)
            {
                qrp.msaaSampleCount = 4;
                qrp.shadowDistance = 60f;
                EditorUtility.SetDirty(qrp);
            }
        }
    }
}
