* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : current_mirror_ota
* Source  : ALIGN analog layout examples
* File    : current_mirror_ota\current_mirror_ota.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 12
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param m17_L=0.15 m17_W=50 m17_Nf=4
.param m16_L=0.15 m16_W=35.7 m16_Nf=2
.param m15_L=0.15 m15_W=50 m15_Nf=4
.param m14_L=0.15 m14_W=35.7 m14_Nf=2
.param m11_L=0.15 m11_W=85.7 m11_Nf=2
.param m10_L=0.15 m10_W=85.7 m10_Nf=2
.param m21_L=0.15 m21_W=71.45 m21_Nf=6
.param m20_L=0.15 m20_W=71.45 m20_Nf=24
.param m20s_L=0.15 m20s_W=71.45 m20s_Nf=24
.param m19_L=0.15 m19_W=71.45 m19_Nf=6
.param m18_L=0.15 m18_W=71.45 m18_Nf=24
.param m18s_L=0.15 m18s_W=71.45 m18s_Nf=24


* --- CIRCUIT DEFINITION ---
.subckt current_mirror_ota id vinn vinp VSSA VDDA voutp vbiasnd
Xm17 net16 vinn net24 VSSA sky130_fd_pr__nfet_01v8 L={m17_L} W={m17_W} nf={m17_Nf}
Xm16 net24 id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m16_L} W={m16_W} nf={m16_Nf}
Xm15 net27 vinp net24 VSSA sky130_fd_pr__nfet_01v8 L={m15_L} W={m15_W} nf={m15_Nf}
Xm14 id id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m14_L} W={m14_W} nf={m14_Nf}
Xm11 vbiasnd vbiasnd VSSA VSSA sky130_fd_pr__nfet_01v8 L={m11_L} W={m11_W} nf={m11_Nf}
Xm10 voutp vbiasnd VSSA VSSA sky130_fd_pr__nfet_01v8 L={m10_L} W={m10_W} nf={m10_Nf}
Xm21 net16 net16 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m21_L} W={m21_W} nf={m21_Nf}
Xm20 m20stack net16 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m20_L} W={m20_W} nf={m20_Nf}
Xm20s vbiasnd net16 m20stack VDDA sky130_fd_pr__pfet_01v8 L={m20s_L} W={m20s_W} nf={m20s_Nf}
Xm19 net27 net27 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m19_L} W={m19_W} nf={m19_Nf}
Xm18 m18stack net27 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m18_L} W={m18_W} nf={m18_Nf}
Xm18s voutp net27 m18stack VDDA sky130_fd_pr__pfet_01v8 L={m18s_L} W={m18s_W} nf={m18s_Nf}
.ends current_mirror_ota
