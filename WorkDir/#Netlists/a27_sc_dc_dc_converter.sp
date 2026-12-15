* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : sc_dc_dc_converter
* Source  : ALIGN analog layout examples
* File    : sc_dc_dc_converter\sc_dc_dc_converter.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 7
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8
*   Passives     : 0 resistors, 2 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_c1_L=22.365 cap_c1_W=22.365
.param cap_c0_L=22.365 cap_c0_W=22.365
.param m8_L=0.15 m8_Nf=832
.param m7_L=0.15 m7_Nf=832
.param m6_L=0.15 m6_Nf=832
.param m5_L=0.15 m5_Nf=832
.param m4_L=0.15 m4_Nf=832
.param m3_L=0.15 m3_Nf=832
.param m0_L=0.15 m0_Nf=832


* --- CIRCUIT DEFINITION ---
.subckt sc_dc_dc_converter phi1 phi2 vout vin VSSA
Xm8 vout phi1 net7 VSSA sky130_fd_pr__nfet_01v8 L={m8_L} W=349.44 nf={m8_Nf}
Xm7 net7 phi2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={m7_L} W=349.44 nf={m7_Nf}
Xm6 vout phi2 net8 VSSA sky130_fd_pr__nfet_01v8 L={m6_L} W=349.44 nf={m6_Nf}
Xm5 net9 phi1 net8 VSSA sky130_fd_pr__nfet_01v8 L={m5_L} W=349.44 nf={m5_Nf}
Xm4 net9 phi2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={m4_L} W=349.44 nf={m4_Nf}
Xm3 vout phi2 net10 VSSA sky130_fd_pr__nfet_01v8 L={m3_L} W=349.44 nf={m3_Nf}
Xm0 net10 phi1 vin VSSA sky130_fd_pr__nfet_01v8 L={m0_L} W=349.44 nf={m0_Nf}
Xc1 net8 net7 sky130_fd_pr__cap_mim_m3_1 W={cap_c1_W} L={cap_c1_L} MF=1 m=1
Xc0 net10 net9 sky130_fd_pr__cap_mim_m3_1 W={cap_c0_W} L={cap_c0_L} MF=1 m=1
.ends sc_dc_dc_converter
