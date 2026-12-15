* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : test_vga
* Source  : ALIGN analog layout examples
* File    : test_vga\test_vga.sp
* ============================================================
* Stats:
*   Subcircuits  : 7
*   Devices (M)  : 36
*   Device types : sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8_lvt
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param nlvt_s_pcell_0_mi1_W=1.3 nlvt_s_pcell_0_mi1_L=0.3 nlvt_s_pcell_0_mi1_M=1 nlvt_s_pcell_0_mi1_Nf=2
.param nlvt_s_pcell_0_mi2_W=1.3 nlvt_s_pcell_0_mi2_L=0.3 nlvt_s_pcell_0_mi2_M=1 nlvt_s_pcell_0_mi2_Nf=2
.param nlvt_s_pcell_0_mi3_W=1.3 nlvt_s_pcell_0_mi3_L=0.3 nlvt_s_pcell_0_mi3_M=1 nlvt_s_pcell_0_mi3_Nf=2
.param nlvt_s_pcell_0_mi4_W=1.3 nlvt_s_pcell_0_mi4_L=0.3 nlvt_s_pcell_0_mi4_M=1 nlvt_s_pcell_0_mi4_Nf=2
.param nlvt_s_pcell_0_mi5_W=1.3 nlvt_s_pcell_0_mi5_L=0.3 nlvt_s_pcell_0_mi5_M=1 nlvt_s_pcell_0_mi5_Nf=2
.param nlvt_s_pcell_0_mi6_W=1.3 nlvt_s_pcell_0_mi6_L=0.3 nlvt_s_pcell_0_mi6_M=1 nlvt_s_pcell_0_mi6_Nf=2
.param plvt_s_pcell_1_mi8_W=2.55 plvt_s_pcell_1_mi8_L=0.35 plvt_s_pcell_1_mi8_M=1 plvt_s_pcell_1_mi8_Nf=2
.param plvt_s_pcell_1_mi7_W=2.55 plvt_s_pcell_1_mi7_L=0.35 plvt_s_pcell_1_mi7_M=1 plvt_s_pcell_1_mi7_Nf=2
.param plvt_s_pcell_1_mi6_W=2.55 plvt_s_pcell_1_mi6_L=0.35 plvt_s_pcell_1_mi6_M=1 plvt_s_pcell_1_mi6_Nf=2
.param plvt_s_pcell_1_mi5_W=2.55 plvt_s_pcell_1_mi5_L=0.35 plvt_s_pcell_1_mi5_M=1 plvt_s_pcell_1_mi5_Nf=2
.param plvt_s_pcell_1_mi4_W=2.55 plvt_s_pcell_1_mi4_L=0.35 plvt_s_pcell_1_mi4_M=1 plvt_s_pcell_1_mi4_Nf=2
.param plvt_s_pcell_1_mi3_W=2.55 plvt_s_pcell_1_mi3_L=0.35 plvt_s_pcell_1_mi3_M=1 plvt_s_pcell_1_mi3_Nf=2
.param plvt_s_pcell_1_mi2_W=2.55 plvt_s_pcell_1_mi2_L=0.35 plvt_s_pcell_1_mi2_M=1 plvt_s_pcell_1_mi2_Nf=2
.param plvt_s_pcell_1_mi1_W=2.55 plvt_s_pcell_1_mi1_L=0.35 plvt_s_pcell_1_mi1_M=1 plvt_s_pcell_1_mi1_Nf=2
.param plvt_s_pcell_2_mi4_W=2.55 plvt_s_pcell_2_mi4_L=0.35 plvt_s_pcell_2_mi4_M=1 plvt_s_pcell_2_mi4_Nf=2
.param plvt_s_pcell_2_mi3_W=2.55 plvt_s_pcell_2_mi3_L=0.35 plvt_s_pcell_2_mi3_M=1 plvt_s_pcell_2_mi3_Nf=2
.param plvt_s_pcell_2_mi2_W=2.55 plvt_s_pcell_2_mi2_L=0.35 plvt_s_pcell_2_mi2_M=1 plvt_s_pcell_2_mi2_Nf=2
.param plvt_s_pcell_2_mi1_W=2.55 plvt_s_pcell_2_mi1_L=0.35 plvt_s_pcell_2_mi1_M=1 plvt_s_pcell_2_mi1_Nf=2
.param plvt_s_pcell_3_mi4_W=2.55 plvt_s_pcell_3_mi4_L=0.35 plvt_s_pcell_3_mi4_M=1 plvt_s_pcell_3_mi4_Nf=2
.param plvt_s_pcell_3_mi3_W=2.55 plvt_s_pcell_3_mi3_L=0.35 plvt_s_pcell_3_mi3_M=1 plvt_s_pcell_3_mi3_Nf=2
.param plvt_s_pcell_3_mi2_W=2.55 plvt_s_pcell_3_mi2_L=0.35 plvt_s_pcell_3_mi2_M=1 plvt_s_pcell_3_mi2_Nf=2
.param plvt_s_pcell_3_mi1_W=2.55 plvt_s_pcell_3_mi1_L=0.35 plvt_s_pcell_3_mi1_M=1 plvt_s_pcell_3_mi1_Nf=2
.param test_vga_inv_als_mqn1_W=1.3 test_vga_inv_als_mqn1_L=0.3 test_vga_inv_als_mqn1_M=1 test_vga_inv_als_mqn1_Nf=2
.param test_vga_inv_als_mqp1_W=1.3 test_vga_inv_als_mqp1_L=0.35 test_vga_inv_als_mqp1_M=1 test_vga_inv_als_mqp1_Nf=2
.param test_vga_mmn16_W=11.55 test_vga_mmn16_L=0.3 test_vga_mmn16_M=1 test_vga_mmn16_Nf=6
.param test_vga_mmn211_W=11.55 test_vga_mmn211_L=0.3 test_vga_mmn211_M=1 test_vga_mmn211_Nf=6
.param test_vga_mmn221_W=11.55 test_vga_mmn221_L=0.3 test_vga_mmn221_M=1 test_vga_mmn221_Nf=6
.param test_vga_mmn23_W=11.55 test_vga_mmn23_L=0.3 test_vga_mmn23_M=1 test_vga_mmn23_Nf=6
.param test_vga_mmn14_W=11.55 test_vga_mmn14_L=0.3 test_vga_mmn14_M=1 test_vga_mmn14_Nf=6
.param test_vga_mmn19_W=11.55 test_vga_mmn19_L=0.3 test_vga_mmn19_M=1 test_vga_mmn19_Nf=6
.param test_vga_mmn20_W=11.55 test_vga_mmn20_L=0.3 test_vga_mmn20_M=1 test_vga_mmn20_Nf=6
.param test_vga_mmn24_W=11.55 test_vga_mmn24_L=0.3 test_vga_mmn24_M=1 test_vga_mmn24_Nf=6
.param test_vga_mmp10_W=10.3 test_vga_mmp10_L=0.35 test_vga_mmp10_M=1 test_vga_mmp10_Nf=4
.param test_vga_mmp91_W=10.3 test_vga_mmp91_L=0.35 test_vga_mmp91_M=1 test_vga_mmp91_Nf=4
.param test_vga_mmp6_W=10.3 test_vga_mmp6_L=0.35 test_vga_mmp6_M=1 test_vga_mmp6_Nf=4
.param test_vga_mmp2_W=10.3 test_vga_mmp2_L=0.35 test_vga_mmp2_M=1 test_vga_mmp2_Nf=4


