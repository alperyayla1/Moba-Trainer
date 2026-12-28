// Arena floor: a painted colour map (baked by GroundBake) lit by the sun with shadows and the brazier
// lights, with an animated river (mask R) and glowing lava (mask G). Past the arena it sinks into the
// forest's haze instead of black.
Shader "MobaTrainer/StylizedGround"
{
    Properties
    {
        _BaseMap ("Painted Colour", 2D) = "gray" {}
        _MaskMap ("Masks (R water, G lava)", 2D) = "black" {}
        _Extent ("Half Size Covered By The Maps", Float) = 36
        _Outer ("Outside Colour", Color) = (0.03,0.07,0.08,1)
        _Radius ("Arena Radius", Float) = 20
        _EdgeFade ("Edge Fade", Float) = 14
        _WaterDeep ("Water Deep", Color) = (0.03,0.13,0.17,1)
        _WaterShallow ("Water Shallow", Color) = (0.10,0.36,0.36,1)
        _Caustic ("Water Light Lines", Color) = (0.36,0.90,0.82,1)
        [HDR] _Lava ("Lava Glow", Color) = (3.2,0.85,0.12,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST; float4 _MaskMap_ST;
            half4 _Outer; half4 _WaterDeep; half4 _WaterShallow; half4 _Caustic; half4 _Lava;
            float _Extent; float _Radius; float _EdgeFade;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "Ground"
            Tags { "LightMode"="UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_MaskMap); SAMPLER(sampler_MaskMap);

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionHCS : SV_POSITION; float3 positionWS : TEXCOORD0; float fog : TEXCOORD1; };

            Varyings vert (Attributes IN)
            {
                Varyings OUT;
                OUT.positionWS = TransformObjectToWorld(IN.positionOS.xyz);
                OUT.positionHCS = TransformWorldToHClip(OUT.positionWS);
                OUT.fog = ComputeFogFactor(OUT.positionHCS.z);
                return OUT;
            }

            float2 h22(float2 p) { float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
            // Distance between the two nearest drifting points: thin where cells meet (water light lines).
            float cells(float2 p, float t)
            {
                float2 n = floor(p), f = frac(p); float a = 8, b = 8;
                for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++)
                {
                    float2 g = float2(i, j), o = h22(n + g);
                    o = 0.5 + 0.38 * sin(t + 6.2831 * o);
                    float d = length(g + o - f);
                    if (d < a) { b = a; a = d; } else b = min(b, d);
                }
                return b - a;
            }

            half4 frag (Varyings IN) : SV_Target
            {
                float2 w = IN.positionWS.xz;
                float2 uv = w / (2.0 * _Extent) + 0.5;
                half2 mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv).rg;
                half water = smoothstep(0.30, 0.42, mask.r);

                half3 col; half3 glow = 0; half spec = 0;
                if (mask.r > 0.02)
                {
                    float t = _Time.y;
                    float2 wob = float2(sin(w.y * 2.1 + t * 0.9), cos(w.x * 1.9 + t * 0.8)) * 0.05;
                    col = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv + wob * water / (2.0 * _Extent)).rgb;
                    float c1 = cells(w * 0.95 + wob * 2 + float2(t * 0.05, 0), t * 0.7);
                    float c2 = cells(w * 1.7 - wob * 2 + 7.3, t * 0.9);
                    half lines = smoothstep(0.13, 0.0, c1) * 0.8 + smoothstep(0.10, 0.0, c2) * 0.28;
                    half deep = smoothstep(0.42, 0.95, mask.r);
                    half3 tint = lerp(_WaterShallow.rgb, _WaterDeep.rgb, deep);
                    half3 body = lerp(col * tint * 3.2, tint, 0.45 + 0.35 * deep);
                    // Soft foam that breathes along the bank.
                    float bank = mask.r + sin(t * 0.8 + w.x * 1.3 + w.y) * 0.02 + (c2 - 0.3) * 0.05;
                    half foam = smoothstep(0.33, 0.37, bank) * smoothstep(0.47, 0.39, bank);
                    body += _Caustic.rgb * lines * lerp(0.42, 0.20, deep) + _Caustic.rgb * foam * 0.45;
                    col = lerp(col, body, water);
                    spec = water * lines;
                }
                else col = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb;

                if (mask.g > 0.01)
                {
                    float pulse = 0.78 + 0.22 * sin(_Time.y * 1.3 + w.x * 0.7 + w.y * 0.5);
                    float flow = cells(w * 1.6, _Time.y * 0.5);
                    glow = _Lava.rgb * mask.g * mask.g * pulse * lerp(0.45, 1.0, smoothstep(0.0, 0.5, flow));
                }

                InputData inputData = (InputData)0;
                inputData.positionWS = IN.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(IN.positionHCS);

                Light sun = GetMainLight(TransformWorldToShadowCoord(IN.positionWS));
                half ao = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                ao = SampleAmbientOcclusion(inputData.normalizedScreenSpaceUV);
                #endif
                half3 light = sun.color * saturate(sun.direction.y) * sun.shadowAttenuation * lerp(1, ao, 0.35) + SampleSH(half3(0, 1, 0)) * ao;
                #if defined(_ADDITIONAL_LIGHTS)
                uint count = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(count)
                    Light l = GetAdditionalLight(lightIndex, IN.positionWS);
                    light += l.color * l.distanceAttenuation * saturate(l.direction.y * 0.7 + 0.3);
                LIGHT_LOOP_END
                #endif
                half3 lit = col * light + glow + _Caustic.rgb * spec * sun.shadowAttenuation * 0.10;

                float r = length(w);
                half outside = smoothstep(_Radius - 0.5, _Radius + _EdgeFade, r);
                lit = lerp(lit, _Outer.rgb, outside * outside * (3 - 2 * outside));
                // A slightly darker band just past the border, so the playable circle stays readable.
                lit *= 1 - 0.30 * smoothstep(_Radius - 0.4, _Radius + 0.5, r);

                return half4(MixFog(lit, IN.fog), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On
            ColorMask R
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half frag () : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half4 frag () : SV_Target { return half4(0, 1, 0, 0); }
            ENDHLSL
        }
    }
}
