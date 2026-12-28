"""Small reader for Tripo's glb files: mesh, uv, textures, joints and weights. Blender space, faces -Y."""
import json, struct, os, numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def load(path, texdir):
    d=open(path,"rb").read(); n=struct.unpack("<I",d[12:16])[0]; j=json.loads(d[20:20+n]); b=d[20+n+8:]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; t=np.dtype(CT[a["componentType"]]); c=NC[a["type"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); st=v.get("byteStride",0) or t.itemsize*c
        r=np.frombuffer(b,np.uint8,count=st*(a["count"]-1)+t.itemsize*c,offset=o); r=np.lib.stride_tricks.as_strided(r,(a["count"],t.itemsize*c),(st,1)).copy(); r=r.view(t).reshape(a["count"],c)
        return r/np.iinfo(t).max if a.get("normalized") else r
    def loc(nd):
        if "matrix" in nd: return np.array(nd["matrix"],float).reshape(4,4).T
        x,y,z,w=nd.get("rotation",[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        M=np.eye(4); M[:3,:3]=R*np.array(nd.get("scale",[1,1,1])); M[:3,3]=nd.get("translation",[0,0,0]); return M
    N=j["nodes"]; W=[None]*len(N); par=[-1]*len(N)
    def walk(i,M,p):
        W[i]=M@loc(N[i]); par[i]=p
        for c in N[i].get("children",[]): walk(c,W[i],i)
    for r in j["scenes"][j.get("scene",0)]["nodes"]: walk(r,np.eye(4),-1)
    p=j["meshes"][0]["primitives"][0]; A=p["attributes"]; v=acc(A["POSITION"]).astype(float); no=acc(A["NORMAL"]).astype(float); uv=acc(A["TEXCOORD_0"]).astype(float); f=acc(p["indices"]).reshape(-1,3).astype(int)
    sk=j["skins"][0]; J=sk["joints"]; ib=acc(sk["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1); ji=acc(A["JOINTS_0"]).astype(int); jw=acc(A["WEIGHTS_0"]).astype(float)
    bind=np.linalg.inv(ib)                                                               # joint matrices the mesh was bound with
    C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); tex={}
    os.makedirs(texdir,exist_ok=True); m=j["materials"][0]; pb=m.get("pbrMetallicRoughness",{})
    for k,t in (("base",pb.get("baseColorTexture")),("mr",pb.get("metallicRoughnessTexture")),("normal",m.get("normalTexture")),("emit",m.get("emissiveTexture"))):
        if t is None: continue
        im=j["images"][j["textures"][t["index"]]["source"]]; bv=j["bufferViews"][im["bufferView"]]; q=os.path.join(texdir,k+(".jpg" if "jp" in im["mimeType"] else "."+im["mimeType"].split("/")[1])); open(q,"wb").write(b[bv.get("byteOffset",0):bv.get("byteOffset",0)+bv["byteLength"]]); tex[k]=q
    names=[N[i].get("name",str(i)) for i in J]; pos={i:k for k,i in enumerate(J)}; parent=[pos.get(par[i],-1) for i in J]
    return dict(v=v@C.T,n=no@C.T,uv=uv,f=f,names=names,parent=parent,head=bind[:,:3,3]@C.T,ji=ji,jw=jw,tex=tex,json=j)
