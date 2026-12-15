* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : telescopic_three_stage_flow
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/Telescopic_Three_stage_flow.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 32
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 6 resistors, 4 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_xC7_L=6.485 cap_xC7_W=6.485
.param cap_xC6_L=6.485 cap_xC6_W=6.485
.param cap_xC5_L=11.1 cap_xC5_W=11.1
.param cap_xC1_L=11.1 cap_xC1_W=11.1
.param res_xR8_L=25
.param res_xR4_L=100.12
.param res_xR9_L=20
.param res_xR6q_L=100.12
.param res_xR10_L=20
.param res_xR7_L=25
.param M60_L=0.5 M60_W=22 M60_M=1 M60_Nf=4
.param M105_L=1 M105_W=55 M105_M=4 M105_Nf=8
.param M93_L=0.5 M93_W=22 M93_M=1 M93_Nf=4
.param M110_L=1 M110_W=50 M110_M=1 M110_Nf=8
.param M75_L=1 M75_W=50 M75_M=1 M75_Nf=8
.param M97_L=1 M97_W=55 M97_M=2 M97_Nf=4
.param M24_L=2.5 M24_W=75 M24_M=2 M24_Nf=10
.param M96_L=1 M96_W=55 M96_M=2 M96_Nf=4
.param M21_L=1 M21_W=55 M21_M=2 M21_Nf=4
.param M113_L=1 M113_W=100 M113_M=1 M113_Nf=16
.param M13_L=1 M13_W=100 M13_M=1 M13_Nf=16
.param M102_L=1 M102_W=55 M102_M=2 M102_Nf=4
.param M18_L=1 M18_W=55 M18_M=2 M18_Nf=4
.param M106_L=0.5 M106_W=75 M106_M=2 M106_Nf=10
.param M4_L=1 M4_W=96.25 M4_M=8 M4_Nf=28
.param M3_L=0.5 M3_W=75 M3_M=2 M3_Nf=10
.param M63_L=0.5 M63_W=25 M63_M=1 M63_Nf=4
.param M112_L=2 M112_W=62.5 M112_M=16 M112_Nf=40
.param M73_L=2 M73_W=62.5 M73_M=16 M73_Nf=40
.param M114_L=0.5 M114_W=25 M114_M=1 M114_Nf=4
.param M26_L=4 M26_W=62.5 M26_M=2 M26_Nf=10
.param M90_L=2 M90_W=100 M90_M=1 M90_Nf=4
.param M111_L=2 M111_W=62.5 M111_M=16 M111_Nf=40
.param M14_L=2 M14_W=62.5 M14_M=16 M14_Nf=40
.param M109_L=1 M109_W=62.5 M109_M=32 M109_Nf=80
.param M9_L=1 M9_W=62.5 M9_M=32 M9_Nf=80
.param M7_L=2 M7_W=100 M7_M=1 M7_Nf=4
.param M6_L=0.5 M6_W=62.5 M6_M=2 M6_Nf=10
.param M107_L=0.5 M107_W=62.5 M107_M=2 M107_Nf=10
.param M108_L=2 M108_W=100 M108_M=1 M108_Nf=4
.param M12_L=2 M12_W=56.25 M12_M=4 M12_Nf=10
.param M2_L=2 M2_W=56.25 M2_M=4 M2_Nf=10


* --- CIRCUIT DEFINITION ---
* Generated for: spectre
* Generated on: May  3 15:01:57 2019
* Design library name: 2019_Synthesizing_OTA_copy
* Design cell name: Telescopic_Three_stage_flow
* Design view name: schematic
* simulator lang=spectre
* global 0
* include "/usr/local/packages/tsmc_40/pdk/tsmcN40/../models/spectre/toplevel.scs" section=top_tt

* Library name: 2019_Synthesizing_OTA_copy
* Cell name: Telescopic_Three_stage_flow
* View name: schematic
* terminal mapping: INM	= INM
* INP	= INP
* OUTM	= OUTM
* OUTP	= OUTP
* VBN1	= VBN1
* VDD	= VDD
* VREF	= VREF
* VSS	= VSS
.subckt Telescopic_Three_stage_flow INM INP OUTM OUTP VBN1 VDDA VREF VSSA

