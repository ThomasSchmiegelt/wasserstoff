#include "setup.hpp"
#include <fstream>

// ─────────────────────────────────────────────────────────────────────────────
// ALTERED SOURCE VERSION of FluidX3D (ProjectPhysX).
// Original: https://github.com/ProjectPhysX/FluidX3D — licence notice retained,
// see LICENSE.md and HERKUNFT.txt next to this tree.
//
// ERZEUGT von wasserstoff/sim/gas/lauf_fluidx3d.py aus setup_vorlage.cpp — nicht von Hand aendern.
// Fall: video_B
//
// Kathoden-Flowfield einer PEM-Zelle (Einzelplatte, Spalt 0,4 mm):
//   x = Kanalrichtung, y = quer zu den Kanaelen, z = Tiefe (z=0: BPP-Boden, z=Nz-1: GDL-Seite).
//   Einlass-/Auslass-Manifold = TYPE_E (fester Druck), dazwischen Verteilerzone + 50 Kanaele.
//   Waende TYPE_S|TYPE_T mit Kuehlmittel-Temperaturprofil (Gleichstrom 70 -> 80 °C), GDL-Seite +3 K.
// ─────────────────────────────────────────────────────────────────────────────

static void marke(const string& s) { std::cout << "\nFX3D_STAGE:" << s << "\n" << std::flush; }

// Geometrie in mm (Plattenkoordinaten, Ursprung Plattenmitte)
static const float DX = 0.100000f;            // mm je Zelle
static const float X0 = -182.0000f, Y0 = -62.0000f;  // Ecke des Gitters
static const int   NK = 50;          // Kanaele
static const float KB = 1.0000f, KS = 1.0000f, AX = 280.0000f, AY = 100.0000f;
// Manifold-Loecher und Verteilerzonen: (x0,x1,y0,y1)
static const float EIN_LOCH[4] = { -180.0000f, -150.0000f, 20.0000f, 60.0000f };
static const float EIN_ZONE[4] = { -150.0000f, -140.0000f, -50.0000f, 60.0000f };
static const float AUS_LOCH[4] = { 150.0000f, 180.0000f, -60.0000f, -20.0000f };
static const float AUS_ZONE[4] = { 140.0000f, 150.0000f, -60.0000f, 50.0000f };

static inline bool in(const float* r, float x, float y) { return x>=r[0] && x<r[1] && y>=r[2] && y<r[3]; }
static inline bool kanal(float x, float y) {
	if(x<-0.5f*AX || x>=0.5f*AX) return false;
	const float yy = y + 0.5f*AY;               // 0..AY
	if(yy<0.0f || yy>=AY) return false;
	const float p = fmod(yy, KB+KS);            // Teilung: halber Steg | Kanal | halber Steg
	return p>=0.5f*KS && p<0.5f*KS+KB;
}
static inline float t_bpp(float x) {          // Kuehlmittel-Gleichstrom 70 -> 80 °C ueber die aktive Laenge
	float s = (x + 0.5f*AX)/AX; s = s<0.0f ? 0.0f : (s>1.0f ? 1.0f : s);
	return 70.000f + (80.000f - 70.000f)*s;
}
static inline float tl(float t_C) { return 1.0f + (t_C - 75.0f)/50.0f; }   // °C -> LBM-Temperatur

