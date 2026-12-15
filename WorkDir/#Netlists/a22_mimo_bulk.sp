* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : mimo_bulk
* Source  : ALIGN analog layout examples
* File    : mimo_bulk\mimo_bulk.sp
* ============================================================
* Stats:
*   Subcircuits  : 21
*   Devices (M)  : 88
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 12 resistors, 20 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_bottom_plate_4path_beamforming_r11_L=0.62
.param res_bottom_plate_4path_beamforming_r10_L=0.62
.param res_bottom_plate_4path_beamforming_r9_L=0.62
.param res_bottom_plate_4path_beamforming_r8_L=0.62
.param res_bottom_plate_4path_beamforming_r3_L=0.62
.param res_bottom_plate_4path_beamforming_r2_L=0.62
.param res_bottom_plate_4path_beamforming_r1_L=0.62
.param res_bottom_plate_4path_beamforming_r0_L=0.62
.param cap_bottom_plate_4path_beamforming_c8_L=22.365 cap_bottom_plate_4path_beamforming_c8_W=22.365
.param cap_bottom_plate_4path_beamforming_c9_L=22.365 cap_bottom_plate_4path_beamforming_c9_W=22.365
.param cap_bottom_plate_4path_beamforming_c4_L=22.365 cap_bottom_plate_4path_beamforming_c4_W=22.365
.param cap_bottom_plate_4path_beamforming_c5_L=22.365 cap_bottom_plate_4path_beamforming_c5_W=22.365
.param cap_bottom_plate_4path_beamforming_c7_L=22.365 cap_bottom_plate_4path_beamforming_c7_W=22.365
.param cap_bottom_plate_4path_beamforming_c6_L=22.365 cap_bottom_plate_4path_beamforming_c6_W=22.365
.param cap_bottom_plate_4path_beamforming_c2_L=22.365 cap_bottom_plate_4path_beamforming_c2_W=22.365
.param cap_bottom_plate_4path_beamforming_c3_L=22.365 cap_bottom_plate_4path_beamforming_c3_W=22.365
.param cap_bottom_plate_4path_beamforming_c1_L=22.365 cap_bottom_plate_4path_beamforming_c1_W=22.365
.param cap_bottom_plate_4path_beamforming_c0_L=22.365 cap_bottom_plate_4path_beamforming_c0_W=22.365
.param cap_CLK_IO_c0_L=10 cap_CLK_IO_c0_W=10
.param cap_CLK_IO_c1_L=10 cap_CLK_IO_c1_W=10
.param cap_bottom_plate_4path_mixer_diff_end_c7_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c7_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c3_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c3_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c8_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c8_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c9_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c9_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c5_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c5_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c4_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c4_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c6_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c6_W=28.505
.param cap_bottom_plate_4path_mixer_diff_end_c10_L=28.505 cap_bottom_plate_4path_mixer_diff_end_c10_W=28.505
.param TIA_1_m1_L=2.85 TIA_1_m1_W=57.15 TIA_1_m1_M=8 TIA_1_m1_Nf=8
.param TIA_1_m0_L=2.85 TIA_1_m0_W=57.15 TIA_1_m0_M=8 TIA_1_m0_Nf=8
.param TIA_1_m5_L=1.45 TIA_1_m5_W=57.15 TIA_1_m5_M=4 TIA_1_m5_Nf=8
.param TIA_1_m4_L=1.45 TIA_1_m4_W=57.15 TIA_1_m4_M=4 TIA_1_m4_Nf=8
.param TIA_1_m3_L=1.45 TIA_1_m3_W=85.7 TIA_1_m3_M=16 TIA_1_m3_Nf=32
.param TIA_1_m2_L=1.45 TIA_1_m2_W=85.7 TIA_1_m2_M=16 TIA_1_m2_Nf=32
.param bottom_plate_4path_beamforming_m15_L=0.45 bottom_plate_4path_beamforming_m15_W=14.3 bottom_plate_4path_beamforming_m15_Nf=16
.param bottom_plate_4path_beamforming_m14_L=0.45 bottom_plate_4path_beamforming_m14_W=14.3 bottom_plate_4path_beamforming_m14_Nf=16
.param bottom_plate_4path_beamforming_m13_L=0.45 bottom_plate_4path_beamforming_m13_W=14.3 bottom_plate_4path_beamforming_m13_Nf=16
.param bottom_plate_4path_beamforming_m12_L=0.45 bottom_plate_4path_beamforming_m12_W=14.3 bottom_plate_4path_beamforming_m12_Nf=16
.param bottom_plate_4path_beamforming_m11_L=0.45 bottom_plate_4path_beamforming_m11_W=14.3 bottom_plate_4path_beamforming_m11_Nf=16
.param bottom_plate_4path_beamforming_m10_L=0.45 bottom_plate_4path_beamforming_m10_W=14.3 bottom_plate_4path_beamforming_m10_Nf=16
.param bottom_plate_4path_beamforming_m9_L=0.45 bottom_plate_4path_beamforming_m9_W=14.3 bottom_plate_4path_beamforming_m9_Nf=16
.param bottom_plate_4path_beamforming_m8_L=0.45 bottom_plate_4path_beamforming_m8_W=14.3 bottom_plate_4path_beamforming_m8_Nf=16
.param bottom_plate_4path_beamforming_m7_L=0.45 bottom_plate_4path_beamforming_m7_W=14.3 bottom_plate_4path_beamforming_m7_Nf=16
.param bottom_plate_4path_beamforming_m6_L=0.45 bottom_plate_4path_beamforming_m6_W=14.3 bottom_plate_4path_beamforming_m6_Nf=16
.param bottom_plate_4path_beamforming_m5_L=0.45 bottom_plate_4path_beamforming_m5_W=14.3 bottom_plate_4path_beamforming_m5_Nf=16
.param bottom_plate_4path_beamforming_m4_L=0.45 bottom_plate_4path_beamforming_m4_W=14.3 bottom_plate_4path_beamforming_m4_Nf=16
.param bottom_plate_4path_beamforming_m3_L=0.45 bottom_plate_4path_beamforming_m3_W=14.3 bottom_plate_4path_beamforming_m3_Nf=16
.param bottom_plate_4path_beamforming_m2_L=0.45 bottom_plate_4path_beamforming_m2_W=14.3 bottom_plate_4path_beamforming_m2_Nf=16
.param bottom_plate_4path_beamforming_m1_L=0.45 bottom_plate_4path_beamforming_m1_W=14.3 bottom_plate_4path_beamforming_m1_Nf=16
.param bottom_plate_4path_beamforming_m0_L=0.45 bottom_plate_4path_beamforming_m0_W=14.3 bottom_plate_4path_beamforming_m0_Nf=16
.param INVx1_8Phase_m1_L=0.45 INVx1_8Phase_m1_W=8.55 INVx1_8Phase_m1_Nf=4
.param INVx1_8Phase_m0_L=0.45 INVx1_8Phase_m0_W=4.3 INVx1_8Phase_m0_Nf=4
.param CLK_IO_m6_L=0.45 CLK_IO_m6_W=2.15 CLK_IO_m6_Nf=2
.param CLK_IO_m4_L=0.45 CLK_IO_m4_W=2.15 CLK_IO_m4_Nf=2
.param CLK_IO_m0_L=0.45 CLK_IO_m0_W=2.15 CLK_IO_m0_Nf=2
.param CLK_IO_m2_L=0.45 CLK_IO_m2_W=2.15 CLK_IO_m2_Nf=2
.param CLK_IO_m7_L=0.45 CLK_IO_m7_W=2.15 CLK_IO_m7_Nf=2
.param CLK_IO_m5_L=0.45 CLK_IO_m5_W=2.15 CLK_IO_m5_Nf=2
.param CLK_IO_m3_L=0.45 CLK_IO_m3_W=5.35 CLK_IO_m3_Nf=2
.param CLK_IO_m1_L=0.45 CLK_IO_m1_W=5.35 CLK_IO_m1_Nf=2
.param INVx1_8Phase_schematic_m1_L=0.45 INVx1_8Phase_schematic_m1_W=8.55 INVx1_8Phase_schematic_m1_Nf=4
.param INVx1_8Phase_schematic_m0_L=0.45 INVx1_8Phase_schematic_m0_W=4.3 INVx1_8Phase_schematic_m0_Nf=4
.param INVx4_8Phase_m1_L=0.45 INVx4_8Phase_m1_W=8.55 INVx4_8Phase_m1_Nf=16
.param INVx4_8Phase_m0_L=0.45 INVx4_8Phase_m0_W=6.72 INVx4_8Phase_m0_Nf=16
.param AND2_m4_L=0.45 AND2_m4_W=4.3 AND2_m4_Nf=4
.param AND2_m6_L=0.45 AND2_m6_W=4.3 AND2_m6_Nf=4
.param AND2_m5_L=0.45 AND2_m5_W=4.3 AND2_m5_Nf=4
.param AND2_m13_L=0.45 AND2_m13_W=8.55 AND2_m13_Nf=4
.param AND2_m14_L=0.45 AND2_m14_W=8.55 AND2_m14_Nf=4
.param AND2_m1_L=0.45 AND2_m1_W=8.55 AND2_m1_Nf=4
.param FF_DTG_m1_L=0.45 FF_DTG_m1_W=4.3 FF_DTG_m1_Nf=4
.param FF_DTG_m2_L=0.45 FF_DTG_m2_W=4.3 FF_DTG_m2_Nf=4
.param FF_DTG_m3_L=0.45 FF_DTG_m3_W=4.3 FF_DTG_m3_Nf=4
.param FF_DTG_m5_L=0.45 FF_DTG_m5_W=4.3 FF_DTG_m5_Nf=4
.param FF_DTG_m14_L=0.45 FF_DTG_m14_W=4.3 FF_DTG_m14_Nf=4
.param FF_DTG_m12_L=0.45 FF_DTG_m12_W=4.3 FF_DTG_m12_Nf=4
.param FF_DTG_m11_L=0.45 FF_DTG_m11_W=4.3 FF_DTG_m11_Nf=4
.param FF_DTG_m6_L=0.45 FF_DTG_m6_W=4.3 FF_DTG_m6_Nf=4
.param FF_DTG_m10_L=0.45 FF_DTG_m10_W=4.3 FF_DTG_m10_Nf=4
.param FF_DTG_m20_L=0.45 FF_DTG_m20_W=8.55 FF_DTG_m20_Nf=4
.param FF_DTG_m0_L=0.45 FF_DTG_m0_W=8.55 FF_DTG_m0_Nf=4
.param FF_DTG_m4_L=0.45 FF_DTG_m4_W=8.55 FF_DTG_m4_Nf=4
.param FF_DTG_m8_L=0.45 FF_DTG_m8_W=8.55 FF_DTG_m8_Nf=4
.param FF_DTG_m7_L=0.45 FF_DTG_m7_W=8.55 FF_DTG_m7_Nf=4
.param FF_DTG_m17_L=0.45 FF_DTG_m17_W=8.55 FF_DTG_m17_Nf=4
.param FF_DTG_m13_L=0.45 FF_DTG_m13_W=8.55 FF_DTG_m13_Nf=4
.param FF_DTG_m16_L=0.45 FF_DTG_m16_W=8.55 FF_DTG_m16_Nf=4
.param FF_DTG_m9_L=0.45 FF_DTG_m9_W=8.55 FF_DTG_m9_Nf=4
.param Divider_m3<0>_L=0.15 Divider_m3<0>_W=0.42 Divider_m3<0>_Nf=4
.param Divider_m3<1>_L=0.15 Divider_m3<1>_W=0.42 Divider_m3<1>_Nf=4
.param Divider_m3<2>_L=0.15 Divider_m3<2>_W=0.42 Divider_m3<2>_Nf=4
.param Divider_m3<3>_L=0.15 Divider_m3<3>_W=0.42 Divider_m3<3>_Nf=4
.param Divider_m2<0>_L=0.15 Divider_m2<0>_W=0.42 Divider_m2<0>_Nf=4
.param Divider_m2<1>_L=0.15 Divider_m2<1>_W=0.42 Divider_m2<1>_Nf=4
.param Divider_m2<2>_L=0.15 Divider_m2<2>_W=0.42 Divider_m2<2>_Nf=4
.param Divider_m2<3>_L=0.15 Divider_m2<3>_W=0.42 Divider_m2<3>_Nf=4
.param Divider_m0<0>_L=0.15 Divider_m0<0>_W=0.42 Divider_m0<0>_Nf=4
.param Divider_m0<1>_L=0.15 Divider_m0<1>_W=0.42 Divider_m0<1>_Nf=4
.param Divider_m0<2>_L=0.15 Divider_m0<2>_W=0.42 Divider_m0<2>_Nf=4
.param Divider_m0<3>_L=0.15 Divider_m0<3>_W=0.42 Divider_m0<3>_Nf=4
.param Divider_m1<0>_L=0.15 Divider_m1<0>_W=0.42 Divider_m1<0>_Nf=4
.param Divider_m1<1>_L=0.15 Divider_m1<1>_W=0.42 Divider_m1<1>_Nf=4
.param Divider_m1<2>_L=0.15 Divider_m1<2>_W=0.42 Divider_m1<2>_Nf=4
.param Divider_m1<3>_L=0.15 Divider_m1<3>_W=0.42 Divider_m1<3>_Nf=4
.param bottom_plate_4path_mixer_diff_end_m0_L=0.45 bottom_plate_4path_mixer_diff_end_m0_W=28.55 bottom_plate_4path_mixer_diff_end_m0_Nf=16
.param bottom_plate_4path_mixer_diff_end_m1_L=0.45 bottom_plate_4path_mixer_diff_end_m1_W=28.55 bottom_plate_4path_mixer_diff_end_m1_Nf=16
.param bottom_plate_4path_mixer_diff_end_m2_L=0.45 bottom_plate_4path_mixer_diff_end_m2_W=28.55 bottom_plate_4path_mixer_diff_end_m2_Nf=16
.param bottom_plate_4path_mixer_diff_end_m3_L=0.45 bottom_plate_4path_mixer_diff_end_m3_W=28.55 bottom_plate_4path_mixer_diff_end_m3_Nf=16
.param bottom_plate_4path_mixer_diff_end_m4_L=0.45 bottom_plate_4path_mixer_diff_end_m4_W=28.55 bottom_plate_4path_mixer_diff_end_m4_Nf=16
.param bottom_plate_4path_mixer_diff_end_m5_L=0.45 bottom_plate_4path_mixer_diff_end_m5_W=28.55 bottom_plate_4path_mixer_diff_end_m5_Nf=16
.param bottom_plate_4path_mixer_diff_end_m6_L=0.45 bottom_plate_4path_mixer_diff_end_m6_W=28.55 bottom_plate_4path_mixer_diff_end_m6_Nf=16
.param bottom_plate_4path_mixer_diff_end_m7_L=0.45 bottom_plate_4path_mixer_diff_end_m7_W=28.55 bottom_plate_4path_mixer_diff_end_m7_Nf=16
.param bottom_plate_4path_mixer_diff_end_m8_L=0.45 bottom_plate_4path_mixer_diff_end_m8_W=28.55 bottom_plate_4path_mixer_diff_end_m8_Nf=16
.param bottom_plate_4path_mixer_diff_end_m9_L=0.45 bottom_plate_4path_mixer_diff_end_m9_W=28.55 bottom_plate_4path_mixer_diff_end_m9_Nf=16
.param bottom_plate_4path_mixer_diff_end_m10_L=0.45 bottom_plate_4path_mixer_diff_end_m10_W=28.55 bottom_plate_4path_mixer_diff_end_m10_Nf=16
.param bottom_plate_4path_mixer_diff_end_m11_L=0.45 bottom_plate_4path_mixer_diff_end_m11_W=28.55 bottom_plate_4path_mixer_diff_end_m11_Nf=16