* nch Instance M60 = spectre device M60
XM60 net057 net056 net058 VSSA sky130_fd_pr__nfet_01v8 L={M60_L} W={M60_W} nf={M60_Nf} mult={M60_M} m={M60_M}

* nch Instance M105 = spectre device M105
XM105 net058 VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M105_L} W={M105_W} nf={M105_Nf} mult={M105_M} m={M105_M}

* nch Instance M93 = spectre device M93
XM93 VCMFB3 VREF net058 VSSA sky130_fd_pr__nfet_01v8 L={M93_L} W={M93_W} nf={M93_Nf} mult={M93_M} m={M93_M}

* nch Instance M110 = spectre device M110
XM110 VOM2 VCMFB2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={M110_L} W={M110_W} nf={M110_Nf} mult={M110_M} m={M110_M}

* nch Instance M75 = spectre device M75
XM75 VOP2 VCMFB2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={M75_L} W={M75_W} nf={M75_Nf} mult={M75_M} m={M75_M}

* nch Instance M97 = spectre device M97
XM97 VBP VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M97_L} W={M97_W} nf={M97_Nf} mult={M97_M} m={M97_M}

* nch Instance M24 = spectre device M24
XM24 VBN1 VBN1 VBN VSSA sky130_fd_pr__nfet_01v8 L={M24_L} W={M24_W} nf={M24_Nf} mult={M24_M} m={M24_M}

* nch Instance M96 = spectre device M96
XM96 VBP1 VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M96_L} W={M96_W} nf={M96_Nf} mult={M96_M} m={M96_M}

* nch Instance M21 = spectre device M21
XM21 VBN VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M21_L} W={M21_W} nf={M21_Nf} mult={M21_M} m={M21_M}

* nch Instance M113 = spectre device M113
XM113 OUTP VOM2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={M113_L} W={M113_W} nf={M113_Nf} mult={M113_M} m={M113_M}

* nch Instance M13 = spectre device M13
XM13 OUTM VOP2 VSSA VSSA sky130_fd_pr__nfet_01v8 L={M13_L} W={M13_W} nf={M13_Nf} mult={M13_M} m={M13_M}

* nch Instance M102 = spectre device M102
XM102 VOM2 VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M102_L} W={M102_W} nf={M102_Nf} mult={M102_M} m={M102_M}

* nch Instance M18 = spectre device M18
XM18 VOP2 VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M18_L} W={M18_W} nf={M18_Nf} mult={M18_M} m={M18_M}

* nch Instance M106 = spectre device M106
XM106 VOP1 VBN1 net2 VSSA sky130_fd_pr__nfet_01v8 L={M106_L} W={M106_W} nf={M106_Nf} mult={M106_M} m={M106_M}

* nch Instance M4 = spectre device M4
XM4 net1 VBN VSSA VSSA sky130_fd_pr__nfet_01v8 L={M4_L} W={M4_W} nf={M4_Nf} mult={M4_M} m={M4_M}

* nch Instance M3 = spectre device M3
XM3 VOM1 VBN1 net4 VSSA sky130_fd_pr__nfet_01v8 L={M3_L} W={M3_W} nf={M3_Nf} mult={M3_M} m={M3_M}

* pch Instance M63 = spectre device M63
XM63 net057 net057 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M63_L} W={M63_W} nf={M63_Nf} mult={M63_M} m={M63_M}

* pch Instance M112 = spectre device M112
XM112 OUTP VCMFB3 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M112_L} W={M112_W} nf={M112_Nf} mult={M112_M} m={M112_M}

* pch Instance M73 = spectre device M73
XM73 OUTM VCMFB3 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M73_L} W={M73_W} nf={M73_Nf} mult={M73_M} m={M73_M}

* pch Instance M114 = spectre device M114
XM114 VCMFB3 net057 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M114_L} W={M114_W} nf={M114_Nf} mult={M114_M} m={M114_M}

* pch Instance M26 = spectre device M26
XM26 VBP1 VBP1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M26_L} W={M26_W} nf={M26_Nf} mult={M26_M} m={M26_M}

* pch Instance M90 = spectre device M90
XM90 VBP VBP VDDA VDDA sky130_fd_pr__pfet_01v8 L={M90_L} W={M90_W} nf={M90_Nf} mult={M90_M} m={M90_M}

