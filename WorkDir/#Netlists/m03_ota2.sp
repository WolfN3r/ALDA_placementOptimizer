* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : ota2
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/ota2.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 35
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8 sky130_fd_pr__pfet_01v8_hvt sky130_fd_pr__pfet_01v8_lvt sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 6 resistors, 8 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_xC7_L=3.48 cap_xC7_W=3.48
.param cap_xC6_L=3.48 cap_xC6_W=3.48
.param cap_xC5_L=2.595 cap_xC5_W=2.595
.param cap_xC4_L=2.595 cap_xC4_W=2.595
.param cap_xC3_L=17.39 cap_xC3_W=17.39
.param cap_xC2_L=17.39 cap_xC2_W=17.39
.param cap_xC1_L=8.3 cap_xC1_W=8.3
.param cap_xC0_L=8.3 cap_xC0_W=8.3
.param res_xR11_L=54
.param res_xR14_L=54
.param res_xR5_L=100.12
.param res_xR12_L=100.12
.param res_xR13_L=90
.param res_xR0_L=90
.param M36_L=0.4 M36_W=8 M36_M=1 M36_Nf=2
.param M33_L=0.3 M33_W=12 M33_M=1 M33_Nf=4
.param M32_L=0.3 M32_W=18 M32_M=1 M32_Nf=6
.param M21_L=0.3 M21_W=13.5 M21_M=1 M21_Nf=6
.param M20_L=0.3 M20_W=13.5 M20_M=1 M20_Nf=6
.param M18_L=0.6 M18_W=74.25 M18_M=4 M18_Nf=33
.param M17_L=0.6 M17_W=74.25 M17_M=4 M17_Nf=33
.param M7_L=0.3 M7_W=29.25 M7_M=1 M7_Nf=13
.param M8_L=0.6 M8_W=72 M8_M=4 M8_Nf=32
.param M9_L=0.3 M9_W=67.5 M9_M=4 M9_Nf=30
.param M10_L=0.6 M10_W=72 M10_M=4 M10_Nf=32
.param M12_L=0.3 M12_W=67.5 M12_M=4 M12_Nf=30
.param M1_L=0.3 M1_W=58.5 M1_M=4 M1_Nf=104
.param M19_L=0.3 M19_W=24.75 M19_M=1 M19_Nf=11
.param M16_L=0.3 M16_W=29.25 M16_M=1 M16_Nf=13
.param M15_L=0.3 M15_W=29.25 M15_M=1 M15_Nf=13
.param M14_L=0.6 M14_W=3 M14_M=1 M14_Nf=2
.param M13_L=0.3 M13_W=11.25 M13_M=1 M13_Nf=5
.param M3_L=0.3 M3_W=11.25 M3_M=1 M3_Nf=5
.param M4_L=0.3 M4_W=29.25 M4_M=1 M4_Nf=13
.param M2_L=0.3 M2_W=29.25 M2_M=1 M2_Nf=13
.param M74_L=0.35 M74_W=60 M74_M=2 M74_Nf=40
.param M71_L=0.35 M71_W=60 M71_M=2 M71_Nf=20
.param M70_L=0.35 M70_W=60 M70_M=2 M70_Nf=20
.param M69_L=0.35 M69_W=18 M69_M=1 M69_Nf=6
.param M68_L=0.35 M68_W=18 M68_M=1 M68_Nf=6
.param M35_L=0.6 M35_W=54 M35_M=4 M35_Nf=24
.param M34_L=0.6 M34_W=54 M34_M=4 M34_Nf=24
.param M27_L=0.6 M27_W=78 M27_M=4 M27_Nf=26
.param M26_L=0.6 M26_W=78 M26_M=4 M26_Nf=26
.param M28_L=0.35 M28_W=3 M28_M=1 M28_Nf=1
.param M25_L=0.35 M25_W=12 M25_M=1 M25_Nf=4
.param M24_L=0.35 M24_W=18 M24_M=1 M24_Nf=6
.param M50_L=0.4 M50_W=100 M50_M=4 M50_Nf=40
.param M6_L=0.6 M6_W=3 M6_M=1 M6_Nf=2


