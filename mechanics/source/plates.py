"""Export standard 3MF plates by color in millimeters, without printer profiles or G-code."""
import lib3mf as l
import rectpack
from generate import *
W=l.get_wrapper()
DIR=ROOT/"plates"
DIR.mkdir(exist_ok=True)
CAMA,SEPARA,MARGEN=200,13,9
def guardar(ruta,objetos):
    m=W.CreateModel()
    colores=m.AddBaseMaterialGroup()
    tabla={}
    for n,s,c in objetos:
        if c not in tabla:
            tabla[c]=colores.AddMaterial(c,W.RGBAToColor(*bytes.fromhex(PALETA[c]),255))
        mesh=m.AddMeshObject()
        mesh.SetName(n)
        a=s.to_mesh()
        mesh.SetGeometry([l.Position(tuple(p[:3])) for p in a.vert_properties.tolist()],
                         [l.Triangle(tuple(t)) for t in a.tri_verts.tolist()])
        mesh.SetObjectLevelProperty(colores.GetUniqueResourceID(),tabla[c])
        assert mesh.IsValid(),n
        m.AddBuildItem(mesh,W.GetIdentityTransform())
    m.QueryWriter("3mf").WriteToFile(str(ruta))
    lectura=W.CreateModel()
    lector=lectura.QueryReader("3mf")
    lector.SetStrictModeActive(True)
    lector.ReadFromFile(str(ruta))
    assert lectura.GetBuildItems().Count()==len(objetos)
    assert lector.GetWarningCount()==0
    print(ruta.name,len(objetos),"parts")
def placas():
    distribucion=[]
    for c in sorted(set(o["color"] for o in piezas.values())):
        cap=CAMA-2*MARGEN+SEPARA
        pack=rectpack.newPacker(rotation=True)
        for n,o in sorted(piezas.items()):
            if o["color"]!=c or o["n"]==0: continue
            b=o["p"].bounding_box()
            w,h=[math.ceil(b[k+3]-b[k]-1e-5)+SEPARA for k in (0,1)]
            for j in range(o["n"]):
                pack.add_rect(w,h,(n,j+1,w,h))
        pack.add_bin(cap,cap,count=12)
        pack.pack()
        for i,b in enumerate(pack):
            objetos=[]
            archivo=c+"_%02d.3mf"%(i+1)
            for r in b:
                n,j,w,h=r.rid
                s=piezas[n]["p"]
                if r.width!=w: s=rot(s,z=90)
                s=mov(s,MARGEN+r.x+(r.width-SEPARA)/2,MARGEN+r.y+(r.height-SEPARA)/2)
                box=s.bounding_box()
                assert min(box[0],box[1])>=MARGEN-.001
                assert max(box[3],box[4])<=CAMA-MARGEN+.001 and abs(box[2])<.001
                objetos.append((n+"_"+str(j),s,c))
                distribucion.append((archivo,n+".stl",j))
            assert not mirar_solape(objetos)
            guardar(DIR/archivo,objetos)
    assert len(distribucion)==len(escena)
    with (DIR/"contents.csv").open("w",encoding="utf-8-sig",newline="") as f:
        wr=csv.writer(f,delimiter=";",lineterminator="\n")
        wr.writerow(["Plate","File","Copy"])
        wr.writerows(distribucion)
if __name__=="__main__":
    placas()
    guardar(ROOT/"Assembly_do_not_slice.3mf",[(n,mov(s,180,180,76),c) for n,s,c,g in escena])