* --- HELPER SUBCKTS (split-resistor wrappers) ---
.subckt res8 n1 n2
.param seg_L=1 seg_r=100
Xr1 n1 x1 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr2 x1 x2 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr3 x2 x3 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr4 x3 x4 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr5 x4 x5 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr6 x5 x6 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr7 x6 x7 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr8 x7 n2 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
.ends res8

.subckt res18 n1 n2
.param seg_L=2 seg_r=200
Xr1 n1 x1 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr2 x1 x2 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr3 x2 x3 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr4 x3 x4 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr5 x4 x5 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr6 x5 x6 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr7 x6 x7 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr8 x7 x8 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr9 x8 x9 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr10 x9 x10 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr11 x10 x11 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr12 x11 x12 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr13 x12 x13 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr14 x13 x14 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr15 x14 x15 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr16 x15 x16 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr17 x16 x17 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
Xr18 x17 n2 VSS sky130_fd_pr__res_xhigh_po_0p35 L=0.62 mult=1 m=1
.ends res18


* --- CIRCUIT DEFINITION ---
** Generated for: hspiceD
** Generated on: Mar  6 10:41:14 2021
** Design library name: TO65_20200429
** Design cell name: mimo_bulk
** Design view name: schematic



.TEMP 25.0
.OPTION ARTIST=2 INGOLD=2 PARHIER=LOCAL PSF=2

