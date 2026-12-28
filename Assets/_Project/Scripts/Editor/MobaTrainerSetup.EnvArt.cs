using System.Collections.Generic;
using System.IO;
using MobaTrainer.Core;
using UnityEditor;
using UnityEngine;

namespace MobaTrainer.EditorTools
{
    /// <summary>
    /// The map's art: generated prop meshes with painted vertex colours (chipped rocks, ruins, layered
    /// conifers, leafy trees, river brush) and the baked, painted ground. Rendered with MobaTrainer/StylizedEnv
    /// and MobaTrainer/StylizedGround. Everything is seeded, so each rebuild gives the same map.
    /// </summary>
    public static partial class MobaTrainerSetup
    {
        private const float GroundExtent = 36f;
        private const int GroundTextureSize = 4096;

        // ------------------------------------------------------------------ ground

        /// <summary>Paints the arena floor for a set of blocking circles and points <paramref name="mat"/> at the result.</summary>
        private static void BakeGround(Material mat, string file, IList<Vector4> obstacles, bool ember)
        {
            Shader shader = FindShader("Hidden/MobaTrainer/GroundBake");
            var circles = new Vector4[128];
            int count = Mathf.Min(circles.Length, obstacles.Count);
            for (int i = 0; i < count; i++) circles[i] = new Vector4(obstacles[i].x, obstacles[i].z, obstacles[i].w, 0f);
            // One material per pass: importing an asset resets values the shader does not list as properties.
            foreach (bool isMask in new[] { false, true })
            {
                var bake = new Material(shader);
                bake.SetVectorArray("_Circles", circles);
                bake.SetInt("_CircleCount", count);
                bake.SetFloat("_Extent", GroundExtent);
                bake.SetFloat("_Ember", ember ? 1f : 0f);
                bake.SetFloat("_Mode", isMask ? 1f : 0f);
                if (isMask) BakeTexture(bake, GenDir + "/" + file + "_Mask.png", 1024, false);
                else BakeTexture(bake, GenDir + "/" + file + "_Color.jpg", GroundTextureSize, true);
                Object.DestroyImmediate(bake);
            }
            // Loaded only now: a later import can invalidate a texture reference taken before it.
            var colour = AssetDatabase.LoadAssetAtPath<Texture2D>(GenDir + "/" + file + "_Color.jpg");
            var mask = AssetDatabase.LoadAssetAtPath<Texture2D>(GenDir + "/" + file + "_Mask.png");
            if (colour == null || mask == null) throw new System.InvalidOperationException("Ground bake failed: " + file);

            mat.SetTexture("_BaseMap", colour);
            mat.SetTexture("_MaskMap", mask);
            mat.SetFloat("_Extent", GroundExtent);
            mat.SetFloat("_Radius", ArenaRadius);
            mat.SetFloat("_EdgeFade", 13f);
            mat.SetColor("_Outer", ember ? Palette.Hex(0x24110C) : Palette.Hex(0x0E1F22));
            mat.SetColor("_WaterDeep", Palette.Hex(0x174A55));
            mat.SetColor("_WaterShallow", Palette.Hex(0x3C8784));
            mat.SetColor("_Caustic", Palette.Hex(0x8FE6D8));
            mat.SetColor("_Lava", new Color(1.9f, 0.42f, 0.06f, 1f));
            EditorUtility.SetDirty(mat);
        }

