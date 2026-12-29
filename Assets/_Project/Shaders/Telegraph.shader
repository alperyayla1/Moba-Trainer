// Fill-progress telegraph: the area up to _Fill (along uv.y: radius for discs, length for lines,
// distance from apex for cones) is drawn solid, the rest faint, with a bright leading edge. The true
// border of the area is a crisp bright line, because that is what the player has to read.
// _RectSize = (width, length) for line shapes, (0, 0, half angle) for cones, 0 for circles (set by GroundMarker).
Shader "MobaTrainer/Telegraph"
{
    Properties
    {
        _Color ("Color", Color) = (1,0.2,0.2,0.4)
        _Fill ("Fill", Range(0,1)) = 0
        _BaseAlpha ("Unfilled Alpha", Range(0,1)) = 0.35
        _EdgeWidth ("Leading Edge Width", Range(0,0.2)) = 0.04
        _RectSize ("Rect Size", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "Telegraph"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                float _Fill;
                float _BaseAlpha;
                float _EdgeWidth;
                float4 _RectSize;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionHCS : SV_POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; float2 pos : TEXCOORD1; nointerpolation float scale : TEXCOORD2; };

            Varyings vert (Attributes IN)
            {
                Varyings OUT;
                OUT.positionHCS = TransformObjectToHClip(IN.positionOS.xyz);
                OUT.color = IN.color;
                OUT.uv = IN.uv;
                OUT.pos = IN.positionOS.xz;
                float4x4 m = GetObjectToWorldMatrix();
                OUT.scale = length(float3(m._m00, m._m10, m._m20));
                return OUT;
            }

            float h21(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
            float vn(float2 p)
            {
                float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(h21(i), h21(i + float2(1,0)), f.x), lerp(h21(i + float2(0,1)), h21(i + float2(1,1)), f.x), f.y);
            }

            half4 frag (Varyings IN) : SV_Target
            {
                float d = IN.uv.y;
                float aa = max(fwidth(d), 1e-4);
                float filled = 1.0 - smoothstep(_Fill - aa, _Fill + aa, d);
                float running = step(0.001, _Fill) * step(_Fill, 0.999);

                float border, flow, lead;     // border = distance to the true edge in metres
                if (_RectSize.x > 0)
                {
                    border = min(_RectSize.x * 0.5 - abs(IN.pos.x), min(IN.pos.y, _RectSize.y - IN.pos.y));
                    flow = vn(float2(IN.pos.x * 5, IN.pos.y * 0.9 - _Time.y * 5));
                    lead = saturate(1 - abs(d - _Fill) * _RectSize.y / 0.35);
                }
                else
                {
                    float r = length(IN.pos), radius = r / max(d, 1e-3) * IN.scale;     // uv.y runs 0..1 along the radius
                    border = (1 - d) * radius;
                    if (_RectSize.z > 0) border = min(border, r * IN.scale * sin(max(_RectSize.z - atan2(abs(IN.pos.x), IN.pos.y), 0)));
                    flow = vn(IN.pos * IN.scale * 1.6 + float2(_Time.y * 0.35, -_Time.y * 0.25));
                    lead = saturate(1 - abs(d - _Fill) * radius / 0.22);
                }
                border = max(border, 0);
                float fw = max(fwidth(border), 1e-4);
                float lineMask = 1 - smoothstep(0.045, 0.045 + fw * 1.5, border);
                float glow = exp(-border * 4.5);

                half alpha = _Color.a * lerp(_BaseAlpha, 1.0, filled) * (0.62 + 0.55 * flow);
                alpha += glow * _Color.a * 0.8 + lineMask * 0.85 + lead * lead * running * 0.55;
                half3 rgb = lerp(_Color.rgb, lerp(_Color.rgb, half3(1, 1, 1), 0.22) * 1.35, saturate(lineMask + lead * running * 0.8));
                return half4(rgb, saturate(alpha) * IN.color.a);
            }
            ENDHLSL
        }
    }
}
