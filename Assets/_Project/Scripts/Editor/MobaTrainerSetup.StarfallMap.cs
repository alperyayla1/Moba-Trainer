using System.Collections.Generic;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using UnityEditor;
using UnityEngine;

namespace MobaTrainer.EditorTools
{
    /// <summary>The map of Starfall Circuit (see EnableStarfallCircuit).</summary>
    public static partial class MobaTrainerSetup
    {
        /// <summary>Starfall's Astral Foundry: 52 radius, 14 blockers and shared instanced primitives.</summary>
        private static MapVariant BuildStarfallMap(Transform arenaRoot, Light sun)
        {
            var root = new GameObject("AstralFoundry"); root.transform.SetParent(arenaRoot, false);
            Shader lit = FindShader("Universal Render Pipeline/Lit");
            Material stone = LitMat("AstralStone", lit, 0x29354A, .2f);
            Material metal = LitMat("AstralMetal", lit, 0x51627B, .45f);
            Material glow = LitMat("AstralCrystal", lit, 0x38BFC5, .35f);
            glow.EnableKeyword("_EMISSION"); glow.SetColor("_EmissionColor", Palette.Hex(0x38BFC5) * 1.2f);
            EditorUtility.SetDirty(glow);
            NewMeshObject("FoundryFloor", root.transform, SaveMesh("AstralFloor", MeshFactory.FloorDisc(68f)), stone);
            var circles = new List<Vector4>();
            for (int i = 0; i < 14; i++)
            {
                float angle = i * Mathf.PI * 2f / 14f;
                float radius = i % 2 == 0 ? 20f : 35f;
                Vector3 at = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle)) * radius;
                var plinth = NewPrimitive(PrimitiveType.Cylinder, "RelayPlinth", root.transform, metal);
                plinth.transform.localPosition = at + Vector3.up * .35f;
                plinth.transform.localScale = new Vector3(3, .35f, 3);
                var crystal = NewPrimitive(PrimitiveType.Cube, "RelayCrystal", root.transform, glow);
                crystal.transform.localPosition = at + Vector3.up * 1.6f;
                crystal.transform.localRotation = Quaternion.Euler(0, angle * Mathf.Rad2Deg, 25);
                crystal.transform.localScale = new Vector3(.7f, 2.4f, .7f);
                circles.Add(new Vector4(at.x, 0, at.z, 1.5f));
            }
            for (int i = 0; i < 40; i++)
            {
                float angle = i * Mathf.PI * 2 / 40;
                var rim = NewPrimitive(PrimitiveType.Cube, "BoundaryBeacon", root.transform, i % 5 == 0 ? glow : metal);
                rim.transform.localPosition = new Vector3(Mathf.Cos(angle) * 52.5f, .3f, Mathf.Sin(angle) * 52.5f);
                rim.transform.localRotation = Quaternion.Euler(0, -angle * Mathf.Rad2Deg, 0);
                rim.transform.localScale = new Vector3(.35f, .6f, 3f);
            }
            var holder = new GameObject("StarfallMapSwitch"); holder.transform.SetParent(arenaRoot,false);
            var variant = holder.AddComponent<MapVariant>(); variant.root = root; variant.circles = circles.ToArray();
            variant.arenaRadiusOverride = 52f; variant.pathCellSizeOverride = .8f;
            var hide = new List<GameObject>();
            foreach (string path in new[] { "Floor", "Environment", "Motes" })
            { Transform child = arenaRoot.Find(path); if (child != null) hide.Add(child.gameObject); }
            variant.hide = hide.ToArray(); variant.sun = sun; variant.sunColor = Palette.Hex(0xC1DBFF); variant.sunIntensity = 1.05f;
            variant.ambientSky = Palette.Hex(0x657DA4); variant.ambientEquator = Palette.Hex(0x354357); variant.ambientGround = Palette.Hex(0x172130);
            variant.fogColor = variant.cameraBackground = Palette.Hex(0x101B2B); variant.fogDensity = .005f;
            root.SetActive(false); return variant;
        }
    }
}
