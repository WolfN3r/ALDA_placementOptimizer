* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : cascode_current_mirror_ota
* Source  : ALIGN analog layout examples
* File    : cascode_current_mirror_ota\cascode_current_mirror_ota.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 20
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param m25_L=0.15 m25_W=85.7 m25_Nf=2
.param m24_L=0.15 m24_W=85.7 m24_Nf=2
.param m17_L=0.15 m17_W=57.15 m17_Nf=4
.param m16_L=0.15 m16_W=57.15 m16_Nf=2
.param m15_L=0.15 m15_W=57.15 m15_Nf=4
.param m14_L=0.15 m14_W=57.15 m14_Nf=2
.param m11_L=0.15 m11_W=57.15 m11_Nf=4
.param m10_L=0.15 m10_W=57.15 m10_Nf=4
.param m1nup_L=0.15 m1nup_W=14.3 m1nup_Nf=2
.param m1ndown_L=0.15 m1ndown_W=21.45 m1ndown_Nf=2
.param m1pup_L=0.15 m1pup_W=21.45 m1pup_Nf=2
.param m1pdown_L=0.15 m1pdown_W=21.45 m1pdown_Nf=2
.param m27_L=0.15 m27_W=71.45 m27_Nf=6
.param m26_L=0.15 m26_W=71.45 m26_Nf=6
.param m23_L=0.15 m23_W=85.7 m23_Nf=10
.param m22_L=0.15 m22_W=85.7 m22_Nf=10
.param m21_L=0.15 m21_W=21.45 m21_Nf=2
.param m20_L=0.15 m20_W=35.7 m20_Nf=2
.param m19_L=0.15 m19_W=21.45 m19_Nf=2
.param m18_L=0.15 m18_W=35.7 m18_Nf=2


* --- CIRCUIT DEFINITION ---
.subckt cascode_current_mirror_ota id vbiasn vbiasnd vbiasp vinn vinp voutp VSSA VDDA
Xm25 voutp vbiasn net034 VSSA sky130_fd_pr__nfet_01v8 L={m25_L} W={m25_W} nf={m25_Nf}
Xm24 vbiasnd vbiasn net033 VSSA sky130_fd_pr__nfet_01v8 L={m24_L} W={m24_W} nf={m24_Nf}
Xm17 net16 vinn net24 VSSA sky130_fd_pr__nfet_01v8 L={m17_L} W={m17_W} nf={m17_Nf}
Xm16 net24 id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m16_L} W={m16_W} nf={m16_Nf}
Xm15 net27 vinp net24 VSSA sky130_fd_pr__nfet_01v8 L={m15_L} W={m15_W} nf={m15_Nf}
Xm14 id id VSSA VSSA sky130_fd_pr__nfet_01v8 L={m14_L} W={m14_W} nf={m14_Nf}
Xm11 net033 vbiasnd VSSA VSSA sky130_fd_pr__nfet_01v8 L={m11_L} W={m11_W} nf={m11_Nf}
Xm10 net034 vbiasnd VSSA VSSA sky130_fd_pr__nfet_01v8 L={m10_L} W={m10_W} nf={m10_Nf}

Xm1nup vbiasn vbiasn net9b VSSA sky130_fd_pr__nfet_01v8 L={m1nup_L} W={m1nup_W} nf={m1nup_Nf}
Xm1ndown net9b net9b VSSA VSSA sky130_fd_pr__nfet_01v8 L={m1ndown_L} W={m1ndown_W} nf={m1ndown_Nf}

Xm1pup net8b net8b VDDA VDDA sky130_fd_pr__pfet_01v8 L={m1pup_L} W={m1pup_W} nf={m1pup_Nf}
Xm1pdown vbiasp vbiasp net8b VDDA sky130_fd_pr__pfet_01v8 L={m1pdown_L} W={m1pdown_W} nf={m1pdown_Nf}
Xm27 net27 vbiasp net021 VDDA sky130_fd_pr__pfet_01v8 L={m27_L} W={m27_W} nf={m27_Nf}
Xm26 net16 vbiasp net015 VDDA sky130_fd_pr__pfet_01v8 L={m26_L} W={m26_W} nf={m26_Nf}
Xm23 voutp vbiasp net024 VDDA sky130_fd_pr__pfet_01v8 L={m23_L} W={m23_W} nf={m23_Nf}
Xm22 vbiasnd vbiasp net06 VDDA sky130_fd_pr__pfet_01v8 L={m22_L} W={m22_W} nf={m22_Nf}
Xm21 net015 net16 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m21_L} W={m21_W} nf={m21_Nf}
Xm20 net06 net16 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m20_L} W={m20_W} nf={m20_Nf}
Xm19 net021 net27 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m19_L} W={m19_W} nf={m19_Nf}
Xm18 net024 net27 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m18_L} W={m18_W} nf={m18_Nf}
.ends cascode_current_mirror_ota