* --- CIRCUIT DEFINITION ---

.subckt nlvt_s_pcell_0 d g s b
.param m=1
Xmi1 d g inet1 b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi1_L} W={nlvt_s_pcell_0_mi1_W} nf={nlvt_s_pcell_0_mi1_Nf} mult={nlvt_s_pcell_0_mi1_M} m={nlvt_s_pcell_0_mi1_M}
Xmi2 inet1 g inet2 b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi2_L} W={nlvt_s_pcell_0_mi2_W} nf={nlvt_s_pcell_0_mi2_Nf} mult={nlvt_s_pcell_0_mi2_M} m={nlvt_s_pcell_0_mi2_M}
Xmi3 inet2 g inet3 b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi3_L} W={nlvt_s_pcell_0_mi3_W} nf={nlvt_s_pcell_0_mi3_Nf} mult={nlvt_s_pcell_0_mi3_M} m={nlvt_s_pcell_0_mi3_M}
Xmi4 inet3 g inet4 b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi4_L} W={nlvt_s_pcell_0_mi4_W} nf={nlvt_s_pcell_0_mi4_Nf} mult={nlvt_s_pcell_0_mi4_M} m={nlvt_s_pcell_0_mi4_M}
Xmi5 inet4 g inet5 b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi5_L} W={nlvt_s_pcell_0_mi5_W} nf={nlvt_s_pcell_0_mi5_Nf} mult={nlvt_s_pcell_0_mi5_M} m={nlvt_s_pcell_0_mi5_M}
Xmi6 inet5 g s b sky130_fd_pr__nfet_01v8_lvt L={nlvt_s_pcell_0_mi6_L} W={nlvt_s_pcell_0_mi6_W} nf={nlvt_s_pcell_0_mi6_Nf} mult={nlvt_s_pcell_0_mi6_M} m={nlvt_s_pcell_0_mi6_M}
.ends nlvt_s_pcell_0

