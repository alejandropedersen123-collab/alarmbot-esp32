"""Alarmbot ESP32 geometry in millimeters, with each part oriented for printing.
Use Python 3.12 and the packages pinned in requirements.txt.
X points to the robot's right, the sensor faces -Y, and Z points up.
"""
from pathlib import Path
import math, csv, json, zipfile, sys, itertools
import numpy as np
import manifold3d as md
import trimesh as tm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "STL"
OUT.mkdir(exist_ok=True)
M, C = md.Manifold, md.CrossSection
BOTH = (-1, 1)
# Interface dimensions. Check your parts before adjusting the model.
MOTOR = (22.8,12.2)     # Servo housing without tabs
JUEGO = 0.4              # Clearance on each side
PASO = 28.0              # Mounting hole pitch
EJE = 5.7                # Shaft offset from case center
BRAZO = 14.5             # Tab plane to outer horn face
PACK = (74,40,21)        # Protected 2S pack envelope
SONAR = 26.0             # Transducer pitch
LED = 37.0               # LED ring board diameter
FRENTE, TRASERA = 59, 31
PALETA = dict(charcoal="292932",graphite="40414d",white="ebeff5",silver="a3a9b5",
              ice="70f7ff",blue="0099fc",black="171821",metal="757986",pcb="187976",
              copper="d4944c",battery="426493",rubber="1d1d26",green="68b282",yellow="fadc31",purple="4a3e78")
piezas, escena, hardware = {}, [], []
def mov(a,x=0,y=0,z=0): return a.translate((x,y,z))
def rot(a,x=0,y=0,z=0): return a.rotate((x,y,z))
def ref(a,x=1,y=1):
    if x<0: a=a.mirror((1,0,0))
    if y<0: a=a.mirror((0,1,0))
    return a
def juntar(*a): return M.batch_boolean(a,md.OpType.Add)
def hull(*a): return M.batch_hull(a)
def caja(x,y,z,w,d,h):
    return mov(M.cube((w,d,h),True),x,y,z+h/2)
def cil(x,y,z,r,h,n=48): return mov(M.cylinder(h,r,-1,n),x,y,z)
def cy(x,y,z,r,h,n=48): return mov(rot(M.cylinder(h,r,-1,n),-90),x,y,z)
def red(w,d,r):
    r=min(r,w/2-.01,d/2-.01)
    return C.square((w-2*r,d-2*r),True).offset(r,md.JoinType.Round,2,48)
def rr(x,y,z,w,d,r,h): return mov(red(w,d,r).extrude(h),x,y,z)
def ry(x,y,z,w,h,r,d): return mov(rot(red(w,h,r).extrude(d),-90),x,y,z)
def pol(pts): return C.even_odd(np.array(pts,dtype=float))
def xy(pts,z,h): return mov(pol(pts).extrude(h),0,0,z)
def xz(pts,y,d,off=0):
    q=pol(pts)
    if off: q=q.offset(off,md.JoinType.Round,2,32)
    return mov(rot(q.extrude(d),90),0,y+d,0)
def cap(x1,y1,x2,y2,z,r,h):
    return hull(cil(x1,y1,z,r,h,28),cil(x2,y2,z,r,h,28))
def capas(rows):
    # Convex hull of rounded rectangular sections.
    return M.hull_points(np.array([(u+x,v+y,z) for x,y,z,w,d,r in rows
                                  for u,v in red(w,d,r).to_polygons()[0]]))
def alta(nombre,s,color,giro=(0,0,0),soporte="No",grupo="cuerpo",nota=""):
    s=s.simplify(.001)
    assert s.status()==md.Error.NoError and s.volume()>0, nombre
    if len(s.decompose())!=1: raise ValueError((nombre,[v.volume() for v in s.decompose()]))
    p=s.rotate(giro)
    box=p.bounding_box()
    p=mov(p,-(box[0]+box[3])/2,-(box[1]+box[4])/2,-box[2])
    piezas[nombre]=dict(p=p,s=s,color=color,grupo=grupo,sop=soporte,nota=nota,n=0)
    return nombre
def sit(nom,fn=lambda a:a,tag=""):
    o=piezas[nom]
    o["n"]+=1
    escena.append((nom+"_"+str(o["n"]),fn(o["s"]),o["color"],tag or o["grupo"]))
def real(nom,s,c="black",g="componentes"):
    hardware.append((nom,s,c,g))
def cuerpo(n,s,c,**kwargs):
    alta(n,s,c,**kwargs)
    sit(n)
