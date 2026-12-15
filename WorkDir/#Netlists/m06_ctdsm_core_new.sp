* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : ctdsm_core_new
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/CTDSM_CORE_NEW_hspice.sp
* ============================================================
* Stats:
*   Subcircuits  : 21
*   Devices (M)  : 182
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8 sky130_fd_pr__pfet_01v8_lvt sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 13 resistors, 47 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param cap_Gm2_v5_Practice_schematic_xc0_L=2.54 cap_Gm2_v5_Practice_schematic_xc0_W=2.54
.param cap_Gm2_v5_Practice_schematic_xc1_L=2.54 cap_Gm2_v5_Practice_schematic_xc1_W=2.54
.param res_Gm2_v5_Practice_schematic_xr11_L=100.12
.param res_Gm2_v5_Practice_schematic_xr12_L=100.12
.param res_Gm1_v5_Practice_schematic_xr12_L=100.12
.param res_Gm1_v5_Practice_schematic_xr11_L=100.12
.param cap_Gm1_v5_Practice_schematic_xc1_L=2.54 cap_Gm1_v5_Practice_schematic_xc1_W=2.54
.param cap_Gm1_v5_Practice_schematic_xc0_L=2.54 cap_Gm1_v5_Practice_schematic_xc0_W=2.54
.param res_C_DAC_CTDSM_DEC2016_schematic_xr27_L=100.12
.param res_C_DAC_CTDSM_DEC2016_schematic_xr64_L=100.12
.param cap_C2_BANK_xc14_L=5.165 cap_C2_BANK_xc14_W=5.165
.param cap_C2_BANK_xc11_L=28.19 cap_C2_BANK_xc11_W=28.19
.param cap_C2_BANK_xc16_3__L=5.165 cap_C2_BANK_xc16_3__W=5.165
.param cap_C2_BANK_xc16_2__L=5.165 cap_C2_BANK_xc16_2__W=5.165
.param cap_C2_BANK_xc16_1__L=5.165 cap_C2_BANK_xc16_1__W=5.165
.param cap_C2_BANK_xc16_0__L=5.165 cap_C2_BANK_xc16_0__W=5.165
.param cap_C2_BANK_xc15_1__L=5.165 cap_C2_BANK_xc15_1__W=5.165
.param cap_C2_BANK_xc15_0__L=5.165 cap_C2_BANK_xc15_0__W=5.165
.param cap_C2_BANK_xc17_7__L=5.165 cap_C2_BANK_xc17_7__W=5.165
.param cap_C2_BANK_xc17_6__L=5.165 cap_C2_BANK_xc17_6__W=5.165
.param cap_C2_BANK_xc17_5__L=5.165 cap_C2_BANK_xc17_5__W=5.165
.param cap_C2_BANK_xc17_4__L=5.165 cap_C2_BANK_xc17_4__W=5.165
.param cap_C2_BANK_xc17_3__L=5.165 cap_C2_BANK_xc17_3__W=5.165
.param cap_C2_BANK_xc17_2__L=5.165 cap_C2_BANK_xc17_2__W=5.165
.param cap_C2_BANK_xc17_1__L=5.165 cap_C2_BANK_xc17_1__W=5.165
.param cap_C2_BANK_xc17_0__L=5.165 cap_C2_BANK_xc17_0__W=5.165
.param cap_C1_BANK_xc16_7__L=11.47 cap_C1_BANK_xc16_7__W=11.47
.param cap_C1_BANK_xc16_6__L=11.47 cap_C1_BANK_xc16_6__W=11.47
.param cap_C1_BANK_xc16_5__L=11.47 cap_C1_BANK_xc16_5__W=11.47
.param cap_C1_BANK_xc16_4__L=11.47 cap_C1_BANK_xc16_4__W=11.47
.param cap_C1_BANK_xc16_3__L=11.47 cap_C1_BANK_xc16_3__W=11.47
.param cap_C1_BANK_xc16_2__L=11.47 cap_C1_BANK_xc16_2__W=11.47
.param cap_C1_BANK_xc16_1__L=11.47 cap_C1_BANK_xc16_1__W=11.47
.param cap_C1_BANK_xc16_0__L=11.47 cap_C1_BANK_xc16_0__W=11.47
.param cap_C1_BANK_xc15_3__L=11.47 cap_C1_BANK_xc15_3__W=11.47
.param cap_C1_BANK_xc15_2__L=11.47 cap_C1_BANK_xc15_2__W=11.47
.param cap_C1_BANK_xc15_1__L=11.47 cap_C1_BANK_xc15_1__W=11.47
.param cap_C1_BANK_xc15_0__L=11.47 cap_C1_BANK_xc15_0__W=11.47
.param cap_C1_BANK_xc14_1__L=11.47 cap_C1_BANK_xc14_1__W=11.47
.param cap_C1_BANK_xc14_0__L=11.47 cap_C1_BANK_xc14_0__W=11.47
.param cap_C1_BANK_xc13_L=11.47 cap_C1_BANK_xc13_W=11.47
.param cap_C1_BANK_xc1_3__L=30 cap_C1_BANK_xc1_3__W=30
.param cap_C1_BANK_xc1_2__L=30 cap_C1_BANK_xc1_2__W=30
.param cap_C1_BANK_xc1_1__L=30 cap_C1_BANK_xc1_1__W=30
.param cap_C1_BANK_xc1_0__L=30 cap_C1_BANK_xc1_0__W=30
.param res_INPUT_RES_xr16_L=49.8
.param res_DAC3_xr27_L=100.12
.param res_DAC3_xr64_L=100.12
.param res_DAC1_xr19_L=49.8
.param res_DAC1_xr48_L=49.8
.param cap_CAP2_RES2_xc0_L=30 cap_CAP2_RES2_xc0_W=30
.param res_CAP2_RES2_xr51_L=49.8
.param res_CAP2_RES2_xr25_L=49.8
.param cap_CAP1_xc1_3__L=30 cap_CAP1_xc1_3__W=30
.param cap_CAP1_xc1_2__L=30 cap_CAP1_xc1_2__W=30
.param cap_CAP1_xc1_1__L=30 cap_CAP1_xc1_1__W=30
.param cap_CAP1_xc1_0__L=30 cap_CAP1_xc1_0__W=30
.param cap_CTDSM_CORE_NEW_schematic_cap3_L=30 cap_CTDSM_CORE_NEW_schematic_cap3_W=30
.param Gm2_v5_Practice_schematic_Mm20_L=9 Gm2_v5_Practice_schematic_Mm20_W=7 Gm2_v5_Practice_schematic_Mm20_M=1 Gm2_v5_Practice_schematic_Mm20_Nf=1
.param Gm2_v5_Practice_schematic_Mm18_L=9 Gm2_v5_Practice_schematic_Mm18_W=7 Gm2_v5_Practice_schematic_Mm18_M=1 Gm2_v5_Practice_schematic_Mm18_Nf=1
.param Gm2_v5_Practice_schematic_Mm0_L=0.4 Gm2_v5_Practice_schematic_Mm0_W=1.75 Gm2_v5_Practice_schematic_Mm0_M=1 Gm2_v5_Practice_schematic_Mm0_Nf=2
.param Gm2_v5_Practice_schematic_Mm24_L=0.4 Gm2_v5_Practice_schematic_Mm24_W=1.75 Gm2_v5_Practice_schematic_Mm24_M=1 Gm2_v5_Practice_schematic_Mm24_Nf=2
.param Gm2_v5_Practice_schematic_Mm23_L=0.4 Gm2_v5_Practice_schematic_Mm23_W=3.5 Gm2_v5_Practice_schematic_Mm23_M=1 Gm2_v5_Practice_schematic_Mm23_Nf=4
.param Gm2_v5_Practice_schematic_Mm14_L=0.4 Gm2_v5_Practice_schematic_Mm14_W=3.5 Gm2_v5_Practice_schematic_Mm14_M=1 Gm2_v5_Practice_schematic_Mm14_Nf=4
.param Gm2_v5_Practice_schematic_Mm22_L=0.4 Gm2_v5_Practice_schematic_Mm22_W=7.8 Gm2_v5_Practice_schematic_Mm22_M=1 Gm2_v5_Practice_schematic_Mm22_Nf=4
.param Gm2_v5_Practice_schematic_Mm12_L=5.5 Gm2_v5_Practice_schematic_Mm12_W=5.25 Gm2_v5_Practice_schematic_Mm12_M=1 Gm2_v5_Practice_schematic_Mm12_Nf=1
.param Gm2_v5_Practice_schematic_Mm11_L=5.5 Gm2_v5_Practice_schematic_Mm11_W=5.25 Gm2_v5_Practice_schematic_Mm11_M=1 Gm2_v5_Practice_schematic_Mm11_Nf=1
.param Gm2_v5_Practice_schematic_Mm13_L=0.4 Gm2_v5_Practice_schematic_Mm13_W=2.9 Gm2_v5_Practice_schematic_Mm13_M=1 Gm2_v5_Practice_schematic_Mm13_Nf=4
.param Gm2_v5_Practice_schematic_Mm21_L=0.4 Gm2_v5_Practice_schematic_Mm21_W=2.9 Gm2_v5_Practice_schematic_Mm21_M=1 Gm2_v5_Practice_schematic_Mm21_Nf=4
.param Gm1_v5_Practice_schematic_Mm8_L=0.4 Gm1_v5_Practice_schematic_Mm8_W=10.75 Gm1_v5_Practice_schematic_Mm8_M=1 Gm1_v5_Practice_schematic_Mm8_Nf=4
.param Gm1_v5_Practice_schematic_Mm2_L=8.25 Gm1_v5_Practice_schematic_Mm2_W=7.4 Gm1_v5_Practice_schematic_Mm2_M=1 Gm1_v5_Practice_schematic_Mm2_Nf=1
.param Gm1_v5_Practice_schematic_Mm4_L=8.25 Gm1_v5_Practice_schematic_Mm4_W=7.4 Gm1_v5_Practice_schematic_Mm4_M=1 Gm1_v5_Practice_schematic_Mm4_Nf=1
.param Gm1_v5_Practice_schematic_Mm12_L=0.35 Gm1_v5_Practice_schematic_Mm12_W=1.45 Gm1_v5_Practice_schematic_Mm12_M=1 Gm1_v5_Practice_schematic_Mm12_Nf=1
.param Gm1_v5_Practice_schematic_Mm11_L=0.35 Gm1_v5_Practice_schematic_Mm11_W=5.85 Gm1_v5_Practice_schematic_Mm11_M=1 Gm1_v5_Practice_schematic_Mm11_Nf=4
.param Gm1_v5_Practice_schematic_Mm15_L=0.35 Gm1_v5_Practice_schematic_Mm15_W=1.45 Gm1_v5_Practice_schematic_Mm15_M=1 Gm1_v5_Practice_schematic_Mm15_Nf=1
.param Gm1_v5_Practice_schematic_Mm14_L=0.35 Gm1_v5_Practice_schematic_Mm14_W=5.85 Gm1_v5_Practice_schematic_Mm14_M=1 Gm1_v5_Practice_schematic_Mm14_Nf=4
.param Gm1_v5_Practice_schematic_Mm3_L=5.5 Gm1_v5_Practice_schematic_Mm3_W=6.25 Gm1_v5_Practice_schematic_Mm3_M=1 Gm1_v5_Practice_schematic_Mm3_Nf=1
.param Gm1_v5_Practice_schematic_Mm0_L=5.5 Gm1_v5_Practice_schematic_Mm0_W=6.25 Gm1_v5_Practice_schematic_Mm0_M=1 Gm1_v5_Practice_schematic_Mm0_Nf=1
.param Gm1_v5_Practice_schematic_Mm26_L=0.6 Gm1_v5_Practice_schematic_Mm26_W=8.5 Gm1_v5_Practice_schematic_Mm26_M=1 Gm1_v5_Practice_schematic_Mm26_Nf=8
.param Gm1_v5_Practice_schematic_Mm27_L=0.6 Gm1_v5_Practice_schematic_Mm27_W=8.5 Gm1_v5_Practice_schematic_Mm27_M=1 Gm1_v5_Practice_schematic_Mm27_Nf=8
.param DFCNQD2BWP_LVT_M0_L=0.15 DFCNQD2BWP_LVT_M0_W=0.42 DFCNQD2BWP_LVT_M0_M=1 DFCNQD2BWP_LVT_M0_Nf=1
.param DFCNQD2BWP_LVT_Mmi4_L=0.15 DFCNQD2BWP_LVT_Mmi4_W=0.8 DFCNQD2BWP_LVT_Mmi4_M=1 DFCNQD2BWP_LVT_Mmi4_Nf=1
.param DFCNQD2BWP_LVT_M1_L=0.15 DFCNQD2BWP_LVT_M1_W=0.5 DFCNQD2BWP_LVT_M1_M=1 DFCNQD2BWP_LVT_M1_Nf=1
.param DFCNQD2BWP_LVT_M2_L=0.15 DFCNQD2BWP_LVT_M2_W=0.42 DFCNQD2BWP_LVT_M2_M=1 DFCNQD2BWP_LVT_M2_Nf=1
.param DFCNQD2BWP_LVT_Mmi29_L=0.15 DFCNQD2BWP_LVT_Mmi29_W=0.42 DFCNQD2BWP_LVT_Mmi29_M=1 DFCNQD2BWP_LVT_Mmi29_Nf=1
.param DFCNQD2BWP_LVT_Mmi15_L=0.15 DFCNQD2BWP_LVT_Mmi15_W=0.42 DFCNQD2BWP_LVT_Mmi15_M=1 DFCNQD2BWP_LVT_Mmi15_Nf=1
.param DFCNQD2BWP_LVT_M3_L=0.15 DFCNQD2BWP_LVT_M3_W=0.5 DFCNQD2BWP_LVT_M3_M=1 DFCNQD2BWP_LVT_M3_Nf=1
.param DFCNQD2BWP_LVT_M4_L=0.15 DFCNQD2BWP_LVT_M4_W=0.5 DFCNQD2BWP_LVT_M4_M=1 DFCNQD2BWP_LVT_M4_Nf=1
.param DFCNQD2BWP_LVT_M5_L=0.15 DFCNQD2BWP_LVT_M5_W=0.42 DFCNQD2BWP_LVT_M5_M=1 DFCNQD2BWP_LVT_M5_Nf=1
.param DFCNQD2BWP_LVT_Mmi5_L=0.15 DFCNQD2BWP_LVT_Mmi5_W=0.8 DFCNQD2BWP_LVT_Mmi5_M=1 DFCNQD2BWP_LVT_Mmi5_Nf=1
.param DFCNQD2BWP_LVT_Mmi49_L=0.15 DFCNQD2BWP_LVT_Mmi49_W=0.42 DFCNQD2BWP_LVT_Mmi49_M=1 DFCNQD2BWP_LVT_Mmi49_Nf=1
.param DFCNQD2BWP_LVT_M6_L=0.15 DFCNQD2BWP_LVT_M6_W=0.5 DFCNQD2BWP_LVT_M6_M=1 DFCNQD2BWP_LVT_M6_Nf=1
.param DFCNQD2BWP_LVT_Mmi26_L=0.15 DFCNQD2BWP_LVT_Mmi26_W=0.42 DFCNQD2BWP_LVT_Mmi26_M=1 DFCNQD2BWP_LVT_Mmi26_Nf=1
.param DFCNQD2BWP_LVT_Mmi48_L=0.15 DFCNQD2BWP_LVT_Mmi48_W=0.42 DFCNQD2BWP_LVT_Mmi48_M=1 DFCNQD2BWP_LVT_Mmi48_Nf=1
.param DFCNQD2BWP_LVT_M7_L=0.15 DFCNQD2BWP_LVT_M7_W=0.8 DFCNQD2BWP_LVT_M7_M=1 DFCNQD2BWP_LVT_M7_Nf=1
.param DFCNQD2BWP_LVT_M8_L=0.15 DFCNQD2BWP_LVT_M8_W=0.8 DFCNQD2BWP_LVT_M8_M=1 DFCNQD2BWP_LVT_M8_Nf=1
.param DFCNQD2BWP_LVT_Mmi47_L=0.15 DFCNQD2BWP_LVT_Mmi47_W=0.42 DFCNQD2BWP_LVT_Mmi47_M=1 DFCNQD2BWP_LVT_Mmi47_Nf=1
.param DFCNQD2BWP_LVT_Mmi33_L=0.35 DFCNQD2BWP_LVT_Mmi33_W=0.42 DFCNQD2BWP_LVT_Mmi33_M=1 DFCNQD2BWP_LVT_Mmi33_Nf=1
.param DFCNQD2BWP_LVT_M9_L=0.35 DFCNQD2BWP_LVT_M9_W=1 DFCNQD2BWP_LVT_M9_M=1 DFCNQD2BWP_LVT_M9_Nf=1
.param DFCNQD2BWP_LVT_M10_L=0.35 DFCNQD2BWP_LVT_M10_W=0.9 DFCNQD2BWP_LVT_M10_M=1 DFCNQD2BWP_LVT_M10_Nf=1
.param DFCNQD2BWP_LVT_Mmi43_L=0.35 DFCNQD2BWP_LVT_Mmi43_W=0.42 DFCNQD2BWP_LVT_Mmi43_M=1 DFCNQD2BWP_LVT_Mmi43_Nf=1
.param DFCNQD2BWP_LVT_Mmi6_L=0.35 DFCNQD2BWP_LVT_Mmi6_W=0.85 DFCNQD2BWP_LVT_Mmi6_M=1 DFCNQD2BWP_LVT_Mmi6_Nf=1
.param DFCNQD2BWP_LVT_M11_L=0.35 DFCNQD2BWP_LVT_M11_W=1 DFCNQD2BWP_LVT_M11_M=1 DFCNQD2BWP_LVT_M11_Nf=1
.param DFCNQD2BWP_LVT_M12_L=0.35 DFCNQD2BWP_LVT_M12_W=0.9 DFCNQD2BWP_LVT_M12_M=1 DFCNQD2BWP_LVT_M12_Nf=1
.param DFCNQD2BWP_LVT_M13_L=0.35 DFCNQD2BWP_LVT_M13_W=0.9 DFCNQD2BWP_LVT_M13_M=1 DFCNQD2BWP_LVT_M13_Nf=1
.param DFCNQD2BWP_LVT_Mmi44_L=0.35 DFCNQD2BWP_LVT_Mmi44_W=0.42 DFCNQD2BWP_LVT_Mmi44_M=1 DFCNQD2BWP_LVT_Mmi44_Nf=1
.param DFCNQD2BWP_LVT_M14_L=0.35 DFCNQD2BWP_LVT_M14_W=0.9 DFCNQD2BWP_LVT_M14_M=1 DFCNQD2BWP_LVT_M14_Nf=1
.param DFCNQD2BWP_LVT_M15_L=0.35 DFCNQD2BWP_LVT_M15_W=0.45 DFCNQD2BWP_LVT_M15_M=1 DFCNQD2BWP_LVT_M15_Nf=1
.param DFCNQD2BWP_LVT_M16_L=0.35 DFCNQD2BWP_LVT_M16_W=0.5 DFCNQD2BWP_LVT_M16_M=1 DFCNQD2BWP_LVT_M16_Nf=1
.param DFCNQD2BWP_LVT_Mmi16_L=0.35 DFCNQD2BWP_LVT_Mmi16_W=0.45 DFCNQD2BWP_LVT_Mmi16_M=1 DFCNQD2BWP_LVT_Mmi16_Nf=1
.param DFCNQD2BWP_LVT_M17_L=0.35 DFCNQD2BWP_LVT_M17_W=0.5 DFCNQD2BWP_LVT_M17_M=1 DFCNQD2BWP_LVT_M17_Nf=1
.param DFCNQD2BWP_LVT_Mmi32_L=0.35 DFCNQD2BWP_LVT_Mmi32_W=0.42 DFCNQD2BWP_LVT_Mmi32_M=1 DFCNQD2BWP_LVT_Mmi32_Nf=1
.param DFCNQD2BWP_LVT_Mmi45_L=0.35 DFCNQD2BWP_LVT_Mmi45_W=0.42 DFCNQD2BWP_LVT_Mmi45_M=1 DFCNQD2BWP_LVT_Mmi45_Nf=1
.param DFCNQD2BWP_LVT_Mmi7_L=0.35 DFCNQD2BWP_LVT_Mmi7_W=0.85 DFCNQD2BWP_LVT_Mmi7_M=1 DFCNQD2BWP_LVT_Mmi7_Nf=1
.param DFCNQD2BWP_LVT_schematic_M0_L=0.15 DFCNQD2BWP_LVT_schematic_M0_W=0.42 DFCNQD2BWP_LVT_schematic_M0_M=1 DFCNQD2BWP_LVT_schematic_M0_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi4_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi4_W=0.8 DFCNQD2BWP_LVT_schematic_Mmi4_M=1 DFCNQD2BWP_LVT_schematic_Mmi4_Nf=1
.param DFCNQD2BWP_LVT_schematic_M1_L=0.15 DFCNQD2BWP_LVT_schematic_M1_W=0.5 DFCNQD2BWP_LVT_schematic_M1_M=1 DFCNQD2BWP_LVT_schematic_M1_Nf=1
.param DFCNQD2BWP_LVT_schematic_M2_L=0.15 DFCNQD2BWP_LVT_schematic_M2_W=0.42 DFCNQD2BWP_LVT_schematic_M2_M=1 DFCNQD2BWP_LVT_schematic_M2_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi29_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi29_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi29_M=1 DFCNQD2BWP_LVT_schematic_Mmi29_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi15_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi15_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi15_M=1 DFCNQD2BWP_LVT_schematic_Mmi15_Nf=1
.param DFCNQD2BWP_LVT_schematic_M3_L=0.15 DFCNQD2BWP_LVT_schematic_M3_W=0.5 DFCNQD2BWP_LVT_schematic_M3_M=1 DFCNQD2BWP_LVT_schematic_M3_Nf=1
.param DFCNQD2BWP_LVT_schematic_M4_L=0.15 DFCNQD2BWP_LVT_schematic_M4_W=0.5 DFCNQD2BWP_LVT_schematic_M4_M=1 DFCNQD2BWP_LVT_schematic_M4_Nf=1
.param DFCNQD2BWP_LVT_schematic_M5_L=0.15 DFCNQD2BWP_LVT_schematic_M5_W=0.42 DFCNQD2BWP_LVT_schematic_M5_M=1 DFCNQD2BWP_LVT_schematic_M5_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi5_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi5_W=0.8 DFCNQD2BWP_LVT_schematic_Mmi5_M=1 DFCNQD2BWP_LVT_schematic_Mmi5_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi49_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi49_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi49_M=1 DFCNQD2BWP_LVT_schematic_Mmi49_Nf=1
.param DFCNQD2BWP_LVT_schematic_M6_L=0.15 DFCNQD2BWP_LVT_schematic_M6_W=0.5 DFCNQD2BWP_LVT_schematic_M6_M=1 DFCNQD2BWP_LVT_schematic_M6_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi26_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi26_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi26_M=1 DFCNQD2BWP_LVT_schematic_Mmi26_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi48_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi48_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi48_M=1 DFCNQD2BWP_LVT_schematic_Mmi48_Nf=1
.param DFCNQD2BWP_LVT_schematic_M7_L=0.15 DFCNQD2BWP_LVT_schematic_M7_W=0.8 DFCNQD2BWP_LVT_schematic_M7_M=1 DFCNQD2BWP_LVT_schematic_M7_Nf=1
.param DFCNQD2BWP_LVT_schematic_M8_L=0.15 DFCNQD2BWP_LVT_schematic_M8_W=0.8 DFCNQD2BWP_LVT_schematic_M8_M=1 DFCNQD2BWP_LVT_schematic_M8_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi47_L=0.15 DFCNQD2BWP_LVT_schematic_Mmi47_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi47_M=1 DFCNQD2BWP_LVT_schematic_Mmi47_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi33_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi33_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi33_M=1 DFCNQD2BWP_LVT_schematic_Mmi33_Nf=1
.param DFCNQD2BWP_LVT_schematic_M9_L=0.35 DFCNQD2BWP_LVT_schematic_M9_W=1 DFCNQD2BWP_LVT_schematic_M9_M=1 DFCNQD2BWP_LVT_schematic_M9_Nf=1
.param DFCNQD2BWP_LVT_schematic_M10_L=0.35 DFCNQD2BWP_LVT_schematic_M10_W=0.9 DFCNQD2BWP_LVT_schematic_M10_M=1 DFCNQD2BWP_LVT_schematic_M10_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi43_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi43_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi43_M=1 DFCNQD2BWP_LVT_schematic_Mmi43_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi6_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi6_W=0.85 DFCNQD2BWP_LVT_schematic_Mmi6_M=1 DFCNQD2BWP_LVT_schematic_Mmi6_Nf=1
.param DFCNQD2BWP_LVT_schematic_M11_L=0.35 DFCNQD2BWP_LVT_schematic_M11_W=1 DFCNQD2BWP_LVT_schematic_M11_M=1 DFCNQD2BWP_LVT_schematic_M11_Nf=1
.param DFCNQD2BWP_LVT_schematic_M12_L=0.35 DFCNQD2BWP_LVT_schematic_M12_W=0.9 DFCNQD2BWP_LVT_schematic_M12_M=1 DFCNQD2BWP_LVT_schematic_M12_Nf=1
.param DFCNQD2BWP_LVT_schematic_M13_L=0.35 DFCNQD2BWP_LVT_schematic_M13_W=0.9 DFCNQD2BWP_LVT_schematic_M13_M=1 DFCNQD2BWP_LVT_schematic_M13_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi44_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi44_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi44_M=1 DFCNQD2BWP_LVT_schematic_Mmi44_Nf=1
.param DFCNQD2BWP_LVT_schematic_M14_L=0.35 DFCNQD2BWP_LVT_schematic_M14_W=0.9 DFCNQD2BWP_LVT_schematic_M14_M=1 DFCNQD2BWP_LVT_schematic_M14_Nf=1
.param DFCNQD2BWP_LVT_schematic_M15_L=0.35 DFCNQD2BWP_LVT_schematic_M15_W=0.45 DFCNQD2BWP_LVT_schematic_M15_M=1 DFCNQD2BWP_LVT_schematic_M15_Nf=1
.param DFCNQD2BWP_LVT_schematic_M16_L=0.35 DFCNQD2BWP_LVT_schematic_M16_W=0.5 DFCNQD2BWP_LVT_schematic_M16_M=1 DFCNQD2BWP_LVT_schematic_M16_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi16_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi16_W=0.45 DFCNQD2BWP_LVT_schematic_Mmi16_M=1 DFCNQD2BWP_LVT_schematic_Mmi16_Nf=1
.param DFCNQD2BWP_LVT_schematic_M17_L=0.35 DFCNQD2BWP_LVT_schematic_M17_W=0.5 DFCNQD2BWP_LVT_schematic_M17_M=1 DFCNQD2BWP_LVT_schematic_M17_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi32_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi32_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi32_M=1 DFCNQD2BWP_LVT_schematic_Mmi32_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi45_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi45_W=0.42 DFCNQD2BWP_LVT_schematic_Mmi45_M=1 DFCNQD2BWP_LVT_schematic_Mmi45_Nf=1
.param DFCNQD2BWP_LVT_schematic_Mmi7_L=0.35 DFCNQD2BWP_LVT_schematic_Mmi7_W=0.85 DFCNQD2BWP_LVT_schematic_Mmi7_M=1 DFCNQD2BWP_LVT_schematic_Mmi7_Nf=1
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm0_L=2.5 myComparator_v3_CTDSM_DEC2016_schematic_Mm0_W=2.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm0_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm0_Nf=1
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm22_L=2.5 myComparator_v3_CTDSM_DEC2016_schematic_Mm22_W=2.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm22_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm22_Nf=1
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm16_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm16_W=3.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm16_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm16_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm17_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm17_W=3.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm17_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm17_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm4_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm4_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm4_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm4_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm3_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm3_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm3_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm3_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm7_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm7_W=17.25 myComparator_v3_CTDSM_DEC2016_schematic_Mm7_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm7_Nf=15
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm5_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm5_W=36 myComparator_v3_CTDSM_DEC2016_schematic_Mm5_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm5_Nf=15
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm6_L=0.15 myComparator_v3_CTDSM_DEC2016_schematic_Mm6_W=36 myComparator_v3_CTDSM_DEC2016_schematic_Mm6_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm6_Nf=15
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm8_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm8_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm8_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm8_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm18_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm18_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm18_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm18_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm15_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm15_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm15_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm15_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm2_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm2_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm2_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm2_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm1_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm1_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm1_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm1_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm12_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm12_W=4.8 myComparator_v3_CTDSM_DEC2016_schematic_Mm12_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm12_Nf=4
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm14_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm14_W=9.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm14_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm14_Nf=8
.param myComparator_v3_CTDSM_DEC2016_schematic_Mm13_L=0.35 myComparator_v3_CTDSM_DEC2016_schematic_Mm13_W=9.6 myComparator_v3_CTDSM_DEC2016_schematic_Mm13_M=1 myComparator_v3_CTDSM_DEC2016_schematic_Mm13_Nf=8
.param NR2D8BWP_LVT_M0_L=0.2 NR2D8BWP_LVT_M0_W=12.4 NR2D8BWP_LVT_M0_M=1 NR2D8BWP_LVT_M0_Nf=2
.param NR2D8BWP_LVT_M1_L=0.2 NR2D8BWP_LVT_M1_W=12.4 NR2D8BWP_LVT_M1_M=1 NR2D8BWP_LVT_M1_Nf=2
.param NR2D8BWP_LVT_M2_L=0.35 NR2D8BWP_LVT_M2_W=16.4 NR2D8BWP_LVT_M2_M=1 NR2D8BWP_LVT_M2_Nf=2
.param NR2D8BWP_LVT_M3_L=0.35 NR2D8BWP_LVT_M3_W=16.4 NR2D8BWP_LVT_M3_M=1 NR2D8BWP_LVT_M3_Nf=2
.param INVD4BWP_LVT_m0_L=0.15 INVD4BWP_LVT_m0_W=0.8 INVD4BWP_LVT_m0_M=1 INVD4BWP_LVT_m0_Nf=1
.param INVD4BWP_LVT_m1_L=0.15 INVD4BWP_LVT_m1_W=0.8 INVD4BWP_LVT_m1_M=1 INVD4BWP_LVT_m1_Nf=1
.param INVD4BWP_LVT_m2_L=0.15 INVD4BWP_LVT_m2_W=1 INVD4BWP_LVT_m2_M=1 INVD4BWP_LVT_m2_Nf=1
.param INVD4BWP_LVT_m3_L=0.15 INVD4BWP_LVT_m3_W=1 INVD4BWP_LVT_m3_M=1 INVD4BWP_LVT_m3_Nf=1
.param C2_BANK_Mm17_L=0.15 C2_BANK_Mm17_W=15 C2_BANK_Mm17_M=1 C2_BANK_Mm17_Nf=12
.param C2_BANK_Mm15_L=0.15 C2_BANK_Mm15_W=1 C2_BANK_Mm15_M=1 C2_BANK_Mm15_Nf=1
.param C2_BANK_Mm13_L=0.15 C2_BANK_Mm13_W=15 C2_BANK_Mm13_M=1 C2_BANK_Mm13_Nf=12
.param C2_BANK_Mm12_L=0.15 C2_BANK_Mm12_W=1 C2_BANK_Mm12_M=1 C2_BANK_Mm12_Nf=1
.param C2_BANK_Mm10_L=0.15 C2_BANK_Mm10_W=7.5 C2_BANK_Mm10_M=1 C2_BANK_Mm10_Nf=6
.param C2_BANK_Mm8_L=0.15 C2_BANK_Mm8_W=1 C2_BANK_Mm8_M=1 C2_BANK_Mm8_Nf=1
.param C2_BANK_Mm20_L=0.15 C2_BANK_Mm20_W=1 C2_BANK_Mm20_M=1 C2_BANK_Mm20_Nf=1
.param C2_BANK_Mm18_L=0.15 C2_BANK_Mm18_W=30 C2_BANK_Mm18_M=1 C2_BANK_Mm18_Nf=24
.param C2_BANK_Mm23_L=0.15 C2_BANK_Mm23_W=1 C2_BANK_Mm23_M=1 C2_BANK_Mm23_Nf=1
.param C2_BANK_Mm11_L=0.15 C2_BANK_Mm11_W=1 C2_BANK_Mm11_M=1 C2_BANK_Mm11_Nf=1
.param C2_BANK_Mm6_L=0.15 C2_BANK_Mm6_W=7.5 C2_BANK_Mm6_M=1 C2_BANK_Mm6_Nf=6
.param C2_BANK_Mm2_L=0.15 C2_BANK_Mm2_W=3.75 C2_BANK_Mm2_M=1 C2_BANK_Mm2_Nf=3
.param C2_BANK_Mm4_L=0.15 C2_BANK_Mm4_W=1 C2_BANK_Mm4_M=1 C2_BANK_Mm4_Nf=1
.param C2_BANK_Mm5_L=0.15 C2_BANK_Mm5_W=1 C2_BANK_Mm5_M=1 C2_BANK_Mm5_Nf=1
.param C2_BANK_Mm0_L=0.15 C2_BANK_Mm0_W=3.75 C2_BANK_Mm0_M=1 C2_BANK_Mm0_Nf=3
.param C2_BANK_Mm22_L=0.15 C2_BANK_Mm22_W=30 C2_BANK_Mm22_M=1 C2_BANK_Mm22_Nf=24
.param C2_BANK_Mm16_L=0.35 C2_BANK_Mm16_W=30 C2_BANK_Mm16_M=1 C2_BANK_Mm16_Nf=12
.param C2_BANK_Mm14_L=0.35 C2_BANK_Mm14_W=30 C2_BANK_Mm14_M=1 C2_BANK_Mm14_Nf=12
.param C2_BANK_Mm9_L=0.35 C2_BANK_Mm9_W=15 C2_BANK_Mm9_M=1 C2_BANK_Mm9_Nf=6
.param C2_BANK_Mm7_L=0.35 C2_BANK_Mm7_W=15 C2_BANK_Mm7_M=1 C2_BANK_Mm7_Nf=6
.param C2_BANK_Mm19_L=0.35 C2_BANK_Mm19_W=60 C2_BANK_Mm19_M=1 C2_BANK_Mm19_Nf=24
.param C2_BANK_Mm1_L=0.35 C2_BANK_Mm1_W=7.5 C2_BANK_Mm1_M=1 C2_BANK_Mm1_Nf=3
.param C2_BANK_Mm21_L=0.35 C2_BANK_Mm21_W=60 C2_BANK_Mm21_M=1 C2_BANK_Mm21_Nf=24
.param C2_BANK_Mm3_L=0.35 C2_BANK_Mm3_W=7.5 C2_BANK_Mm3_M=1 C2_BANK_Mm3_Nf=3
.param C1_BANK_Mm17_L=0.15 C1_BANK_Mm17_W=100 C1_BANK_Mm17_M=1 C1_BANK_Mm17_Nf=80
.param C1_BANK_Mm15_L=0.15 C1_BANK_Mm15_W=1 C1_BANK_Mm15_M=1 C1_BANK_Mm15_Nf=1
.param C1_BANK_Mm13_L=0.15 C1_BANK_Mm13_W=100 C1_BANK_Mm13_M=1 C1_BANK_Mm13_Nf=80
.param C1_BANK_Mm12_L=0.15 C1_BANK_Mm12_W=1 C1_BANK_Mm12_M=1 C1_BANK_Mm12_Nf=1
.param C1_BANK_Mm10_L=0.15 C1_BANK_Mm10_W=50 C1_BANK_Mm10_M=1 C1_BANK_Mm10_Nf=40
.param C1_BANK_Mm8_L=0.15 C1_BANK_Mm8_W=1 C1_BANK_Mm8_M=1 C1_BANK_Mm8_Nf=1
.param C1_BANK_Mm20_L=0.15 C1_BANK_Mm20_W=1 C1_BANK_Mm20_M=1 C1_BANK_Mm20_Nf=1
.param C1_BANK_Mm18_L=0.15 C1_BANK_Mm18_W=100 C1_BANK_Mm18_M=2 C1_BANK_Mm18_Nf=160
.param C1_BANK_Mm23_L=0.15 C1_BANK_Mm23_W=1 C1_BANK_Mm23_M=1 C1_BANK_Mm23_Nf=1
.param C1_BANK_Mm11_L=0.15 C1_BANK_Mm11_W=1 C1_BANK_Mm11_M=1 C1_BANK_Mm11_Nf=1
.param C1_BANK_Mm6_L=0.15 C1_BANK_Mm6_W=50 C1_BANK_Mm6_M=1 C1_BANK_Mm6_Nf=40
.param C1_BANK_Mm2_L=0.15 C1_BANK_Mm2_W=25 C1_BANK_Mm2_M=1 C1_BANK_Mm2_Nf=20
.param C1_BANK_Mm4_L=0.15 C1_BANK_Mm4_W=1 C1_BANK_Mm4_M=1 C1_BANK_Mm4_Nf=1
.param C1_BANK_Mm5_L=0.15 C1_BANK_Mm5_W=1 C1_BANK_Mm5_M=1 C1_BANK_Mm5_Nf=1
.param C1_BANK_Mm0_L=0.15 C1_BANK_Mm0_W=25 C1_BANK_Mm0_M=1 C1_BANK_Mm0_Nf=20
.param C1_BANK_Mm22_L=0.15 C1_BANK_Mm22_W=100 C1_BANK_Mm22_M=2 C1_BANK_Mm22_Nf=160
.param C1_BANK_Mm16_L=0.35 C1_BANK_Mm16_W=100 C1_BANK_Mm16_M=2 C1_BANK_Mm16_Nf=80
.param C1_BANK_Mm14_L=0.35 C1_BANK_Mm14_W=100 C1_BANK_Mm14_M=2 C1_BANK_Mm14_Nf=80
.param C1_BANK_Mm9_L=0.35 C1_BANK_Mm9_W=100 C1_BANK_Mm9_M=1 C1_BANK_Mm9_Nf=40
.param C1_BANK_Mm7_L=0.35 C1_BANK_Mm7_W=100 C1_BANK_Mm7_M=1 C1_BANK_Mm7_Nf=40
.param C1_BANK_Mm19_L=0.35 C1_BANK_Mm19_W=100 C1_BANK_Mm19_M=4 C1_BANK_Mm19_Nf=160
.param C1_BANK_Mm1_L=0.35 C1_BANK_Mm1_W=50 C1_BANK_Mm1_M=1 C1_BANK_Mm1_Nf=20
.param C1_BANK_Mm21_L=0.35 C1_BANK_Mm21_W=100 C1_BANK_Mm21_M=4 C1_BANK_Mm21_Nf=160
.param C1_BANK_Mm3_L=0.35 C1_BANK_Mm3_W=50 C1_BANK_Mm3_M=1 C1_BANK_Mm3_Nf=20
.param DIGITAL_TOP_flat_Mm0_L=2.5 DIGITAL_TOP_flat_Mm0_W=2.6 DIGITAL_TOP_flat_Mm0_M=1 DIGITAL_TOP_flat_Mm0_Nf=1
.param DIGITAL_TOP_flat_Mm22_L=2.5 DIGITAL_TOP_flat_Mm22_W=2.6 DIGITAL_TOP_flat_Mm22_M=1 DIGITAL_TOP_flat_Mm22_Nf=1
.param DIGITAL_TOP_flat_Mm16_L=0.15 DIGITAL_TOP_flat_Mm16_W=3.6 DIGITAL_TOP_flat_Mm16_M=1 DIGITAL_TOP_flat_Mm16_Nf=4
.param DIGITAL_TOP_flat_Mm17_L=0.15 DIGITAL_TOP_flat_Mm17_W=3.6 DIGITAL_TOP_flat_Mm17_M=1 DIGITAL_TOP_flat_Mm17_Nf=4
.param DIGITAL_TOP_flat_Mm4_L=0.15 DIGITAL_TOP_flat_Mm4_W=4.8 DIGITAL_TOP_flat_Mm4_M=1 DIGITAL_TOP_flat_Mm4_Nf=4
.param DIGITAL_TOP_flat_Mm3_L=0.15 DIGITAL_TOP_flat_Mm3_W=4.8 DIGITAL_TOP_flat_Mm3_M=1 DIGITAL_TOP_flat_Mm3_Nf=4
.param DIGITAL_TOP_flat_Mm7_L=0.15 DIGITAL_TOP_flat_Mm7_W=17.25 DIGITAL_TOP_flat_Mm7_M=1 DIGITAL_TOP_flat_Mm7_Nf=15
.param DIGITAL_TOP_flat_Mm5_L=0.15 DIGITAL_TOP_flat_Mm5_W=36 DIGITAL_TOP_flat_Mm5_M=1 DIGITAL_TOP_flat_Mm5_Nf=15
.param DIGITAL_TOP_flat_Mm6_L=0.15 DIGITAL_TOP_flat_Mm6_W=36 DIGITAL_TOP_flat_Mm6_M=1 DIGITAL_TOP_flat_Mm6_Nf=15
.param DIGITAL_TOP_flat_Mm8_L=0.35 DIGITAL_TOP_flat_Mm8_W=4.8 DIGITAL_TOP_flat_Mm8_M=1 DIGITAL_TOP_flat_Mm8_Nf=4
.param DIGITAL_TOP_flat_Mm18_L=0.35 DIGITAL_TOP_flat_Mm18_W=4.8 DIGITAL_TOP_flat_Mm18_M=1 DIGITAL_TOP_flat_Mm18_Nf=4
.param DIGITAL_TOP_flat_Mm15_L=0.35 DIGITAL_TOP_flat_Mm15_W=4.8 DIGITAL_TOP_flat_Mm15_M=1 DIGITAL_TOP_flat_Mm15_Nf=4
.param DIGITAL_TOP_flat_Mm2_L=0.35 DIGITAL_TOP_flat_Mm2_W=4.8 DIGITAL_TOP_flat_Mm2_M=1 DIGITAL_TOP_flat_Mm2_Nf=4
.param DIGITAL_TOP_flat_Mm1_L=0.35 DIGITAL_TOP_flat_Mm1_W=4.8 DIGITAL_TOP_flat_Mm1_M=1 DIGITAL_TOP_flat_Mm1_Nf=4
.param DIGITAL_TOP_flat_Mm12_L=0.35 DIGITAL_TOP_flat_Mm12_W=4.8 DIGITAL_TOP_flat_Mm12_M=1 DIGITAL_TOP_flat_Mm12_Nf=4
.param DIGITAL_TOP_flat_Mm14_L=0.35 DIGITAL_TOP_flat_Mm14_W=9.6 DIGITAL_TOP_flat_Mm14_M=1 DIGITAL_TOP_flat_Mm14_Nf=8
.param DIGITAL_TOP_flat_Mm13_L=0.35 DIGITAL_TOP_flat_Mm13_W=9.6 DIGITAL_TOP_flat_Mm13_M=1 DIGITAL_TOP_flat_Mm13_Nf=8
.param wrapper_m1_L=0.7 wrapper_m1_W=0.7 wrapper_m1_M=1 wrapper_m1_Nf=1
.param wrapper_m0_L=0.7 wrapper_m0_W=0.7 wrapper_m0_M=1 wrapper_m0_Nf=1


