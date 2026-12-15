* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : five_transistor_ota_high_frequency
* Source  : ALIGN analog layout examples
* File    : five_transistor_ota_high_frequency\five_transistor_ota_high_frequency.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 6
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param m5_M=1 m5_L=0.15 m5_W=85.7 m5_Nf=2
.param m4_L=0.15 m4_W=85.7 m4_Nf=2
.param m3_M=1 m3_L=0.15 m3_W=85.7 m3_Nf=2
.param m2_M=1 m2_L=0.15 m2_W=85.7 m2_Nf=16
.param m1_M=1 m1_L=0.15 m1_W=85.7 m1_Nf=40
.param m0_M=1 m0_L=0.15 m0_W=85.7 m0_Nf=40


* --- CIRCUIT DEFINITION ---
.subckt five_transistor_ota_high_frequency vinn_ota vinp_ota vout_ota id_ota VDDA VSSA
Xm5 vout_ota net19 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m5_L} W={m5_W} nf={m5_Nf} mult={m5_M} m={m5_M}
Xm4 net19 net19 VDDA VDDA sky130_fd_pr__pfet_01v8 L={m4_L} W={m4_W} nf={m4_Nf}
Xm3 id_ota id_ota VSSA VSSA sky130_fd_pr__nfet_01v8 L={m3_L} W={m3_W} nf={m3_Nf} mult={m3_M} m={m3_M}
Xm2 net017 id_ota VSSA VSSA sky130_fd_pr__nfet_01v8 L={m2_L} W={m2_W} nf={m2_Nf} mult={m2_M} m={m2_M}
Xm1 vout_ota vinn_ota net017 VSSA sky130_fd_pr__nfet_01v8 L={m1_L} W={m1_W} nf={m1_Nf} mult={m1_M} m={m1_M}
Xm0 net19 vinp_ota net017 VSSA sky130_fd_pr__nfet_01v8 L={m0_L} W={m0_W} nf={m0_Nf} mult={m0_M} m={m0_M}
.ends five_transistor_ota_high_frequency