** Library name: TO65_20200429
** Cell name: TIA_1
** View name: schematic
.subckt TIA_1 _net3 _net1 _net0 _net2 VDDA VSSA
Xm1 _net0 _net1 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={TIA_1_m1_L} W={TIA_1_m1_W} nf={TIA_1_m1_Nf} mult={TIA_1_m1_M} m={TIA_1_m1_M}
Xm0 _net2 _net3 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={TIA_1_m0_L} W={TIA_1_m0_W} nf={TIA_1_m0_Nf} mult={TIA_1_m0_M} m={TIA_1_m0_M}
Xm5 net13 _net0 VDDA VDDA sky130_fd_pr__pfet_01v8 L={TIA_1_m5_L} W={TIA_1_m5_W} nf={TIA_1_m5_Nf} mult={TIA_1_m5_M} m={TIA_1_m5_M}
Xm4 net13 _net2 VDDA VDDA sky130_fd_pr__pfet_01v8 L={TIA_1_m4_L} W={TIA_1_m4_W} nf={TIA_1_m4_Nf} mult={TIA_1_m4_M} m={TIA_1_m4_M}
Xm3 _net0 _net1 net13 net13 sky130_fd_pr__pfet_01v8 L={TIA_1_m3_L} W={TIA_1_m3_W} nf={TIA_1_m3_Nf} mult={TIA_1_m3_M} m={TIA_1_m3_M}
Xm2 _net2 _net3 net13 net13 sky130_fd_pr__pfet_01v8 L={TIA_1_m2_L} W={TIA_1_m2_W} nf={TIA_1_m2_Nf} mult={TIA_1_m2_M} m={TIA_1_m2_M}
.ends TIA_1
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: bottom_plate_4path_beamforming
** View name: schematic
.subckt bottom_plate_4path_beamforming clk_x1 clk_x1_b clk_x2 clk_x2_b clk_x3 clk_x3_b clk_x4 clk_x4_b _net19 _net17 vcmbias VDDA VSSA _net11 _net6 _net10 _net4 _net9 _net2 _net8 _net0
Xm15 _net0 clk_x4 _net1 _net1 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m15_L} W={bottom_plate_4path_beamforming_m15_W} nf={bottom_plate_4path_beamforming_m15_Nf}
Xm14 _net2 clk_x3 _net3 _net3 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m14_L} W={bottom_plate_4path_beamforming_m14_W} nf={bottom_plate_4path_beamforming_m14_Nf}
Xm13 _net4 clk_x2 _net5 _net5 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m13_L} W={bottom_plate_4path_beamforming_m13_W} nf={bottom_plate_4path_beamforming_m13_Nf}
Xm12 _net6 clk_x1 _net7 _net7 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m12_L} W={bottom_plate_4path_beamforming_m12_W} nf={bottom_plate_4path_beamforming_m12_Nf}
Xm11 _net8 clk_x4_b _net1 _net1 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m11_L} W={bottom_plate_4path_beamforming_m11_W} nf={bottom_plate_4path_beamforming_m11_Nf}
Xm10 _net9 clk_x3_b _net3 _net3 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m10_L} W={bottom_plate_4path_beamforming_m10_W} nf={bottom_plate_4path_beamforming_m10_Nf}
Xm9 _net10 clk_x2_b _net5 _net5 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m9_L} W={bottom_plate_4path_beamforming_m9_W} nf={bottom_plate_4path_beamforming_m9_Nf}
Xm8 _net11 clk_x1_b _net7 _net7 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m8_L} W={bottom_plate_4path_beamforming_m8_W} nf={bottom_plate_4path_beamforming_m8_Nf}
Xm7 _net0 clk_x4_b _net12 _net12 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m7_L} W={bottom_plate_4path_beamforming_m7_W} nf={bottom_plate_4path_beamforming_m7_Nf}
Xm6 _net2 clk_x3_b _net13 _net13 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m6_L} W={bottom_plate_4path_beamforming_m6_W} nf={bottom_plate_4path_beamforming_m6_Nf}
Xm5 _net4 clk_x2_b _net14 _net14 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m5_L} W={bottom_plate_4path_beamforming_m5_W} nf={bottom_plate_4path_beamforming_m5_Nf}
Xm4 _net6 clk_x1_b _net15 _net15 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m4_L} W={bottom_plate_4path_beamforming_m4_W} nf={bottom_plate_4path_beamforming_m4_Nf}
Xm3 _net8 clk_x4 _net12 _net12 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m3_L} W={bottom_plate_4path_beamforming_m3_W} nf={bottom_plate_4path_beamforming_m3_Nf}
Xm2 _net9 clk_x3 _net13 _net13 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m2_L} W={bottom_plate_4path_beamforming_m2_W} nf={bottom_plate_4path_beamforming_m2_Nf}
Xm1 _net10 clk_x2 _net14 _net14 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m1_L} W={bottom_plate_4path_beamforming_m1_W} nf={bottom_plate_4path_beamforming_m1_Nf}
Xm0 _net11 clk_x1 _net15 _net15 sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_beamforming_m0_L} W={bottom_plate_4path_beamforming_m0_W} nf={bottom_plate_4path_beamforming_m0_Nf}
xR18 _net16 _net17 res8

