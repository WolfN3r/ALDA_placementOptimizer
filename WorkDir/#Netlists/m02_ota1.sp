* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : ota1
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/ota1.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 23
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8 sky130_fd_pr__pfet_01v8_lvt
*   Passives     : 0 resistors, 2 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_xC1_L=19.55 cap_xC1_W=19.55
.param cap_xC0_L=19.55 cap_xC0_W=19.55
.param MP1c_L=0.3 MP1c_W=40 MP1c_M=1 MP1c_Nf=8
.param M20_L=0.3 M20_W=40 M20_M=1 M20_Nf=8
.param M7_L=0.3 M7_W=40 M7_M=1 M7_Nf=8
.param M5_L=0.3 M5_W=40 M5_M=1 M5_Nf=8
.param MP1a_L=0.3 MP1a_W=100 MP1a_M=1 MP1a_Nf=20
.param MP1b_L=0.3 MP1b_W=100 MP1b_M=1 MP1b_Nf=20
.param M10_L=0.3 M10_W=80 M10_M=1 M10_Nf=16
.param M9_L=0.3 M9_W=30 M9_M=1 M9_Nf=6
.param M6_L=0.3 M6_W=30 M6_M=1 M6_Nf=6
.param M13_L=0.3 M13_W=10 M13_M=1 M13_Nf=2
.param M12_L=0.3 M12_W=10 M12_M=1 M12_Nf=2
.param M11_L=0.3 M11_W=20 M11_M=1 M11_Nf=4
.param M4_L=0.3 M4_W=20 M4_M=1 M4_Nf=4
.param M19_L=0.35 M19_W=40 M19_M=1 M19_Nf=8
.param M17_L=0.35 M17_W=40 M17_M=1 M17_Nf=8
.param M15_L=0.35 M15_W=40 M15_M=1 M15_Nf=8
.param M25_L=0.35 M25_W=60 M25_M=1 M25_Nf=12
.param M23_L=0.35 M23_W=60 M23_M=1 M23_Nf=12
.param M3_L=0.35 M3_W=60 M3_M=1 M3_Nf=12
.param M1_L=0.35 M1_W=60 M1_M=1 M1_Nf=12
.param M18_L=0.35 M18_W=40 M18_M=1 M18_Nf=8
.param M0_L=1.25 M0_W=75 M0_M=2 M0_Nf=12
.param M2_L=1.25 M2_W=75 M2_M=2 M2_Nf=12


* --- CIRCUIT DEFINITION ---
* Generated for: spectre
* Generated on: Dec  9 17:25:45 2018
* Design library name: Two_stage_miller
* Design cell name: Core
* Design view name: schematic
* simulator lang=spectre
* global 0
* include "/usr/local/packages/tsmc_40/pdk/tsmcN40/../models/spectre/toplevel.scs" section=top_tt

* Library name: Two_stage_miller
* Cell name: Core
* View name: schematic
* terminal mapping: INM	= INM
* INP	= INP
* OUTM	= OUTM
* OUTP	= OUTP
* VBIAS_P	= VBIAS_P
* VDD	= VDD
* VREF	= VREF
* VSS	= VSS
.subckt Core_test_flow INM INP OUTM OUTP VBIAS_P VDDA VREF VSSA
* pch Instance MP1c = spectre device MP1c
XMP1c net020 VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={MP1c_L} W={MP1c_W} nf={MP1c_Nf} mult={MP1c_M} m={MP1c_M}

* pch Instance M20 = spectre device M20
XM20 net028 VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={M20_L} W={M20_W} nf={M20_Nf} mult={M20_M} m={M20_M}

* pch Instance M7 = spectre device M7
XM7 vbias_n VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={M7_L} W={M7_W} nf={M7_Nf} mult={M7_M} m={M7_M}

* pch Instance M5 = spectre device M5
XM5 VBIAS_P VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={M5_L} W={M5_W} nf={M5_Nf} mult={M5_M} m={M5_M}

* pch Instance MP1a = spectre device MP1a
XMP1a intm VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={MP1a_L} W={MP1a_W} nf={MP1a_Nf} mult={MP1a_M} m={MP1a_M}

* pch Instance MP1b = spectre device MP1b
XMP1b intp VBIAS_P VDDA VDDA sky130_fd_pr__pfet_01v8 L={MP1b_L} W={MP1b_W} nf={MP1b_Nf} mult={MP1b_M} m={MP1b_M}

* cfmom_2t Instance C1 = spectre device C1
xC1 OUTM net037 sky130_fd_pr__cap_mim_m3_1 W={cap_xC1_W} L={cap_xC1_L} MF=1 m=1

