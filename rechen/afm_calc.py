"""AFM 20-Pax: Rotor-Nachweis (exakte Lame-Losung, nu=0.3) + Ku.
Geometrie: a=110mm (Magneten Innen), b=125mm (Magneten außen), L_rotor=60mm,
rho=7500, NdFeB Zugzul. 35MPa, Bandzugzul. 450MPa, n=12500/15000,
P=100/55kW, eta=0.96, Wasser 5L/min. Verif.: Vollkoerper-Limit + Bilanz-Residual.
"""
import math
a,b=0.110,0.125; rho,nu=7500.0,0.30
def lame(n):
    w=2.0*math.pi*n/60.0
    K=(3+nu)*rho*w*w/8.0; K2=(1+3*nu)*rho*w*w/8.0
    B=K*a*a*b*b; A=K*(a*a+b*b)
    st=lambda r: A+B/r/r-K2*r*r
    sr=lambda r: A-B/r/r-K*r*r
    r=0.5*(a+b)
    res=abs((2*B/r**3-2*K*r)+(sr(r)-st(r))/r+rho*w*w*r)
    F=rho*w*w*2*math.pi*0.06*(b**3-a**3)/3.0
    return w,st(a),st(b),F,res
sig_m_zul=35e6
sig_b_zul=450e6
for n in (12500.0,15000.0):
    w,sti,stb,F,res=lame(n)
    stmax=max(sti,stb)
    print(f"n={n:.0f} | w={w:.0f} rad/s | st_in={sti/1e6:.1f} MPa | "
          f"st_out={stb/1e6:.1f} MPa | Stmax={stmax/1e6:.1f} MPa | "
          f"Fs_mag={sig_m_zul/stmax:.2f} | Kraft={F/1e3:.1f} kN | "
          f"res={res:.1e} Pa")
print("Band-Dicke t=F/(pi*L*sigzul):")
for n in (12500.0,15000.0):
    w,sti,stb,F,res=lame(n)
    t=F/(math.pi*0.06*sig_b_zul)
    print(f"  n={n:.0f}: t={t*1e3:.2f} mm")
# --- Bandage (Formel nach cae_orchestrator/ema_axial.py: t=F/(2*pi*s*sigzul)) ---
print("\nBandage (sigma_zul Stahl 450 MPa):")
s=0.060
for n in (12500.0,15000.0):
    w,sti,stb,F,res=lame(n)
    t=F/(2.0*math.pi*s*sig_b_zul)
    print(f"  n={n:.0f}: F={F/1e3:.0f} kN, t_Band={t*1e3:.1f} mm")
v=lambda n,nz: n/math.sqrt(nz)
print(f"  n_zul (Sf=1 am Magnet): {v(12500,192.9)} "
      f"-> bei 12500: S_f=0.18, bei 15000: S_f=0.13")
sig_zen=rho*(2*math.pi*12500/60)**2*(0.5*(a+b))**2
print(f"  duennring sigma_zen ~ {sig_zen/1e6:.0f} MPa (naehernd, exakt=193/278 MPa)")
m_w=5.0/60.0*1.0  # 5 L/min Kuhlwasser (Wasser ~1 kg/L) [kg/s]
cp=4180.0
UA=m_w*cp
dPp=100e3*(1/0.96-1); dPc=55e3*(1/0.96-1)
print("\nKuehlung (BZ-Produktwasser):")
for lab,Q in (("peak",dPp),("cont",dPc)):
    dT=Q/UA
    print(f"  {lab}: Q={Q/1e3:.1f} kW  dT={dT:.1f} K  "
          f"T_end={45+dT:.1f} degC (Einlass 45 degC)")
