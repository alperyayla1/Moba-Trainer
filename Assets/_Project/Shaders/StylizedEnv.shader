// Hand-painted look for the map props (rock, ruins, foliage): soft wrapped light with coloured shadows,
// painterly noise, brushed-on edge light from the vertex colours, moss on upward faces, a cool dark foot
// and wind. Vertex colour: rgb = painted tint, a = how much the wind moves it.
Shader "MobaTrainer/StylizedEnv"
{
    Properties
    {
        _BaseColor ("Colour", Color) = (1,1,1,1)
        _TopColor ("Sunlit Tint", Color) = (1.15,1.10,0.95,1)
        _ShadowColor ("Shadow Tint", Color) = (0.34,0.46,0.56,1)
        _MossColor ("Moss", Color) = (0.30,0.42,0.18,1)
        _MossAmount ("Moss Amount", Range(0,1)) = 0
        _NoiseScale ("Paint Noise Scale", Float) = 1.6
        _NoiseStrength ("Paint Noise Strength", Range(0,1)) = 0.35
        _FootFade ("Dark Foot Height", Float) = 1.2
        _FootStrength ("Dark Foot Strength", Range(0,1)) = 0.45
        _Wrap ("Light Wrap", Range(0,1)) = 0.35
        _Rim ("Rim Light", Range(0,1)) = 0.15
        _Wind ("Wind", Float) = 0
        [HDR] _Emission ("Emission", Color) = (0,0,0,1)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor; half4 _TopColor; half4 _ShadowColor; half4 _MossColor; half4 _Emission;
            float _MossAmount; float _NoiseScale; float _NoiseStrength; float _FootFade; float _FootStrength;
            float _Wrap; float _Rim; float _Wind; float _Cull;
        CBUFFER_END

        struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };

        float3 WindWS(float3 p, half weight)
        {
            float t = _Time.y;
            float gust = sin(t * 0.9 + p.x * 0.35 + p.z * 0.25) * 0.6 + 0.4;
            float2 s = float2(sin(t * 2.1 + p.x * 1.7 + p.z), cos(t * 1.7 + p.z * 1.9)) * 0.45 + float2(0.7, 0.3) * gust;
            p.xz += s * weight * _Wind;
            return p;
        }
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Varyings
            {
                float4 positionHCS : SV_POSITION; float3 positionWS : TEXCOORD0; half3 normalWS : TEXCOORD1; half4 color : COLOR; float fog : TEXCOORD2;
            };

            Varyings vert (Attributes IN)
            {
                UNITY_SETUP_INSTANCE_ID(IN);
                Varyings OUT;
                OUT.positionWS = WindWS(TransformObjectToWorld(IN.positionOS.xyz), IN.color.a);
                OUT.positionHCS = TransformWorldToHClip(OUT.positionWS);
                OUT.normalWS = TransformObjectToWorldNormal(IN.normalOS);
                OUT.color = IN.color;
                OUT.fog = ComputeFogFactor(OUT.positionHCS.z);
                return OUT;
            }

            float h31(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
            float vn3(float3 p)
            {
                float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                float4 a = float4(h31(i), h31(i + float3(1,0,0)), h31(i + float3(0,1,0)), h31(i + float3(1,1,0)));
                float4 b = float4(h31(i + float3(0,0,1)), h31(i + float3(1,0,1)), h31(i + float3(0,1,1)), h31(i + 1));
                float4 c = lerp(a, b, f.z); float2 d = lerp(c.xy, c.zw, f.y);
                return lerp(d.x, d.y, f.x);
            }

            half4 frag (Varyings IN, bool front : SV_IsFrontFace) : SV_Target
            {
                half3 n = normalize(IN.normalWS);
                float3 p = IN.positionWS;
                half paint = vn3(p * _NoiseScale) * 0.6 + vn3(p * _NoiseScale * float3(3.1, 1.6, 3.1) + 9) * 0.4;

                half3 albedo = _BaseColor.rgb * IN.color.rgb * (1 + (paint - 0.5) * 2 * _NoiseStrength);
                half moss = smoothstep(0.42, 0.74, n.y + (paint - 0.5) * 0.9) * _MossAmount;
                albedo = lerp(albedo, _MossColor.rgb * (0.70 + 0.65 * paint) * lerp(0.85, 1.15, IN.color.g), moss);
                albedo *= lerp(1 - _FootStrength, 1, saturate(p.y / max(0.01, _FootFade)));

                InputData inputData = (InputData)0;
                inputData.positionWS = p;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(IN.positionHCS);
                half ao = 1;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                ao = SampleAmbientOcclusion(inputData.normalizedScreenSpaceUV);
                #endif

                Light sun = GetMainLight(TransformWorldToShadowCoord(p));
                half ndl = saturate((dot(n, sun.direction) + _Wrap) / (1 + _Wrap));
                half lit = ndl * lerp(0.12, 1, sun.shadowAttenuation) * lerp(1, ao, 0.4);
                half3 ambient = SampleSH(n) * ao;
                half3 light = lerp(_ShadowColor.rgb * 0.55, sun.color * _TopColor.rgb, lit) * lerp(1, ao, 0.5) + ambient * 0.62;
                #if defined(_ADDITIONAL_LIGHTS)
                uint count = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(count)
                    Light l = GetAdditionalLight(lightIndex, p);
                    light += l.color * l.distanceAttenuation * saturate(dot(n, l.direction) * 0.7 + 0.3);
                LIGHT_LOOP_END
                #endif

                half3 v = normalize(GetCameraPositionWS() - p);
                half rim = pow(1 - saturate(dot(n, v)), 3) * saturate(n.y * 0.6 + 0.4) * _Rim;
                half3 col = albedo * light + sun.color * rim * lerp(0.35, 1, lit) * albedo * 2 + _Emission.rgb * IN.color.rgb;
                return half4(MixFog(col, IN.fog), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float4 vert (Attributes IN) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(IN);
                float3 ws = WindWS(TransformObjectToWorld(IN.positionOS.xyz), IN.color.a);
                float4 cs = TransformWorldToHClip(ApplyShadowBias(ws, TransformObjectToWorldNormal(IN.normalOS), _LightDirection));
                #if UNITY_REVERSED_Z
                cs.z = min(cs.z, UNITY_NEAR_CLIP_VALUE);
                #else
                cs.z = max(cs.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return cs;
            }
            half4 frag () : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            float4 vert (Attributes IN) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(IN);
                return TransformWorldToHClip(WindWS(TransformObjectToWorld(IN.positionOS.xyz), IN.color.a));
            }
            half frag () : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct V { float4 positionHCS : SV_POSITION; half3 normalWS : TEXCOORD0; };
            V vert (Attributes IN)
            {
                UNITY_SETUP_INSTANCE_ID(IN);
                V o;
                o.positionHCS = TransformWorldToHClip(WindWS(TransformObjectToWorld(IN.positionOS.xyz), IN.color.a));
                o.normalWS = TransformObjectToWorldNormal(IN.normalOS);
                return o;
            }
            half4 frag (V i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