def hueco(x,y,z,h):
    ancho,alto = MOTOR[0]+2*JUEGO,MOTOR[1]+2*JUEGO
    # Route the flat cable beside the tab without cutting into the pilot hole.
    a=rr(x,y,z,ancho,alto,.65,h)
    for i in BOTH: a+=rr(x+i*ancho/2,y+4.4,z,6,3.8,.65,h)
    return a
def fijaciones(x,y,z,h):
    return juntar(*[cil(x+sign*PASO/2,y,z,.85,h,28) for sign in BOTH])
def ranuras(z,h):
    return juntar(cil(0,0,z,3.8,h),
                  *[cap(sign*7.1,0,sign*12.1,0,z,1.05,h) for sign in BOTH])
def mg():
    # Body, tabs, boss and drive shaft. Mounting plane at Z=0, output toward -Z.
    s=rr(0,0,-6,*MOTOR,1,27)+rr(0,0,-2.4,32.6,12,1,2.4)
    s+=cil(EJE,0,-10.9,5.9,5.1)+cil(EJE,0,-BRAZO+1.8,3.4,BRAZO-12.5)
    return s-fijaciones(0,0,-4,6)
def palanca():
    return cap(-13,0,13,0,-BRAZO,2.4,1.8)+cil(0,0,-BRAZO,3.45,1.8)

# The electronics tray stands between the pack and the hip servos.
pares=list(itertools.product(BOTH,repeat=2))
anclajes=[(29*i,42*j) for i,j in pares]
postes=[(22*i,35.3*j) for i,j in pares]
base=rr(0,0,0,132,108,26,3.2)
for i,j in pares:
    x,y=45.5*i,34*j
    base-=hueco(x,y,-1,6)+fijaciones(x,y,-1,6)
    base-=rr(51*i,24*j,-1,12,5.4,1.6,6)
    real("MG90S_hip_%s_%s"%(i,j),mov(ref(mg(),i),x,y))
    # Round the stops and leave openings for both battery straps.
    base+=rr((PACK[0]/2+1.6)*i,13*j,3,2.2,12,1,5)
    base+=rr(25*i,(PACK[1]/2+1.6)*j,3,22,2.2,1,5)
    base-=rr(14*i,24.2*j,-1,9,2.6,.9,6)
    base-=rr(62.5*i,10*j,-1,2.4,6,.8,6)
    base-=rr(41*i,10*j,-1,2.2,6,.8,6)
    base+=rr(52*i,21.1*j,3,15,1.8,.85,3.5)
for x,y in anclajes: base-=cil(x,y,-1,1.75,6)
for x,y in postes:
    base+=cil(x,y,3,3.85,24)
    base-=cil(x,y,17,1.04,13)
for i in BOTH:
    if i==1:
        for yy in (-14,0,14): base-=cap(-6,yy,6,yy,-1,1.5,6)
    for dx in (37,45,52): base-=rr(dx*i,43,-1,5,2.5,1,6)
    for yy in (-5,4): base-=cap(i*48,yy,i*56,yy,-1,1.5,6)
    real("Buck_"+str(i),rr(52*i,0,3.8,20,39.6,1,15),"pcb")
real("Pack_2S",rr(0,0,4,*PACK[:2],4,PACK[2]),"battery")
cuerpo("01_frame",base,"charcoal")
# Ventilated electronics tray and board guides.
deck=rr(0,0,27,74,77,8,2.6)

for x,y in anclajes: deck-=cil(x,y,25,5.25,8)
for x,y in postes: deck-=cil(x,y,26,1.45,6)
for y in (-10,12):
    for x in (-19,0,19): deck-=rr(x,y,26,13,7,2,6)
def placa(s,x,y,w,d,h,n,axis=1):
    lim=rr(x,y,29.4,w+3.8,d+3.8,2,2.6)-rr(x,y,29,w+.9,d+.9,.8,5)
    lim-=caja(x,y,28,w+6,d*.48,6)+caja(x,y,28,w*.48,d+6,6)
    s+=lim
    real(n,rr(x,y,30.4,w,d,.8,1.6),"pcb")
    real(n+"_volumen",rr(x,y,32,w-1,d-1,.8,h-1.6),"black")
    return s
deck=placa(deck,0,-13.7,64,26,21,"PCA9685")
deck=placa(deck,0,16.9,55,28,12,"ESP32")

for i in BOTH:
    deck-=rr(12*i,-32,26,10,5.6,1,6)
    deck-=rr(10*i,35,26,9,4,1,6)
cuerpo("02_electronics_tray",deck,"charcoal")