* --- CIRCUIT DEFINITION ---
** Generated for: hspiceD
** Generated on: Mar 24 14:26:23 2020
** Design library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Design cell name: CTDSM_CORE_NEW
** Design view name: schematic


** .TEMP 25.0
** .OPTION
** +    ARTIST=2
** +    INGOLD=2
** +    PARHIER=LOCAL
** +    PSF=2
** .LIB "/usr/local/packages/tsmc_40/pdk/models/hspice/toplevel.l" top_tt

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: Gm2_v5_Practice
** View name: schematic
.subckt Gm2_v5_Practice_schematic ibias vdd vim vip vom vop vss
XMm20 vdd ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm20_L} W={Gm2_v5_Practice_schematic_Mm20_W} nf={Gm2_v5_Practice_schematic_Mm20_Nf} mult={Gm2_v5_Practice_schematic_Mm20_M} m={Gm2_v5_Practice_schematic_Mm20_M}
XMm18 vdd ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm18_L} W={Gm2_v5_Practice_schematic_Mm18_W} nf={Gm2_v5_Practice_schematic_Mm18_Nf} mult={Gm2_v5_Practice_schematic_Mm18_M} m={Gm2_v5_Practice_schematic_Mm18_M}
xc0 ntail2 vop sky130_fd_pr__cap_mim_m3_1 W={cap_Gm2_v5_Practice_schematic_xc0_W} L={cap_Gm2_v5_Practice_schematic_xc0_L} MF=1 m=1
xc1 ntail2 vom sky130_fd_pr__cap_mim_m3_1 W={cap_Gm2_v5_Practice_schematic_xc1_W} L={cap_Gm2_v5_Practice_schematic_xc1_L} MF=1 m=1
XMm0 ibias ibias vdd vdd sky130_fd_pr__pfet_01v8 L={Gm2_v5_Practice_schematic_Mm0_L} W={Gm2_v5_Practice_schematic_Mm0_W} nf={Gm2_v5_Practice_schematic_Mm0_Nf} mult={Gm2_v5_Practice_schematic_Mm0_M} m={Gm2_v5_Practice_schematic_Mm0_M}
XMm24 ibias ibias vdd vdd sky130_fd_pr__pfet_01v8 L={Gm2_v5_Practice_schematic_Mm24_L} W={Gm2_v5_Practice_schematic_Mm24_W} nf={Gm2_v5_Practice_schematic_Mm24_Nf} mult={Gm2_v5_Practice_schematic_Mm24_M} m={Gm2_v5_Practice_schematic_Mm24_M}
XMm23 vop ibias vdd vdd sky130_fd_pr__pfet_01v8 L={Gm2_v5_Practice_schematic_Mm23_L} W={Gm2_v5_Practice_schematic_Mm23_W} nf={Gm2_v5_Practice_schematic_Mm23_Nf} mult={Gm2_v5_Practice_schematic_Mm23_M} m={Gm2_v5_Practice_schematic_Mm23_M}
XMm14 vom ibias vdd vdd sky130_fd_pr__pfet_01v8 L={Gm2_v5_Practice_schematic_Mm14_L} W={Gm2_v5_Practice_schematic_Mm14_W} nf={Gm2_v5_Practice_schematic_Mm14_Nf} mult={Gm2_v5_Practice_schematic_Mm14_M} m={Gm2_v5_Practice_schematic_Mm14_M}
**Series configuration of R11
xr11 vom ntail2 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_Gm2_v5_Practice_schematic_xr11_L} mult=1 m=1
**End of R11