* cfmom_2t Instance C0 = spectre device C0
xC0 OUTP net047 sky130_fd_pr__cap_mim_m3_1 W={cap_xC0_W} L={cap_xC0_L} MF=1 m=1

* nch_lvt Instance M10 = spectre device M10
XM10 net7 vbias_n VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M10_L} W={M10_W} nf={M10_Nf} mult={M10_M} m={M10_M}

* nch_lvt Instance M9 = spectre device M9
XM9 OUTM vbias_n VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M9_L} W={M9_W} nf={M9_Nf} mult={M9_M} m={M9_M}

* nch_lvt Instance M6 = spectre device M6
XM6 OUTP vbias_n VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M6_L} W={M6_W} nf={M6_Nf} mult={M6_M} m={M6_M}

* nch_lvt Instance M13 = spectre device M13
XM13 vcmfb vcmfb VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M13_L} W={M13_W} nf={M13_Nf} mult={M13_M} m={M13_M}

* nch_lvt Instance M12 = spectre device M12
XM12 net025 net025 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M12_L} W={M12_W} nf={M12_Nf} mult={M12_M} m={M12_M}

* nch_lvt Instance M11 = spectre device M11
XM11 net7 vcmfb VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M11_L} W={M11_W} nf={M11_Nf} mult={M11_M} m={M11_M}

* nch_lvt Instance M4 = spectre device M4
XM4 vbias_n vbias_n VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={M4_L} W={M4_W} nf={M4_Nf} mult={M4_M} m={M4_M}

* pch_lvt Instance M19 = spectre device M19
XM19 net025 VREF net028 VDDA sky130_fd_pr__pfet_01v8_lvt L={M19_L} W={M19_W} nf={M19_Nf} mult={M19_M} m={M19_M}

* pch_lvt Instance M17 = spectre device M17
XM17 net025 VREF net020 VDDA sky130_fd_pr__pfet_01v8_lvt L={M17_L} W={M17_W} nf={M17_Nf} mult={M17_M} m={M17_M}

* pch_lvt Instance M15 = spectre device M15
XM15 vcmfb OUTP net020 VDDA sky130_fd_pr__pfet_01v8_lvt L={M15_L} W={M15_W} nf={M15_Nf} mult={M15_M} m={M15_M}

* pch_lvt Instance M25 = spectre device M25
XM25 net037 VSSA intp VDDA sky130_fd_pr__pfet_01v8_lvt L={M25_L} W={M25_W} nf={M25_Nf} mult={M25_M} m={M25_M}

* pch_lvt Instance M23 = spectre device M23
XM23 net047 VSSA intm VDDA sky130_fd_pr__pfet_01v8_lvt L={M23_L} W={M23_W} nf={M23_Nf} mult={M23_M} m={M23_M}

* pch_lvt Instance M3 = spectre device M3
XM3 OUTP intm VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M3_L} W={M3_W} nf={M3_Nf} mult={M3_M} m={M3_M}

* pch_lvt Instance M1 = spectre device M1
XM1 OUTM intp VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={M1_L} W={M1_W} nf={M1_Nf} mult={M1_M} m={M1_M}

* pch_lvt Instance M18 = spectre device M18
XM18 vcmfb OUTM net028 VDDA sky130_fd_pr__pfet_01v8_lvt L={M18_L} W={M18_W} nf={M18_Nf} mult={M18_M} m={M18_M}

* nch_25ud18_mac Instance M0 = spectre device M0
XM0 intp INM net7 VSSA sky130_fd_pr__nfet_01v8 L={M0_L} W={M0_W} nf={M0_Nf} mult={M0_M} m={M0_M}

* nch_25ud18_mac Instance M2 = spectre device M2
XM2 intm INP net7 VSSA sky130_fd_pr__nfet_01v8 L={M2_L} W={M2_W} nf={M2_Nf} mult={M2_M} m={M2_M}
.ends Core_test_flow

* simulatorOptions options reltol=1e-3 vabstol=1e-6 iabstol=1e-12 temp=27 //     tnom=27 scalem=1.0 scale=1.0 gmin=1e-12 rforce=1 maxnotes=5 maxwarns=5 //     digits=5 cols=80 pivrel=1e-3 sensfile="../psf/sens.output" //     checklimitdest=psf
* modelParameter info what=models where=rawfile
* element info what=inst where=rawfile
* outputParameter info what=output where=rawfile
* designParamVals info what=parameters where=rawfile
* primitives info what=primitives where=rawfile
* subckts info what=subckts where=rawfile
* saveOptions options save=allpub