# Keep both sonar openings clear below the head.
def torso(e):
    return capas([(0,0,z,w-2*e,d-2*e,r-e) for z,w,d,r in
        [(3.2-e,132,108,26),(19,132,108,26),(23,130,106,28),(31.8+e*.2,116,103,39)]])
ext=torso(0)
faja=ext-torso(2.15)
for x,y in anclajes:
    faja+=cil(x,y,3.2,4.52,28.6)
    faja+=caja(x,math.copysign(47.6,y),3.2,6,10.5,28.6)^ext
    faja-=cil(x,y,1,1.75,35)
for i in BOTH:
    faja-=ry(i*16.5,48,14.4,13.3,8.3,.55,10)
    real("Switch_"+str(i),ry(i*16.5,43,14.4,12.9,7.9,.4,13))
    for k in range(4):
        faja-=mov(rot(caja(0,0,-5,13,2.45,10),x=-29),i*65,-10.5+7*k,14)
    # Angled grooves in the lower front panel.
    faja-=ref(xz([(32,4),(43,23),(44.5,23),(33.5,4)],-55,3.5),i)
faja+=cy(0,46.8,14.4,9.1,6)-cy(0,45,14.4,7.8,8)
for x in (-4,0,4): faja-=ry(x,51,14.4,2,9 if x==0 else 6,.86,6)
real("Piezo",cy(0,47,14.4,7.4,4.2))
faja+=ry(0,-53.8,16,49,24.6,4,13.1)
faja-=ry(0,-41.8,16,46.6,21.5,1.1,4)
faja-=caja(0,-41,3,15,4,6)
for i in BOTH:
    u=SONAR*i/2
    faja-=cy(u,-56,16,8.8,18)
    faja-=cy(u,-55,16,10.05,2)
    real("Sonar_%s"%i,cy(u,-55.3,16,8.1,13.5,64)-cy(u,-56,16,6.85,3.1,64),"graphite")
    real("Grille_%s"%i,cy(u,-53.65,16,6.75,.7,64),"black")
real("HC_SR04",ry(0,-41.8,16,45.4,20.4,1,1.6),"pcb")
cuerpo("03_torso",faja,"charcoal",soporte="At sensor, piezo and bridges",grupo="cinturon")

# Cover the straps while clearing the hip disks.
def quilla(e):
    return capas([(0,0,z,w-2*e,d-2*e,r-e) for z,w,d,r in [
        (-22+e,27,42,12),(-19+e,44,60,17),(-10,59,80,22),(-4,62,85,24),(e,59,83,22)]])
bajo=quilla(0)-quilla(2)
for i in BOTH:
    bajo+=rr(0,i*35.5,-3,28,8,2,3)
    bajo-=cap(i*7,-16,i*7,16,-24,1.6,6)
    bajo-=mov(rot(caja(0,0,-25,2.2,93,15),y=20*i),i*25,0,3)
cuerpo("26_belly",bajo,"charcoal",giro=(180,0,0),soporte="On lips",grupo="cuerpo")
# The helmet has a hollow core with curved overlay panels.
CZ=82
def esfera(e):
    a=[(0,30),(56-e,30),(57-e,32),(60-e,39),(64-e,48),(66.9-e,57),
       (68.5-e,66),(69.2-e,73)]
    a += [((69.5-e)*math.cos(t),(59.5-e)*math.sin(t)+78)
          for t in np.linspace(0,math.pi/2,36)]
    a[-1]=(0,137.5-e)
    return M.revolve(pol(a),128).scale((1,.974,1))
piel=esfera(0)
cup=(piel-esfera(1.7))^caja(0,0,31.8,160,160,118)
for x,y in anclajes:
    cup+=cil(x,y,31.8,4.55,13)
    cup+=(caja(x+.85*math.copysign(4,x),y+.85*math.copysign(6,y),31.8,7.2,12.4,13)^piel)
    cup-=cil(x,y,30,1.27,12.5)
# The front eye socket supports the white shell.
cup+=cy(0,-67.5,CZ,25.8,12,112)
cup-=cy(0,-80,CZ,23.45,28,112)
for k in range(4):
    cup-=ry(0,52,61+k*5,26-k*2.7,2.2,1.05,22)
cuerpo("04_helmet_core",cup,"graphite",soporte="Inside and under bosses",grupo="cupula")
# Cutouts expose the graphite core along the cheek and jaw seams.
libre=esfera(-.2)
ojo=cy(0,-92,CZ,27.15,60,112)
franja=rr(0,-2,121,29,69,7,30)
def frontal(w):
    return xz([(-20-w,69),(20+w,69),(48+w,147),(-48-w,147)],-95,124)
