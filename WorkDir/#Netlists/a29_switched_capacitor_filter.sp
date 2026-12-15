* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : switched_capacitor_filter
* Source  : ALIGN analog layout examples
* File    : switched_capacitor_filter\switched_capacitor_filter.sp
* ============================================================
* Stats:
*   Subcircuits  : 2
*   Devices (M)  : 22
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 10 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_switched_capacitor_filter_c9_L=5.48 cap_switched_capacitor_filter_c9_W=5.48
.param cap_switched_capacitor_filter_c8_L=5.48 cap_switched_capacitor_filter_c8_W=5.48
.param cap_switched_capacitor_filter_c7_L=3.875 cap_switched_capacitor_filter_c7_W=3.875
.param cap_switched_capacitor_filter_c6_L=5.48 cap_switched_capacitor_filter_c6_W=5.48
.param cap_switched_capacitor_filter_c5_L=3.875 cap_switched_capacitor_filter_c5_W=3.875
.param cap_switched_capacitor_filter_c4_L=5.48 cap_switched_capacitor_filter_c4_W=5.48
.param cap_switched_capacitor_filter_c3_L=5.48 cap_switched_capacitor_filter_c3_W=5.48
.param cap_switched_capacitor_filter_c2_L=3.875 cap_switched_capacitor_filter_c2_W=3.875
.param cap_switched_capacitor_filter_c1_L=3.875 cap_switched_capacitor_filter_c1_W=3.875
.param cap_switched_capacitor_filter_c0_L=5.48 cap_switched_capacitor_filter_c0_W=5.48
.param telescopic_ota_m9_L=0.15 telescopic_ota_m9_W=64.3 telescopic_ota_m9_Nf=4
.param telescopic_ota_m8_L=0.15 telescopic_ota_m8_W=64.3 telescopic_ota_m8_Nf=4
.param telescopic_ota_m5_L=0.15 telescopic_ota_m5_W=42.85 telescopic_ota_m5_Nf=4
.param telescopic_ota_m4_L=0.15 telescopic_ota_m4_W=42.85 telescopic_ota_m4_Nf=6
.param telescopic_ota_m3_L=0.15 telescopic_ota_m3_W=85.7 telescopic_ota_m3_Nf=6
.param telescopic_ota_m0_L=0.15 telescopic_ota_m0_W=85.7 telescopic_ota_m0_Nf=6
.param telescopic_ota_m7_L=0.15 telescopic_ota_m7_W=85.7 telescopic_ota_m7_Nf=2
.param telescopic_ota_m6_L=0.15 telescopic_ota_m6_W=85.7 telescopic_ota_m6_Nf=2
.param telescopic_ota_m2_L=0.15 telescopic_ota_m2_W=42.85 telescopic_ota_m2_Nf=2
.param telescopic_ota_m1_L=0.15 telescopic_ota_m1_W=42.85 telescopic_ota_m1_Nf=2
.param switched_capacitor_filter_m0_L=0.15 switched_capacitor_filter_m0_W=42.85 switched_capacitor_filter_m0_Nf=2
.param switched_capacitor_filter_m7_L=0.15 switched_capacitor_filter_m7_W=42.85 switched_capacitor_filter_m7_Nf=2
.param switched_capacitor_filter_m6_L=0.15 switched_capacitor_filter_m6_W=42.85 switched_capacitor_filter_m6_Nf=2
.param switched_capacitor_filter_m3_L=0.15 switched_capacitor_filter_m3_W=42.85 switched_capacitor_filter_m3_Nf=2
.param switched_capacitor_filter_m5_L=0.15 switched_capacitor_filter_m5_W=42.85 switched_capacitor_filter_m5_Nf=2
.param switched_capacitor_filter_m4_L=0.15 switched_capacitor_filter_m4_W=42.85 switched_capacitor_filter_m4_Nf=2
.param switched_capacitor_filter_m8_L=0.15 switched_capacitor_filter_m8_W=42.85 switched_capacitor_filter_m8_Nf=2
.param switched_capacitor_filter_m11_L=0.15 switched_capacitor_filter_m11_W=42.85 switched_capacitor_filter_m11_Nf=2
.param switched_capacitor_filter_m9_L=0.15 switched_capacitor_filter_m9_W=42.85 switched_capacitor_filter_m9_Nf=2
.param switched_capacitor_filter_m10_L=0.15 switched_capacitor_filter_m10_W=42.85 switched_capacitor_filter_m10_Nf=2
.param switched_capacitor_filter_m12_L=0.15 switched_capacitor_filter_m12_W=42.85 switched_capacitor_filter_m12_Nf=2
.param switched_capacitor_filter_m14_L=0.15 switched_capacitor_filter_m14_W=42.85 switched_capacitor_filter_m14_Nf=2


* --- CIRCUIT DEFINITION ---
** Generated for: hspiceD
** Generated on: Jun 19 10:29:58 2019
** Design library name: ALIGN_circuits_ASAP7nm
** Design cell name: switched_capacitor_filter_spice
** Design view name: schematic


