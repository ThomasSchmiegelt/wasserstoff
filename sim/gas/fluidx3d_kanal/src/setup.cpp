#include "setup.hpp"
#include <fstream>
// ALTERED SOURCE VERSION of FluidX3D (ProjectPhysX), licence notice retained (LICENSE.md, HERKUNFT.txt).
// ERZEUGT von wasserstoff/sim/gas/kanal_thermisch.py — Einzelkanal 1 x 0,4 mm bei realer Re, thermischer Einlauf.
// x = Stroemung, y = Kanalbreite, z = Tiefe (z = Nz-1 : GDL-Seite). Waende TYPE_S, wandnahe Fluidlage TYPE_T.
static void marke(const string& s) { std::cout << "\nFX3D_STAGE:" << s << "\n" << std::flush; }
static inline float tl(float t_C) { return 1.0f + (t_C - 75.0f)/50.0f; }
void main_setup() {
	const uint Nx = 2400u, Ny = 82u, Nz = 34u;
	const float nu = 0.0078643f, alpha = 0.0110765f, U = 0.05000f;
	const ulong SCHRITTE = 120000ull;
	const string AUS = "/home/cae/hermes/wasserstoff/sim/gas/laeufe/kanal_re291";
	LBM lbm(Nx, Ny, Nz, nu, 0.0f, 0.0f, 0.0f, 0.0f, alpha, 0.0f);
	parallel_for(lbm.get_N(), [&](ulong n) { uint x=0u, y=0u, z=0u; lbm.coordinates(n, x, y, z);
		if(y==0u || y==Ny-1u || z==0u || z==Nz-1u) { lbm.flags[n] = TYPE_S; return; }
		lbm.rho[n] = 1.0f + 0.044373f*(1.0f - (float)x/(float)(Nx-1u));
		if(x==0u) { lbm.flags[n] = TYPE_E|TYPE_T; lbm.u.x[n] = U; lbm.T[n] = tl(70.00f); return; }
		if(x==Nx-1u) { lbm.flags[n] = TYPE_E; lbm.u.x[n] = U; lbm.rho[n] = 1.0f; return; }
		lbm.u.x[n] = U; lbm.T[n] = tl(70.00f);
		const bool gdl = (z==Nz-2u), bpp = (y==1u || y==Ny-2u || z==1u);
		if(x>=80u && (gdl || bpp)) { lbm.flags[n] = TYPE_T; lbm.T[n] = tl(gdl ? 83.00f : 80.00f); }
	});
	marke("Kanal gesetzt");
	lbm.run(0u);
	for(ulong t=0ull; t<SCHRITTE; t+=500ull) { lbm.run(500ull);
		lbm.u.read_from_device(); lbm.T.read_from_device(); const ulong nc = lbm.index(Nx/2u, Ny/2u, Nz/2u);
		std::cout << "\nFX3D_STEP:" << t+500ull << "/" << SCHRITTE << " u=" << lbm.u.x[nc] << " T=" << lbm.T[nc] << "\n" << std::flush;
		if(!(lbm.u.x[nc]==lbm.u.x[nc])) { marke("DIVERGIERT"); break; } }
	lbm.u.read_from_device(); lbm.T.read_from_device(); lbm.rho.read_from_device();
	std::ofstream f(AUS + "/kanal.csv");
	f << "x,u_mittel,T_misch_lbm,T_misch_kern_lbm,rho_mittel\n";   // kern: ohne TYPE_T-Lage
	for(uint x=1u; x<Nx-1u; x++) {
		double su=0, sut=0, suk=0, sutk=0, sr=0; uint c=0u;
		for(uint y=1u; y<Ny-1u; y++) for(uint z=1u; z<Nz-1u; z++) { const ulong n = lbm.index(x, y, z);
			su += lbm.u.x[n]; sut += lbm.u.x[n]*lbm.T[n]; sr += lbm.rho[n]; c++;
			if(!(lbm.flags[n]&TYPE_T)) { suk += lbm.u.x[n]; sutk += lbm.u.x[n]*lbm.T[n]; } }
		f << x << "," << su/c << "," << sut/su << "," << sutk/suk << "," << sr/c << "\n";
	}
	f.close();
	std::ofstream q(AUS + "/querschnitt.csv");     // u und T im Querschnitt bei x = 3/4 Nx
	for(uint z=0u; z<Nz; z++) { for(uint y=0u; y<Ny; y++) { const ulong n = lbm.index(3u*Nx/4u, y, z);
		q << lbm.u.x[n] << " " << lbm.T[n] << (y+1u<Ny ? " " : ""); } q << "\n"; }
	q.close();
	std::cout << "\nFX3D_DONE\n" << std::flush; exit(0);
}