def placas_casco():
    frontal_white=(esfera(-2.75)-libre)^frontal(0)
    frontal_white-=ojo+franja
    cuerpo("05_forehead",frontal_white,"white",giro=(145,0,0),soporte="Inside curve",grupo="cupula")
    superior=(esfera(-4.2)-libre)-ojo-frontal(3.2)-franja
    superior=superior^caja(0,-25,54,170,104,96)
    lateral=xz([(22,72),(31,71),(84,102),(84,152),(19,152)],-90,121)
    medio=xz([(25,67),(32,68),(85,98),(85,72),(33,56),(19,56)],-90,121)
    inferior=xz([(25,53),(37,54),(82,68),(82,52),(35,40),(19,40)],-90,120)
    for i,nom in [(-1,"L"),(1,"R")]:
        def panel(n,forma,angulo,material):
            cuerpo(n+"_"+nom,ref(forma,i),material,giro=angulo,soporte="Inside curve",grupo="cupula")
        panel("06_temple",superior^lateral,(135,45*i,0),"white")
        panel("07_cheek",((esfera(-3.15)-libre)-ojo)^medio,(95,55*i,0),"white")
        panel("08_jaw",((esfera(-2.2)-libre)-ojo)^inferior,(70,48*i,0),"silver")
    barbilla=xz([(-23,71),(23,71),(14.8,43),(-14.8,43)],-90,57)
    for i in BOTH:
        barbilla-=ref(xz([(25,67),(32,68),(85,98),(85,72),(33,56),(19,56)],-90,121,2.1),i)
        barbilla-=ref(xz([(25,53),(37,54),(82,68),(35,40),(19,40)],-90,120,1.8),i)
    cuerpo("09_chin",((esfera(-3.15)-libre)-ojo)^barbilla,"white",
           giro=(65,0,0),soporte="Inside curve",grupo="cupula")
placas_casco()
puente=(esfera(-4.3)-libre)^rr(0,-2,121,25.5,65,6,30)
for k in range(4): puente-=rr(0,3+k*5,128,16,2.1,1,20)
cuerpo("10_crest",puente,"charcoal",giro=(180,0,0),soporte="Edge",grupo="cupula")
# Rear shell ribs flank the vent.
for i,nom in [(-1,"L"),(1,"R")]:
    f=xz([(10,93),(32,64),(35,66),(13,95)],36,50)
    cuerpo("11_rib_"+nom,ref((esfera(-2)-libre)^f,i),"charcoal",
           giro=(-90,0,0),soporte="Local",grupo="cupula")
# Insert the ring through the front before fitting the diffuser.
def torno(frente):
    return mov(rot(M.revolve(pol(frente),112),x=90),0,0,CZ)
aro=torno([(19,54),(23.16,54),(23.16,67.5),(26.55,67.5),(26.55,69.5),
           (24,72.4),(21.2,73.4),(19.65,73.4),(19.65,70),(20.55,70),(20.55,60),(19,60)])
aro+=cy(0,-58.8,CZ,19.65,4.8,96)-cy(0,-60,CZ,16.75,7,96)-caja(0,-56,CZ-21,11,8,7)
cuerpo("12_bezel",aro,"charcoal",giro=(-90,0,0),soporte="Outer lip",grupo="frente")
# Central lens and concentric light guide.
halo=torno([(13.5,68.3),(19.35,68.3),(19.35,73.6),(18.45,74.55),(16.6,74.55),
            (16.25,74.05),(15.9,74.55),(14.3,74.55),(13.5,73.9)])
lente=torno([(0,67),(18.95,67),(18.95,68.3),(13.25,68.3),(13.25,74.25),(12.3,75.2),(11,75.2),
            (10.7,74.8),(10.4,75.2),(7.7,75.65),(0,76)])
filete=torno([(20.2,73.4),(23,73.4),(22.55,74.18),(20.2,74.18)])
cuerpo("27_trim",filete,"silver",giro=(-90,0,0),grupo="frente")
cuerpo("13_halo",halo,"blue",giro=(-90,0,0),grupo="frente")
cuerpo("14_lens",lente,"ice",giro=(-90,0,0),grupo="frente")
real("LedRing",cy(0,-60.4,CZ,LED/2,1.6,80)-cy(0,-61,CZ,11.6,4,72),"pcb")
for j in range(12):
    a=math.radians(30*j)
    real("Pixel_%02d"%j,cy(15*math.cos(a),-62.2,CZ+15*math.sin(a),2.52,1.8),"ice")