**Series configuration of R12
xr12 ntail2 vop vss sky130_fd_pr__res_xhigh_po_0p35 L={res_Gm2_v5_Practice_schematic_xr12_L} mult=1 m=1
**End of R12

XMm22 net100 ntail2 vss vss sky130_fd_pr__nfet_01v8 L={Gm2_v5_Practice_schematic_Mm22_L} W={Gm2_v5_Practice_schematic_Mm22_W} nf={Gm2_v5_Practice_schematic_Mm22_Nf} mult={Gm2_v5_Practice_schematic_Mm22_M} m={Gm2_v5_Practice_schematic_Mm22_M}
XMm12 vss ntail2 vss vss sky130_fd_pr__nfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm12_L} W={Gm2_v5_Practice_schematic_Mm12_W} nf={Gm2_v5_Practice_schematic_Mm12_Nf} mult={Gm2_v5_Practice_schematic_Mm12_M} m={Gm2_v5_Practice_schematic_Mm12_M}
XMm11 vss ntail2 vss vss sky130_fd_pr__nfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm11_L} W={Gm2_v5_Practice_schematic_Mm11_W} nf={Gm2_v5_Practice_schematic_Mm11_Nf} mult={Gm2_v5_Practice_schematic_Mm11_M} m={Gm2_v5_Practice_schematic_Mm11_M}
XMm13 vop vim net100 vss sky130_fd_pr__nfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm13_L} W={Gm2_v5_Practice_schematic_Mm13_W} nf={Gm2_v5_Practice_schematic_Mm13_Nf} mult={Gm2_v5_Practice_schematic_Mm13_M} m={Gm2_v5_Practice_schematic_Mm13_M}
XMm21 vom vip net100 vss sky130_fd_pr__nfet_01v8_lvt L={Gm2_v5_Practice_schematic_Mm21_L} W={Gm2_v5_Practice_schematic_Mm21_W} nf={Gm2_v5_Practice_schematic_Mm21_Nf} mult={Gm2_v5_Practice_schematic_Mm21_M} m={Gm2_v5_Practice_schematic_Mm21_M}
.ends Gm2_v5_Practice_schematic
** End of subcircuit definition.


** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: Gm1_v5_Practice
** View name: schematic
.subckt Gm1_v5_Practice_schematic ibias vdd vim vip vom vop vss
XMm8 net08 ntail1 vss vss sky130_fd_pr__nfet_01v8 L={Gm1_v5_Practice_schematic_Mm8_L} W={Gm1_v5_Practice_schematic_Mm8_W} nf={Gm1_v5_Practice_schematic_Mm8_Nf} mult={Gm1_v5_Practice_schematic_Mm8_M} m={Gm1_v5_Practice_schematic_Mm8_M}
XMm2 vdd ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm2_L} W={Gm1_v5_Practice_schematic_Mm2_W} nf={Gm1_v5_Practice_schematic_Mm2_Nf} mult={Gm1_v5_Practice_schematic_Mm2_M} m={Gm1_v5_Practice_schematic_Mm2_M}
XMm4 vdd ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm4_L} W={Gm1_v5_Practice_schematic_Mm4_W} nf={Gm1_v5_Practice_schematic_Mm4_Nf} mult={Gm1_v5_Practice_schematic_Mm4_M} m={Gm1_v5_Practice_schematic_Mm4_M}
XMm12 ibias ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm12_L} W={Gm1_v5_Practice_schematic_Mm12_W} nf={Gm1_v5_Practice_schematic_Mm12_Nf} mult={Gm1_v5_Practice_schematic_Mm12_M} m={Gm1_v5_Practice_schematic_Mm12_M}
XMm11 vom ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm11_L} W={Gm1_v5_Practice_schematic_Mm11_W} nf={Gm1_v5_Practice_schematic_Mm11_Nf} mult={Gm1_v5_Practice_schematic_Mm11_M} m={Gm1_v5_Practice_schematic_Mm11_M}
XMm15 ibias ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm15_L} W={Gm1_v5_Practice_schematic_Mm15_W} nf={Gm1_v5_Practice_schematic_Mm15_Nf} mult={Gm1_v5_Practice_schematic_Mm15_M} m={Gm1_v5_Practice_schematic_Mm15_M}
XMm14 vop ibias vdd vdd sky130_fd_pr__pfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm14_L} W={Gm1_v5_Practice_schematic_Mm14_W} nf={Gm1_v5_Practice_schematic_Mm14_Nf} mult={Gm1_v5_Practice_schematic_Mm14_M} m={Gm1_v5_Practice_schematic_Mm14_M}
**Series configuration of R12
xr12 ntail1 vop vss sky130_fd_pr__res_xhigh_po_0p35 L={res_Gm1_v5_Practice_schematic_xr12_L} mult=1 m=1
**End of R12

**Series configuration of R11
xr11 vom ntail1 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_Gm1_v5_Practice_schematic_xr11_L} mult=1 m=1
**End of R11