.subckt plvt_s_pcell_1 d g s b
.param m=1
Xmi8 inet7 g s b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi8_L} W={plvt_s_pcell_1_mi8_W} nf={plvt_s_pcell_1_mi8_Nf} mult={plvt_s_pcell_1_mi8_M} m={plvt_s_pcell_1_mi8_M}
Xmi7 inet6 g inet7 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi7_L} W={plvt_s_pcell_1_mi7_W} nf={plvt_s_pcell_1_mi7_Nf} mult={plvt_s_pcell_1_mi7_M} m={plvt_s_pcell_1_mi7_M}
Xmi6 inet5 g inet6 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi6_L} W={plvt_s_pcell_1_mi6_W} nf={plvt_s_pcell_1_mi6_Nf} mult={plvt_s_pcell_1_mi6_M} m={plvt_s_pcell_1_mi6_M}
Xmi5 inet4 g inet5 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi5_L} W={plvt_s_pcell_1_mi5_W} nf={plvt_s_pcell_1_mi5_Nf} mult={plvt_s_pcell_1_mi5_M} m={plvt_s_pcell_1_mi5_M}
Xmi4 inet3 g inet4 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi4_L} W={plvt_s_pcell_1_mi4_W} nf={plvt_s_pcell_1_mi4_Nf} mult={plvt_s_pcell_1_mi4_M} m={plvt_s_pcell_1_mi4_M}
Xmi3 inet2 g inet3 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi3_L} W={plvt_s_pcell_1_mi3_W} nf={plvt_s_pcell_1_mi3_Nf} mult={plvt_s_pcell_1_mi3_M} m={plvt_s_pcell_1_mi3_M}
Xmi2 inet1 g inet2 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi2_L} W={plvt_s_pcell_1_mi2_W} nf={plvt_s_pcell_1_mi2_Nf} mult={plvt_s_pcell_1_mi2_M} m={plvt_s_pcell_1_mi2_M}
Xmi1 d g inet1 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_1_mi1_L} W={plvt_s_pcell_1_mi1_W} nf={plvt_s_pcell_1_mi1_Nf} mult={plvt_s_pcell_1_mi1_M} m={plvt_s_pcell_1_mi1_M}
.ends plvt_s_pcell_1