* --- CIRCUIT DEFINITION ---
.subckt OTA_2 VSSA IBIAS VCM VDDA VIM VIP VOM VOP
    XM36 net0134 PCAS VDDA VDDA sky130_fd_pr__pfet_01v8_hvt L={M36_L} W={M36_W} nf={M36_Nf} mult={M36_M} m={M36_M}
    xC7 vtail VOP sky130_fd_pr__cap_mim_m3_1 W={cap_xC7_W} L={cap_xC7_L} MF=1 m=1
    xC6 VOM vtail sky130_fd_pr__cap_mim_m3_1 W={cap_xC6_W} L={cap_xC6_L} MF=1 m=1
    xC5 VOM net0101 sky130_fd_pr__cap_mim_m3_1 W={cap_xC5_W} L={cap_xC5_L} MF=1 m=1
    xC4 net0101 VOP sky130_fd_pr__cap_mim_m3_1 W={cap_xC4_W} L={cap_xC4_L} MF=1 m=1
    xC3 VIM net096 sky130_fd_pr__cap_mim_m3_1 W={cap_xC3_W} L={cap_xC3_L} MF=1 m=1
    xC2 VIP net092 sky130_fd_pr__cap_mim_m3_1 W={cap_xC2_W} L={cap_xC2_L} MF=1 m=1
    xC1 VO1P net0118 sky130_fd_pr__cap_mim_m3_1 W={cap_xC1_W} L={cap_xC1_L} MF=1 m=1
    xC0 net0118 VO1M sky130_fd_pr__cap_mim_m3_1 W={cap_xC0_W} L={cap_xC0_L} MF=1 m=1
    XM33 net0138 net077 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M33_L} W={M33_W} nf={M33_Nf} mult={M33_M} m={M33_M}
    XM32 net0136 net077 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M32_L} W={M32_W} nf={M32_Nf} mult={M32_M} m={M32_M}
    XM21 net0104 net0101 CMFBTAIL VSSA sky130_fd_pr__nfet_01v8_lvt L={M21_L} W={M21_W} nf={M21_Nf} mult={M21_M} m={M21_M}
    XM20 vtail VCM CMFBTAIL VSSA sky130_fd_pr__nfet_01v8_lvt L={M20_L} W={M20_W} nf={M20_Nf} mult={M20_M} m={M20_M}
    XM18 VO1P IBIAS net0131 VSSA sky130_fd_pr__nfet_01v8_lvt L={M18_L} W={M18_W} nf={M18_Nf} mult={M18_M} m={M18_M}
    XM17 VO1M IBIAS net0133 VSSA sky130_fd_pr__nfet_01v8_lvt L={M17_L} W={M17_W} nf={M17_Nf} mult={M17_M} m={M17_M}
    XM7 CMFBTAIL NBIAS_TAIL VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M7_L} W={M7_W} nf={M7_Nf} mult={M7_M} m={M7_M}
    XM8 net0133 VIP NTAIL VSSA sky130_fd_pr__nfet_01v8_lvt L={M8_L} W={M8_W} nf={M8_Nf} mult={M8_M} m={M8_M}
    XM9 VOM net092 vs VSSA sky130_fd_pr__nfet_01v8_lvt L={M9_L} W={M9_W} nf={M9_Nf} mult={M9_M} m={M9_M}
    XM10 net0131 VIM NTAIL VSSA sky130_fd_pr__nfet_01v8_lvt L={M10_L} W={M10_W} nf={M10_Nf} mult={M10_M} m={M10_M}
    XM12 VOP net096 vs VSSA sky130_fd_pr__nfet_01v8_lvt L={M12_L} W={M12_W} nf={M12_Nf} mult={M12_M} m={M12_M}
    XM1 NTAIL NBIAS_TAIL VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M1_L} W={M1_W} nf={M1_Nf} mult={M1_M} m={M1_M}
    XM19 IBIAS IBIAS NBIAS_TAIL VSSA sky130_fd_pr__nfet_01v8_lvt L={M19_L} W={M19_W} nf={M19_Nf} mult={M19_M} m={M19_M}
    XM16 PCAS VCM VN1 VSSA sky130_fd_pr__nfet_01v8_lvt L={M16_L} W={M16_W} nf={M16_Nf} mult={M16_M} m={M16_M}
    XM15 NBIAS_TAIL VCM VN2 VSSA sky130_fd_pr__nfet_01v8_lvt L={M15_L} W={M15_W} nf={M15_Nf} mult={M15_M} m={M15_M}
    XM14 INCM2 INCM2 net0137 VSSA sky130_fd_pr__nfet_01v8_lvt L={M14_L} W={M14_W} nf={M14_Nf} mult={M14_M} m={M14_M}
    XM13 net077 VCM net0135 VSSA sky130_fd_pr__nfet_01v8_lvt L={M13_L} W={M13_W} nf={M13_Nf} mult={M13_M} m={M13_M}
    XM3 net0135 NBIAS_TAIL VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M3_L} W={M3_W} nf={M3_Nf} mult={M3_M} m={M3_M}
    XM4 VN2 NBIAS_TAIL VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M4_L} W={M4_W} nf={M4_Nf} mult={M4_M} m={M4_M}
    XM2 VN1 NBIAS_TAIL VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M2_L} W={M2_W} nf={M2_Nf} mult={M2_M} m={M2_M}
    XM74 PTAIL net0118 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M74_L} W={M74_W} nf={M74_Nf} mult={M74_M} m={M74_M}
    XM71 VOP VO1M VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M71_L} W={M71_W} nf={M71_Nf} mult={M71_M} m={M71_M}
    XM70 VOM VO1P VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M70_L} W={M70_W} nf={M70_Nf} mult={M70_M} m={M70_M}
    XM69 net0104 net0104 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M69_L} W={M69_W} nf={M69_Nf} mult={M69_M} m={M69_M}
    XM68 vtail net0104 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M68_L} W={M68_W} nf={M68_Nf} mult={M68_M} m={M68_M}
    XM35 net0132 VIP PTAIL VDDA sky130_fd_pr__pfet_01v8_lvt L={M35_L} W={M35_W} nf={M35_Nf} mult={M35_M} m={M35_M}
    XM34 net0130 VIM PTAIL VDDA sky130_fd_pr__pfet_01v8_lvt L={M34_L} W={M34_W} nf={M34_Nf} mult={M34_M} m={M34_M}
    XM27 VO1P PCAS net0130 VDDA sky130_fd_pr__pfet_01v8_lvt L={M27_L} W={M27_W} nf={M27_Nf} mult={M27_M} m={M27_M}
    XM26 VO1M PCAS net0132 VDDA sky130_fd_pr__pfet_01v8_lvt L={M26_L} W={M26_W} nf={M26_Nf} mult={M26_M} m={M26_M}
    XM28 PCAS PCAS net0134 VDDA sky130_fd_pr__pfet_01v8_lvt L={M28_L} W={M28_W} nf={M28_Nf} mult={M28_M} m={M28_M}
    XM25 INCM2 PCAS net0138 VDDA sky130_fd_pr__pfet_01v8_lvt L={M25_L} W={M25_W} nf={M25_Nf} mult={M25_M} m={M25_M}
    XM24 net077 PCAS net0136 VDDA sky130_fd_pr__pfet_01v8_lvt L={M24_L} W={M24_W} nf={M24_Nf} mult={M24_M} m={M24_M}
    XM50 vs vtail VSSA VSSA sky130_fd_pr__nfet_01v8 L={M50_L} W={M50_W} nf={M50_Nf} mult={M50_M} m={M50_M}
    XM6 net0137 INCM2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={M6_L} W={M6_W} nf={M6_Nf} mult={M6_M} m={M6_M}

xR11 net0101 VOM VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR11_L} mult=1 m=1

xR14 VOP net0101 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR14_L} mult=1 m=1

xR5 VO1M net0118 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR5_L} mult=1 m=1

xR12 net0118 VO1P VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR12_L} mult=1 m=1

xR13 net096 INCM2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR13_L} mult=1 m=1

xR0 net092 INCM2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR0_L} mult=1 m=1


.ends OTA_2