xR16 _net18 _net19 res8
Xr11 _net1 _net18 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r11_L} mult=1 m=1
Xr10 _net3 _net18 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r10_L} mult=1 m=1
Xr9 _net5 _net18 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r9_L} mult=1 m=1
Xr8 _net7 _net18 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r8_L} mult=1 m=1
Xr3 _net12 _net16 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r3_L} mult=1 m=1
Xr2 _net13 _net16 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r2_L} mult=1 m=1
Xr1 _net14 _net16 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r1_L} mult=1 m=1
Xr0 _net15 _net16 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_bottom_plate_4path_beamforming_r0_L} mult=1 m=1

Xc8 _net16 _net17 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c8_W} L={cap_bottom_plate_4path_beamforming_c8_L} MF=2 m=2
Xc9 _net18 _net19 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c9_W} L={cap_bottom_plate_4path_beamforming_c9_L} MF=2 m=2
Xc4 _net7 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c4_W} L={cap_bottom_plate_4path_beamforming_c4_L} MF=2 m=2
Xc5 _net5 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c5_W} L={cap_bottom_plate_4path_beamforming_c5_L} MF=2 m=2
Xc7 _net1 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c7_W} L={cap_bottom_plate_4path_beamforming_c7_L} MF=2 m=2
Xc6 _net3 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c6_W} L={cap_bottom_plate_4path_beamforming_c6_L} MF=2 m=2
Xc2 _net13 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c2_W} L={cap_bottom_plate_4path_beamforming_c2_L} MF=2 m=2
Xc3 _net12 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c3_W} L={cap_bottom_plate_4path_beamforming_c3_L} MF=2 m=2
Xc1 _net15 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c1_W} L={cap_bottom_plate_4path_beamforming_c1_L} MF=2 m=2
Xc0 _net14 vcmbias sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_beamforming_c0_W} L={cap_bottom_plate_4path_beamforming_c0_L} MF=2 m=2
xi0 _net16 _net18 _net19 _net17 VDDA VSSA TIA_1
.ends bottom_plate_4path_beamforming
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: bottom_plate_4path_BB_beamformer
** View name: schematic
.subckt bottom_plate_4path_BB_beamformer _net18 _net19 _net0 _net1 _net20 _net21 _net2 _net3 _net22 _net23 _net4 _net5 _net24 _net25 _net6 _net7 _net27 _net26 _net9 _net8 vcmbias _net10 _net11 _net12 _net13 _net14 _net15 _net16 _net17 vdda_bb vssa_bb
xi1 _net0 _net1 _net2 _net3 _net4 _net5 _net6 _net7 _net8 _net9 vcmbias vdda_bb vssa_bb _net10 _net11 _net12 _net13 _net14 _net15 _net16 _net17 bottom_plate_4path_beamforming
xi0 _net18 _net19 _net20 _net21 _net22 _net23 _net24 _net25 _net26 _net27 vcmbias vdda_bb vssa_bb _net10 _net11 _net12 _net13 _net14 _net15 _net16 _net17 bottom_plate_4path_beamforming
.ends bottom_plate_4path_BB_beamformer
** End of subcircuit definition.