# Mount the level shifter behind the eye cartridge.
tapa_ojo=cy(0,-54,CZ,22.9,2,96)
tapa_ojo+=ry(0,-52.2,CZ,21,39,2,2.6)-ry(0,-53,CZ,17.9,35.9,.7,5)
for x in BOTH: tapa_ojo-=ry(15*x,-55,CZ,6,12,2,6)
cuerpo("15_eye_back",tapa_ojo,"charcoal",giro=(90,0,0),grupo="frente")
real("Adapter",ry(0,-51.3,CZ,17,35,.7,1.6),"pcb")
real("Buffer",ry(0,-49.7,CZ,16,34,1,9.4),"black")



# Front right leg coordinates. The U axis points radially outward.
U,V,Z=68+EJE,-9-BRAZO,8
eje1=45.5+EJE
def montar(a,i,j,yaw=0):
    rumbo=FRENTE if j<0 else TRASERA
    return ref(mov(rot(a,z=-rumbo+yaw),eje1,-34),i,-j)
def rodilla(a,grados):
    return mov(rot(mov(a,-U,-V,-Z),y=grados),U,V,Z)
def lateral(a): return mov(rot(a,-90),68,-9,Z)
def tib(a): return mov(a,U,V,Z)
def bola(x,y,z,A,B,D):
    return mov(M.sphere(1,48).scale((A,B,D)),x,y,z)
# Raised hip arm with an upper cable channel.
disco=cil(0,0,-BRAZO-3.8,15.5,3.8,72)-ranuras(-21,9)
nexo=hull(rr(9.8,0,-BRAZO-3.8,5.5,17,2,3.8),rr(24,3,-21,10,26,4,10))
puente=hull(rr(22,3,-21,9,26,3,10),rr(48,4,-3.6,12,25,3,8.5))
puente-=hull(rr(19,8,-14.5,10,8,2,7),rr(49,12,1.3,12,8,2,7))
piso=rr(67,5.5,Z-10.4,48,31,4,2.9)
cuna=ry(68,-9,Z-.75,43,18.1,2.8,3.8)
cuna-=lateral(hueco(0,0,-2,8)+fijaciones(0,0,-2,8))
coxa=juntar(disco,nexo,puente,piso,cuna)
coxa-=ranuras(-26,18)+rr(0,0,-BRAZO,33.2,9,3,6)
coxa+=rr(67.5,19.8,Z-8,39,2,1,16.3)
coxa+=rr(90,5.5,Z-8,2,26,.95,16.3)
for u in (48,86.8):
    coxa+=cil(u,3,Z-8,3.25,16.3)
    coxa-=cil(u,3,Z-1,.85,14)
# Reinforce the joint and route wires to the channel.
coxa+=hull(rr(30,2,-12,6,30,2,2),rr(35,3,-8,6,30,2,2))
coxa-=hull(rr(25,9,-9.6,7,8,2,7),rr(46,12,.2,9,8,2,7))
# Rounded cover with a hollow underside.
casco=capas([(68,1,Z-11,49,40,9),(68,1,Z-7,55,45,10),
             (68,1,Z+5,55,45,10),(68,1,Z+13,52,43,10),(68,1,Z+19,46,38,12),
             (68,1,Z+23,37,29,12),(68,1,Z+25,20,17,8)])
vacio=capas([(68,1,Z-13,53,43,7),(68,1,Z+6,51,42,7),
             (68,1,Z+11,49,39,7),(68,1,Z+17,42,33,10),
             (68,1,Z+21,33,25,10),(68,1,Z+23,17,15,7)])
tapa=casco-vacio
tapa-=caja(44,4,Z-14,24,38,19)
tapa-=rr(67.5,19.8,Z-8,40,2.7,.95,17)
tapa-=cy(U,-30,Z,6,16)
for u in (48,86.8):
    tapa+=cil(u,3,Z+8.3,3.95,19)^casco
    tapa-=cil(u,3,Z+6,1.22,29)
    tapa-=cil(u,3,Z+11,2.55,24)
# Raised ribs on the cover.
for i in BOTH:
    tapa+=hull(bola(60,1+6*i,Z+24.5,2.4,2.35,1.7),
               bola(74,1+10*i,Z+23,2.4,2.35,1.65))
# Access cover for the central hip screw.
tapon=cil(0,0,-21.6,14.4,1.6,64)+cil(0,0,-20.3,14.4,2,64)
tapon-=cil(0,0,-20.3,12.9,2.5,64)
tapon-=caja(16,0,-21.9,19,32,5)
tapon-=cil(0,0,-22.3,7.8,1.3,6)
tapon=mov(tapon,0,0,14.5-BRAZO)
# The shin carries the double horn and the decorative center cap.
armadura=hull(cy(0,-10,0,18.8,10,88),cy(5,-11,-7,18.2,11,72),
              ry(21,-10,-35,26,24,7,10),ry(25,-7,-45,20,8,3,7))
