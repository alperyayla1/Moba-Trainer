using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// A pooled flat mesh on the ground (ring, disc, rectangle, sector) tinted through a
    /// MaterialPropertyBlock. Used by indicators, telegraphs and short-lived effects.
    /// </summary>
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public class GroundMarker : MonoBehaviour
    {
        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static readonly int FillId = Shader.PropertyToID("_Fill");

        private static readonly int ModeId = Shader.PropertyToID("_Mode");
        private static readonly int RectSizeId = Shader.PropertyToID("_RectSize");

        private MeshFilter filter;
        private MeshRenderer meshRenderer;
        private MaterialPropertyBlock mpb;
        private Color color = Color.white;
        private float fill = 1f;
        private float mode;
        private Vector4 rectSize;

        public Color Color => color;

        private void Awake()
        {
            filter = GetComponent<MeshFilter>();
            meshRenderer = GetComponent<MeshRenderer>();
            meshRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            meshRenderer.receiveShadows = false;
            mpb = new MaterialPropertyBlock();
        }

        public void Set(Mesh mesh, Vector3 position, Quaternion rotation, Vector3 scale, Color tint, float heightOffset = 0.02f)
        {
            if (filter == null) Awake();
            filter.sharedMesh = mesh;
            rectSize = Core.MeshFactory.ShapeInfo(mesh);
            position.y = heightOffset;
            transform.SetPositionAndRotation(position, rotation);
            transform.localScale = scale;
            fill = 1f;
            SetColor(tint);
        }

        public void SetMaterial(Material material)
        {
            if (meshRenderer == null) Awake();
            meshRenderer.sharedMaterial = material;
        }

        public void SetSortingOrder(int order)
        {
            if (meshRenderer == null) Awake();
            meshRenderer.sortingOrder = order;
        }

        public void SetColor(Color tint)
        {
            color = tint;
            Apply();
        }

        /// <summary>0..1 fill progress for telegraph materials (ignored by plain unlit).</summary>
        public void SetFill(float value)
        {
            fill = value;
            Apply();
        }

        /// <summary>Which picture the SpellFx material draws (ignored by the other materials).</summary>
        public void SetMode(float value)
        {
            mode = value;
            Apply();
        }

        private void Apply()
        {
            if (meshRenderer == null) Awake();
            meshRenderer.GetPropertyBlock(mpb);
            mpb.SetColor(ColorId, color);
            mpb.SetFloat(FillId, fill);
            mpb.SetFloat(ModeId, mode);
            mpb.SetVector(RectSizeId, rectSize);
            meshRenderer.SetPropertyBlock(mpb);
        }
    }
}