XMm3 vss ntail1 vss vss sky130_fd_pr__nfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm3_L} W={Gm1_v5_Practice_schematic_Mm3_W} nf={Gm1_v5_Practice_schematic_Mm3_Nf} mult={Gm1_v5_Practice_schematic_Mm3_M} m={Gm1_v5_Practice_schematic_Mm3_M}
XMm0 vss ntail1 vss vss sky130_fd_pr__nfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm0_L} W={Gm1_v5_Practice_schematic_Mm0_W} nf={Gm1_v5_Practice_schematic_Mm0_Nf} mult={Gm1_v5_Practice_schematic_Mm0_M} m={Gm1_v5_Practice_schematic_Mm0_M}
XMm26 vop vim net08 vss sky130_fd_pr__nfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm26_L} W={Gm1_v5_Practice_schematic_Mm26_W} nf={Gm1_v5_Practice_schematic_Mm26_Nf} mult={Gm1_v5_Practice_schematic_Mm26_M} m={Gm1_v5_Practice_schematic_Mm26_M}
XMm27 vom vip net08 vss sky130_fd_pr__nfet_01v8_lvt L={Gm1_v5_Practice_schematic_Mm27_L} W={Gm1_v5_Practice_schematic_Mm27_W} nf={Gm1_v5_Practice_schematic_Mm27_Nf} mult={Gm1_v5_Practice_schematic_Mm27_M} m={Gm1_v5_Practice_schematic_Mm27_M}
xc1 ntail1 vop sky130_fd_pr__cap_mim_m3_1 W={cap_Gm1_v5_Practice_schematic_xc1_W} L={cap_Gm1_v5_Practice_schematic_xc1_L} MF=1 m=1
xc0 ntail1 vom sky130_fd_pr__cap_mim_m3_1 W={cap_Gm1_v5_Practice_schematic_xc0_W} L={cap_Gm1_v5_Practice_schematic_xc0_L} MF=1 m=1
.ends Gm1_v5_Practice_schematic
** End of subcircuit definition.
** Library name: 2019_CTDSM_MAGICAL
** Cell name: DFCNQD2BWP_LVT
** View name: schematic
.subckt DFCNQD2BWP_LVT d cp cdn q vdd vss
XM0 net63 cp vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M0_L} W={DFCNQD2BWP_LVT_M0_W} nf={DFCNQD2BWP_LVT_M0_Nf} mult={DFCNQD2BWP_LVT_M0_M} m={DFCNQD2BWP_LVT_M0_M}
XMmi4 net61 net63 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi4_L} W={DFCNQD2BWP_LVT_Mmi4_W} nf={DFCNQD2BWP_LVT_Mmi4_Nf} mult={DFCNQD2BWP_LVT_Mmi4_M} m={DFCNQD2BWP_LVT_Mmi4_M}
XM1 net97 cdn net60 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M1_L} W={DFCNQD2BWP_LVT_M1_W} nf={DFCNQD2BWP_LVT_M1_Nf} mult={DFCNQD2BWP_LVT_M1_M} m={DFCNQD2BWP_LVT_M1_M}
XM2 net123 net95 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M2_L} W={DFCNQD2BWP_LVT_M2_W} nf={DFCNQD2BWP_LVT_M2_Nf} mult={DFCNQD2BWP_LVT_M2_M} m={DFCNQD2BWP_LVT_M2_M}
XMmi29 net49 net63 net17 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi29_L} W={DFCNQD2BWP_LVT_Mmi29_W} nf={DFCNQD2BWP_LVT_Mmi29_Nf} mult={DFCNQD2BWP_LVT_Mmi29_M} m={DFCNQD2BWP_LVT_Mmi29_M}
XMmi15 net123 net81 net49 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi15_L} W={DFCNQD2BWP_LVT_Mmi15_W} nf={DFCNQD2BWP_LVT_Mmi15_Nf} mult={DFCNQD2BWP_LVT_Mmi15_M} m={DFCNQD2BWP_LVT_Mmi15_M}
XM3 net60 net49 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M3_L} W={DFCNQD2BWP_LVT_M3_W} nf={DFCNQD2BWP_LVT_M3_Nf} mult={DFCNQD2BWP_LVT_M3_M} m={DFCNQD2BWP_LVT_M3_M}
XM4 net97 cdn net21 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M4_L} W={DFCNQD2BWP_LVT_M4_W} nf={DFCNQD2BWP_LVT_M4_Nf} mult={DFCNQD2BWP_LVT_M4_M} m={DFCNQD2BWP_LVT_M4_M}
XM5 net81 net63 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M5_L} W={DFCNQD2BWP_LVT_M5_W} nf={DFCNQD2BWP_LVT_M5_Nf} mult={DFCNQD2BWP_LVT_M5_M} m={DFCNQD2BWP_LVT_M5_M}
XMmi5 net95 d net61 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi5_L} W={DFCNQD2BWP_LVT_Mmi5_W} nf={DFCNQD2BWP_LVT_Mmi5_Nf} mult={DFCNQD2BWP_LVT_Mmi5_M} m={DFCNQD2BWP_LVT_Mmi5_M}
XMmi49 net25 cdn vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi49_L} W={DFCNQD2BWP_LVT_Mmi49_W} nf={DFCNQD2BWP_LVT_Mmi49_Nf} mult={DFCNQD2BWP_LVT_Mmi49_M} m={DFCNQD2BWP_LVT_Mmi49_M}
XM6 net21 net49 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M6_L} W={DFCNQD2BWP_LVT_M6_W} nf={DFCNQD2BWP_LVT_M6_Nf} mult={DFCNQD2BWP_LVT_M6_M} m={DFCNQD2BWP_LVT_M6_M}
XMmi26 net17 net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi26_L} W={DFCNQD2BWP_LVT_Mmi26_W} nf={DFCNQD2BWP_LVT_Mmi26_Nf} mult={DFCNQD2BWP_LVT_Mmi26_M} m={DFCNQD2BWP_LVT_Mmi26_M}
XMmi48 net13 net123 net25 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi48_L} W={DFCNQD2BWP_LVT_Mmi48_W} nf={DFCNQD2BWP_LVT_Mmi48_Nf} mult={DFCNQD2BWP_LVT_Mmi48_M} m={DFCNQD2BWP_LVT_Mmi48_M}
XM7 q net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M7_L} W={DFCNQD2BWP_LVT_M7_W} nf={DFCNQD2BWP_LVT_M7_Nf} mult={DFCNQD2BWP_LVT_M7_M} m={DFCNQD2BWP_LVT_M7_M}
XM8 q net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_M8_L} W={DFCNQD2BWP_LVT_M8_W} nf={DFCNQD2BWP_LVT_M8_Nf} mult={DFCNQD2BWP_LVT_M8_M} m={DFCNQD2BWP_LVT_M8_M}
XMmi47 net95 net81 net13 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi47_L} W={DFCNQD2BWP_LVT_Mmi47_W} nf={DFCNQD2BWP_LVT_Mmi47_Nf} mult={DFCNQD2BWP_LVT_Mmi47_M} m={DFCNQD2BWP_LVT_Mmi47_M}
XMmi33 net80 net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi33_L} W={DFCNQD2BWP_LVT_Mmi33_W} nf={DFCNQD2BWP_LVT_Mmi33_Nf} mult={DFCNQD2BWP_LVT_Mmi33_M} m={DFCNQD2BWP_LVT_Mmi33_M}
XM9 q net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M9_L} W={DFCNQD2BWP_LVT_M9_W} nf={DFCNQD2BWP_LVT_M9_Nf} mult={DFCNQD2BWP_LVT_M9_M} m={DFCNQD2BWP_LVT_M9_M}
XM10 net97 net49 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M10_L} W={DFCNQD2BWP_LVT_M10_W} nf={DFCNQD2BWP_LVT_M10_Nf} mult={DFCNQD2BWP_LVT_M10_M} m={DFCNQD2BWP_LVT_M10_M}
XMmi43 net101 net123 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi43_L} W={DFCNQD2BWP_LVT_Mmi43_W} nf={DFCNQD2BWP_LVT_Mmi43_Nf} mult={DFCNQD2BWP_LVT_Mmi43_M} m={DFCNQD2BWP_LVT_Mmi43_M}
XMmi6 net95 d net120 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi6_L} W={DFCNQD2BWP_LVT_Mmi6_W} nf={DFCNQD2BWP_LVT_Mmi6_Nf} mult={DFCNQD2BWP_LVT_Mmi6_M} m={DFCNQD2BWP_LVT_Mmi6_M}
XM11 q net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M11_L} W={DFCNQD2BWP_LVT_M11_W} nf={DFCNQD2BWP_LVT_M11_Nf} mult={DFCNQD2BWP_LVT_M11_M} m={DFCNQD2BWP_LVT_M11_M}
XM12 net97 net49 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M12_L} W={DFCNQD2BWP_LVT_M12_W} nf={DFCNQD2BWP_LVT_M12_Nf} mult={DFCNQD2BWP_LVT_M12_M} m={DFCNQD2BWP_LVT_M12_M}
XM13 net97 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M13_L} W={DFCNQD2BWP_LVT_M13_W} nf={DFCNQD2BWP_LVT_M13_Nf} mult={DFCNQD2BWP_LVT_M13_M} m={DFCNQD2BWP_LVT_M13_M}
XMmi44 net101 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi44_L} W={DFCNQD2BWP_LVT_Mmi44_W} nf={DFCNQD2BWP_LVT_Mmi44_Nf} mult={DFCNQD2BWP_LVT_Mmi44_M} m={DFCNQD2BWP_LVT_Mmi44_M}
XM14 net97 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M14_L} W={DFCNQD2BWP_LVT_M14_W} nf={DFCNQD2BWP_LVT_M14_Nf} mult={DFCNQD2BWP_LVT_M14_M} m={DFCNQD2BWP_LVT_M14_M}
XM15 net123 net95 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M15_L} W={DFCNQD2BWP_LVT_M15_W} nf={DFCNQD2BWP_LVT_M15_Nf} mult={DFCNQD2BWP_LVT_M15_M} m={DFCNQD2BWP_LVT_M15_M}
XM16 net63 cp vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M16_L} W={DFCNQD2BWP_LVT_M16_W} nf={DFCNQD2BWP_LVT_M16_Nf} mult={DFCNQD2BWP_LVT_M16_M} m={DFCNQD2BWP_LVT_M16_M}
XMmi16 net123 net63 net49 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi16_L} W={DFCNQD2BWP_LVT_Mmi16_W} nf={DFCNQD2BWP_LVT_Mmi16_Nf} mult={DFCNQD2BWP_LVT_Mmi16_M} m={DFCNQD2BWP_LVT_Mmi16_M}
XM17 net81 net63 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_M17_L} W={DFCNQD2BWP_LVT_M17_W} nf={DFCNQD2BWP_LVT_M17_Nf} mult={DFCNQD2BWP_LVT_M17_M} m={DFCNQD2BWP_LVT_M17_M}
XMmi32 net49 net81 net80 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi32_L} W={DFCNQD2BWP_LVT_Mmi32_W} nf={DFCNQD2BWP_LVT_Mmi32_Nf} mult={DFCNQD2BWP_LVT_Mmi32_M} m={DFCNQD2BWP_LVT_Mmi32_M}
XMmi45 net95 net63 net101 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi45_L} W={DFCNQD2BWP_LVT_Mmi45_W} nf={DFCNQD2BWP_LVT_Mmi45_Nf} mult={DFCNQD2BWP_LVT_Mmi45_M} m={DFCNQD2BWP_LVT_Mmi45_M}
XMmi7 net120 net81 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_Mmi7_L} W={DFCNQD2BWP_LVT_Mmi7_W} nf={DFCNQD2BWP_LVT_Mmi7_Nf} mult={DFCNQD2BWP_LVT_Mmi7_M} m={DFCNQD2BWP_LVT_Mmi7_M}
.ends DFCNQD2BWP_LVT
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: C_DAC_CTDSM_DEC2016
** View name: schematic
.subckt C_DAC_CTDSM_DEC2016_schematic clkb in r3 r4 rstb vdd vss
**Series configuration of R27
xr27 r3 net10 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_C_DAC_CTDSM_DEC2016_schematic_xr27_L} mult=1 m=1
**End of R27

**Series configuration of R64
xr64 r4 in vss sky130_fd_pr__res_xhigh_po_0p35 L={res_C_DAC_CTDSM_DEC2016_schematic_xr64_L} mult=1 m=1
**End of R64