** Library name: Tape_Jan20
** Cell name: INVx1_8Phase
** View name: schematic
.subckt INVx1_8Phase in out VDDD VSSD
Xm1 out in VDDD VDDD sky130_fd_pr__pfet_01v8 L={INVx1_8Phase_m1_L} W={INVx1_8Phase_m1_W} nf={INVx1_8Phase_m1_Nf}
Xm0 out in VSSD VSSD sky130_fd_pr__nfet_01v8 L={INVx1_8Phase_m0_L} W={INVx1_8Phase_m0_W} nf={INVx1_8Phase_m0_Nf}
.ends INVx1_8Phase
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK_IO
** View name: schematic
** Digital
.subckt CLK_IO inn inp outn outp VDDD VSSD
Xc0 net3 inp sky130_fd_pr__cap_mim_m3_1 W={cap_CLK_IO_c0_W} L={cap_CLK_IO_c0_L} MF=1 m=1
Xc1 net2 inn sky130_fd_pr__cap_mim_m3_1 W={cap_CLK_IO_c1_W} L={cap_CLK_IO_c1_L} MF=1 m=1
xR2 bias net3 res18

xR0 net2 bias res18

xi3 net1b outn VDDD VSSD INVx1_8Phase
xi2 net1 outp VDDD VSSD INVx1_8Phase
xi1 net2 net1b VDDD VSSD INVx1_8Phase
xi0 net3 net1 VDDD VSSD INVx1_8Phase
Xm6 net1 net1b VSSD VSSD sky130_fd_pr__nfet_01v8 L={CLK_IO_m6_L} W={CLK_IO_m6_W} nf={CLK_IO_m6_Nf}
Xm4 net1b net1 VSSD VSSD sky130_fd_pr__nfet_01v8 L={CLK_IO_m4_L} W={CLK_IO_m4_W} nf={CLK_IO_m4_Nf}
Xm0 bias bias net026 VSSD sky130_fd_pr__nfet_01v8 L={CLK_IO_m0_L} W={CLK_IO_m0_W} nf={CLK_IO_m0_Nf}
Xm2 net026 VDDD VSSD VSSD sky130_fd_pr__nfet_01v8 L={CLK_IO_m2_L} W={CLK_IO_m2_W} nf={CLK_IO_m2_Nf}
Xm7 net1 net1b VDDD VDDD sky130_fd_pr__pfet_01v8 L={CLK_IO_m7_L} W={CLK_IO_m7_W} nf={CLK_IO_m7_Nf}
Xm5 net1b net1 VDDD VDDD sky130_fd_pr__pfet_01v8 L={CLK_IO_m5_L} W={CLK_IO_m5_W} nf={CLK_IO_m5_Nf}
Xm3 net011 VSSD VDDD VDDD sky130_fd_pr__pfet_01v8 L={CLK_IO_m3_L} W={CLK_IO_m3_W} nf={CLK_IO_m3_Nf}
Xm1 bias bias net011 VDDD sky130_fd_pr__pfet_01v8 L={CLK_IO_m1_L} W={CLK_IO_m1_W} nf={CLK_IO_m1_Nf}
.ends CLK_IO
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: INVx1_8Phase
** View name: schematic
.subckt INVx1_8Phase_schematic in out VDDD VSSD
Xm1 out in VDDD VDDD sky130_fd_pr__pfet_01v8 L={INVx1_8Phase_schematic_m1_L} W={INVx1_8Phase_schematic_m1_W} nf={INVx1_8Phase_schematic_m1_Nf}
Xm0 out in VSSD VSSD sky130_fd_pr__nfet_01v8 L={INVx1_8Phase_schematic_m0_L} W={INVx1_8Phase_schematic_m0_W} nf={INVx1_8Phase_schematic_m0_Nf}
.ends INVx1_8Phase_schematic
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: INVx4_8Phase
** View name: schematic
.subckt INVx4_8Phase in out VDDD VSSD
Xm1 out in VDDD VDDD sky130_fd_pr__pfet_01v8 L={INVx4_8Phase_m1_L} W={INVx4_8Phase_m1_W} nf={INVx4_8Phase_m1_Nf}
Xm0 out in VSSD VSSD sky130_fd_pr__nfet_01v8 L={INVx4_8Phase_m0_L} W={INVx4_8Phase_m0_W} nf={INVx4_8Phase_m0_Nf}
.ends INVx4_8Phase
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: AND2
** View name: schematic
.subckt AND2 a b out VDDD VSSD
Xm4 net26 b VSSD VSSD sky130_fd_pr__nfet_01v8 L={AND2_m4_L} W={AND2_m4_W} nf={AND2_m4_Nf}
Xm6 out net21 VSSD VSSD sky130_fd_pr__nfet_01v8 L={AND2_m6_L} W={AND2_m6_W} nf={AND2_m6_Nf}
Xm5 net21 a net26 VSSD sky130_fd_pr__nfet_01v8 L={AND2_m5_L} W={AND2_m5_W} nf={AND2_m5_Nf}
Xm13 net21 b VDDD VDDD sky130_fd_pr__pfet_01v8 L={AND2_m13_L} W={AND2_m13_W} nf={AND2_m13_Nf}
Xm14 net21 a VDDD VDDD sky130_fd_pr__pfet_01v8 L={AND2_m14_L} W={AND2_m14_W} nf={AND2_m14_Nf}
Xm1 out net21 VDDD VDDD sky130_fd_pr__pfet_01v8 L={AND2_m1_L} W={AND2_m1_W} nf={AND2_m1_Nf}
.ends AND2
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: FF_DTG
** View name: schematic
** Digital
.subckt FF_DTG clk clkb in out0 out90 out180 out270 set setb VDDD VSSD
Xm1 in setb VSSD VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m1_L} W={FF_DTG_m1_W} nf={FF_DTG_m1_Nf}
Xm2 net59 in VSSD VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m2_L} W={FF_DTG_m2_W} nf={FF_DTG_m2_Nf}
Xm3 net_l1 out90 VSSD VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m3_L} W={FF_DTG_m3_W} nf={FF_DTG_m3_Nf}
Xm5 net023 net_l1 VSSD VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m5_L} W={FF_DTG_m5_W} nf={FF_DTG_m5_Nf}
Xm14 net59 clkb out90 VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m14_L} W={FF_DTG_m14_W} nf={FF_DTG_m14_Nf}
Xm12 net_l1 clk out0 VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m12_L} W={FF_DTG_m12_W} nf={FF_DTG_m12_Nf}
Xm11 net023 clk out180 VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m11_L} W={FF_DTG_m11_W} nf={FF_DTG_m11_Nf}
Xm6 net026 net59 VSSD VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m6_L} W={FF_DTG_m6_W} nf={FF_DTG_m6_Nf}
Xm10 net026 clkb out270 VSSD sky130_fd_pr__nfet_01v8 L={FF_DTG_m10_L} W={FF_DTG_m10_W} nf={FF_DTG_m10_Nf}
Xm20 out90 clk net59 VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m20_L} W={FF_DTG_m20_W} nf={FF_DTG_m20_Nf}
Xm0 in set VDDD VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m0_L} W={FF_DTG_m0_W} nf={FF_DTG_m0_Nf}
Xm4 net59 in VDDD VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m4_L} W={FF_DTG_m4_W} nf={FF_DTG_m4_Nf}
Xm8 net023 net_l1 VDDD VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m8_L} W={FF_DTG_m8_W} nf={FF_DTG_m8_Nf}
Xm7 net_l1 out90 VDDD VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m7_L} W={FF_DTG_m7_W} nf={FF_DTG_m7_Nf}
Xm17 out0 clkb net_l1 VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m17_L} W={FF_DTG_m17_W} nf={FF_DTG_m17_Nf}
Xm13 out270 clk net026 VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m13_L} W={FF_DTG_m13_W} nf={FF_DTG_m13_Nf}
Xm16 out180 clkb net023 VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m16_L} W={FF_DTG_m16_W} nf={FF_DTG_m16_Nf}
Xm9 net026 net59 VDDD VDDD sky130_fd_pr__pfet_01v8 L={FF_DTG_m9_L} W={FF_DTG_m9_W} nf={FF_DTG_m9_Nf}
.ends FF_DTG
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: Divider
** View name: schematic
** Digital
.subckt Divider clk clkb out<0> out<90> out<180> out<270> set setb VDDD VSSD
xi0 clk clkb d<180> d<0> d<90> d<180> d<270> set setb VDDD VSSD FF_DTG
Xm3<0> out<0> net012<0> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m3<0>_L} W={Divider_m3<0>_W} nf={Divider_m3<0>_Nf}
Xm3<1> out<90> net012<1> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m3<1>_L} W={Divider_m3<1>_W} nf={Divider_m3<1>_Nf}
Xm3<2> out<180> net012<2> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m3<2>_L} W={Divider_m3<2>_W} nf={Divider_m3<2>_Nf}
Xm3<3> out<270> net012<3> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m3<3>_L} W={Divider_m3<3>_W} nf={Divider_m3<3>_Nf}
Xm2<0> net012<0> d<0> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m2<0>_L} W={Divider_m2<0>_W} nf={Divider_m2<0>_Nf}
Xm2<1> net012<1> d<90> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m2<1>_L} W={Divider_m2<1>_W} nf={Divider_m2<1>_Nf}
Xm2<2> net012<2> d<180> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m2<2>_L} W={Divider_m2<2>_W} nf={Divider_m2<2>_Nf}
Xm2<3> net012<3> d<270> VSSD VSSD sky130_fd_pr__nfet_01v8 L={Divider_m2<3>_L} W={Divider_m2<3>_W} nf={Divider_m2<3>_Nf}
Xm0<0> net012<0> d<0> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m0<0>_L} W={Divider_m0<0>_W} nf={Divider_m0<0>_Nf}
Xm0<1> net012<1> d<90> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m0<1>_L} W={Divider_m0<1>_W} nf={Divider_m0<1>_Nf}
Xm0<2> net012<2> d<180> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m0<2>_L} W={Divider_m0<2>_W} nf={Divider_m0<2>_Nf}
Xm0<3> net012<3> d<270> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m0<3>_L} W={Divider_m0<3>_W} nf={Divider_m0<3>_Nf}
Xm1<0> out<0> net012<0> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m1<0>_L} W={Divider_m1<0>_W} nf={Divider_m1<0>_Nf}
Xm1<1> out<90> net012<1> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m1<1>_L} W={Divider_m1<1>_W} nf={Divider_m1<1>_Nf}
Xm1<2> out<180> net012<2> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m1<2>_L} W={Divider_m1<2>_W} nf={Divider_m1<2>_Nf}
Xm1<3> out<270> net012<3> VDDD VDDD sky130_fd_pr__pfet_01v8 L={Divider_m1<3>_L} W={Divider_m1<3>_W} nf={Divider_m1<3>_Nf}
.ends Divider
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: 4Phase
** View name: schematic
** Digital
.subckt TO65_20200429_4Phase_schematic clk clkb ph<0> ph<1> ph<2> ph<3> set setb VDDD VSSD
xi27<0> d1<0> clkb ph<0> VDDD VSSD AND2
xi27<1> d1<90> clk ph<1> VDDD VSSD AND2
xi27<2> d1<180> clkb ph<2> VDDD VSSD AND2
xi27<3> d1<270> clk ph<3> VDDD VSSD AND2
xi17 clk clkb d1<0> d1<90> d1<180> d1<270> set setb VDDD VSSD Divider
.ends TO65_20200429_4Phase_schematic
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK_DIST_NW1
** View name: schematic
** Digital
.subckt CLK_DIST_NW1 clk clk0 clk180 clk270 clk90 clkb set setb VDDD VSSD
xi3 ph<3> net11 VDDD VSSD INVx1_8Phase_schematic
xi2 ph<2> net10 VDDD VSSD INVx1_8Phase_schematic
xi1 ph<1> net9 VDDD VSSD INVx1_8Phase_schematic
xi0 ph<0> net8 VDDD VSSD INVx1_8Phase_schematic
xi4 net8 clk0 VDDD VSSD INVx4_8Phase
xi5 net9 clk90 VDDD VSSD INVx4_8Phase
xi6 net10 clk180 VDDD VSSD INVx4_8Phase
xi7 net11 clk270 VDDD VSSD INVx4_8Phase
xi28 clk clkb ph<0> ph<1> ph<2> ph<3> set setb VDDD VSSD TO65_20200429_4Phase_schematic
.ends CLK_DIST_NW1
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK_BUFFER_4X
** View name: schematic
** Digital
.subckt CLK_BUFFER_4X in out VDDD VSSD
xi0<0> in net2 VDDD VSSD INVx4_8Phase
xi0<1> in net2 VDDD VSSD INVx4_8Phase
xi0<2> in net2 VDDD VSSD INVx4_8Phase
xi0<3> in net2 VDDD VSSD INVx4_8Phase
xi1<0> net2 out VDDD VSSD INVx4_8Phase
xi1<1> net2 out VDDD VSSD INVx4_8Phase
xi1<2> net2 out VDDD VSSD INVx4_8Phase
xi1<3> net2 out VDDD VSSD INVx4_8Phase
.ends CLK_BUFFER_4X
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK_DIST_NW2
** View name: schematic
** Digital
.subckt CLK_DIST_NW2 clk clk0 clk180 clk270 clk90 clkb set setb VDDD VSSD
xi0 clk clk1 clk3 clk4 clk2 clkb set setb VDDD VSSD CLK_DIST_NW1
xi5 clk4 clk270 VDDD VSSD CLK_BUFFER_4X
xi4 clk3 clk180 VDDD VSSD CLK_BUFFER_4X
xi3 clk2 clk90 VDDD VSSD CLK_BUFFER_4X
xi1 clk1 clk0 VDDD VSSD CLK_BUFFER_4X
.ends CLK_DIST_NW2
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK_IO_DIST_NW1
** View name: schematic
** Digital
.subckt CLK_IO_DIST_NW1 clk0 clk180 clk270 clk90 _net1 _net0 set VDDD VSSD
xi0 _net0 _net1 net15 net16 VDDD VSSD CLK_IO
xi1 net16 clk0 clk180 clk270 clk90 net15 set net14 VDDD VSSD CLK_DIST_NW2
xi2 set net14 VDDD VSSD INVx1_8Phase_schematic
.ends CLK_IO_DIST_NW1
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: CLK4Phase_BUFFER_4X
** View name: schematic
** Digital
.subckt CLK4Phase_BUFFER_4X clk1 clk1_buf clk2 clk2_buf clk3 clk3_buf clk4 clk4_buf VDDD VSSD
xi4 clk3 clk3_buf VDDD VSSD CLK_BUFFER_4X
xi3 clk4 clk4_buf VDDD VSSD CLK_BUFFER_4X
xi2 clk2 clk2_buf VDDD VSSD CLK_BUFFER_4X
xi0 clk1 clk1_buf VDDD VSSD CLK_BUFFER_4X
.ends CLK4Phase_BUFFER_4X
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: MIMO_Beamformers_CLK_NW2
** View name: schematic
.subckt MIMO_Beamformers_CLK_NW2 clk0 clk180 clk270 clk90 _net12 _net13 _net14 _net15 _net0 _net1 _net2 _net3 _net20 _net21 _net22 _net23 _net16 _net17 _net18 _net19 _net24 _net25 set vcmbias vdda_bb VDDD vssa_bb VSSD _net4 _net5 _net6 _net7 _net8 _net9 _net10 _net11
xi11 clk0_k01 clk180_k01 clk90_k01 clk270_k01 clk90_k01 clk270_k01 clk180_k01 clk0_k01 clk180_k01 clk0_k01 clk270_k01 clk90_k01 clk270_k01 clk90_k01 clk0_k01 clk180_k01 _net0 _net1 _net2 _net3 vcmbias _net4 _net5 _net6 _net7 _net8 _net9 _net10 _net11 vdda_bb vssa_bb bottom_plate_4path_BB_beamformer
xi9 clk0_k01 clk180_k01 clk90_k01 clk270_k01 clk0_k01 clk180_k01 clk90_k01 clk270_k01 clk0_k01 clk180_k01 clk90_k01 clk270_k01 clk0_k01 clk180_k01 clk90_k01 clk270_k01 _net12 _net13 _net14 _net15 vcmbias _net4 _net5 _net6 _net7 _net8 _net9 _net10 _net11 vdda_bb vssa_bb bottom_plate_4path_BB_beamformer
xi12 clk0_k23 clk180_k23 clk90_k23 clk270_k23 clk270_k23 clk90_k23 clk0_k23 clk180_k23 clk180_k23 clk0_k23 clk270_k23 clk90_k23 clk90_k23 clk270_k23 clk180_k23 clk0_k23 _net16 _net17 _net18 _net19 vcmbias _net4 _net5 _net6 _net7 _net8 _net9 _net10 _net11 vdda_bb vssa_bb bottom_plate_4path_BB_beamformer
xi10 clk0_k23 clk180_k23 clk90_k23 clk270_k23 clk180_k23 clk0_k23 clk270_k23 clk90_k23 clk0_k23 clk180_k23 clk90_k23 clk270_k23 clk180_k23 clk0_k23 clk270_k23 clk90_k23 _net20 _net21 _net22 _net23 vcmbias _net4 _net5 _net6 _net7 _net8 _net9 _net10 _net11 vdda_bb vssa_bb bottom_plate_4path_BB_beamformer
xi0 clk0 clk180 clk270 clk90 _net24 _net25 set VDDD VSSD CLK_IO_DIST_NW1
xi3 clk0 clk0_k23 clk90 clk90_k23 clk180 clk180_k23 clk270 clk270_k23 VDDD VSSD CLK4Phase_BUFFER_4X
xi2 clk0 clk0_k01 clk90 clk90_k01 clk180 clk180_k01 clk270 clk270_k01 VDDD VSSD CLK4Phase_BUFFER_4X
.ends MIMO_Beamformers_CLK_NW2
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: bottom_plate_4path_mixer_diff_end
** View name: schematic
.subckt bottom_plate_4path_mixer_diff_end clk0 clk90 clk180 clk270 _net1 _net0 vcmbias vdda_q
Xc7 n5 _net0 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c7_W} L={cap_bottom_plate_4path_mixer_diff_end_c7_L} MF=8 m=8
Xc3 n1 _net1 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c3_W} L={cap_bottom_plate_4path_mixer_diff_end_c3_L} MF=8 m=8
Xc8 n6 _net0 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c8_W} L={cap_bottom_plate_4path_mixer_diff_end_c8_L} MF=8 m=8
Xc9 n7 _net0 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c9_W} L={cap_bottom_plate_4path_mixer_diff_end_c9_L} MF=8 m=8
Xc5 n3 _net1 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c5_W} L={cap_bottom_plate_4path_mixer_diff_end_c5_L} MF=8 m=8
Xc4 n2 _net1 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c4_W} L={cap_bottom_plate_4path_mixer_diff_end_c4_L} MF=8 m=8
Xc6 n4 _net1 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c6_W} L={cap_bottom_plate_4path_mixer_diff_end_c6_L} MF=8 m=8
Xc10 n8 _net0 sky130_fd_pr__cap_mim_m3_1 W={cap_bottom_plate_4path_mixer_diff_end_c10_W} L={cap_bottom_plate_4path_mixer_diff_end_c10_L} MF=8 m=8
Xm0 n1 clk0 n5 vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m0_L} W={bottom_plate_4path_mixer_diff_end_m0_W} nf={bottom_plate_4path_mixer_diff_end_m0_Nf}
Xm1 n2 clk90 n6 vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m1_L} W={bottom_plate_4path_mixer_diff_end_m1_W} nf={bottom_plate_4path_mixer_diff_end_m1_Nf}
Xm2 n3 clk180 n7 vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m2_L} W={bottom_plate_4path_mixer_diff_end_m2_W} nf={bottom_plate_4path_mixer_diff_end_m2_Nf}
Xm3 n4 clk270 n8 vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m3_L} W={bottom_plate_4path_mixer_diff_end_m3_W} nf={bottom_plate_4path_mixer_diff_end_m3_Nf}
Xm4 n1 clk0 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m4_L} W={bottom_plate_4path_mixer_diff_end_m4_W} nf={bottom_plate_4path_mixer_diff_end_m4_Nf}
Xm5 n2 clk90 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m5_L} W={bottom_plate_4path_mixer_diff_end_m5_W} nf={bottom_plate_4path_mixer_diff_end_m5_Nf}
Xm6 n3 clk180 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m6_L} W={bottom_plate_4path_mixer_diff_end_m6_W} nf={bottom_plate_4path_mixer_diff_end_m6_Nf}
Xm7 n4 clk270 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m7_L} W={bottom_plate_4path_mixer_diff_end_m7_W} nf={bottom_plate_4path_mixer_diff_end_m7_Nf}
Xm8 n5 clk0 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m8_L} W={bottom_plate_4path_mixer_diff_end_m8_W} nf={bottom_plate_4path_mixer_diff_end_m8_Nf}
Xm9 n6 clk90 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m9_L} W={bottom_plate_4path_mixer_diff_end_m9_W} nf={bottom_plate_4path_mixer_diff_end_m9_Nf}
Xm10 n7 clk180 vcmbias vcmbias sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m10_L} W={bottom_plate_4path_mixer_diff_end_m10_W} nf={bottom_plate_4path_mixer_diff_end_m10_Nf}
Xm11 n8 clk270 vcmbias vdda_q sky130_fd_pr__nfet_01v8 L={bottom_plate_4path_mixer_diff_end_m11_L} W={bottom_plate_4path_mixer_diff_end_m11_W} nf={bottom_plate_4path_mixer_diff_end_m11_Nf}
** vdda_q was floating add to one port @jitesh to fix it
.ends bottom_plate_4path_mixer_diff_end
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: MIMO_mixers_bottom_plate
** View name: schematic
.subckt MIMO_mixers_bottom_plate clk0 clk180 clk270 clk90 vcmbias vdda_q _net0 _net1 _net2 _net3 _net4 _net5 _net6 _net7
xi0 clk0 clk90 clk180 clk270 _net0 _net1 vcmbias vdda_q bottom_plate_4path_mixer_diff_end
xi1 clk0 clk90 clk180 clk270 _net2 _net3 vcmbias vdda_q bottom_plate_4path_mixer_diff_end
xi2 clk0 clk90 clk180 clk270 _net4 _net5 vcmbias vdda_q bottom_plate_4path_mixer_diff_end
xi3 clk0 clk90 clk180 clk270 _net6 _net7 vcmbias vdda_q bottom_plate_4path_mixer_diff_end
.ends MIMO_mixers_bottom_plate
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: MIMO_MIXER_CLK_BUFFER
** View name: schematic
.subckt MIMO_MIXER_CLK_BUFFER clk1 clk2 clk3 clk4 vcmbias vdda_q VDDD VSSD _net0 _net1 _net2 _net3 _net4 _net5 _net6 _net7
xi0 clk0 clk180 clk270 clk90 vcmbias vdda_q _net0 _net1 _net2 _net3 _net4 _net5 _net6 _net7 MIMO_mixers_bottom_plate
xi3<1> clk3 clk180 VDDD VSSD CLK_BUFFER_4X
xi3<0> clk3 clk180 VDDD VSSD CLK_BUFFER_4X
xi2<1> clk1 clk0 VDDD VSSD CLK_BUFFER_4X
xi2<0> clk1 clk0 VDDD VSSD CLK_BUFFER_4X
xi1<1> clk2 clk90 VDDD VSSD CLK_BUFFER_4X
xi1<0> clk2 clk90 VDDD VSSD CLK_BUFFER_4X
xi4<1> clk4 clk270 VDDD VSSD CLK_BUFFER_4X
xi4<0> clk4 clk270 VDDD VSSD CLK_BUFFER_4X
.ends MIMO_MIXER_CLK_BUFFER
** End of subcircuit definition.

** Library name: TO65_20200429
** Cell name: mimo_bulk
** View name: schematic
.subckt mimo_bulk _net7 _net25 _net11 _net10 _net9 _net14 _net13 _net12 _net6 _net5 _net4 _net3 _net2 _net1 _net0 _net8 _net16 _net15 set vcmbias vdda_bb VDDD vssa_bb VSSD _net17 _net24 _net22 _net23 _net20 _net21 _net18 _net19
xi0 clk0 clk180 clk270 clk90 _net7 _net25 _net11 _net10 _net9 _net14 _net13 _net12 _net6 _net5 _net4 _net3 _net2 _net1 _net0 _net8 _net16 _net15 set vcmbias vdda_bb VDDD vssa_bb VSSD _net17 _net24 _net22 _net23 _net20 _net21 _net18 _net19 MIMO_Beamformers_CLK_NW2
xi1 clk0 clk90 clk180 clk270 vcmbias vdda_bb VDDD VSSD _net17 _net24 _net22 _net23 _net20 _net21 _net18 _net19 MIMO_MIXER_CLK_BUFFER
.ends mimo_bulk
** End of subcircuit definition.
.ends
