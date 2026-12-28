// Editor only: paints the arena floor once into a texture (see MobaTrainerSetup.Ground.cs), so the game
// itself only samples it. _Mode 0 = colour, 1 = masks (R water depth, G lava, B gloss).
// _Ember 0 = forest rift (grass, worn dirt paths, sunken flagstones, river pools), 1 = Ember Wastes.
Shader "Hidden/MobaTrainer/GroundBake"
{
    Properties { _MainTex ("", 2D) = "white" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            float _Mode, _Ember, _Extent;
            int _CircleCount;
            float4 _Circles[128];   // x, z, radius of everything that blocks

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
            v2f vert (appdata_img v) { v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.texcoord; return o; }

            float h21(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
            float2 h22(float2 p) { float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
            float vn(float2 p)
            {
                float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(h21(i), h21(i + float2(1,0)), f.x), lerp(h21(i + float2(0,1)), h21(i + float2(1,1)), f.x), f.y);
            }
            float fbm(float2 p)
            {
                float a = 0.5, s = 0;
                for (int i = 0; i < 5; i++) { s += a * vn(p); p = mul(float2x2(0.8, -0.6, 0.6, 0.8), p) * 2.03 + 17.1; a *= 0.5; }
                return s / 0.97;
            }
            // Voronoi with true border distance. id = cell, out e = distance to the nearest border.
            float2 voro(float2 p, float jitter, out float e, out float2 toCenter)
            {
                float2 n = floor(p), f = frac(p), mg = 0, mr = 0; float md = 8;
                for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++)
                {
                    float2 g = float2(i, j), r = g + 0.5 + (h22(n + g) - 0.5) * jitter - f; float d = dot(r, r);
                    if (d < md) { md = d; mr = r; mg = g; }
                }
                e = 8;
                for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++)
                {
                    float2 g = mg + float2(x, y), r = g + 0.5 + (h22(n + g) - 0.5) * jitter - f;
                    if (dot(mr - r, mr - r) > 1e-5) e = min(e, dot(0.5 * (mr + r), normalize(r - mr)));
                }
                toCenter = mr;
                return n + mg;
            }
            float segD(float2 p, float2 a, float2 b) { float2 pa = p - a, ba = b - a; return length(pa - ba * saturate(dot(pa, ba) / dot(ba, ba))); }

            float wallDist(float2 p)
            {
                float d = 99;
                for (int i = 0; i < _CircleCount; i++) d = min(d, length(p - _Circles[i].xy) - _Circles[i].z);
                return d;
            }

            // 0..1 river depth: two curved pools behind the long walls (NW and SE).
            float waterMask(float2 p)
            {
                float2 q = p.x < 0 ? p : -p;
                float r = length(q), a = atan2(q.y, q.x) - 2.426;               // 139 degrees
                float arc = abs(a) * 16.0;
                float2 d = float2(abs(r - 16.1) - 0.7, arc - 4.6);
                float sd = length(max(d, 0)) + min(max(d.x, d.y), 0);
                sd += (fbm(p * 0.55 + 3.7) - 0.5) * 1.9;
                return smoothstep(1.35, -0.25, sd);
            }

            // How much worn paving there is here: the round plaza plus the four lanes that leave it.
            float paveMask(float2 p, float wall)
            {
                float n = fbm(p * 0.28 + 9.1) - 0.5;
                float plaza = smoothstep(1.6, -1.6, length(p) - 6.6 + n * 6.0);
                float2 q = p + float2(fbm(p.yx * 0.2) - 0.5, fbm(p.yx * 0.2 + 5) - 0.5) * 3.0;
                float lane = min(min(segD(q, 0, float2(2.2, 24)), segD(q, 0, float2(-2.2, -24))), min(segD(q, 0, float2(24, 4.5)), segD(q, 0, float2(-24, -4.5))));
                float lanes = smoothstep(2.3, 0.4, lane + n * 2.6) * 0.75;
                return saturate(max(plaza, lanes)) * smoothstep(0.1, 1.2, wall);
            }
            float dirtMask(float2 p, float wall)
            {
                float n = fbm(p * 0.33 + 41.7) - 0.5;
                float2 q = p + float2(fbm(p.yx * 0.2) - 0.5, fbm(p.yx * 0.2 + 5) - 0.5) * 3.0;
                float lane = min(min(segD(q, 0, float2(2.2, 24)), segD(q, 0, float2(-2.2, -24))), min(segD(q, 0, float2(24, 4.5)), segD(q, 0, float2(-24, -4.5))));
                float a = smoothstep(4.3, 1.8, lane + n * 4.2);
                float b = smoothstep(2.2, -1.4, length(p) - 8.6 + n * 7.5);
                float bare = smoothstep(0.63, 0.74, fbm(p * 0.17 + 77));
                return saturate(max(max(a, b), bare * 0.8));
            }

            // Stones. Returns height; fills tone / gap / id.
            float stones(float2 p, float mask, out float id, out float present, out float e)
            {
                float r = length(p); float2 cell, c; float scale = 1.0;
                if (r < 3.35)
                {
                    // Carved round dais in the middle: a hub and two rings of long slabs.
                    float a = atan2(p.y, p.x) / 6.2831853 + 0.5;
                    float ring = r < 1.15 ? 0 : (r < 2.2 ? 1 : 2);
                    float seg = ring == 0 ? 1 : (ring == 1 ? 9 : 14);
                    float2 lim = ring == 0 ? float2(-9, 1.15) : (ring == 1 ? float2(1.15, 2.2) : float2(2.2, 3.35));
                    float fa = frac(a * seg + ring * 0.37), arc = 6.2831853 * r / seg;
                    e = min(min(r - lim.x, lim.y - r), ring == 0 ? 9 : min(fa, 1 - fa) * arc);
                    e += (vn(p * 5) - 0.5) * 0.03;
                    cell = float2(ring * 31 + floor(a * seg + ring * 0.37), ring);
                    c = 0; id = h21(cell + 3.3); present = 1;
                    float carve = 0;
                    if (ring == 0) { carve = smoothstep(0.03, 0.0, abs(r - 0.72)) + smoothstep(0.035, 0.0, abs(abs(p.x) + abs(p.y) - 0.52)); }
                    if (ring == 1) { carve = smoothstep(0.03, 0.0, abs(r - 1.68)); }
                    return smoothstep(0.02, 0.13, e) * (0.9 + 0.1 * id) - 0.35 * saturate(carve);
                }
                float2 q = p * 0.82 + (float2(vn(p * 1.4), vn(p * 1.4 + 9)) - 0.5) * 0.18;
                cell = voro(q, 0.82, e, c);
                e /= 0.82;
                id = h21(cell + 11.7);
                present = step(id * 0.92 + 0.04, mask);
                float tilt = dot(c, h22(cell + 4.4) - 0.5) * 0.9;                 // each slab leans its own way
                float h = smoothstep(0.03, 0.17, e) * (0.85 + 0.3 * id + tilt);
                float ce; float2 cc; voro(p * 1.9 + 40, 1, ce, cc);               // hairline cracks on some slabs
                if (id > 0.45) h -= smoothstep(0.035, 0.0, ce) * 0.28 * smoothstep(0.35, 0.65, vn(p * 0.8 + id * 30));
                return h * present;
            }

            // Painted grass blades: short tapered strokes, lighter at the tip.
            float3 strokes(float2 p, float scale, float len, float seed, float3 dark, float3 light, float3 base, float dens)
            {
                float2 g = p * scale, n = floor(g); float3 col = base; float best = -1;
                for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++)
                {
                    float2 c = n + float2(i, j); float2 r = h22(c + seed);
                    if (h21(c * 1.7 + seed) > dens) continue;
                    float an = 1.57 + (fbm(c / scale * 0.5) - 0.5) * 3.4 + (r.x - 0.5) * 1.1;
                    float2 dir = float2(cos(an), sin(an)), d = g - (c + r);
                    float along = dot(d, dir) / len, side = abs(dot(d, float2(-dir.y, dir.x)));
                    float w = 0.13 * (1 - along * 0.85);
                    float a = smoothstep(w, w * 0.35, side) * step(0, along) * step(along, 1);
                    if (a > 0.02 && r.y > best) { best = r.y; col = lerp(col, lerp(dark, light, along * 0.8 + r.y * 0.25), a * 0.8); }
                }
                return col;
            }

            float3 forest(float2 p)
            {
                float wall = wallDist(p), water = waterMask(p);
                float n1 = fbm(p * 0.22 + 2), n2 = fbm(p * 0.9 + 13), n3 = fbm(p * 3.1 + 5);
                float pave = paveMask(p, wall) * (1 - smoothstep(0.02, 0.3, water));
                float dirt = dirtMask(p, wall);

                // Grass: cool deep greens with sunlit olive patches.
                float3 gDark = float3(0.150, 0.255, 0.170), gMid = float3(0.250, 0.375, 0.180), gLight = float3(0.415, 0.490, 0.215);
                float3 grass = lerp(gDark, gMid, smoothstep(0.25, 0.6, n1 * 0.7 + n2 * 0.3));
                grass = lerp(grass, gLight, smoothstep(0.52, 0.8, n1 * 0.5 + n2 * 0.5) * 0.75);
                grass = strokes(p, 5.2, 1.05, 3.1, grass * 0.55, grass * 1.55 + float3(0.03, 0.04, 0), grass, 0.85);
                grass = strokes(p, 7.7, 1.1, 19.4, grass * 0.72, grass * 1.40, grass, 0.6);

                // Dirt: warm trodden earth, brushed along with darker damp blotches and pebbles.
                float3 earth = lerp(float3(0.315, 0.262, 0.190), float3(0.470, 0.400, 0.290), smoothstep(0.3, 0.72, n2 * 0.6 + n1 * 0.4));
                earth *= 0.88 + 0.26 * n3;
                float pe; float2 pc; float2 pid = voro(p * 3.4, 1, pe, pc);
                if (h21(pid + 8.8) > 0.9) { float s = smoothstep(0.24, 0.16, length(pc)); earth = lerp(earth, float3(0.52, 0.50, 0.44) * (0.8 + 0.5 * saturate(pc.y * 2 + 0.4)), s * 0.8); }

                float dEdge = dirt + (n3 - 0.5) * 0.55 + (n2 - 0.5) * 0.3;
                float3 col = lerp(grass, earth, smoothstep(0.42, 0.62, dEdge));
                // Short grass creeping over the border.
                col = lerp(col, grass * 0.72, smoothstep(0.30, 0.46, dEdge) * smoothstep(0.60, 0.46, dEdge) * 0.6);

                // Flagstones, lit from the sun's side so they read as raised without a normal map.
                float id, pr, e, i2, p2, e2;
                float h = stones(p, pave, id, pr, e);
                float2 L = normalize(float2(-0.53, 0.62)) * 0.035;
                float hl = stones(p + L, pave, i2, p2, e2);
                float relief = clamp((h - hl) * 1.9, -0.5, 0.6);
                float3 stone = lerp(float3(0.425, 0.445, 0.425), float3(0.560, 0.560, 0.515), id);
                stone = lerp(stone, float3(0.400, 0.455, 0.440), step(0.72, frac(id * 7.3)) * 0.8);
                stone *= 0.86 + 0.28 * n3;
                stone *= 1 + relief;
                float moss = smoothstep(0.50, 0.72, n2 * 0.55 + n1 * 0.45 + (0.20 - min(e, 0.2)) * 1.1);
                stone = lerp(stone, float3(0.285, 0.365, 0.180) * (0.8 + 0.4 * n3), moss * (length(p) < 3.35 ? 0.35 : 0.72));
                float body = pr * smoothstep(0.015, 0.05, e);
                float3 gap = lerp(float3(0.190, 0.200, 0.140), float3(0.215, 0.290, 0.135), smoothstep(0.4, 0.6, n2));
                float rimGap = pr * (1 - smoothstep(0.015, 0.05, e));
                col = lerp(col, gap, rimGap * 0.85);
                col = lerp(col, stone, body);

                // River bed, wet dark bank.
                float3 bed = lerp(float3(0.250, 0.290, 0.250), float3(0.120, 0.210, 0.215), smoothstep(0.2, 0.9, water)) * (0.8 + 0.5 * n3);
                float be; float2 bc; float2 bid = voro(p * 1.7 + 60, 1, be, bc);
                bed *= lerp(0.75, 1.25, h21(bid)) * lerp(0.7, 1, smoothstep(0.0, 0.12, be));
                col = lerp(col, float3(0.200, 0.185, 0.130), smoothstep(0.02, 0.25, water) * 0.75);
                col = lerp(col, bed, smoothstep(0.22, 0.42, water));

                // Contact shade and lusher, darker growth at the foot of the walls.
                float ao = smoothstep(-0.1, 1.5, wall);
                col = lerp(col, float3(0.140, 0.230, 0.150) * (0.7 + 0.6 * n3), (1 - smoothstep(0.05, 0.9, wall + (n2 - 0.5))) * 0.65);
                col *= lerp(float3(0.62, 0.70, 0.74), 1, ao);
                // Broad painted light and shade.
                col *= lerp(float3(0.84, 0.92, 0.98), float3(1.10, 1.06, 0.98), smoothstep(0.3, 0.7, fbm(p * 0.09 + 55)));
                return col;
            }

            float lavaField(float2 p, out float e, out float2 id)
            {
                float2 c; float2 q = p * 0.42 + (float2(fbm(p * 0.5), fbm(p * 0.5 + 8)) - 0.5) * 0.55;
                id = voro(q, 0.9, e, c); e /= 0.42;
                float hot = smoothstep(0.50, 0.66, fbm(p * 0.13 + 21));
                return hot * smoothstep(0.17 + 0.10 * hot, 0.02, e + (fbm(p * 3) - 0.5) * 0.12);
            }
            float3 ember(float2 p)
            {
                float e; float2 id; float lava = lavaField(p, e, id);
                float e2; float2 id2; float2 L = normalize(float2(-0.53, 0.62)) * 0.06; lavaField(p + L, e2, id2);
                float n1 = fbm(p * 0.22 + 2), n2 = fbm(p * 1.1 + 13), n3 = fbm(p * 3.6 + 5);
                float t = h21(id + 2.2);
                float3 rock = lerp(float3(0.255, 0.215, 0.215), float3(0.395, 0.335, 0.310), t) * (0.72 + 0.56 * n3);
                rock = lerp(rock, float3(0.450, 0.395, 0.365) * (0.8 + 0.4 * n2), smoothstep(0.52, 0.72, n1 * 0.6 + n2 * 0.4) * 0.65);     // ash drifts
                rock *= 1 + clamp((smoothstep(0.02, 0.35, e) - smoothstep(0.02, 0.35, e2)) * 1.5, -0.45, 0.45);
                float ce; float2 cc; voro(p * 1.25 + (n2 - 0.5), 1, ce, cc);
                rock *= 1 - smoothstep(0.045, 0.0, ce) * 0.42 * smoothstep(0.4, 0.6, n2);
                rock *= lerp(0.45, 1, smoothstep(0.0, 0.16, e));
                float hot = smoothstep(0.50, 0.66, fbm(p * 0.13 + 21));
                rock = lerp(rock, float3(0.52, 0.20, 0.09), hot * smoothstep(0.75, 0.0, e) * 0.55);
                rock = lerp(rock, float3(0.95, 0.42, 0.10), lava);
                return rock * lerp(0.45, 1, smoothstep(-0.1, 1.4, wallDist(p)));
            }

            float4 frag (v2f i) : SV_Target
            {
                float2 p = (i.uv * 2 - 1) * _Extent;
                if (_Mode < 0.5) return float4(saturate(_Ember > 0.5 ? ember(p) : forest(p)), 1);
                if (_Ember > 0.5) { float e; float2 id; return float4(0, lavaField(p, e, id), 0, 1); }
                return float4(waterMask(p), 0, 0, 1);
            }
            ENDHLSL
        }
    }
}
