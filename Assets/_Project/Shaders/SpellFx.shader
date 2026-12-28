// Every spell visual, drawn procedurally on a flat quad (uv 0..1). _Mode picks the picture (see SpellFx.cs),
// _Color is the spell's colour, _Fill its age 0..1. Premultiplied output: glows like light, but keeps a
// little body so bright spells still read on a bright floor.
Shader "MobaTrainer/SpellFx"
{
    Properties
    {
        _Color ("Colour", Color) = (0.4,0.8,1,1)
        _Fill ("Age 0..1", Range(0,1)) = 0
        _Mode ("Mode", Float) = 0
        _Intensity ("Intensity", Float) = 1.6
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+10" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "Spell"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _Color; float _Fill; float _Mode; float _Intensity;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionHCS : SV_POSITION; float2 uv : TEXCOORD0; nointerpolation float4 info : TEXCOORD1; };

            Varyings vert (Attributes IN)
            {
                Varyings o;
                o.positionHCS = TransformObjectToHClip(IN.positionOS.xyz);
                o.uv = IN.uv;
                float4x4 m = GetObjectToWorldMatrix();
                float sx = length(float3(m._m00, m._m10, m._m20)), sz = length(float3(m._m02, m._m12, m._m22));
                o.info = float4(sx, sz, sz / max(sx, 1e-4), frac(m._m03 * 0.37 + m._m23 * 0.61));   // size, aspect, seed
                return o;
            }

            float h21(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
            float vn(float2 p)
            {
                float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(h21(i), h21(i + float2(1,0)), f.x), lerp(h21(i + float2(0,1)), h21(i + float2(1,1)), f.x), f.y);
            }
            float fb(float2 p) { return vn(p) * 0.55 + vn(p * 2.1 + 7) * 0.3 + vn(p * 4.3 + 3) * 0.15; }
            float band(float x, float c, float w) { return smoothstep(w, 0, abs(x - c)); }
            // Noise around a circle without a seam.
            float ringNoise(float2 dir, float freq, float shift) { return fb(dir * freq + shift); }

            half4 frag (Varyings IN) : SV_Target
            {
                float2 uv = IN.uv, p = uv * 2 - 1;
                float t = _Time.y, seed = IN.info.w * 40, r = length(p), age = _Fill;
                float2 dir = p / max(r, 1e-4);
                float ang = atan2(p.y, p.x);
                float3 c = _Color.rgb; float A = _Color.a;
                float g = 0, w = 0, body = 0;      // coloured light, white-hot light, opacity
                int mode = (int)(_Mode + 0.5);

                if (mode == 0)                      // soft glow
                {
                    g = pow(saturate(1 - r), 2.2);
                }
                else if (mode == 1)                 // comet: bright head, long licking tail
                {
                    float len = IN.info.z * 2;      // quad length in half-widths
                    float v = (uv.y * len) - (len - 1);
                    float k = saturate(-v / (len - 1.2));
                    float n = fb(float2(p.x * 2.5 + seed, v * 0.9 + t * 13)) - 0.5;
                    float x = abs(p.x + n * 0.55 * k);
                    float d = length(float2(p.x, v > 0 ? v * 1.15 : v * 0.75));
                    float wide = lerp(0.50, 0.05, pow(k, 0.7));
                    float tail = v < 0 ? smoothstep(wide, 0, x) * pow(1 - k, 1.4) : 0;
                    float core = smoothstep(0.50, 0.28, d);
                    g = pow(saturate(1 - d), 2.0) * 0.8 + tail * (0.9 + n * 1.2) + core;
                    w = smoothstep(0.38, 0.05, d) * 0.85 + (v < 0 ? smoothstep(wide * 0.38, 0, x) * pow(1 - k, 2.5) * 0.9 : 0);
                    g += band(d, 0.52, 0.10) * (v > 0 ? 0.9 : 0.25);          // bow wave
                    body = saturate(core + tail * 0.6);
                }
                else if (mode == 2)                 // shock ring
                {
                    float n = ringNoise(dir, 3.5, seed + age * 2);
                    float wid = lerp(0.20, 0.03, age);
                    float ring = smoothstep(wid, 0, abs(r - 0.80)) * smoothstep(age * 1.05 - 0.25, age * 1.05, n + 0.15);
                    float inner = saturate(r / 0.8) * step(r, 0.8) * pow(1 - age, 3) * 0.35;
                    g = (ring * 1.3 + inner) * (1 - age * age); w = ring * pow(1 - age, 3) * 0.45; body = ring * (1 - age) * 0.5;
                }
                else if (mode == 3)                 // beam (uv.y along it)
                {
                    float x = abs(p.x), k = 1 - age, along = uv.y * IN.info.y;
                    float n = fb(float2(p.x * 3 + seed, along * 0.9 - t * 22)), n2 = fb(float2(p.x * 7, along * 0.35 - t * 30));
                    float half_ = 0.62 * lerp(0.25, 1, k);
                    float bodyM = smoothstep(half_ + 0.06, half_ - 0.05, x + (n - 0.5) * 0.12);
                    float caps = smoothstep(0, 0.03, uv.y) * smoothstep(1, 0.97, uv.y);
                    float edge = band(x, half_, 0.09);
                    g = (bodyM * (0.55 + n2 * 0.9) + edge * 1.3 + pow(saturate(1 - x), 2) * 0.45) * caps * k;
                    w = smoothstep(half_ * 0.45, 0, x + (n - 0.5) * 0.15) * caps * pow(k, 1.3) * 0.8;
                    body = bodyM * caps * k * 0.7;
                }
                else if (mode == 4)                 // burst: rays thrown outwards inside a hard rim
                {
                    float rr = r / 0.87;
                    float n = ringNoise(dir, 6, seed), n2 = ringNoise(dir, 2.5, seed + 9);
                    float front = lerp(0.35, 1.0, 1 - pow(1 - age, 3));
                    float rays = smoothstep(0.35, 0.85, n) * smoothstep(front, front * 0.35, rr) * smoothstep(age * 0.9 - 0.1, age * 0.9 + 0.25, rr);
                    float rim = band(rr, front * 0.97, 0.10 * (1 - age) + 0.02);
                    float flash = pow(saturate(1 - rr), 1.5) * pow(1 - age, 5) * 1.0;
                    g = (rays * 1.1 + rim * (0.7 + n2 * 0.7) + smoothstep(1, 0.9, rr) * 0.28) * (1 - age) + flash;
                    w = flash * 0.35 + rim * pow(1 - age, 3) * 0.4; body = saturate(rays + rim) * (1 - age) * 0.45;
                }
                else if (mode == 5)                 // rune circle, outer line at 0.9
                {
                    float px = max(fwidth(r), 0.002), th = 0.012 + px;
                    float a1 = ang + t * 0.55, a2 = ang - t * 0.8;
                    float lines = band(r, 0.90, th * 1.5) + band(r, 0.74, th) * 0.8;
                    float cell = a1 / 6.2831853 * 24; float id = floor(cell), f = frac(cell);
                    float glyph = step(0.25, h21(float2(id, 3))) * (band(f, 0.35, 0.10) + band(f, 0.65, 0.10) * step(0.5, h21(float2(id, 7))) + band(r, 0.79 + 0.06 * h21(float2(id, 5)), th) * step(0.3, f) * step(f, 0.7));
                    lines += glyph * step(0.765, r) * step(r, 0.875) * 0.75;
                    // Two turning squares inside.
                    for (int i = 0; i < 2; i++)
                    {
                        float q = a2 + i * 0.7853982; float2 s = float2(cos(q), sin(q)) * r;
                        lines += band(max(abs(s.x), abs(s.y)), 0.52, th) * 0.55;
                    }
                    g = lines * 0.95 + band(r, 0.90, 0.10) * 0.25; w = band(r, 0.90, th) * 0.25; body = saturate(lines) * 0.4;
                }
                else if (mode == 6)                 // move click: four arrows closing in on a point
                {
                    float2 q = abs(p.x) > abs(p.y) ? float2(p.y, abs(p.x)) : float2(p.x, abs(p.y));
                    float at = lerp(0.72, 0.30, 1 - pow(1 - age, 2.5));
                    float y = q.y - at;
                    float arrow = step(0, y) * smoothstep(0.03, 0, abs(q.x) - y * 0.75) * smoothstep(0.30, 0.26, y);
                    arrow *= 1 - step(0.10, y) * smoothstep(0.03, 0, abs(q.x) - (y - 0.10) * 0.75) * 0.8;     // chevron notch
                    float ring = band(r, at * 0.62, 0.05);
                    float fade = 1 - pow(age, 2.5);
                    g = (arrow * 1.2 + ring * 0.7 + pow(saturate(1 - r), 3) * 0.35) * fade; w = arrow * 0.25 * fade; body = saturate(arrow + ring) * fade * 0.7;
                }
                else if (mode == 7 || mode == 8)    // 7 = erupting column of fire, 8 = steady flame (upright quad)
                {
                    float y = uv.y, k = mode == 7 ? age : 0;
                    float n = fb(float2(p.x * 1.6 + seed, y * 1.8 - t * (mode == 7 ? 4.5 : 2.4)));
                    float sway = (n - 0.5) * (0.25 + y * 0.75);
                    float x = abs(p.x + sway);
                    float rise = mode == 7 ? saturate(age * 6) : 1;
                    float wide = mode == 7 ? lerp(0.62, 0.30, y) * (1 - k * 0.55) : 0.60 * pow(saturate(1 - y), 0.75) * smoothstep(0, 0.16, y + 0.08);
                    float shape = smoothstep(wide, wide * 0.35, x + (n - 0.5) * 0.35);
                    float top = smoothstep(rise, rise - 0.45, y + (n - 0.5) * 0.4);
                    float cut = smoothstep(k * 1.1 - 0.35, k * 1.1, n + 0.05);
                    float f = shape * top * cut * (mode == 7 ? smoothstep(0, 0.12, y) : 1);
                    g = f * 1.35 + pow(saturate(1 - length(float2(p.x, (y - 0.25) * 1.3))), 2) * 0.35 * (1 - k);
                    w = smoothstep(wide * 0.6, 0, x) * top * cut * saturate(1.1 - y * 1.5) * smoothstep(0, 0.12, y) * 0.6 * (1 - k);
                    c = lerp(c, c * float3(1.0, 0.42, 0.30), saturate(y * 1.1 + k * 0.5));
                    body = f * 0.55 * (1 - k);
                }
                else if (mode == 9)                 // orb: dense ball, turning halo, short wake
                {
                    float d = r;
                    float swirl = fb(dir * 1.6 + float2(cos(t * 3), sin(t * 3)) * 0.6 + d * 3 - t * 2);
                    float ball = smoothstep(0.50, 0.40, d);
                    float halo = band(d, 0.66, 0.05) * smoothstep(-0.2, 0.5, sin(ang * 2 + t * 9)) + band(d, 0.80, 0.03) * smoothstep(0.1, 0.7, sin(ang * 3 - t * 7)) * 0.7;
                    g = ball * (0.7 + swirl) + halo * 1.5 + pow(saturate(1 - d), 1.6) * 0.8;
                    w = smoothstep(0.32, 0.02, d) * 0.8 + ball * smoothstep(0.55, 0.8, swirl) * 0.8 + band(d, 0.44, 0.05) * 0.35;
                    body = saturate(ball + halo * 0.6);
                }

                float3 rgb = (c * g + lerp(c, 1, 0.8) * w) * _Intensity * A;
                return half4(max(rgb, 0), saturate(body * A));
            }
            ENDHLSL
        }
    }
}