armadura+=hull(cy(0,-13,0,15.8,6,80),cy(0,-11,0,18.2,6,80))
armadura+=hull(ry(19,-13,-31,22,18,6,8),ry(24,-11,-43,18,9,4,6))
# Wrap the lower shell under the servo.
armadura+=hull(ry(16,-9,-28,20,12,5,16),ry(25,-7,-41,18,13,4,21))
armadura-=cy(0,-17,0,13.3,13,80)
armadura-=cy(0,-6,0,3.8,8)
for i in BOTH: armadura-=ry(0,-6,9.6*i,2.1,7.1,1,8)
# The outer guard flares away from the shaft.
def peto(e=0):
    return capas([(x,y,z,w-2*e,d-2*e,r-e) for x,y,z,w,d,r in [
       (27.5,1,-50+e,19,24,7),(28,2,-46+e*.6,26,31,9),
       (27,2,-38,30.5,37,11),(22,4,-24,36,43,13),
       (16,3,-10,35,39,13),(13,2,-3,26,32,11),(13,1,1-e,16,19,7)]])
def proteccion():
    s=peto()-peto(2.4)
    s-=cy(0,-.8,0,29,40,80)
    s-=cy(0,-22,0,15.2,22,80)
    s-=caja(25,2,-54,16,15,5)
    s-=caja(0,-4, -10,38,13,16)
    return s
armadura+=proteccion()
# Front-facing cyan insert in the radial edge of the shin.
def cara_tibia(s): return mov(rot(s,z=90),0,1.5,-41)
armadura-=cara_tibia(ry(0,-46,0,18.3,5.5,1,8))
banda=cara_tibia(ry(0,-42.25,0,17.8,5.05,.8,4.25))
for i in BOTH:
    armadura+=hull(bola(38.7,3+7.7*i,-20,2.85,2.2,2.55),
                   bola(41.75,3+5.25*i,-29.3,2.55,2.1,2.55))
# Socket for the foot tenon.
armadura-=rr(25,2,-52,11.8,10.8,2,11.4)
aro_tibia=torno([(11.6,10),(13,10),(13,13.3),(14.8,13.3),(14.8,14.9),
                 (13.35,16.3),(11.85,16.3),(11.85,14.2),(0,14.2),(0,11.4),(11.6,11.4)])
aro_tibia=mov(aro_tibia,0,0,-CZ)
disco_silver=mov(torno([(0,14.2),(11.53,14.2),(11.53,16.4),(10.35,17.55),(0,17.9)]),0,0,-CZ)
tobX,tobY,tobZ=22,2,-70
espinilla=hull(rr(25,2,-52,14,13,3,3),rr(tobX,2,-70,18,18,5,6))
espinilla+=rr(25,2,-50,11.1,10.1,1.8,9)
espinilla+=bola(tobX,tobY,tobZ,16.7,15.8,16.5)
espinilla-=caja(28,0,-100,62,70,19)
espinilla-=cy(tobX,-19,-70,10.4,10,64)+cy(tobX,13,-70,10.4,10,64)
espinilla-=cil(tobX,2,-84,6.8,7.1)
buje=mov(torno([(0,9),(10.08,9),(10.08,13.5),(9.05,14.7),(0,15.1)]),tobX,0,-70-CZ)
suela=cil(tobX,2,-84,11.85,3,72)+cil(tobX,2,-81.5,6.5,4.2)
for k in (-6,0,6): suela-=caja(tobX+k,2,-85,2,26,1.8)

alta("18_access_cap",tapon,"graphite",grupo="pata")
for prefijo,s,col,ang in [("20_rim",aro_tibia,"white",90),("21_disk",disco_silver,"silver",-90),
                          ("22_strip",banda,"ice",90),("24_hub",buje,"silver",-90)]:
    alta(prefijo,tib(s),col,((0,90,0) if prefijo=="22_strip" else (ang,0,0)),grupo="pata",soporte="Local" if prefijo=="20_rim" else "No")
alta("25_sole",tib(suela),"rubber",grupo="pata",nota="3 mm brim")
for letra,m in (("A",1),("B",-1)):
    for n,s,col,ang,nota in [("16_coxa_",coxa,"charcoal",(0,0,0),"Under arm and cradle"),
                              ("17_knee_cover_",tapa,"white",(0,0,0),"Interior"),
                              ("19_shin_",tib(armadura),"white",(-90*m,0,0),"Under flange and socket"),
                              ("23_foot_",tib(espinilla),"black",(0,0,0),"Under sphere")]:
        alta(n+letra,ref(s,1,m),col,ang,nota,"pata")