        private static void BakeTexture(Material bake, string path, int size, bool colour)
        {
            // Rendered 2x and averaged down: clean edges on the painted stones.
            var big = RenderTexture.GetTemporary(size * 2, size * 2, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            var rt = RenderTexture.GetTemporary(size, size, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            big.filterMode = FilterMode.Bilinear;
            Graphics.Blit(Texture2D.whiteTexture, big, bake, 0);
            Graphics.Blit(big, rt);
            RenderTexture previous = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(size, size, TextureFormat.RGB24, false, true);
            tex.ReadPixels(new Rect(0, 0, size, size), 0, 0);
            tex.Apply();
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(rt);
            RenderTexture.ReleaseTemporary(big);
            File.WriteAllBytes(path, colour ? tex.EncodeToJPG(90) : tex.EncodeToPNG());
            Object.DestroyImmediate(tex);

            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.textureType = TextureImporterType.Default;
            ti.sRGBTexture = colour;
            ti.mipmapEnabled = true;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.filterMode = FilterMode.Trilinear;
            ti.anisoLevel = colour ? 8 : 1;
            ti.maxTextureSize = size;
            ti.alphaSource = TextureImporterAlphaSource.None;
            ti.textureCompression = colour ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Uncompressed;
            ti.SaveAndReimport();
        }

        // ------------------------------------------------------------------ materials

        private static Material EnvMat(string name, int hex, float moss = 0f, float wind = 0f, float noise = 0.35f, float foot = 0.45f, float footHeight = 1.2f,
            float wrap = 0.35f, float rim = 0.15f, bool twoSided = false, int mossHex = 0x5E7A3A)
        {
            Material m = MakeMaterial(name, FindShader("MobaTrainer/StylizedEnv"));
            m.SetColor("_BaseColor", Palette.Hex(hex));
            m.SetColor("_TopColor", new Color(1.10f, 1.06f, 0.94f, 1f));
            m.SetColor("_ShadowColor", new Color(0.30f, 0.44f, 0.56f, 1f));
            m.SetColor("_MossColor", Palette.Hex(mossHex));
            m.SetFloat("_MossAmount", moss);
            m.SetFloat("_Wind", wind);
            m.SetFloat("_NoiseScale", 1.6f);
            m.SetFloat("_NoiseStrength", noise);
            m.SetFloat("_FootStrength", foot);
            m.SetFloat("_FootFade", footHeight);
            m.SetFloat("_Wrap", wrap);
            m.SetFloat("_Rim", rim);
            m.SetColor("_Emission", Color.black);
            m.SetFloat("_Cull", twoSided ? 0f : 2f);
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        // ------------------------------------------------------------------ mesh building

        /// <summary>Vertices with a painted colour (rgb) and a wind weight (a).</summary>
        private class PaintBuilder
        {
            public readonly List<Vector3> v = new List<Vector3>();
            public readonly List<Vector3> n = new List<Vector3>();
            public readonly List<Color> c = new List<Color>();
            public readonly List<int> t = new List<int>();

            public int Add(Vector3 p, Vector3 normal, Color col) { v.Add(p); n.Add(normal); c.Add(col); return v.Count - 1; }

            public void Flat(Vector3 a, Vector3 b, Vector3 d, Color ca, Color cb, Color cd)
            {
                Vector3 nrm = Vector3.Cross(b - a, d - a);
                if (nrm.sqrMagnitude < 1e-12f) return;
                nrm.Normalize();
                int i = Add(a, nrm, ca); Add(b, nrm, cb); Add(d, nrm, cd);
                t.Add(i); t.Add(i + 1); t.Add(i + 2);
            }

            /// <summary>Flat triangle turned to face <paramref name="facing"/>.</summary>
            public void FlatFacing(Vector3 a, Vector3 b, Vector3 d, Color ca, Color cb, Color cd, Vector3 facing)
            {
                if (Vector3.Dot(Vector3.Cross(b - a, d - a), facing) < 0f) Flat(a, d, b, ca, cd, cb);
                else Flat(a, b, d, ca, cb, cd);
            }

            public void Tri(int a, int b, int d) { t.Add(a); t.Add(b); t.Add(d); }

            public Mesh ToMesh()
            {
                var m = new Mesh { indexFormat = v.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
                m.SetVertices(v); m.SetNormals(n); m.SetColors(c); m.SetTriangles(t, 0);
                return m;
            }
        }

        private static Color Shade(Color c, float k, float wind = 0f) => new Color(c.r * k, c.g * k, c.b * k, wind);

        private static void Ico(int subdivisions, out List<Vector3> v, out List<int> t)
        {
            float g = (1f + Mathf.Sqrt(5f)) / 2f;
            v = new List<Vector3>
            {
                new Vector3(-1, g, 0), new Vector3(1, g, 0), new Vector3(-1, -g, 0), new Vector3(1, -g, 0), new Vector3(0, -1, g), new Vector3(0, 1, g),
                new Vector3(0, -1, -g), new Vector3(0, 1, -g), new Vector3(g, 0, -1), new Vector3(g, 0, 1), new Vector3(-g, 0, -1), new Vector3(-g, 0, 1),
            };
            for (int i = 0; i < v.Count; i++) v[i] = v[i].normalized;
            t = new List<int> { 0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1 };
            for (int s = 0; s < subdivisions; s++)
            {
                var mid = new Dictionary<long, int>();
                var next = new List<int>(t.Count * 4);
                List<Vector3> verts = v;
                int Mid(int a, int b)
                {
                    long key = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                    if (mid.TryGetValue(key, out int i)) return i;
                    verts.Add(((verts[a] + verts[b]) * 0.5f).normalized);
                    return mid[key] = verts.Count - 1;
                }
                for (int i = 0; i < t.Count; i += 3)
                {
                    int a = t[i], b = t[i + 1], c = t[i + 2], ab = Mid(a, b), bc = Mid(b, c), ca = Mid(c, a);
                    next.AddRange(new[] { a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca });
                }
                t = next;
            }
        }

        private static Vector3 OnSphere(System.Random rng)
        {
            float z = Rand(rng, -1f, 1f), a = Rand(rng, 0f, Mathf.PI * 2f), r = Mathf.Sqrt(1f - z * z);
            return new Vector3(r * Mathf.Cos(a), z, r * Mathf.Sin(a));
        }

        /// <summary>
        /// Sculpted rock: a ball cut by random planes, flat shaded, with light brushed on the edges where cuts
        /// meet. Base at y = 0, about 1 unit across. <paramref name="block"/> cuts a hewn stone block instead.
        /// </summary>
        private static Mesh ChippedRock(System.Random rng, int subdivisions, int cuts, bool block = false)
        {
            Ico(subdivisions, out List<Vector3> v, out List<int> t);
            var planes = new List<Vector4>();
            if (block)
            {
                foreach (Vector3 a in new[] { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back })
                {
                    Vector3 d = (a + OnSphere(rng) * 0.05f).normalized;
                    planes.Add(new Vector4(d.x, d.y, d.z, 0.60f + Rand(rng, -0.02f, 0.02f)));
                }
            }
            for (int i = 0; i < cuts; i++)
            {
                Vector3 d = OnSphere(rng);
                planes.Add(new Vector4(d.x, d.y, d.z, block ? Rand(rng, 0.80f, 0.93f) : Rand(rng, 0.55f, 0.86f)));
            }
            var edge = new float[v.Count];
            for (int i = 0; i < v.Count; i++)
            {
                Vector3 p = v[i];
                for (int pass = 0; pass < 3; pass++)
                    foreach (Vector4 pl in planes)
                    {
                        float d = pl.x * p.x + pl.y * p.y + pl.z * p.z - pl.w;
                        if (d > 0f) p -= new Vector3(pl.x, pl.y, pl.z) * d;
                    }
                int touching = 0;
                foreach (Vector4 pl in planes) if (pl.x * p.x + pl.y * p.y + pl.z * p.z - pl.w > -0.05f) touching++;
                edge[i] = touching >= 2 ? 1f : 0f;
                v[i] = p;
            }
            float bottom = block ? -0.58f : -0.42f;
            var b = new PaintBuilder();
            for (int i = 0; i < t.Count; i += 3)
            {
                int a = t[i], bb = t[i + 1], c = t[i + 2];
                float tone = Rand(rng, 0.93f, 1.06f);
                Vector3 P(int k) => new Vector3(v[k].x * 0.62f, (Mathf.Max(v[k].y, bottom) - bottom) * 0.72f, v[k].z * 0.62f);
                Color C(int k)
                {
                    float h = Mathf.InverseLerp(bottom, 0.9f, v[k].y);
                    float s = tone * Mathf.Lerp(0.78f, 1.08f, h) * (1f + 0.30f * edge[k]);
                    return new Color(s, s, s * Mathf.Lerp(1.05f, 0.98f, h), 0f);
                }
                b.Flat(P(a), P(bb), P(c), C(a), C(bb), C(c));
            }
            return b.ToMesh();
        }

        /// <summary>Turned stone: rings of (radius, height, tone), flat faces.</summary>
        private static Mesh Lathe(int sides, System.Random rng, float jitter, Color tint, params Vector3[] rings)
        {
            var b = new PaintBuilder();
            var p = new Vector3[rings.Length, sides];
            for (int r = 0; r < rings.Length; r++)
                for (int i = 0; i < sides; i++)
                {
                    float a = (i + 0.5f) / sides * Mathf.PI * 2f, rad = rings[r].x * (1f + Rand(rng, -jitter, jitter));
                    p[r, i] = new Vector3(Mathf.Cos(a) * rad, rings[r].y + Rand(rng, -jitter, jitter) * 0.3f, Mathf.Sin(a) * rad);
                }
            for (int r = 0; r < rings.Length - 1; r++)
                for (int i = 0; i < sides; i++)
                {
                    int j = (i + 1) % sides;
                    Vector3 mid = (p[r, i] + p[r + 1, j]) * 0.5f;
                    var facing = new Vector3(mid.x, 0f, mid.z);
                    if (Mathf.Abs(rings[r + 1].y - rings[r].y) < 0.02f) facing = rings[r + 1].x < rings[r].x ? Vector3.up : Vector3.down;
                    float k = Rand(rng, 0.94f, 1.05f);
                    Color c0 = Shade(tint, rings[r].z * k), c1 = Shade(tint, rings[r + 1].z * k);
                    b.FlatFacing(p[r, i], p[r + 1, i], p[r + 1, j], c0, c1, c1, facing);
                    b.FlatFacing(p[r, i], p[r + 1, j], p[r, j], c0, c1, c0, facing);
                }
            int last = rings.Length - 1;
            var top = new Vector3(0f, rings[last].y, 0f);
            for (int i = 0; i < sides; i++)
                b.FlatFacing(top, p[last, i], p[last, (i + 1) % sides], Shade(tint, rings[last].z), Shade(tint, rings[last].z), Shade(tint, rings[last].z), Vector3.up);
            return b.ToMesh();
        }

        private static void AddTrunk(PaintBuilder b, System.Random rng, float height, float r0, float r1, Color bark)
        {
            const int sides = 7;
            int start = b.v.Count;
            for (int k = 0; k < 3; k++)
            {
                float t = k / 2f, rad = Mathf.Lerp(r0, r1, Mathf.Sqrt(t));
                for (int i = 0; i <= sides; i++)
                {
                    float a = i / (float)sides * Mathf.PI * 2f;
                    var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                    float flare = k == 0 ? 1f + 0.35f * Mathf.Abs(Mathf.Sin(a * 2.5f)) : 1f;
                    b.Add(d * rad * flare + Vector3.up * (height * t), d, Shade(bark, Mathf.Lerp(0.65f, 1f, t) * (i % 2 == 0 ? 1.08f : 0.9f)));
                }
            }
            for (int k = 0; k < 2; k++)
                for (int i = 0; i < sides; i++)
                {
                    int a = start + k * (sides + 1) + i, c = a + sides + 1;
                    b.Tri(a, c, a + 1); b.Tri(a + 1, c, c + 1);
                }
        }

        /// <summary>Conifer with drooping, star-shaped tiers: dark near the trunk, sunlit needle tips.</summary>
        private static Mesh ConiferMesh(System.Random rng, Color dark, Color light)
        {
            var b = new PaintBuilder();
            AddTrunk(b, rng, 1.1f, 0.26f, 0.16f, new Color(0.36f, 0.27f, 0.20f).linear);
            const int tiers = 7, points = 11;
            for (int k = 0; k < tiers; k++)
            {
                float t = k / (float)(tiers - 1);
                float radius = Mathf.Lerp(1.45f, 0.34f, Mathf.Pow(t, 0.85f)), y = Mathf.Lerp(0.75f, 3.35f, t), h = Mathf.Lerp(1.0f, 0.72f, t);
                float twist = Rand(rng, 0f, 6f);
                Color cd = Shade(dark, 0.75f + 0.25f * t, 0.05f + 0.25f * t), cl = Shade(Color.Lerp(dark, light, 0.55f + 0.45f * t), 1f, 0.25f + 0.35f * t);
                int apex = b.Add(new Vector3(0f, y + h, 0f), Vector3.up, Shade(Color.Lerp(dark, light, 0.35f), 0.95f, 0.2f + 0.3f * t));
                int ring = b.v.Count;
                for (int i = 0; i <= points * 2; i++)
                {
                    float a = (i % (points * 2)) / (float)(points * 2) * Mathf.PI * 2f + twist;
                    bool tip = i % 2 == 0;
                    float wob = 1f + 0.13f * Mathf.Sin(a * 3f + twist * 2f);
                    float r = radius * wob * (tip ? 1f : 0.62f);
                    var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                    b.Add(d * r + Vector3.up * (y + (tip ? -0.10f : 0.16f)), (d + Vector3.up * 0.75f).normalized, tip ? cl : cd);
                }
                for (int i = 0; i < points * 2; i++) b.Tri(apex, ring + i + 1, ring + i);
            }
            return b.ToMesh();
        }

        /// <summary>Painted leaves scattered over a few overlapping balls of foliage.</summary>
        private static void AddCanopy(PaintBuilder b, System.Random rng, Vector4[] balls, int leaves, float leafSize, Color dark, Color light)
        {
            Vector3 centre = Vector3.zero; float top = -99f, low = 99f, total = 0f;
            foreach (Vector4 s in balls)
            {
                centre += new Vector3(s.x, s.y, s.z) / balls.Length; total += s.w * s.w;
                top = Mathf.Max(top, s.y + s.w); low = Mathf.Min(low, s.y - s.w);
            }
            Ico(1, out List<Vector3> iv, out List<int> it);
            foreach (Vector4 s in balls)
            {
                int start = b.v.Count;
                foreach (Vector3 p in iv)
                {
                    Vector3 w = new Vector3(s.x, s.y, s.z) + p * s.w * 0.9f;
                    b.Add(w, (p + Vector3.up * 0.3f).normalized, Shade(dark, Mathf.Lerp(0.55f, 0.95f, Mathf.InverseLerp(low, top, w.y)), 0.25f));
                }
                for (int i = 0; i < it.Count; i += 3) b.Tri(start + it[i], start + it[i + 1], start + it[i + 2]);
            }
            for (int i = 0; i < leaves; i++)
            {
                float pick = Rand(rng, 0f, total); Vector4 s = balls[0];
                foreach (Vector4 q in balls) { pick -= q.w * q.w; if (pick <= 0f) { s = q; break; } }
                Vector3 d = OnSphere(rng);
                if (d.y < -0.35f) d.y = -d.y;
                Vector3 p = new Vector3(s.x, s.y, s.z) + d * s.w * Rand(rng, 0.88f, 1.10f);
                Vector3 side = Vector3.Cross(d, OnSphere(rng)).normalized, along = (Vector3.Cross(side, d) + d * Rand(rng, -0.1f, 0.5f)).normalized;
                float size = leafSize * Rand(rng, 0.7f, 1.3f);
                float sun = Mathf.Clamp01(Mathf.InverseLerp(low, top, p.y) * 0.75f + d.y * 0.25f + Rand(rng, -0.22f, 0.22f));
                Color c = Shade(Color.Lerp(dark, light, sun), Rand(rng, 0.9f, 1.12f), 0.45f);
                Vector3 nrm = (d * 0.8f + (p - centre).normalized * 0.3f + Vector3.up * 0.45f).normalized;
                int a0 = b.Add(p - along * size, nrm, Shade(c, 0.78f, 0.35f)), a1 = b.Add(p + side * size * 0.52f, nrm, c), a2 = b.Add(p + along * size, nrm, Shade(c, 1.15f, 0.6f)), a3 = b.Add(p - side * size * 0.52f, nrm, c);
                b.Tri(a0, a1, a2); b.Tri(a0, a2, a3);
            }
        }

        private static Mesh LeafyTreeMesh(System.Random rng, Color dark, Color light)
        {
            var b = new PaintBuilder();
            AddTrunk(b, rng, 2.0f, 0.30f, 0.17f, new Color(0.38f, 0.30f, 0.23f).linear);
            var balls = new List<Vector4> { new Vector4(0f, 2.65f, 0f, 1.05f) };
            for (int i = 0; i < 5; i++)
            {
                float a = i / 5f * Mathf.PI * 2f + Rand(rng, -0.3f, 0.3f);
                balls.Add(new Vector4(Mathf.Cos(a) * 0.85f, Rand(rng, 1.95f, 2.55f), Mathf.Sin(a) * 0.85f, Rand(rng, 0.58f, 0.8f)));
            }
            AddCanopy(b, rng, balls.ToArray(), 850, 0.155f, dark, light);
            return b.ToMesh();
        }

        private static Mesh BushMesh(System.Random rng, Color dark, Color light)
        {
            var b = new PaintBuilder();
            AddCanopy(b, rng, new[]
            {
                new Vector4(0f, 0.28f, 0f, 0.48f), new Vector4(0.42f, 0.18f, 0.12f, 0.34f), new Vector4(-0.36f, 0.2f, 0.2f, 0.36f), new Vector4(0.02f, 0.18f, -0.4f, 0.32f),
            }, 260, 0.105f, dark, light);
            return b.ToMesh();
        }

        /// <summary>Clump of curved blades. Tall = river brush, short = lawn tufts.</summary>
        private static Mesh BladesMesh(System.Random rng, int blades, float spread, float minH, float maxH, float width, Color root, Color tip)
        {
            var b = new PaintBuilder();
            for (int i = 0; i < blades; i++)
            {
                float a = Rand(rng, 0f, Mathf.PI * 2f), r = Mathf.Sqrt(Rand(rng, 0f, 1f)) * spread;
                var p = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                float yaw = Rand(rng, 0f, Mathf.PI * 2f), h = Rand(rng, minH, maxH), w = width * Rand(rng, 0.75f, 1.25f);
                var side = new Vector3(Mathf.Cos(yaw), 0f, Mathf.Sin(yaw));
                Vector3 lean = (new Vector3(-side.z, 0f, side.x) * Rand(rng, -1f, 1f) + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * 0.6f) * h * 0.42f;
                Vector3 nrm = (Vector3.up + lean * 0.5f).normalized;
                float tone = Rand(rng, 0.82f, 1.18f);
                int start = b.v.Count;
                for (int k = 0; k < 3; k++)
                {
                    float t = k / 3f;
                    Vector3 q = p + Vector3.up * (h * t) + lean * (t * t);
                    Color c = Shade(Color.Lerp(root, tip, t), tone, t * t);
                    float hw = w * (1f - t * 0.55f);
                    b.Add(q - side * hw, nrm, c); b.Add(q + side * hw, nrm, c);
                }
                int end = b.Add(p + Vector3.up * h + lean, nrm, Shade(tip, tone * 1.12f, 1f));
                for (int k = 0; k < 2; k++) { int s = start + k * 2; b.Tri(s, s + 2, s + 1); b.Tri(s + 1, s + 2, s + 3); }
                b.Tri(start + 4, end, start + 5);
            }
            return b.ToMesh();
        }

        private static Mesh FlowersMesh(System.Random rng, Color petal)
        {
            var b = new PaintBuilder();
            for (int i = 0; i < 7; i++)
            {
                float a = Rand(rng, 0f, 6.28f), r = Rand(rng, 0.05f, 0.45f), h = Rand(rng, 0.16f, 0.32f);
                var p = new Vector3(Mathf.Cos(a) * r, h, Mathf.Sin(a) * r);
                for (int k = 0; k < 5; k++)
                {
                    float q = k / 5f * Mathf.PI * 2f + a;
                    Vector3 d = new Vector3(Mathf.Cos(q), 0.35f, Mathf.Sin(q)) * 0.085f, s = new Vector3(-Mathf.Sin(q), 0f, Mathf.Cos(q)) * 0.045f;
                    int o = b.Add(p, Vector3.up, Shade(new Color(1f, 0.85f, 0.4f), 1f, 0.4f));
                    int l = b.Add(p + d * 0.7f - s, Vector3.up, Shade(petal, 0.85f, 0.4f)), m = b.Add(p + d * 1.15f, Vector3.up, Shade(petal, 1.15f, 0.4f)), n = b.Add(p + d * 0.7f + s, Vector3.up, Shade(petal, 0.85f, 0.4f));
                    b.Tri(o, l, m); b.Tri(o, m, n);
                }
            }
            return b.ToMesh();
        }
    }
}