.subckt plvt_s_pcell_2 d g s b
.param m=1
Xmi4 inet3 g s b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_2_mi4_L} W={plvt_s_pcell_2_mi4_W} nf={plvt_s_pcell_2_mi4_Nf} mult={plvt_s_pcell_2_mi4_M} m={plvt_s_pcell_2_mi4_M}
Xmi3 inet2 g inet3 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_2_mi3_L} W={plvt_s_pcell_2_mi3_W} nf={plvt_s_pcell_2_mi3_Nf} mult={plvt_s_pcell_2_mi3_M} m={plvt_s_pcell_2_mi3_M}
Xmi2 inet1 g inet2 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_2_mi2_L} W={plvt_s_pcell_2_mi2_W} nf={plvt_s_pcell_2_mi2_Nf} mult={plvt_s_pcell_2_mi2_M} m={plvt_s_pcell_2_mi2_M}
Xmi1 d g inet1 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_2_mi1_L} W={plvt_s_pcell_2_mi1_W} nf={plvt_s_pcell_2_mi1_Nf} mult={plvt_s_pcell_2_mi1_M} m={plvt_s_pcell_2_mi1_M}
.ends plvt_s_pcell_2

.subckt plvt_s_pcell_3 d g s b
.param m=1
Xmi4 inet3 g s b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_3_mi4_L} W={plvt_s_pcell_3_mi4_W} nf={plvt_s_pcell_3_mi4_Nf} mult={plvt_s_pcell_3_mi4_M} m={plvt_s_pcell_3_mi4_M}
Xmi3 inet2 g inet3 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_3_mi3_L} W={plvt_s_pcell_3_mi3_W} nf={plvt_s_pcell_3_mi3_Nf} mult={plvt_s_pcell_3_mi3_M} m={plvt_s_pcell_3_mi3_M}
Xmi2 inet1 g inet2 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_3_mi2_L} W={plvt_s_pcell_3_mi2_W} nf={plvt_s_pcell_3_mi2_Nf} mult={plvt_s_pcell_3_mi2_M} m={plvt_s_pcell_3_mi2_M}
Xmi1 d g inet1 b sky130_fd_pr__pfet_01v8_lvt L={plvt_s_pcell_3_mi1_L} W={plvt_s_pcell_3_mi1_W} nf={plvt_s_pcell_3_mi1_Nf} mult={plvt_s_pcell_3_mi1_M} m={plvt_s_pcell_3_mi1_M}
.ends plvt_s_pcell_3

.subckt test_vga_inv_als in in_b VDDA VSSA
Xmqn1 in_b in VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_inv_als_mqn1_L} W={test_vga_inv_als_mqn1_W} nf={test_vga_inv_als_mqn1_Nf} mult={test_vga_inv_als_mqn1_M} m={test_vga_inv_als_mqn1_M}
Xmqp1 in_b in VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={test_vga_inv_als_mqp1_L} W={test_vga_inv_als_mqp1_W} nf={test_vga_inv_als_mqp1_Nf} mult={test_vga_inv_als_mqp1_M} m={test_vga_inv_als_mqp1_M}
.ends test_vga_inv_als

.subckt test_vga_buf_als in out VDDA VSSA
xi1 net7 out VDDA VSSA test_vga_inv_als
xi0 in net7 VDDA VSSA test_vga_inv_als
.ends test_vga_buf_als