void main_setup() { // benoetigt: FP16S, TRT, EQUILIBRIUM_BOUNDARIES, TEMPERATURE
	const uint Nx = 3640u, Ny = 1240u, Nz = 6u;
	const float nu = 0.00164705f, alpha = 0.00231978f;
	const float U_ZIEL = 0.002882;              // mittlere Kanalgeschwindigkeit (LBM)
	const float DRHO0 = 0.040000f;            // Druckdifferenz Ein-Aus (als Dichte, p = rho/3), analytischer Startwert
	float drho = 0.02f*DRHO0;                   // sanfter Start, Rampe bis REGEL_AB
	const ulong PRUEF = 2000ull, MIN_SCHRITTE = 240000ull, MAX_SCHRITTE = 240000ull;
	const string AUS = "/home/cae/hermes/wasserstoff/sim/gas/laeufe/video_B";

	LBM lbm(Nx, Ny, Nz, nu, 0.0f, 0.0f, 0.0f, 0.0f, alpha, 0.0f);
	marke("Gitter " + to_string(Nx) + "x" + to_string(Ny) + "x" + to_string(Nz) + ", nu=" + to_string(nu, 5u));

	auto xmm = [&](uint x) { return X0 + ((float)x + 0.5f)*DX; };
	auto ymm = [&](uint y) { return Y0 + ((float)y + 0.5f)*DX; };
	const float T_EIN = tl(70.000f);

	parallel_for(lbm.get_N(), [&](ulong n) { uint x=0u, y=0u, z=0u; lbm.coordinates(n, x, y, z);
		const float px = xmm(x), py = ymm(y);
		const bool rand = (z==0u || z==Nz-1u || x==0u || x==Nx-1u || y==0u || y==Ny-1u);
		const bool e_ein = in(EIN_LOCH, px, py), e_aus = in(AUS_LOCH, px, py);
		const bool fluid = in(EIN_ZONE, px, py) || in(AUS_ZONE, px, py) || kanal(px, py);
		if(!rand && (e_ein || e_aus)) {
			lbm.flags[n] = TYPE_E|TYPE_T;
			lbm.rho[n] = e_ein ? 1.0f + 0.5f*drho : 1.0f - 0.5f*drho;
			lbm.T[n] = e_ein ? T_EIN : tl(t_bpp(px));
		} else if(!rand && fluid) {
			lbm.T[n] = T_EIN;                      // Start: ganzes Gas auf Eintrittstemperatur (Test der Wandkopplung)
		} else {
			lbm.flags[n] = TYPE_S|TYPE_T;          // BPP (Boden, Stege) bzw. GDL-Seite (z = Nz-1)
			lbm.T[n] = tl(t_bpp(px) + (z==Nz-1u ? 3.000f : 0.0f));
		}
	});
	marke("Geometrie gesetzt");

	// Auswertung: Mittelgeschwindigkeit in den Kanaelen bei x = 0 (Plattenmitte)
	const uint x_mitte = (uint)((0.0f - X0)/DX);
	auto u_kanal = [&]() {
		double s = 0.0; ulong c = 0ull;
		for(uint y=1u; y<Ny-1u; y++) for(uint z=1u; z<Nz-1u; z++) {
			const ulong n = lbm.index(x_mitte, y, z);
			if(!(lbm.flags[n]&(TYPE_S|TYPE_E))) { s += lbm.u.x[n]; c++; }
		}
		return c ? s/(double)c : 0.0;
	};
	auto t_misch = [&](uint xi) {   // Mischtemperatur (u-gewichtet) ueber den Querschnitt bei xi
		double s = 0.0, w = 0.0;
		for(uint y=1u; y<Ny-1u; y++) for(uint z=1u; z<Nz-1u; z++) {
			const ulong n = lbm.index(xi, y, z);
			if(!(lbm.flags[n]&(TYPE_S|TYPE_E))) { s += (double)lbm.u.x[n]*lbm.T[n]; w += lbm.u.x[n]; }
		}
		return w!=0.0 ? 75.0 + 50.0*(s/w - 1.0) : 0.0;
	};
	auto setze_drho = [&]() {
		lbm.rho.read_from_device();
		for(ulong n=0ull; n<lbm.get_N(); n++) if(lbm.flags[n]&TYPE_E) {
			uint x=0u, y=0u, z=0u; lbm.coordinates(n, x, y, z);
			lbm.rho[n] = in(EIN_LOCH, xmm(x), ymm(y)) ? 1.0f + 0.5f*drho : 1.0f - 0.5f*drho;
		}
		lbm.rho.write_to_device();
	};
	const uint x_aus = (uint)((0.5f*AX - 1.0f - X0)/DX);

	std::ofstream zr(AUS + "/zeitreihe.csv");
	zr << "schritt,drho,u_kanal,t_misch_aus_C\n";
	lbm.run(0u);
	ulong t = 0ull; double u_alt = 0.0, t_alt = 0.0; uint ruhig = 0u; bool divergiert = false;
	while(t < MAX_SCHRITTE) {
		lbm.run(PRUEF); t += PRUEF;
		lbm.u.read_from_device(); lbm.T.read_from_device();
		if(4000ull > 0ull && t % 4000ull == 0ull) {   // Videobild: tiefenintegriertes |u|, jede 4. Zelle (float32)
			vector<float> b; b.reserve((Nx/4u)*(Ny/4u));
			for(uint y=0u; y+4u<=Ny; y+=4u) for(uint x=0u; x+4u<=Nx; x+=4u) { float s = 0.0f;
				for(uint z=1u; z<Nz-1u; z++) { const ulong n = lbm.index(x+1u, y+1u, z); if(!(lbm.flags[n]&(TYPE_S|TYPE_E))) s += sqrt(sq(lbm.u.x[n])+sq(lbm.u.y[n])); }
				b.push_back(s); }
			std::ofstream fb(AUS + "/bild_" + to_string(t) + ".bin", std::ios::binary); fb.write((const char*)b.data(), b.size()*sizeof(float));
		}
		const double um = u_kanal(), tm = t_misch(x_aus);
		zr << t << "," << drho << "," << um << "," << tm << "\n" << std::flush;
		std::cout << "\nFX3D_STEP:" << t << "/" << MAX_SCHRITTE << " u=" << um << " drho=" << drho << " T_aus=" << tm << "\n" << std::flush;
		if(!(um==um) || fabs(um) > 0.3) { marke("DIVERGIERT"); divergiert = true; break; }
		if(t < 20000ull) { drho = DRHO0*fmax(0.02f, (float)t/(float)20000ull); setze_drho(); }
		else if(false && um > 1e-6) {       // Druckregelung auf Soll-Kanalgeschwindigkeit
			float k = (float)pow(U_ZIEL/um, 0.8); k = fmin(fmax(k, 0.6f), 1.6f);
			if(fabs(k-1.0f) > 0.002f) { drho *= k; setze_drho(); }
		}
		const bool still = fabs(um-u_alt) < 2e-4*fabs(um) && fabs(tm-t_alt) < 0.01 && (!false || fabs(um/U_ZIEL-1.0) < 0.01);
		ruhig = still ? ruhig+1u : 0u;
		u_alt = um; t_alt = tm;
		if(t >= MIN_SCHRITTE && ruhig >= 3u) { marke("KONVERGIERT"); break; }
	}
	zr.close();

	// Tiefenintegrierte Felder (Nx*Ny float32, x schnell): sum_z ux, sum_z uy, sum_z ux*T, mittel rho, mittel T
	lbm.u.read_from_device(); lbm.T.read_from_device(); lbm.rho.read_from_device();
	const ulong NXY = (ulong)Nx*(ulong)Ny;
	vector<float> qx(NXY, 0.0f), qy(NXY, 0.0f), qt(NXY, 0.0f), rh(NXY, 0.0f), tt(NXY, 0.0f), fl(NXY, 0.0f);
	for(uint y=0u; y<Ny; y++) for(uint x=0u; x<Nx; x++) {
		const ulong k = (ulong)y*Nx + x; uint c = 0u;
		for(uint z=1u; z<Nz-1u; z++) {
			const ulong n = lbm.index(x, y, z);
			if(lbm.flags[n]&TYPE_S) continue;
			qx[k] += lbm.u.x[n]; qy[k] += lbm.u.y[n]; qt[k] += lbm.u.x[n]*lbm.T[n];
			rh[k] += lbm.rho[n]; tt[k] += lbm.T[n]; c++;
		}
		if(c) { rh[k] /= (float)c; tt[k] /= (float)c; fl[k] = (lbm.flags[lbm.index(x, y, Nz/2u)]&TYPE_E) ? 2.0f : 1.0f; }
	}
	auto schreibe = [&](const string& name, const vector<float>& v) {
		std::ofstream f(AUS + "/" + name, std::ios::binary); f.write((const char*)v.data(), v.size()*sizeof(float)); };
	schreibe("qx.bin", qx); schreibe("qy.bin", qy); schreibe("qt.bin", qt);
	schreibe("rho.bin", rh); schreibe("T.bin", tt); schreibe("fluid.bin", fl);
	std::ofstream k(AUS + "/kennwerte_lbm.json");
	k << "{\"schritte\": " << t << ", \"drho\": " << drho << ", \"u_kanal\": " << u_kanal()
	  << ", \"t_misch_aus_C\": " << t_misch(x_aus) << ", \"divergiert\": " << (divergiert ? "true" : "false")
	  << ", \"Nx\": " << Nx << ", \"Ny\": " << Ny << ", \"Nz\": " << Nz << "}\n";
	k.close();
	std::cout << "\nFX3D_DONE\n" << std::flush;
	exit(0);
}