for i,j in pares:
    clave=("R" if i>0 else "L")+("B" if j>0 else "F")
    letra="A" if i*j==-1 else "B"
    for nombre in ("16_coxa_","17_knee_cover_","19_shin_","23_foot_"):
        sit(nombre+letra,lambda a:montar(ref(a,1,-i*j),i,j),clave)
    for nombre in ("18_access_cap","20_rim","21_disk","22_strip","24_hub","25_sole"):
        sit(nombre,lambda a:montar(a,i,j),clave)
    sit("24_hub",lambda a:montar(mov(ref(a,1,-1),0,2*(V+2)),i,j),clave)
    real("Horn_1_"+clave,montar(palanca(),i,j),"metal",clave)
    real("MG90S_knee_"+clave,montar(lateral(mg()),i,j),"black",clave)
    real("Horn_2_"+clave,montar(mov(rot(rot(palanca(),z=90),x=-90),U,-9,Z),i,j),"metal",clave)



# Fit coupon with the same cutout as the frame and servo cradle.
galga=rr(0,0,0,54,46,5,3.2)
galga-=hueco(0,11,-1,6)+fijaciones(0,11,-1,6)
for i in BOTH: galga-=cil(i*SONAR/2,-10,-1,8.75,6,64)
for x,r in ((-21,1.05),(21,1.27)): galga-=cil(x,11,-1,r,6)
alta("00_fit_coupon",galga,"charcoal",grupo="prueba",nota="Optional servo, pilot hole and sonar fit test")

def malla(s):
    m=s.to_mesh()
    return tm.Trimesh(np.array(m.vert_properties[:,:3]),np.array(m.tri_verts),process=False)
def mirar_solape(lista):
    choques=[]
    for (n,a,*_),(m,b,*_) in itertools.combinations(lista,2):
        va=a.bounding_box()
        vb=b.bounding_box()
        if any(va[k]>=vb[k+3]-1e-6 or vb[k]>=va[k+3]-1e-6 for k in range(3)): continue
        v=(a^b).volume()
        if v>0.001: choques.append((n,m,round(v,5)))
    return choques