.subckt test_vga cmfb_p1 gain_ctrl[1] gain_ctrl[0] iref VDDA vinn vinp voutn voutp VSSA
xmn29 net093 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn13 net0102 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn30 net092 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn27 net0101 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn31 net091 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn32 net090 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn15 net0103 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
xmn28 net0100 cmfb_p1 VSSA VSSA nlvt_s_pcell_0 m=1
Xmmn16 voutp VDDA net0103 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn16_L} W={test_vga_mmn16_W} nf={test_vga_mmn16_Nf} mult={test_vga_mmn16_M} m={test_vga_mmn16_M}
Xmmn211 voutn gain_ctrl_bf[1] net093 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn211_L} W={test_vga_mmn211_W} nf={test_vga_mmn211_Nf} mult={test_vga_mmn211_M} m={test_vga_mmn211_M}
Xmmn221 voutn gain_ctrl_bf[1] net092 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn221_L} W={test_vga_mmn221_W} nf={test_vga_mmn221_Nf} mult={test_vga_mmn221_M} m={test_vga_mmn221_M}
Xmmn23 voutn gain_ctrl_bf[0] net091 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn23_L} W={test_vga_mmn23_W} nf={test_vga_mmn23_Nf} mult={test_vga_mmn23_M} m={test_vga_mmn23_M}
Xmmn14 voutp gain_ctrl_bf[0] net0102 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn14_L} W={test_vga_mmn14_W} nf={test_vga_mmn14_Nf} mult={test_vga_mmn14_M} m={test_vga_mmn14_M}
Xmmn19 voutp gain_ctrl_bf[1] net0101 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn19_L} W={test_vga_mmn19_W} nf={test_vga_mmn19_Nf} mult={test_vga_mmn19_M} m={test_vga_mmn19_M}
Xmmn20 voutp gain_ctrl_bf[1] net0100 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn20_L} W={test_vga_mmn20_W} nf={test_vga_mmn20_Nf} mult={test_vga_mmn20_M} m={test_vga_mmn20_M}
Xmmn24 voutn VDDA net090 VSSA sky130_fd_pr__nfet_01v8_lvt L={test_vga_mmn24_L} W={test_vga_mmn24_W} nf={test_vga_mmn24_Nf} mult={test_vga_mmn24_M} m={test_vga_mmn24_M}
xmp21 voutp vinn net078 VDDA plvt_s_pcell_1 m=4
xmp20 voutn vinp net078 VDDA plvt_s_pcell_1 m=4
xmp19 voutp vinn net076 VDDA plvt_s_pcell_1 m=4
xmp18 voutn vinp net076 VDDA plvt_s_pcell_1 m=4
xmp5 voutp vinn net88 VDDA plvt_s_pcell_1 m=4
xmp4 voutn vinp net88 VDDA plvt_s_pcell_1 m=4
xmp12 voutp vinn net86 VDDA plvt_s_pcell_1 m=4
xmn0 voutn vinp net86 VDDA plvt_s_pcell_1 m=4
xmn6 iref iref VDDA VDDA plvt_s_pcell_2 m=2
xmp14 net0104 iref VDDA VDDA plvt_s_pcell_3 m=3
xmp01 net0105 iref VDDA VDDA plvt_s_pcell_3 m=3
xmp3 net99 iref VDDA VDDA plvt_s_pcell_3 m=3
xmp0 net100 iref VDDA VDDA plvt_s_pcell_3 m=3
xinv1[1] gain_ctrl_bf[1] gain_ctrlb_bf[1] VDDA VSSA test_vga_inv_als
xinv1[0] gain_ctrl_bf[0] gain_ctrlb_bf[0] VDDA VSSA test_vga_inv_als
xbuf1[1] gain_ctrl[1] gain_ctrl_bf[1] VDDA VSSA test_vga_buf_als
xbuf1[0] gain_ctrl[0] gain_ctrl_bf[0] VDDA VSSA test_vga_buf_als
Xmmp10 net078 gain_ctrlb_bf[1] net0104 VDDA sky130_fd_pr__pfet_01v8_lvt L={test_vga_mmp10_L} W={test_vga_mmp10_W} nf={test_vga_mmp10_Nf} mult={test_vga_mmp10_M} m={test_vga_mmp10_M}
Xmmp91 net076 gain_ctrlb_bf[1] net0105 VDDA sky130_fd_pr__pfet_01v8_lvt L={test_vga_mmp91_L} W={test_vga_mmp91_W} nf={test_vga_mmp91_Nf} mult={test_vga_mmp91_M} m={test_vga_mmp91_M}
Xmmp6 net88 gain_ctrlb_bf[0] net99 VDDA sky130_fd_pr__pfet_01v8_lvt L={test_vga_mmp6_L} W={test_vga_mmp6_W} nf={test_vga_mmp6_Nf} mult={test_vga_mmp6_M} m={test_vga_mmp6_M}
Xmmp2 net86 VSSA net100 VDDA sky130_fd_pr__pfet_01v8_lvt L={test_vga_mmp2_L} W={test_vga_mmp2_W} nf={test_vga_mmp2_Nf} mult={test_vga_mmp2_M} m={test_vga_mmp2_M}
.ends test_vga
