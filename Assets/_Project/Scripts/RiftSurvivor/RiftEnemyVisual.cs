using MobaTrainer.Gameplay;
using UnityEngine;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Reusable primitive accessories attached to the existing BuildCharacter model.</summary>
    public sealed class RiftEnemyVisual
    {
        private readonly Transform badge, crown, mantle;
        private readonly TargetDummy dummy;
        public RiftEnemyVisual(TargetDummy dummy, Material material)
        {
            this.dummy=dummy;
            Transform parent=dummy.visualRoot!=null?dummy.visualRoot.transform:dummy.transform;
            badge=Part(parent,"RiftBadge",PrimitiveType.Cube,material);
            crown=Part(parent,"RiftCrown",PrimitiveType.Sphere,material);
            mantle=Part(parent,"RiftMantle",PrimitiveType.Cylinder,material);
        }
        private static Transform Part(Transform parent,string name,PrimitiveType type,Material material)
        {
            Transform existing=parent.Find(name);
            if(existing!=null) { existing.GetComponent<Renderer>().sharedMaterial=material; return existing; }
            GameObject go=GameObject.CreatePrimitive(type); go.name=name;
            Object.Destroy(go.GetComponent<Collider>()); go.transform.SetParent(parent,false);
            go.GetComponent<Renderer>().sharedMaterial=material;
            go.GetComponent<Renderer>().shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return go.transform;
        }
        public void Set(RiftEnemyKind kind,Color color,bool elite,bool boss)
        {
            dummy.SetTint(color,.8f);
            int k=(int)kind;
            badge.localPosition=new Vector3(.65f,1.3f,0); badge.localRotation=Quaternion.Euler(0,0,k*27);
            badge.localScale=kind==RiftEnemyKind.AnchorGuard?new Vector3(.22f,1.5f,1.1f):new Vector3(.2f,.55f,.2f);
            crown.localPosition=new Vector3(0,2.7f,0); crown.localScale=Vector3.one*(boss?.65f:elite?.45f:.22f);
            mantle.localPosition=new Vector3(0,1.25f,0);
            mantle.localScale=kind==RiftEnemyKind.CoilTotem?new Vector3(1.2f,1.1f,1.2f):new Vector3(1.35f,.08f,1.35f);
            badge.gameObject.SetActive(k%2==0 || elite || boss);
            crown.gameObject.SetActive(k%2!=0 || elite || boss);
            mantle.gameObject.SetActive(kind==RiftEnemyKind.CoilTotem || kind==RiftEnemyKind.DawnMender || kind==RiftEnemyKind.StormWarden || boss);
            var block=new MaterialPropertyBlock(); block.SetColor("_BaseColor",color); block.SetColor("_Color",color);
            foreach(Transform part in new[]{badge,crown,mantle}) part.GetComponent<Renderer>().SetPropertyBlock(block);
        }
    }
}