def stl():
    datos=[]
    for n,o in sorted(piezas.items()):
        ruta=OUT/(n+".stl")
        t=malla(o["p"])
        t.export(ruta)
        v=tm.load_mesh(ruta,process=True)
        dims=v.extents
        print(n,", ".join("%.1f"%x for x in dims),len(v.faces),v.is_volume,v.body_count,flush=True)
        assert v.is_volume and v.is_watertight and v.is_winding_consistent and v.body_count==1,n
        assert abs(v.volume-t.volume)<.02 and min(v.area_faces)>0,n
        color=o["color"]
        datos.append([ruta.name, o["n"] or 1,"TPU 95A" if color=="rubber" else
            "Translucent PETG" if color in ("ice","blue") else "PETG",color,
            "#"+PALETA[color],*[round(a,2) for a in dims],round(v.volume/1000,2),
            o["sop"],o["nota"]])
    with (ROOT/"inventory.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter=";",lineterminator="\n")
        writer.writerow(["STL","Quantity","Material","Color","sRGB","X_mm","Y_mm",
                        "Z_mm","solid_cm3_each","Supports","Notes"])
        writer.writerows(datos)

def presentacion():
    # Show board details in the viewer. Use the larger bounding solids
    # when checking clearances to account for connector space.
    extra=[]
    def hw(n,s,c): extra.append((n,s,c,"componentes"))
    for n,s,c,g in hardware:
        if n.startswith("Buck"):
            x=52 if n=="Buck_1" else -52
            hw(n,rr(x,0,3.8,20,39.6,1,1.6),"pcb")
            hw(n+"_inductor",rr(x,-2,5.4,11,11,1.2,6),"black")
            hw(n+"_regulator",rr(x,10,5.4,8,7,.55,2),"charcoal")
            hw(n+"_cond",cil(x,-13.1,5.4,4.1,10.6),"metal")
            hw(n+"_terminals",juntar(*[cil(x+6*i,17*j,5.4,1.4,.4) for i,j in pares]),"copper")
        elif n=="ESP32_volumen":
            hw("ESP32_shield",rr(11,16.9,32,18,16,1,3),"metal")
            hw("ESP32_USB",rr(-24,16.9,32,7,9,1,3.3)-caja(-27.68,16.9,32.65,1,7,2),"metal")
            hw("ESP32_USB_interior",caja(-27.68,16.9,32.65,.5,7,2),"black")
            hw("ESP32_micro",rr(-9,16.9,32,6,6,.45,1.1),"black")
            hw("ESP32_contacts",juntar(*[cil(2.54*k,16.9+11.8*i,32,.78,1,12)
                for k in range(-9,10) for i in BOTH]),"copper")
        elif n=="PCA9685_volumen":
            for j,col in enumerate(("charcoal","yellow","purple")):
                hw("PCA_row"+str(j),caja(1,-23+2.54*j,32,41,2.4,3),col)
            hw("PCA_conectores",juntar(*[caja(1+2.54*(k-7.5),-23+2.54*j,35,.65,.65,6)
                   for k in range(16) for j in range(3)]),"metal")
            hw("PCA_chip",caja(-4,-10,32,11,6,1.3),"black")
            hw("PCA_capacitor",cil(17,-9,32,4.2,13.2),"metal")
            hw("PCA_terminal",rr(-23,-10,32,11,8,1,9),"green")
        else: extra.append((n,s,c,g))
    return escena+extra

def glb():
    scene=tm.Scene()
    for n,a,c,g in presentacion():
        mesh=malla(a)
        mat=tm.visual.material.PBRMaterial(name=c,baseColorFactor=list(bytes.fromhex(PALETA[c]))+[255],
                                          metallicFactor=.7 if c=="metal" else .05,roughnessFactor=.48)
        if c in ("ice","blue"):
            mat.emissiveFactor=[.12,.8,1.] if c=="ice" else [.0,.18,.72]
        mesh.visual=tm.visual.TextureVisuals(material=mat)
        mesh.apply_scale(.001)
        mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        scene.add_geometry(mesh,node_name=n,geom_name=n)
    scene.export(ROOT/"Alarmbot.glb")
def recorrido():
    # By symmetry, test one leg from each pair.
    # Each stays in its own quadrant even when other legs are at different angles.
    fijos=[(n,s) for n,s,c,g in escena+hardware
           if g in ("cuerpo","cinturon","cupula","frente","componentes") and s.bounding_box()[2]<36]
    movil=juntar(coxa,tapa,tapon,lateral(mg()),palanca())
    inferior=juntar(tib(armadura),tib(aro_tibia),tib(disco_silver),tib(banda),
                    tib(espinilla),tib(buje),mov(ref(tib(buje),1,-1),0,2*(V+2)),
                    tib(suela),mov(rot(rot(palanca(),z=90),x=-90),U,-9,Z))
    muestras=0
    margen=999
    for eleva in range(0,13,2):
        pie=rodilla(inferior,-eleva)
        sol=pie^movil
        assert sol.volume()<=.001,("knee",eleva,sol.volume(),sol.bounding_box())
        for j,giro in itertools.product(BOTH,range(-14,15,2)):
            for sub in (pie,movil):
                pata=montar(sub,1,j,giro)
                box=pata.bounding_box()
                margen=min(margen,box[0],box[1] if j>0 else -box[4])
                assert margen>0,("quadrant",eleva,j,giro,box)
                for n,s in fijos:
                    b=s.bounding_box()
                    if any(box[k]>=b[k+3]-1e-6 or b[k]>=box[k+3]-1e-6 for k in range(3)): continue
                    sol=pata^s
                    assert sol.volume()<=.001,(n,eleva,j,giro,sol.volume(),sol.bounding_box())
            muestras+=1
    return dict(samples=muestras,hip_degrees=[-14,14],lift_degrees=[0,12],
                step_degrees=2,symmetry_plane_clearance_mm=round(margen,2),
                note="Rigid sampling by mirrored leg pair. Excludes fasteners, wiring, flex and dynamics.")


def validar():
    solapes=mirar_solape(escena+hardware)
    assert not solapes,solapes[:12]
    assert not mirar_solape(presentacion())
    geo=np.array([p.bounding_box() for n,p,c,g in escena+hardware])
    dim=geo[:,3:].max(0)-geo[:,:3].min(0)
    resultado=dict(STL_designs=len(piezas),printed_parts=len(escena),
                   checks="Reimported STL, watertight oriented solid, one connected body",
                   solid_volume_cm3=round(sum(p.volume() for n,p,c,g in escena)/1e3,1),
                   dimensions_XYZ_mm=dim.round(2).tolist(),overlaps_above_0_001_mm3=solapes,
                   sweep=recorrido())
    (ROOT/"validation.json").write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(resultado)
if __name__=="__main__":
    stl()
    glb()
    validar()
