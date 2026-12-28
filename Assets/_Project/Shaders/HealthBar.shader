// Unit health bars: rounded shading and a tick every 100 health (_Units = how many hundreds the drawn
// quad spans, 0 = no ticks).
Shader "MobaTrainer/HealthBar"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _Units ("Hundreds Shown", Float) = 0
        [Enum(UnityEngine.Rendering.CompareFunction)] _ZTest ("ZTest", Float) = 8
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+100" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "Bar"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            ZTest [_ZTest]
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color; float _Units; float _ZTest;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionHCS : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings vert (Attributes IN)
            {
                Varyings o;
                o.positionHCS = TransformObjectToHClip(IN.positionOS.xyz);
                o.uv = IN.uv;
                return o;
            }

            half4 frag (Varyings IN) : SV_Target
            {
                half4 c = _Color;
                c.rgb *= lerp(0.62, 1.12, smoothstep(0.0, 0.75, IN.uv.y)) + 0.35 * smoothstep(0.72, 0.80, IN.uv.y) * smoothstep(1.0, 0.92, IN.uv.y);
                if (_Units > 0.01)
                {
                    float u = IN.uv.x * _Units, px = max(fwidth(u), 1e-4);
                    float tick = 1 - smoothstep(px * 0.6, px * 1.3, abs(u - round(u)));
                    tick *= step(0.5, round(u)) * step(u, _Units - px);
                    c.rgb *= 1 - tick * 0.75 * step(0.28, IN.uv.y);
                }
                return c;
            }
            ENDHLSL
        }
    }
}