xi94 in clkb rstb net10 vdd vss DFCNQD2BWP_LVT
.ends C_DAC_CTDSM_DEC2016_schematic
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: DFCNQD2BWP_LVT
** View name: schematic
.subckt DFCNQD2BWP_LVT_schematic d cp cdn q vdd vss
XM0 net63 cp vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M0_L} W={DFCNQD2BWP_LVT_schematic_M0_W} nf={DFCNQD2BWP_LVT_schematic_M0_Nf} mult={DFCNQD2BWP_LVT_schematic_M0_M} m={DFCNQD2BWP_LVT_schematic_M0_M}
XMmi4 net61 net63 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi4_L} W={DFCNQD2BWP_LVT_schematic_Mmi4_W} nf={DFCNQD2BWP_LVT_schematic_Mmi4_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi4_M} m={DFCNQD2BWP_LVT_schematic_Mmi4_M}
XM1 net97 cdn net60 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M1_L} W={DFCNQD2BWP_LVT_schematic_M1_W} nf={DFCNQD2BWP_LVT_schematic_M1_Nf} mult={DFCNQD2BWP_LVT_schematic_M1_M} m={DFCNQD2BWP_LVT_schematic_M1_M}
XM2 net123 net95 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M2_L} W={DFCNQD2BWP_LVT_schematic_M2_W} nf={DFCNQD2BWP_LVT_schematic_M2_Nf} mult={DFCNQD2BWP_LVT_schematic_M2_M} m={DFCNQD2BWP_LVT_schematic_M2_M}
XMmi29 net49 net63 net17 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi29_L} W={DFCNQD2BWP_LVT_schematic_Mmi29_W} nf={DFCNQD2BWP_LVT_schematic_Mmi29_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi29_M} m={DFCNQD2BWP_LVT_schematic_Mmi29_M}
XMmi15 net123 net81 net49 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi15_L} W={DFCNQD2BWP_LVT_schematic_Mmi15_W} nf={DFCNQD2BWP_LVT_schematic_Mmi15_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi15_M} m={DFCNQD2BWP_LVT_schematic_Mmi15_M}
XM3 net60 net49 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M3_L} W={DFCNQD2BWP_LVT_schematic_M3_W} nf={DFCNQD2BWP_LVT_schematic_M3_Nf} mult={DFCNQD2BWP_LVT_schematic_M3_M} m={DFCNQD2BWP_LVT_schematic_M3_M}
XM4 net97 cdn net21 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M4_L} W={DFCNQD2BWP_LVT_schematic_M4_W} nf={DFCNQD2BWP_LVT_schematic_M4_Nf} mult={DFCNQD2BWP_LVT_schematic_M4_M} m={DFCNQD2BWP_LVT_schematic_M4_M}
XM5 net81 net63 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M5_L} W={DFCNQD2BWP_LVT_schematic_M5_W} nf={DFCNQD2BWP_LVT_schematic_M5_Nf} mult={DFCNQD2BWP_LVT_schematic_M5_M} m={DFCNQD2BWP_LVT_schematic_M5_M}
XMmi5 net95 d net61 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi5_L} W={DFCNQD2BWP_LVT_schematic_Mmi5_W} nf={DFCNQD2BWP_LVT_schematic_Mmi5_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi5_M} m={DFCNQD2BWP_LVT_schematic_Mmi5_M}
XMmi49 net25 cdn vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi49_L} W={DFCNQD2BWP_LVT_schematic_Mmi49_W} nf={DFCNQD2BWP_LVT_schematic_Mmi49_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi49_M} m={DFCNQD2BWP_LVT_schematic_Mmi49_M}
XM6 net21 net49 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M6_L} W={DFCNQD2BWP_LVT_schematic_M6_W} nf={DFCNQD2BWP_LVT_schematic_M6_Nf} mult={DFCNQD2BWP_LVT_schematic_M6_M} m={DFCNQD2BWP_LVT_schematic_M6_M}
XMmi26 net17 net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi26_L} W={DFCNQD2BWP_LVT_schematic_Mmi26_W} nf={DFCNQD2BWP_LVT_schematic_Mmi26_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi26_M} m={DFCNQD2BWP_LVT_schematic_Mmi26_M}
XMmi48 net13 net123 net25 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi48_L} W={DFCNQD2BWP_LVT_schematic_Mmi48_W} nf={DFCNQD2BWP_LVT_schematic_Mmi48_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi48_M} m={DFCNQD2BWP_LVT_schematic_Mmi48_M}
XM7 q net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M7_L} W={DFCNQD2BWP_LVT_schematic_M7_W} nf={DFCNQD2BWP_LVT_schematic_M7_Nf} mult={DFCNQD2BWP_LVT_schematic_M7_M} m={DFCNQD2BWP_LVT_schematic_M7_M}
XM8 q net97 vss vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M8_L} W={DFCNQD2BWP_LVT_schematic_M8_W} nf={DFCNQD2BWP_LVT_schematic_M8_Nf} mult={DFCNQD2BWP_LVT_schematic_M8_M} m={DFCNQD2BWP_LVT_schematic_M8_M}
XMmi47 net95 net81 net13 vss sky130_fd_pr__nfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi47_L} W={DFCNQD2BWP_LVT_schematic_Mmi47_W} nf={DFCNQD2BWP_LVT_schematic_Mmi47_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi47_M} m={DFCNQD2BWP_LVT_schematic_Mmi47_M}
XMmi33 net80 net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi33_L} W={DFCNQD2BWP_LVT_schematic_Mmi33_W} nf={DFCNQD2BWP_LVT_schematic_Mmi33_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi33_M} m={DFCNQD2BWP_LVT_schematic_Mmi33_M}
XM9 q net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M9_L} W={DFCNQD2BWP_LVT_schematic_M9_W} nf={DFCNQD2BWP_LVT_schematic_M9_Nf} mult={DFCNQD2BWP_LVT_schematic_M9_M} m={DFCNQD2BWP_LVT_schematic_M9_M}
XM10 net97 net49 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M10_L} W={DFCNQD2BWP_LVT_schematic_M10_W} nf={DFCNQD2BWP_LVT_schematic_M10_Nf} mult={DFCNQD2BWP_LVT_schematic_M10_M} m={DFCNQD2BWP_LVT_schematic_M10_M}
XMmi43 net101 net123 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi43_L} W={DFCNQD2BWP_LVT_schematic_Mmi43_W} nf={DFCNQD2BWP_LVT_schematic_Mmi43_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi43_M} m={DFCNQD2BWP_LVT_schematic_Mmi43_M}
XMmi6 net95 d net120 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi6_L} W={DFCNQD2BWP_LVT_schematic_Mmi6_W} nf={DFCNQD2BWP_LVT_schematic_Mmi6_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi6_M} m={DFCNQD2BWP_LVT_schematic_Mmi6_M}
XM11 q net97 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M11_L} W={DFCNQD2BWP_LVT_schematic_M11_W} nf={DFCNQD2BWP_LVT_schematic_M11_Nf} mult={DFCNQD2BWP_LVT_schematic_M11_M} m={DFCNQD2BWP_LVT_schematic_M11_M}
XM12 net97 net49 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M12_L} W={DFCNQD2BWP_LVT_schematic_M12_W} nf={DFCNQD2BWP_LVT_schematic_M12_Nf} mult={DFCNQD2BWP_LVT_schematic_M12_M} m={DFCNQD2BWP_LVT_schematic_M12_M}
XM13 net97 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M13_L} W={DFCNQD2BWP_LVT_schematic_M13_W} nf={DFCNQD2BWP_LVT_schematic_M13_Nf} mult={DFCNQD2BWP_LVT_schematic_M13_M} m={DFCNQD2BWP_LVT_schematic_M13_M}
XMmi44 net101 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi44_L} W={DFCNQD2BWP_LVT_schematic_Mmi44_W} nf={DFCNQD2BWP_LVT_schematic_Mmi44_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi44_M} m={DFCNQD2BWP_LVT_schematic_Mmi44_M}
XM14 net97 cdn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M14_L} W={DFCNQD2BWP_LVT_schematic_M14_W} nf={DFCNQD2BWP_LVT_schematic_M14_Nf} mult={DFCNQD2BWP_LVT_schematic_M14_M} m={DFCNQD2BWP_LVT_schematic_M14_M}
XM15 net123 net95 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M15_L} W={DFCNQD2BWP_LVT_schematic_M15_W} nf={DFCNQD2BWP_LVT_schematic_M15_Nf} mult={DFCNQD2BWP_LVT_schematic_M15_M} m={DFCNQD2BWP_LVT_schematic_M15_M}
XM16 net63 cp vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M16_L} W={DFCNQD2BWP_LVT_schematic_M16_W} nf={DFCNQD2BWP_LVT_schematic_M16_Nf} mult={DFCNQD2BWP_LVT_schematic_M16_M} m={DFCNQD2BWP_LVT_schematic_M16_M}
XMmi16 net123 net63 net49 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi16_L} W={DFCNQD2BWP_LVT_schematic_Mmi16_W} nf={DFCNQD2BWP_LVT_schematic_Mmi16_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi16_M} m={DFCNQD2BWP_LVT_schematic_Mmi16_M}
XM17 net81 net63 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_M17_L} W={DFCNQD2BWP_LVT_schematic_M17_W} nf={DFCNQD2BWP_LVT_schematic_M17_Nf} mult={DFCNQD2BWP_LVT_schematic_M17_M} m={DFCNQD2BWP_LVT_schematic_M17_M}
XMmi32 net49 net81 net80 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi32_L} W={DFCNQD2BWP_LVT_schematic_Mmi32_W} nf={DFCNQD2BWP_LVT_schematic_Mmi32_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi32_M} m={DFCNQD2BWP_LVT_schematic_Mmi32_M}
XMmi45 net95 net63 net101 vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi45_L} W={DFCNQD2BWP_LVT_schematic_Mmi45_W} nf={DFCNQD2BWP_LVT_schematic_Mmi45_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi45_M} m={DFCNQD2BWP_LVT_schematic_Mmi45_M}
XMmi7 net120 net81 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={DFCNQD2BWP_LVT_schematic_Mmi7_L} W={DFCNQD2BWP_LVT_schematic_Mmi7_W} nf={DFCNQD2BWP_LVT_schematic_Mmi7_Nf} mult={DFCNQD2BWP_LVT_schematic_Mmi7_M} m={DFCNQD2BWP_LVT_schematic_Mmi7_M}
.ends DFCNQD2BWP_LVT_schematic
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: myComparator_v3_CTDSM_DEC2016
** View name: schematic
.subckt myComparator_v3_CTDSM_DEC2016_schematic clk gnd outm outp vdd _net0 _net1
XMm0 gnd intern gnd gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm0_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm0_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm0_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm0_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm0_M}
XMm22 gnd interp gnd gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm22_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm22_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm22_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm22_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm22_M}
XMm16 outm crossp gnd gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm16_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm16_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm16_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm16_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm16_M}
XMm17 outp crossn gnd gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm17_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm17_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm17_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm17_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm17_M}
XMm4 crossn crossp intern gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm4_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm4_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm4_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm4_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm4_M}
XMm3 crossp crossn interp gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm3_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm3_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm3_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm3_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm3_M}
XMm7 net069 clk gnd gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm7_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm7_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm7_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm7_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm7_M}
XMm5 intern _net0 net069 gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm5_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm5_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm5_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm5_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm5_M}
XMm6 interp _net1 net069 gnd sky130_fd_pr__nfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm6_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm6_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm6_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm6_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm6_M}
XMm8 outm crossp vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm8_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm8_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm8_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm8_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm8_M}
XMm18 intern clk vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm18_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm18_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm18_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm18_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm18_M}
XMm15 outp crossn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm15_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm15_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm15_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm15_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm15_M}
XMm2 interp clk vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm2_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm2_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm2_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm2_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm2_M}
XMm1 crossn clk vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm1_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm1_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm1_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm1_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm1_M}
XMm12 crossp clk vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm12_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm12_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm12_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm12_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm12_M}
XMm14 crossn crossp vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm14_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm14_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm14_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm14_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm14_M}
XMm13 crossp crossn vdd vdd sky130_fd_pr__pfet_01v8_lvt L={myComparator_v3_CTDSM_DEC2016_schematic_Mm13_L} W={myComparator_v3_CTDSM_DEC2016_schematic_Mm13_W} nf={myComparator_v3_CTDSM_DEC2016_schematic_Mm13_Nf} mult={myComparator_v3_CTDSM_DEC2016_schematic_Mm13_M} m={myComparator_v3_CTDSM_DEC2016_schematic_Mm13_M}
.ends myComparator_v3_CTDSM_DEC2016_schematic
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL
** Cell name: NR2D8BWP_LVT_RESIZE
** View name: schematic
.subckt NR2D8BWP_LVT a1 a2 zn vdd vss
XM0 zn a2 vss vss sky130_fd_pr__nfet_01v8_lvt L={NR2D8BWP_LVT_M0_L} W={NR2D8BWP_LVT_M0_W} nf={NR2D8BWP_LVT_M0_Nf} mult={NR2D8BWP_LVT_M0_M} m={NR2D8BWP_LVT_M0_M}
XM1 zn a1 vss vss sky130_fd_pr__nfet_01v8_lvt L={NR2D8BWP_LVT_M1_L} W={NR2D8BWP_LVT_M1_W} nf={NR2D8BWP_LVT_M1_Nf} mult={NR2D8BWP_LVT_M1_M} m={NR2D8BWP_LVT_M1_M}
XM2 net13 a2 vdd vdd sky130_fd_pr__pfet_01v8_lvt L={NR2D8BWP_LVT_M2_L} W={NR2D8BWP_LVT_M2_W} nf={NR2D8BWP_LVT_M2_Nf} mult={NR2D8BWP_LVT_M2_M} m={NR2D8BWP_LVT_M2_M}
XM3 zn a1 net13 vdd sky130_fd_pr__pfet_01v8_lvt L={NR2D8BWP_LVT_M3_L} W={NR2D8BWP_LVT_M3_W} nf={NR2D8BWP_LVT_M3_Nf} mult={NR2D8BWP_LVT_M3_M} m={NR2D8BWP_LVT_M3_M}
.ends NR2D8BWP_LVT
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: SR_Latch_CTDSM_DEC2016
** View name: schematic
.subckt SR_Latch_LVT q qb r s vdd vss
xi1 r qb q vdd vss NR2D8BWP_LVT
xi0 s q qb vdd vss NR2D8BWP_LVT
.ends SR_Latch_LVT
** End of subcircuit definition.

.subckt SR_Latch_LVT_wrapper q qb r s vdd vss
x q qb r s vdd vss SR_Latch_LVT
.ends SR_Latch_LVT_wrapper

