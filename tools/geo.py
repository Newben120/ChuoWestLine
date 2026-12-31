"""Coordinates: GSI tiles / latitude-longitude -> plane rectangular zone VII (EPSG:6675) -> world.

World: +X east, +Y up, +Z south, metres. Origin (E0, N0) is next to Kasugai station; Y is the elevation (T.P.).
"""
import math

E0, N0 = -16500.0, -84000.0


def ll(X,Y): return math.degrees(math.atan(math.sinh(math.pi*(1-2*Y)))),X*360-180

# Transverse Mercator, zone VII: origin 36N 137d10mE, scale 0.9999, GRS80
a=6378137.0;f=1/298.257222101;m0=.9999;p0=math.radians(36);l0=math.radians(137+1/6)
nn=f/(2-f)
A=[1+nn**2/4+nn**4/64,-1.5*(nn-nn**3/8-nn**5/64),15/16*(nn**2-nn**4/4),-35/48*(nn**3-5/16*nn**5),315/512*nn**4,-693/1280*nn**5]
al=[0,nn/2-2/3*nn**2+5/16*nn**3+41/180*nn**4-127/288*nn**5,13/48*nn**2-3/5*nn**3+557/1440*nn**4+281/630*nn**5,61/240*nn**3-103/140*nn**4+15061/26880*nn**5,49561/161280*nn**4-179/168*nn**5,34729/80640*nn**5]
Ab=m0*a/(1+nn)*A[0];Sb=m0*a/(1+nn)*(A[0]*p0+sum(A[j]*math.sin(2*j*p0) for j in range(1,6)))
def en(la,lo):
    p=math.radians(la);l=math.radians(lo);k=2*math.sqrt(nn)/(1+nn)
    t=math.sinh(math.atanh(math.sin(p))-k*math.atanh(k*math.sin(p)));tb=math.sqrt(1+t*t)
    xi=math.atan2(t,math.cos(l-l0));et=math.atanh(math.sin(l-l0)/tb)
    N=Ab*(xi+sum(al[j]*math.sin(2*j*xi)*math.cosh(2*j*et) for j in range(1,6)))-Sb
    E=Ab*(et+sum(al[j]*math.cos(2*j*xi)*math.sinh(2*j*et) for j in range(1,6)))
    return E,N


def world(E, N):
    return E - E0, -(N - N0)