* pch Instance M111 = spectre device M111
XM111 OUTP VBP VDDA VDDA sky130_fd_pr__pfet_01v8 L={M111_L} W={M111_W} nf={M111_Nf} mult={M111_M} m={M111_M}

* pch Instance M14 = spectre device M14
XM14 OUTM VBP VDDA VDDA sky130_fd_pr__pfet_01v8 L={M14_L} W={M14_W} nf={M14_Nf} mult={M14_M} m={M14_M}

* pch Instance M109 = spectre device M109
XM109 VOM2 VOP1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M109_L} W={M109_W} nf={M109_Nf} mult={M109_M} m={M109_M}

* pch Instance M9 = spectre device M9
XM9 VOP2 VOM1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M9_L} W={M9_W} nf={M9_Nf} mult={M9_M} m={M9_M}

* pch Instance M7 = spectre device M7
XM7 net07 VCMFB1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M7_L} W={M7_W} nf={M7_Nf} mult={M7_M} m={M7_M}

* pch Instance M6 = spectre device M6
XM6 VOM1 VBP1 net07 VDDA sky130_fd_pr__pfet_01v8 L={M6_L} W={M6_W} nf={M6_Nf} mult={M6_M} m={M6_M}

* pch Instance M107 = spectre device M107
XM107 VOP1 VBP1 net08 VDDA sky130_fd_pr__pfet_01v8 L={M107_L} W={M107_W} nf={M107_Nf} mult={M107_M} m={M107_M}

* pch Instance M108 = spectre device M108
XM108 net08 VCMFB1 VDDA VDDA sky130_fd_pr__pfet_01v8 L={M108_L} W={M108_W} nf={M108_Nf} mult={M108_M} m={M108_M}

* cfmom Instance C7 = spectre device C7
xC7 VOP1 OUTM sky130_fd_pr__cap_mim_m3_1 W={cap_xC7_W} L={cap_xC7_L} MF=1 m=1

* cfmom Instance C6 = spectre device C6
xC6 VOM1 OUTP sky130_fd_pr__cap_mim_m3_1 W={cap_xC6_W} L={cap_xC6_L} MF=1 m=1

* cfmom Instance C5 = spectre device C5
xC5 VOM2 OUTM sky130_fd_pr__cap_mim_m3_1 W={cap_xC5_W} L={cap_xC5_L} MF=1 m=1

* cfmom Instance C1 = spectre device C1
xC1 VOM2 OUTP sky130_fd_pr__cap_mim_m3_1 W={cap_xC1_W} L={cap_xC1_L} MF=1 m=1
xR8 VCMFB2 VOM2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR8_L} mult=1 m=1

* Series configuration of R4
xR4 VOP1 VCMFB1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR4_L} mult=1 m=1
* End of R4

xR9 OUTP net056 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR9_L} mult=1 m=1

* Series configuration of R6q
xR6q VCMFB1 VOM1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR6q_L} mult=1 m=1
* End of R6q

xR10 net056 OUTM VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR10_L} mult=1 m=1

xR7 VOP2 VCMFB2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_xR7_L} mult=1 m=1


* nch_25ud18_mac Instance M12 = spectre device M12
XM12 net4 INP net1 VSSA sky130_fd_pr__nfet_01v8 L={M12_L} W={M12_W} nf={M12_Nf} mult={M12_M} m={M12_M}

* nch_25ud18_mac Instance M2 = spectre device M2
XM2 net2 INM net1 VSSA sky130_fd_pr__nfet_01v8 L={M2_L} W={M2_W} nf={M2_Nf} mult={M2_M} m={M2_M}
.ends Telescopic_Three_stage_flow
* simulatorOptions options reltol=1e-3 vabstol=1e-6 iabstol=1e-12 temp=27 //    tnom=27 scalem=1.0 scale=1.0 gmin=1e-12 rforce=1 maxnotes=5 maxwarns=5 //    digits=5 cols=80 pivrel=1e-3 sensfile="../psf/sens.output" //    checklimitdest=psf
* modelParameter info what=models where=rawfile
* element info what=inst where=rawfile
* outputParameter info what=output where=rawfile
* designParamVals info what=parameters where=rawfile
* primitives info what=primitives where=rawfile
* subckts info what=subckts where=rawfile
* saveOptions options save=allpub