.TEMP 25.0
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
** Library name: ALIGN_circuits_ASAP7nm
** Cell name: telescopic_ota
** View name: schematic
.subckt telescopic_ota d1 VDDA vinn vinp VSSA vbiasn vbiasp1 vbiasp2 voutn voutp
Xm9 voutn vbiasn net8 VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m9_L} W={telescopic_ota_m9_W} nf={telescopic_ota_m9_Nf}
Xm8 voutp vbiasn net014 VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m8_L} W={telescopic_ota_m8_W} nf={telescopic_ota_m8_Nf}
Xm5 d1 d1 VSSA VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m5_L} W={telescopic_ota_m5_W} nf={telescopic_ota_m5_Nf}
Xm4 net10 d1 VSSA VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m4_L} W={telescopic_ota_m4_W} nf={telescopic_ota_m4_Nf}
Xm3 net014 vinn net10 VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m3_L} W={telescopic_ota_m3_W} nf={telescopic_ota_m3_Nf}
Xm0 net8 vinp net10 VSSA sky130_fd_pr__nfet_01v8 L={telescopic_ota_m0_L} W={telescopic_ota_m0_W} nf={telescopic_ota_m0_Nf}
Xm7 voutp vbiasp2 net012 net012 sky130_fd_pr__pfet_01v8 L={telescopic_ota_m7_L} W={telescopic_ota_m7_W} nf={telescopic_ota_m7_Nf}
Xm6 voutn vbiasp2 net06 net06 sky130_fd_pr__pfet_01v8 L={telescopic_ota_m6_L} W={telescopic_ota_m6_W} nf={telescopic_ota_m6_Nf}
Xm2 net012 vbiasp1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={telescopic_ota_m2_L} W={telescopic_ota_m2_W} nf={telescopic_ota_m2_Nf}
Xm1 net06 vbiasp1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={telescopic_ota_m1_L} W={telescopic_ota_m1_W} nf={telescopic_ota_m1_Nf}
.ends telescopic_ota
** End of subcircuit definition.

** Library name: ALIGN_circuits_ASAP7nm
** Cell name: switched_capacitor_filter_spice
** View name: schematic

.subckt switched_capacitor_filter voutn voutp vinp vinn id agnd VSSA VDDA
Xm0 voutn phi1 net67 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m0_L} W={switched_capacitor_filter_m0_W} nf={switched_capacitor_filter_m0_Nf}
Xm7 net66 phi1 net63 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m7_L} W={switched_capacitor_filter_m7_W} nf={switched_capacitor_filter_m7_Nf}
Xm6 net72 phi1 vinn VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m6_L} W={switched_capacitor_filter_m6_W} nf={switched_capacitor_filter_m6_Nf}
Xm3 agnd phi2 net67 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m3_L} W={switched_capacitor_filter_m3_W} nf={switched_capacitor_filter_m3_Nf}
Xm5 agnd phi2 net63 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m5_L} W={switched_capacitor_filter_m5_W} nf={switched_capacitor_filter_m5_Nf}
Xm4 net72 phi2 agnd VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m4_L} W={switched_capacitor_filter_m4_W} nf={switched_capacitor_filter_m4_Nf}
Xm8 net60 phi2 agnd VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m8_L} W={switched_capacitor_filter_m8_W} nf={switched_capacitor_filter_m8_Nf}
Xm11 agnd phi2 net68 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m11_L} W={switched_capacitor_filter_m11_W} nf={switched_capacitor_filter_m11_Nf}
Xm9 agnd phi2 net62 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m9_L} W={switched_capacitor_filter_m9_W} nf={switched_capacitor_filter_m9_Nf}
Xm10 net64 phi1 net62 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m10_L} W={switched_capacitor_filter_m10_W} nf={switched_capacitor_filter_m10_Nf}
Xm12 net60 phi1 vinp VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m12_L} W={switched_capacitor_filter_m12_W} nf={switched_capacitor_filter_m12_Nf}
Xm14 voutp phi1 net68 VSSA sky130_fd_pr__nfet_01v8 L={switched_capacitor_filter_m14_L} W={switched_capacitor_filter_m14_W} nf={switched_capacitor_filter_m14_Nf}
xi0 id VDDA net64 net66 VSSA vbiasn vbiasp1 vbiasp2 voutn voutp telescopic_ota
Xc9 voutp VSSA sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c9_W} L={cap_switched_capacitor_filter_c9_L} MF=1 m=1
Xc8 voutn VSSA sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c8_W} L={cap_switched_capacitor_filter_c8_L} MF=1 m=1
Xc7 net62 net68 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c7_W} L={cap_switched_capacitor_filter_c7_L} MF=1 m=1
Xc6 net64 voutp sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c6_W} L={cap_switched_capacitor_filter_c6_L} MF=1 m=1
Xc5 vinn net64 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c5_W} L={cap_switched_capacitor_filter_c5_L} MF=1 m=1
Xc4 net60 net62 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c4_W} L={cap_switched_capacitor_filter_c4_L} MF=1 m=1
Xc3 net66 voutn sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c3_W} L={cap_switched_capacitor_filter_c3_L} MF=1 m=1
Xc2 vinp net66 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c2_W} L={cap_switched_capacitor_filter_c2_L} MF=1 m=1
Xc1 net63 net67 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c1_W} L={cap_switched_capacitor_filter_c1_L} MF=1 m=1
Xc0 net72 net63 sky130_fd_pr__cap_mim_m3_1 W={cap_switched_capacitor_filter_c0_W} L={cap_switched_capacitor_filter_c0_L} MF=1 m=1
.ends switched_capacitor_filter