** Library name: tcbn40lpbwp
** Cell name: INVD2BWP
** View name: schematic
.subckt INVD4BWP_LVT i zn vdd vss
Xm0 zn i vss vss sky130_fd_pr__nfet_01v8 L={INVD4BWP_LVT_m0_L} W={INVD4BWP_LVT_m0_W} nf={INVD4BWP_LVT_m0_Nf} mult={INVD4BWP_LVT_m0_M} m={INVD4BWP_LVT_m0_M}
Xm1 zn i vss vss sky130_fd_pr__nfet_01v8 L={INVD4BWP_LVT_m1_L} W={INVD4BWP_LVT_m1_W} nf={INVD4BWP_LVT_m1_Nf} mult={INVD4BWP_LVT_m1_M} m={INVD4BWP_LVT_m1_M}
Xm2 zn i vdd vdd sky130_fd_pr__pfet_01v8 L={INVD4BWP_LVT_m2_L} W={INVD4BWP_LVT_m2_W} nf={INVD4BWP_LVT_m2_Nf} mult={INVD4BWP_LVT_m2_M} m={INVD4BWP_LVT_m2_M}
Xm3 zn i vdd vdd sky130_fd_pr__pfet_01v8 L={INVD4BWP_LVT_m3_L} W={INVD4BWP_LVT_m3_W} nf={INVD4BWP_LVT_m3_Nf} mult={INVD4BWP_LVT_m3_M} m={INVD4BWP_LVT_m3_M}
.ends INVD4BWP_LVT
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: C2_BANK
** View name: schematic
.subckt C2_BANK a b vss d_4_ d_3_ d_2_ d_1_ vdd
XMm17 a d_3_ net027 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm17_L} W={C2_BANK_Mm17_W} nf={C2_BANK_Mm17_Nf} mult={C2_BANK_Mm17_M} m={C2_BANK_Mm17_M}
XMm15 net062 db_3_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm15_L} W={C2_BANK_Mm15_W} nf={C2_BANK_Mm15_Nf} mult={C2_BANK_Mm15_M} m={C2_BANK_Mm15_M}
XMm13 b d_3_ net062 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm13_L} W={C2_BANK_Mm13_W} nf={C2_BANK_Mm13_Nf} mult={C2_BANK_Mm13_M} m={C2_BANK_Mm13_M}
XMm12 net027 db_3_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm12_L} W={C2_BANK_Mm12_W} nf={C2_BANK_Mm12_Nf} mult={C2_BANK_Mm12_M} m={C2_BANK_Mm12_M}
XMm10 b d_2_ net063 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm10_L} W={C2_BANK_Mm10_W} nf={C2_BANK_Mm10_Nf} mult={C2_BANK_Mm10_M} m={C2_BANK_Mm10_M}
XMm8 net063 db_2_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm8_L} W={C2_BANK_Mm8_W} nf={C2_BANK_Mm8_Nf} mult={C2_BANK_Mm8_M} m={C2_BANK_Mm8_M}
XMm20 net061 db_4_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm20_L} W={C2_BANK_Mm20_W} nf={C2_BANK_Mm20_Nf} mult={C2_BANK_Mm20_M} m={C2_BANK_Mm20_M}
XMm18 a d_4_ net026 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm18_L} W={C2_BANK_Mm18_W} nf={C2_BANK_Mm18_Nf} mult={C2_BANK_Mm18_M} m={C2_BANK_Mm18_M}
XMm23 net026 db_4_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm23_L} W={C2_BANK_Mm23_W} nf={C2_BANK_Mm23_Nf} mult={C2_BANK_Mm23_M} m={C2_BANK_Mm23_M}
XMm11 net028 db_2_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm11_L} W={C2_BANK_Mm11_W} nf={C2_BANK_Mm11_Nf} mult={C2_BANK_Mm11_M} m={C2_BANK_Mm11_M}
XMm6 a d_2_ net028 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm6_L} W={C2_BANK_Mm6_W} nf={C2_BANK_Mm6_Nf} mult={C2_BANK_Mm6_M} m={C2_BANK_Mm6_M}
XMm2 b d_1_ net041 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm2_L} W={C2_BANK_Mm2_W} nf={C2_BANK_Mm2_Nf} mult={C2_BANK_Mm2_M} m={C2_BANK_Mm2_M}
XMm4 net029 db_1_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm4_L} W={C2_BANK_Mm4_W} nf={C2_BANK_Mm4_Nf} mult={C2_BANK_Mm4_M} m={C2_BANK_Mm4_M}
XMm5 net041 db_1_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm5_L} W={C2_BANK_Mm5_W} nf={C2_BANK_Mm5_Nf} mult={C2_BANK_Mm5_M} m={C2_BANK_Mm5_M}
XMm0 a d_1_ net029 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm0_L} W={C2_BANK_Mm0_W} nf={C2_BANK_Mm0_Nf} mult={C2_BANK_Mm0_M} m={C2_BANK_Mm0_M}
XMm22 b d_4_ net061 vss sky130_fd_pr__nfet_01v8_lvt L={C2_BANK_Mm22_L} W={C2_BANK_Mm22_W} nf={C2_BANK_Mm22_Nf} mult={C2_BANK_Mm22_M} m={C2_BANK_Mm22_M}
xc14 net029 net041 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc14_W} L={cap_C2_BANK_xc14_L} MF=1 m=1
xc11 a b sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc11_W} L={cap_C2_BANK_xc11_L} MF=1 m=1
xc16_3_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc16_3__W} L={cap_C2_BANK_xc16_3__L} MF=1 m=1
xc16_2_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc16_2__W} L={cap_C2_BANK_xc16_2__L} MF=1 m=1
xc16_1_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc16_1__W} L={cap_C2_BANK_xc16_1__L} MF=1 m=1
xc16_0_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc16_0__W} L={cap_C2_BANK_xc16_0__L} MF=1 m=1
xc15_1_ net028 net063 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc15_1__W} L={cap_C2_BANK_xc15_1__L} MF=1 m=1
xc15_0_ net028 net063 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc15_0__W} L={cap_C2_BANK_xc15_0__L} MF=1 m=1
xc17_7_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_7__W} L={cap_C2_BANK_xc17_7__L} MF=1 m=1
xc17_6_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_6__W} L={cap_C2_BANK_xc17_6__L} MF=1 m=1
xc17_5_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_5__W} L={cap_C2_BANK_xc17_5__L} MF=1 m=1
xc17_4_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_4__W} L={cap_C2_BANK_xc17_4__L} MF=1 m=1
xc17_3_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_3__W} L={cap_C2_BANK_xc17_3__L} MF=1 m=1
xc17_2_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_2__W} L={cap_C2_BANK_xc17_2__L} MF=1 m=1
xc17_1_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_1__W} L={cap_C2_BANK_xc17_1__L} MF=1 m=1
xc17_0_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C2_BANK_xc17_0__W} L={cap_C2_BANK_xc17_0__L} MF=1 m=1
XMm16 net027 db_3_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm16_L} W={C2_BANK_Mm16_W} nf={C2_BANK_Mm16_Nf} mult={C2_BANK_Mm16_M} m={C2_BANK_Mm16_M}
XMm14 net062 db_3_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm14_L} W={C2_BANK_Mm14_W} nf={C2_BANK_Mm14_Nf} mult={C2_BANK_Mm14_M} m={C2_BANK_Mm14_M}
XMm9 net063 db_2_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm9_L} W={C2_BANK_Mm9_W} nf={C2_BANK_Mm9_Nf} mult={C2_BANK_Mm9_M} m={C2_BANK_Mm9_M}
XMm7 net028 db_2_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm7_L} W={C2_BANK_Mm7_W} nf={C2_BANK_Mm7_Nf} mult={C2_BANK_Mm7_M} m={C2_BANK_Mm7_M}
XMm19 net026 db_4_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm19_L} W={C2_BANK_Mm19_W} nf={C2_BANK_Mm19_Nf} mult={C2_BANK_Mm19_M} m={C2_BANK_Mm19_M}
XMm1 net029 db_1_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm1_L} W={C2_BANK_Mm1_W} nf={C2_BANK_Mm1_Nf} mult={C2_BANK_Mm1_M} m={C2_BANK_Mm1_M}
XMm21 net061 db_4_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm21_L} W={C2_BANK_Mm21_W} nf={C2_BANK_Mm21_Nf} mult={C2_BANK_Mm21_M} m={C2_BANK_Mm21_M}
XMm3 net041 db_1_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C2_BANK_Mm3_L} W={C2_BANK_Mm3_W} nf={C2_BANK_Mm3_Nf} mult={C2_BANK_Mm3_M} m={C2_BANK_Mm3_M}
xi0_4_ d_4_ db_4_ vdd vss INVD4BWP_LVT
xi0_3_ d_3_ db_3_ vdd vss INVD4BWP_LVT
xi0_2_ d_2_ db_2_ vdd vss INVD4BWP_LVT
xi0_1_ d_1_ db_1_ vdd vss INVD4BWP_LVT
.ends C2_BANK
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: C1_BANK
** View name: schematic
.subckt C1_BANK a b vss d_4_ d_3_ d_2_ d_1_ vdd
XMm17 a d_3_ net027 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm17_L} W={C1_BANK_Mm17_W} nf={C1_BANK_Mm17_Nf} mult={C1_BANK_Mm17_M} m={C1_BANK_Mm17_M}
XMm15 net062 db_3_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm15_L} W={C1_BANK_Mm15_W} nf={C1_BANK_Mm15_Nf} mult={C1_BANK_Mm15_M} m={C1_BANK_Mm15_M}
XMm13 b d_3_ net062 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm13_L} W={C1_BANK_Mm13_W} nf={C1_BANK_Mm13_Nf} mult={C1_BANK_Mm13_M} m={C1_BANK_Mm13_M}
XMm12 net027 db_3_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm12_L} W={C1_BANK_Mm12_W} nf={C1_BANK_Mm12_Nf} mult={C1_BANK_Mm12_M} m={C1_BANK_Mm12_M}
XMm10 b d_2_ net063 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm10_L} W={C1_BANK_Mm10_W} nf={C1_BANK_Mm10_Nf} mult={C1_BANK_Mm10_M} m={C1_BANK_Mm10_M}
XMm8 net063 db_2_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm8_L} W={C1_BANK_Mm8_W} nf={C1_BANK_Mm8_Nf} mult={C1_BANK_Mm8_M} m={C1_BANK_Mm8_M}
XMm20 net061 db_4_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm20_L} W={C1_BANK_Mm20_W} nf={C1_BANK_Mm20_Nf} mult={C1_BANK_Mm20_M} m={C1_BANK_Mm20_M}
XMm18 a d_4_ net026 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm18_L} W={C1_BANK_Mm18_W} nf={C1_BANK_Mm18_Nf} mult={C1_BANK_Mm18_M} m={C1_BANK_Mm18_M}
XMm23 net026 db_4_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm23_L} W={C1_BANK_Mm23_W} nf={C1_BANK_Mm23_Nf} mult={C1_BANK_Mm23_M} m={C1_BANK_Mm23_M}
XMm11 net028 db_2_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm11_L} W={C1_BANK_Mm11_W} nf={C1_BANK_Mm11_Nf} mult={C1_BANK_Mm11_M} m={C1_BANK_Mm11_M}
XMm6 a d_2_ net028 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm6_L} W={C1_BANK_Mm6_W} nf={C1_BANK_Mm6_Nf} mult={C1_BANK_Mm6_M} m={C1_BANK_Mm6_M}
XMm2 b d_1_ net041 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm2_L} W={C1_BANK_Mm2_W} nf={C1_BANK_Mm2_Nf} mult={C1_BANK_Mm2_M} m={C1_BANK_Mm2_M}
XMm4 net029 db_1_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm4_L} W={C1_BANK_Mm4_W} nf={C1_BANK_Mm4_Nf} mult={C1_BANK_Mm4_M} m={C1_BANK_Mm4_M}
XMm5 net041 db_1_ vss vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm5_L} W={C1_BANK_Mm5_W} nf={C1_BANK_Mm5_Nf} mult={C1_BANK_Mm5_M} m={C1_BANK_Mm5_M}
XMm0 a d_1_ net029 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm0_L} W={C1_BANK_Mm0_W} nf={C1_BANK_Mm0_Nf} mult={C1_BANK_Mm0_M} m={C1_BANK_Mm0_M}
XMm22 b d_4_ net061 vss sky130_fd_pr__nfet_01v8_lvt L={C1_BANK_Mm22_L} W={C1_BANK_Mm22_W} nf={C1_BANK_Mm22_Nf} mult={C1_BANK_Mm22_M} m={C1_BANK_Mm22_M}
xc16_7_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_7__W} L={cap_C1_BANK_xc16_7__L} MF=1 m=1
xc16_6_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_6__W} L={cap_C1_BANK_xc16_6__L} MF=1 m=1
xc16_5_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_5__W} L={cap_C1_BANK_xc16_5__L} MF=1 m=1
xc16_4_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_4__W} L={cap_C1_BANK_xc16_4__L} MF=1 m=1
xc16_3_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_3__W} L={cap_C1_BANK_xc16_3__L} MF=1 m=1
xc16_2_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_2__W} L={cap_C1_BANK_xc16_2__L} MF=1 m=1
xc16_1_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_1__W} L={cap_C1_BANK_xc16_1__L} MF=1 m=1
xc16_0_ net026 net061 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc16_0__W} L={cap_C1_BANK_xc16_0__L} MF=1 m=1
xc15_3_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc15_3__W} L={cap_C1_BANK_xc15_3__L} MF=1 m=1
xc15_2_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc15_2__W} L={cap_C1_BANK_xc15_2__L} MF=1 m=1
xc15_1_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc15_1__W} L={cap_C1_BANK_xc15_1__L} MF=1 m=1
xc15_0_ net027 net062 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc15_0__W} L={cap_C1_BANK_xc15_0__L} MF=1 m=1
xc14_1_ net028 net063 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc14_1__W} L={cap_C1_BANK_xc14_1__L} MF=1 m=1
xc14_0_ net028 net063 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc14_0__W} L={cap_C1_BANK_xc14_0__L} MF=1 m=1
xc13 net029 net041 sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc13_W} L={cap_C1_BANK_xc13_L} MF=1 m=1
xc1_3_ a b sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc1_3__W} L={cap_C1_BANK_xc1_3__L} MF=1 m=1
xc1_2_ a b sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc1_2__W} L={cap_C1_BANK_xc1_2__L} MF=1 m=1
xc1_1_ a b sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc1_1__W} L={cap_C1_BANK_xc1_1__L} MF=1 m=1
xc1_0_ a b sky130_fd_pr__cap_mim_m3_1 W={cap_C1_BANK_xc1_0__W} L={cap_C1_BANK_xc1_0__L} MF=1 m=1
XMm16 net027 db_3_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm16_L} W={C1_BANK_Mm16_W} nf={C1_BANK_Mm16_Nf} mult={C1_BANK_Mm16_M} m={C1_BANK_Mm16_M}
XMm14 net062 db_3_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm14_L} W={C1_BANK_Mm14_W} nf={C1_BANK_Mm14_Nf} mult={C1_BANK_Mm14_M} m={C1_BANK_Mm14_M}
XMm9 net063 db_2_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm9_L} W={C1_BANK_Mm9_W} nf={C1_BANK_Mm9_Nf} mult={C1_BANK_Mm9_M} m={C1_BANK_Mm9_M}
XMm7 net028 db_2_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm7_L} W={C1_BANK_Mm7_W} nf={C1_BANK_Mm7_Nf} mult={C1_BANK_Mm7_M} m={C1_BANK_Mm7_M}
XMm19 net026 db_4_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm19_L} W={C1_BANK_Mm19_W} nf={C1_BANK_Mm19_Nf} mult={C1_BANK_Mm19_M} m={C1_BANK_Mm19_M}
XMm1 net029 db_1_ a vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm1_L} W={C1_BANK_Mm1_W} nf={C1_BANK_Mm1_Nf} mult={C1_BANK_Mm1_M} m={C1_BANK_Mm1_M}
XMm21 net061 db_4_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm21_L} W={C1_BANK_Mm21_W} nf={C1_BANK_Mm21_Nf} mult={C1_BANK_Mm21_M} m={C1_BANK_Mm21_M}
XMm3 net041 db_1_ b vdd sky130_fd_pr__pfet_01v8_lvt L={C1_BANK_Mm3_L} W={C1_BANK_Mm3_W} nf={C1_BANK_Mm3_Nf} mult={C1_BANK_Mm3_M} m={C1_BANK_Mm3_M}
xi0_4_ d_4_ db_4_ vdd vss INVD4BWP_LVT
xi0_3_ d_3_ db_3_ vdd vss INVD4BWP_LVT
xi0_2_ d_2_ db_2_ vdd vss INVD4BWP_LVT
xi0_1_ d_1_ db_1_ vdd vss INVD4BWP_LVT
.ends C1_BANK
** End of subcircuit definition.

** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: FIR_DAC_CTDSM_DEC2016
** View name: schematic
** End of subcircuit definition.

.subckt DIGITAL_TOP clk vssd vddd vo3p vo3m outm outp
xi146 clk vss net072 net071 vddd vo3p vo3m myComparator_v3_CTDSM_DEC2016_schematic
xi128 outm outp net072 net071 vddd vssd SR_Latch_LVT
.ends DIGITAL_TOP


.subckt DIGITAL_TOP_flat clk vssd vddd vo3p vo3m outm outp
xi128 outm outp net072 net071 vddd vssd SR_Latch_LVT
XMm0 vssd intern vssd vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm0_L} W={DIGITAL_TOP_flat_Mm0_W} nf={DIGITAL_TOP_flat_Mm0_Nf} mult={DIGITAL_TOP_flat_Mm0_M} m={DIGITAL_TOP_flat_Mm0_M}
XMm22 vssd interp vssd vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm22_L} W={DIGITAL_TOP_flat_Mm22_W} nf={DIGITAL_TOP_flat_Mm22_Nf} mult={DIGITAL_TOP_flat_Mm22_M} m={DIGITAL_TOP_flat_Mm22_M}
XMm16 net072 crossp vssd vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm16_L} W={DIGITAL_TOP_flat_Mm16_W} nf={DIGITAL_TOP_flat_Mm16_Nf} mult={DIGITAL_TOP_flat_Mm16_M} m={DIGITAL_TOP_flat_Mm16_M}
XMm17 net071 crossn vssd vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm17_L} W={DIGITAL_TOP_flat_Mm17_W} nf={DIGITAL_TOP_flat_Mm17_Nf} mult={DIGITAL_TOP_flat_Mm17_M} m={DIGITAL_TOP_flat_Mm17_M}
XMm4 crossn crossp intern vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm4_L} W={DIGITAL_TOP_flat_Mm4_W} nf={DIGITAL_TOP_flat_Mm4_Nf} mult={DIGITAL_TOP_flat_Mm4_M} m={DIGITAL_TOP_flat_Mm4_M}
XMm3 crossp crossn interp vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm3_L} W={DIGITAL_TOP_flat_Mm3_W} nf={DIGITAL_TOP_flat_Mm3_Nf} mult={DIGITAL_TOP_flat_Mm3_M} m={DIGITAL_TOP_flat_Mm3_M}
XMm7 net069 clk vssd vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm7_L} W={DIGITAL_TOP_flat_Mm7_W} nf={DIGITAL_TOP_flat_Mm7_Nf} mult={DIGITAL_TOP_flat_Mm7_M} m={DIGITAL_TOP_flat_Mm7_M}
XMm5 intern vo3p net069 vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm5_L} W={DIGITAL_TOP_flat_Mm5_W} nf={DIGITAL_TOP_flat_Mm5_Nf} mult={DIGITAL_TOP_flat_Mm5_M} m={DIGITAL_TOP_flat_Mm5_M}
XMm6 interp vo3m net069 vssd sky130_fd_pr__nfet_01v8_lvt L={DIGITAL_TOP_flat_Mm6_L} W={DIGITAL_TOP_flat_Mm6_W} nf={DIGITAL_TOP_flat_Mm6_Nf} mult={DIGITAL_TOP_flat_Mm6_M} m={DIGITAL_TOP_flat_Mm6_M}
XMm8 net072 crossp vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm8_L} W={DIGITAL_TOP_flat_Mm8_W} nf={DIGITAL_TOP_flat_Mm8_Nf} mult={DIGITAL_TOP_flat_Mm8_M} m={DIGITAL_TOP_flat_Mm8_M}
XMm18 intern clk vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm18_L} W={DIGITAL_TOP_flat_Mm18_W} nf={DIGITAL_TOP_flat_Mm18_Nf} mult={DIGITAL_TOP_flat_Mm18_M} m={DIGITAL_TOP_flat_Mm18_M}
XMm15 net071 crossn vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm15_L} W={DIGITAL_TOP_flat_Mm15_W} nf={DIGITAL_TOP_flat_Mm15_Nf} mult={DIGITAL_TOP_flat_Mm15_M} m={DIGITAL_TOP_flat_Mm15_M}
XMm2 interp clk vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm2_L} W={DIGITAL_TOP_flat_Mm2_W} nf={DIGITAL_TOP_flat_Mm2_Nf} mult={DIGITAL_TOP_flat_Mm2_M} m={DIGITAL_TOP_flat_Mm2_M}
XMm1 crossn clk vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm1_L} W={DIGITAL_TOP_flat_Mm1_W} nf={DIGITAL_TOP_flat_Mm1_Nf} mult={DIGITAL_TOP_flat_Mm1_M} m={DIGITAL_TOP_flat_Mm1_M}
XMm12 crossp clk vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm12_L} W={DIGITAL_TOP_flat_Mm12_W} nf={DIGITAL_TOP_flat_Mm12_Nf} mult={DIGITAL_TOP_flat_Mm12_M} m={DIGITAL_TOP_flat_Mm12_M}
XMm14 crossn crossp vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm14_L} W={DIGITAL_TOP_flat_Mm14_W} nf={DIGITAL_TOP_flat_Mm14_Nf} mult={DIGITAL_TOP_flat_Mm14_M} m={DIGITAL_TOP_flat_Mm14_M}
XMm13 crossp crossn vddd vddd sky130_fd_pr__pfet_01v8_lvt L={DIGITAL_TOP_flat_Mm13_L} W={DIGITAL_TOP_flat_Mm13_W} nf={DIGITAL_TOP_flat_Mm13_Nf} mult={DIGITAL_TOP_flat_Mm13_M} m={DIGITAL_TOP_flat_Mm13_M}
.ends DIGITAL_TOP_flat


.subckt INPUT_RES vss vi vo
xr16 vi vo vss sky130_fd_pr__res_xhigh_po_0p35 L={res_INPUT_RES_xr16_L} mult=1 m=1
.ends INPUT_RES

.subckt wrapper vss clkb1 clkb2
Xm1 vss clkb2 vss vss sky130_fd_pr__nfet_01v8 L={wrapper_m1_L} W={wrapper_m1_W} nf={wrapper_m1_Nf} mult={wrapper_m1_M} m={wrapper_m1_M}
Xm0 vss clkb1 vss vss sky130_fd_pr__nfet_01v8 L={wrapper_m0_L} W={wrapper_m0_W} nf={wrapper_m0_Nf} mult={wrapper_m0_M} m={wrapper_m0_M}
.ends wrapper

.subckt DAC3 clkb in r3 r4 rstb vdd vss out
xr27 r3 net10 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_DAC3_xr27_L} mult=1 m=1
xr64 r4 in vss sky130_fd_pr__res_xhigh_po_0p35 L={res_DAC3_xr64_L} mult=1 m=1
xi94 in clkb rstb net10 vdd vss DFCNQD2BWP_LVT
xi97 out clkb rstb in vdd vss DFCNQD2BWP_LVT
.ends DAC3

.subckt DAC1 clk in r1 r2 rstb vdd vss out
xr19 net3 r1 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_DAC1_xr19_L} mult=1 m=1
xr48 in r2 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_DAC1_xr48_L} mult=1 m=1
xi86 in clk rstb net3 vdd vss DFCNQD2BWP_LVT
xi88 out clk rstb in vdd vss DFCNQD2BWP_LVT
.ends DAC1

.subckt CAP2_RES2 vo2m vo2p vss
xc0 net074 net073 sky130_fd_pr__cap_mim_m3_1 W={cap_CAP2_RES2_xc0_W} L={cap_CAP2_RES2_xc0_L} MF=1 m=1
xr51 vo2m net073 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_CAP2_RES2_xr51_L} mult=1 m=1
xr25 vo2p net074 vss sky130_fd_pr__res_xhigh_po_0p35 L={res_CAP2_RES2_xr25_L} mult=1 m=1
.ends CAP2_RES2

.subckt CAP1 vo1p vo1m
xc1_3_ vo1p vo1m sky130_fd_pr__cap_mim_m3_1 W={cap_CAP1_xc1_3__W} L={cap_CAP1_xc1_3__L} MF=1 m=1
xc1_2_ vo1p vo1m sky130_fd_pr__cap_mim_m3_1 W={cap_CAP1_xc1_2__W} L={cap_CAP1_xc1_2__L} MF=1 m=1
xc1_1_ vo1p vo1m sky130_fd_pr__cap_mim_m3_1 W={cap_CAP1_xc1_1__W} L={cap_CAP1_xc1_1__L} MF=1 m=1
xc1_0_ vo1p vo1m sky130_fd_pr__cap_mim_m3_1 W={cap_CAP1_xc1_0__W} L={cap_CAP1_xc1_0__L} MF=1 m=1
.ends CAP1

** End of subcircuit definition.
** Library name: 2019_CTDSM_MAGICAL_TAPEOUT
** Cell name: CTDSM_CORE_NEW
** View name: schematic
.subckt CTDSM_CORE_NEW_schematic clk clkb1 clkb2 ibias1 ibias2 outm outp rstb vdda vim vip vssa vddd vssd vo1m vo1p vo2m vo2p vo3m vo3p
Xota2 ibias2 vdda vo2m vo2p vo3p vo3m vssa Gm2_v5_Practice_schematic
Xota1 ibias1 vdda vo1m vo1p vo2p vo2m vssa Gm1_v5_Practice_schematic
Xdac3b clkb2 net063 vo3p vo3m rstb vdda vssa outm DAC3
Xdac3a clkb1 net062 vo3m vo3p rstb vdda vssa outp DAC3
Xdigital0 clk vssd vddd vo3p vo3m outm outp DIGITAL_TOP_flat
** xi168 vo3p vo3m vss d3_4_ d3_3_ d3_2_ d3_1_ vdda C2_BANK
** xi167 net074 net073 vss d2_4_ d2_3_ d2_2_ d2_1_ vdda C2_BANK
** xi166 vo1p vo1m vss d1_4_ d1_3_ d1_2_ d1_1_ vdda C1_BANK
Xcap1 vo1p vo1m CAP1
Xcap2_res2 vo2m vo2p vssa CAP2_RES2
Xcap3 vo3p vo3m sky130_fd_pr__cap_mim_m3_1 W={cap_CTDSM_CORE_NEW_schematic_cap3_W} L={cap_CTDSM_CORE_NEW_schematic_cap3_L} MF=1 m=1
Xdac1b clk net051 vo1m vo1m rstb vdda vssa net063 DAC1
Xdac1a clk net052 vo1p vo1p rstb vdda vssa net062 DAC1
Xw1 vssa clkb1 clkb2 wrapper
Xinput_resp vssa vip vo1p INPUT_RES
Xinput_resm vssa vim vo1m INPUT_RES
.ends CTDSM_CORE_NEW_schematic
** End of subcircuit definition.
** .END
