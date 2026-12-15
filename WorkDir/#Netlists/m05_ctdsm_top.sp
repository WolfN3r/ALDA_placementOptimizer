* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : ctdsm_top
* Source  : MAGICAL analog layout examples
* File    : MAGICALexamples/CTDSM_TOP.sp
* ============================================================
* Stats:
*   Subcircuits  : 12
*   Devices (M)  : 139
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__nfet_01v8_lvt sky130_fd_pr__pfet_01v8_hvt sky130_fd_pr__pfet_01v8_lvt sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 25 resistors, 16 capacitors
* Note: Converted from Spectre/HSPICE format to ALIGN SPICE format.
* SIZES CONVERTED 2026-07-10 scale=2.5 source_L_ref=0.04um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_INPUT_RES_xr13_L=100.12
.param res_INPUT_RES_xr14_L=100.12
.param cap_OTA_XT_MAGICAL_xc0_L=2.63 cap_OTA_XT_MAGICAL_xc0_W=2.63
.param cap_OTA_XT_MAGICAL_xc1_L=2.63 cap_OTA_XT_MAGICAL_xc1_W=2.63
.param cap_OTA_XT_MAGICAL_xc4_L=4.585 cap_OTA_XT_MAGICAL_xc4_W=4.585
.param cap_OTA_XT_MAGICAL_xc7_L=2.195 cap_OTA_XT_MAGICAL_xc7_W=2.195
.param cap_OTA_XT_MAGICAL_xc3_L=4.585 cap_OTA_XT_MAGICAL_xc3_W=4.585
.param cap_OTA_XT_MAGICAL_xc6_L=2.195 cap_OTA_XT_MAGICAL_xc6_W=2.195
.param res_OTA_XT_MAGICAL_xr10_L=54
.param res_OTA_XT_MAGICAL_xr1_L=54
.param res_OTA_XT_MAGICAL_xr8_L=100.12
.param res_OTA_XT_MAGICAL_xr2_L=100.12
.param cap_OTA_XT_MAGICAL_2_xc0_L=2.63 cap_OTA_XT_MAGICAL_2_xc0_W=2.63
.param cap_OTA_XT_MAGICAL_2_xc1_L=2.63 cap_OTA_XT_MAGICAL_2_xc1_W=2.63
.param cap_OTA_XT_MAGICAL_2_xc4_L=4.585 cap_OTA_XT_MAGICAL_2_xc4_W=4.585
.param cap_OTA_XT_MAGICAL_2_xc7_L=2.195 cap_OTA_XT_MAGICAL_2_xc7_W=2.195
.param cap_OTA_XT_MAGICAL_2_xc3_L=4.585 cap_OTA_XT_MAGICAL_2_xc3_W=4.585
.param cap_OTA_XT_MAGICAL_2_xc6_L=2.195 cap_OTA_XT_MAGICAL_2_xc6_W=2.195
.param res_OTA_XT_MAGICAL_2_xr10_L=54
.param res_OTA_XT_MAGICAL_2_xr1_L=54
.param res_OTA_XT_MAGICAL_2_xr8_L=100.12
.param res_OTA_XT_MAGICAL_2_xr2_L=100.12
.param res_CTDSM_TOP_xr47_L=100.12
.param res_CTDSM_TOP_xr28_L=100.12
.param res_CTDSM_TOP_xr21_L=100.12
.param res_CTDSM_TOP_xr20_L=100.12
.param res_CTDSM_TOP_xr23_L=100.12
.param res_CTDSM_TOP_xr25_L=100.12
.param res_CTDSM_TOP_xr24_L=100.12
.param res_CTDSM_TOP_xr22_L=100.12
.param res_CTDSM_TOP_xr19_L=25
.param res_CTDSM_TOP_xr16_L=100.12
.param res_CTDSM_TOP_xr17_L=100.12
.param res_CTDSM_TOP_xr18_L=25
.param cap_CTDSM_TOP_xc4_L=12.91 cap_CTDSM_TOP_xc4_W=12.91
.param cap_CTDSM_TOP_xc2_L=9.825 cap_CTDSM_TOP_xc2_W=9.825
.param cap_CTDSM_TOP_xc0_L=12.91 cap_CTDSM_TOP_xc0_W=12.91
.param cap_CTDSM_TOP_xc1_L=9.825 cap_CTDSM_TOP_xc1_W=9.825
.param INVD4BWP_LVT_M0_L=0.2 INVD4BWP_LVT_M0_W=1.55 INVD4BWP_LVT_M0_M=1 INVD4BWP_LVT_M0_Nf=1
.param INVD4BWP_LVT_M1_L=0.2 INVD4BWP_LVT_M1_W=1.55 INVD4BWP_LVT_M1_M=1 INVD4BWP_LVT_M1_Nf=1
.param INVD4BWP_LVT_M2_L=0.2 INVD4BWP_LVT_M2_W=1.55 INVD4BWP_LVT_M2_M=1 INVD4BWP_LVT_M2_Nf=1
.param INVD4BWP_LVT_M3_L=0.2 INVD4BWP_LVT_M3_W=1.55 INVD4BWP_LVT_M3_M=1 INVD4BWP_LVT_M3_Nf=1
.param INVD4BWP_LVT_M4_L=0.35 INVD4BWP_LVT_M4_W=2.05 INVD4BWP_LVT_M4_M=1 INVD4BWP_LVT_M4_Nf=1
.param INVD4BWP_LVT_M5_L=0.35 INVD4BWP_LVT_M5_W=2.05 INVD4BWP_LVT_M5_M=1 INVD4BWP_LVT_M5_Nf=1
.param INVD4BWP_LVT_M6_L=0.35 INVD4BWP_LVT_M6_W=2.05 INVD4BWP_LVT_M6_M=1 INVD4BWP_LVT_M6_Nf=1
.param INVD4BWP_LVT_M7_L=0.35 INVD4BWP_LVT_M7_W=2.05 INVD4BWP_LVT_M7_M=1 INVD4BWP_LVT_M7_Nf=1
.param DFCND4BWP_LVT_stupid_M0_L=0.35 DFCND4BWP_LVT_stupid_M0_W=2.05 DFCND4BWP_LVT_stupid_M0_M=1 DFCND4BWP_LVT_stupid_M0_Nf=1
.param DFCND4BWP_LVT_stupid_M1_L=0.35 DFCND4BWP_LVT_stupid_M1_W=2.05 DFCND4BWP_LVT_stupid_M1_M=1 DFCND4BWP_LVT_stupid_M1_Nf=1
.param DFCND4BWP_LVT_stupid_M2_L=0.35 DFCND4BWP_LVT_stupid_M2_W=2.05 DFCND4BWP_LVT_stupid_M2_M=1 DFCND4BWP_LVT_stupid_M2_Nf=1
.param DFCND4BWP_LVT_stupid_M3_L=0.35 DFCND4BWP_LVT_stupid_M3_W=2.05 DFCND4BWP_LVT_stupid_M3_M=1 DFCND4BWP_LVT_stupid_M3_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi43_L=0.35 DFCND4BWP_LVT_stupid_Mmi43_W=0.6 DFCND4BWP_LVT_stupid_Mmi43_M=1 DFCND4BWP_LVT_stupid_Mmi43_Nf=1
.param DFCND4BWP_LVT_stupid_M4_L=0.35 DFCND4BWP_LVT_stupid_M4_W=2.05 DFCND4BWP_LVT_stupid_M4_M=1 DFCND4BWP_LVT_stupid_M4_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi6_L=0.35 DFCND4BWP_LVT_stupid_Mmi6_W=1.7 DFCND4BWP_LVT_stupid_Mmi6_M=1 DFCND4BWP_LVT_stupid_Mmi6_Nf=1
.param DFCND4BWP_LVT_stupid_M5_L=0.35 DFCND4BWP_LVT_stupid_M5_W=2.05 DFCND4BWP_LVT_stupid_M5_M=1 DFCND4BWP_LVT_stupid_M5_Nf=1
.param DFCND4BWP_LVT_stupid_M6_L=0.35 DFCND4BWP_LVT_stupid_M6_W=2.05 DFCND4BWP_LVT_stupid_M6_M=1 DFCND4BWP_LVT_stupid_M6_Nf=1
.param DFCND4BWP_LVT_stupid_M7_L=0.35 DFCND4BWP_LVT_stupid_M7_W=2.05 DFCND4BWP_LVT_stupid_M7_M=1 DFCND4BWP_LVT_stupid_M7_Nf=1
.param DFCND4BWP_LVT_stupid_M8_L=0.35 DFCND4BWP_LVT_stupid_M8_W=2.05 DFCND4BWP_LVT_stupid_M8_M=1 DFCND4BWP_LVT_stupid_M8_Nf=1
.param DFCND4BWP_LVT_stupid_M9_L=0.35 DFCND4BWP_LVT_stupid_M9_W=2.05 DFCND4BWP_LVT_stupid_M9_M=1 DFCND4BWP_LVT_stupid_M9_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi44_L=0.35 DFCND4BWP_LVT_stupid_Mmi44_W=0.6 DFCND4BWP_LVT_stupid_Mmi44_M=1 DFCND4BWP_LVT_stupid_Mmi44_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi17_L=0.35 DFCND4BWP_LVT_stupid_Mmi17_W=0.6 DFCND4BWP_LVT_stupid_Mmi17_M=1 DFCND4BWP_LVT_stupid_Mmi17_Nf=1
.param DFCND4BWP_LVT_stupid_M10_L=0.35 DFCND4BWP_LVT_stupid_M10_W=2.05 DFCND4BWP_LVT_stupid_M10_M=1 DFCND4BWP_LVT_stupid_M10_Nf=1
.param DFCND4BWP_LVT_stupid_M11_L=0.35 DFCND4BWP_LVT_stupid_M11_W=0.9 DFCND4BWP_LVT_stupid_M11_M=1 DFCND4BWP_LVT_stupid_M11_Nf=1
.param DFCND4BWP_LVT_stupid_M12_L=0.35 DFCND4BWP_LVT_stupid_M12_W=2.05 DFCND4BWP_LVT_stupid_M12_M=1 DFCND4BWP_LVT_stupid_M12_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi16_L=0.35 DFCND4BWP_LVT_stupid_Mmi16_W=0.9 DFCND4BWP_LVT_stupid_Mmi16_M=1 DFCND4BWP_LVT_stupid_Mmi16_Nf=1
.param DFCND4BWP_LVT_stupid_M13_L=0.35 DFCND4BWP_LVT_stupid_M13_W=1.4 DFCND4BWP_LVT_stupid_M13_M=1 DFCND4BWP_LVT_stupid_M13_Nf=1
.param DFCND4BWP_LVT_stupid_M14_L=0.35 DFCND4BWP_LVT_stupid_M14_W=1.4 DFCND4BWP_LVT_stupid_M14_M=1 DFCND4BWP_LVT_stupid_M14_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi45_L=0.35 DFCND4BWP_LVT_stupid_Mmi45_W=0.6 DFCND4BWP_LVT_stupid_Mmi45_M=1 DFCND4BWP_LVT_stupid_Mmi45_Nf=1
.param DFCND4BWP_LVT_stupid_M15_L=0.35 DFCND4BWP_LVT_stupid_M15_W=2.05 DFCND4BWP_LVT_stupid_M15_M=1 DFCND4BWP_LVT_stupid_M15_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi7_L=0.35 DFCND4BWP_LVT_stupid_Mmi7_W=1.7 DFCND4BWP_LVT_stupid_Mmi7_M=1 DFCND4BWP_LVT_stupid_Mmi7_Nf=1
.param DFCND4BWP_LVT_stupid_M16_L=0.2 DFCND4BWP_LVT_stupid_M16_W=1.55 DFCND4BWP_LVT_stupid_M16_M=1 DFCND4BWP_LVT_stupid_M16_Nf=1
.param DFCND4BWP_LVT_stupid_M17_L=0.2 DFCND4BWP_LVT_stupid_M17_W=1.55 DFCND4BWP_LVT_stupid_M17_M=1 DFCND4BWP_LVT_stupid_M17_Nf=1
.param DFCND4BWP_LVT_stupid_M18_L=0.2 DFCND4BWP_LVT_stupid_M18_W=1.55 DFCND4BWP_LVT_stupid_M18_M=1 DFCND4BWP_LVT_stupid_M18_Nf=1
.param DFCND4BWP_LVT_stupid_M19_L=0.2 DFCND4BWP_LVT_stupid_M19_W=1 DFCND4BWP_LVT_stupid_M19_M=1 DFCND4BWP_LVT_stupid_M19_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi4_L=0.2 DFCND4BWP_LVT_stupid_Mmi4_W=1.55 DFCND4BWP_LVT_stupid_Mmi4_M=1 DFCND4BWP_LVT_stupid_Mmi4_Nf=1
.param DFCND4BWP_LVT_stupid_M20_L=0.2 DFCND4BWP_LVT_stupid_M20_W=1.55 DFCND4BWP_LVT_stupid_M20_M=1 DFCND4BWP_LVT_stupid_M20_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi18_L=0.2 DFCND4BWP_LVT_stupid_Mmi18_W=0.6 DFCND4BWP_LVT_stupid_Mmi18_M=1 DFCND4BWP_LVT_stupid_Mmi18_Nf=1
.param DFCND4BWP_LVT_stupid_M21_L=0.2 DFCND4BWP_LVT_stupid_M21_W=0.75 DFCND4BWP_LVT_stupid_M21_M=1 DFCND4BWP_LVT_stupid_M21_Nf=1
.param DFCND4BWP_LVT_stupid_M22_L=0.2 DFCND4BWP_LVT_stupid_M22_W=1 DFCND4BWP_LVT_stupid_M22_M=1 DFCND4BWP_LVT_stupid_M22_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi15_L=0.2 DFCND4BWP_LVT_stupid_Mmi15_W=0.75 DFCND4BWP_LVT_stupid_Mmi15_M=1 DFCND4BWP_LVT_stupid_Mmi15_Nf=1
.param DFCND4BWP_LVT_stupid_M23_L=0.2 DFCND4BWP_LVT_stupid_M23_W=0.95 DFCND4BWP_LVT_stupid_M23_M=1 DFCND4BWP_LVT_stupid_M23_Nf=1
.param DFCND4BWP_LVT_stupid_M24_L=0.2 DFCND4BWP_LVT_stupid_M24_W=1.55 DFCND4BWP_LVT_stupid_M24_M=1 DFCND4BWP_LVT_stupid_M24_Nf=1
.param DFCND4BWP_LVT_stupid_M25_L=0.2 DFCND4BWP_LVT_stupid_M25_W=1.55 DFCND4BWP_LVT_stupid_M25_M=1 DFCND4BWP_LVT_stupid_M25_Nf=1
.param DFCND4BWP_LVT_stupid_M26_L=0.2 DFCND4BWP_LVT_stupid_M26_W=1 DFCND4BWP_LVT_stupid_M26_M=1 DFCND4BWP_LVT_stupid_M26_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi5_L=0.2 DFCND4BWP_LVT_stupid_Mmi5_W=1.55 DFCND4BWP_LVT_stupid_Mmi5_M=1 DFCND4BWP_LVT_stupid_Mmi5_Nf=1
.param DFCND4BWP_LVT_stupid_M27_L=0.2 DFCND4BWP_LVT_stupid_M27_W=1.55 DFCND4BWP_LVT_stupid_M27_M=1 DFCND4BWP_LVT_stupid_M27_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi49_L=0.2 DFCND4BWP_LVT_stupid_Mmi49_W=0.6 DFCND4BWP_LVT_stupid_Mmi49_M=1 DFCND4BWP_LVT_stupid_Mmi49_Nf=1
.param DFCND4BWP_LVT_stupid_M28_L=0.2 DFCND4BWP_LVT_stupid_M28_W=1 DFCND4BWP_LVT_stupid_M28_M=1 DFCND4BWP_LVT_stupid_M28_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi48_L=0.2 DFCND4BWP_LVT_stupid_Mmi48_W=0.6 DFCND4BWP_LVT_stupid_Mmi48_M=1 DFCND4BWP_LVT_stupid_Mmi48_Nf=1
.param DFCND4BWP_LVT_stupid_M29_L=0.2 DFCND4BWP_LVT_stupid_M29_W=1.55 DFCND4BWP_LVT_stupid_M29_M=1 DFCND4BWP_LVT_stupid_M29_Nf=1
.param DFCND4BWP_LVT_stupid_M30_L=0.2 DFCND4BWP_LVT_stupid_M30_W=1.55 DFCND4BWP_LVT_stupid_M30_M=1 DFCND4BWP_LVT_stupid_M30_Nf=1
.param DFCND4BWP_LVT_stupid_M31_L=0.2 DFCND4BWP_LVT_stupid_M31_W=1.55 DFCND4BWP_LVT_stupid_M31_M=1 DFCND4BWP_LVT_stupid_M31_Nf=1
.param DFCND4BWP_LVT_stupid_Mmi47_L=0.2 DFCND4BWP_LVT_stupid_Mmi47_W=0.6 DFCND4BWP_LVT_stupid_Mmi47_M=1 DFCND4BWP_LVT_stupid_Mmi47_Nf=1
.param OTA_XT_MAGICAL_Mm29_L=0.4 OTA_XT_MAGICAL_Mm29_W=67.5 OTA_XT_MAGICAL_Mm29_M=2 OTA_XT_MAGICAL_Mm29_Nf=15
.param OTA_XT_MAGICAL_Mm5_L=0.3 OTA_XT_MAGICAL_Mm5_W=12 OTA_XT_MAGICAL_Mm5_M=1 OTA_XT_MAGICAL_Mm5_Nf=5
.param OTA_XT_MAGICAL_Mm30_L=0.3 OTA_XT_MAGICAL_Mm30_W=50 OTA_XT_MAGICAL_Mm30_M=1 OTA_XT_MAGICAL_Mm30_Nf=25
.param OTA_XT_MAGICAL_Mm53_L=0.3 OTA_XT_MAGICAL_Mm53_W=18 OTA_XT_MAGICAL_Mm53_M=1 OTA_XT_MAGICAL_Mm53_Nf=8
.param OTA_XT_MAGICAL_Mm12_L=0.3 OTA_XT_MAGICAL_Mm12_W=18 OTA_XT_MAGICAL_Mm12_M=1 OTA_XT_MAGICAL_Mm12_Nf=8
.param OTA_XT_MAGICAL_Mm50_L=0.3 OTA_XT_MAGICAL_Mm50_W=22.5 OTA_XT_MAGICAL_Mm50_M=1 OTA_XT_MAGICAL_Mm50_Nf=10
.param OTA_XT_MAGICAL_Mm49_L=0.3 OTA_XT_MAGICAL_Mm49_W=22.5 OTA_XT_MAGICAL_Mm49_M=1 OTA_XT_MAGICAL_Mm49_Nf=10
.param OTA_XT_MAGICAL_Mm51_L=0.3 OTA_XT_MAGICAL_Mm51_W=10 OTA_XT_MAGICAL_Mm51_M=1 OTA_XT_MAGICAL_Mm51_Nf=5
.param OTA_XT_MAGICAL_Mm47_L=0.3 OTA_XT_MAGICAL_Mm47_W=12 OTA_XT_MAGICAL_Mm47_M=1 OTA_XT_MAGICAL_Mm47_Nf=5
.param OTA_XT_MAGICAL_Mm38_L=0.3 OTA_XT_MAGICAL_Mm38_W=10 OTA_XT_MAGICAL_Mm38_M=1 OTA_XT_MAGICAL_Mm38_Nf=5
.param OTA_XT_MAGICAL_Mm7_L=0.3 OTA_XT_MAGICAL_Mm7_W=90 OTA_XT_MAGICAL_Mm7_M=1 OTA_XT_MAGICAL_Mm7_Nf=15
.param OTA_XT_MAGICAL_Mm43_L=0.3 OTA_XT_MAGICAL_Mm43_W=33.75 OTA_XT_MAGICAL_Mm43_M=1 OTA_XT_MAGICAL_Mm43_Nf=5
.param OTA_XT_MAGICAL_Mm10_L=0.3 OTA_XT_MAGICAL_Mm10_W=90 OTA_XT_MAGICAL_Mm10_M=1 OTA_XT_MAGICAL_Mm10_Nf=15
.param OTA_XT_MAGICAL_Mm40_L=0.3 OTA_XT_MAGICAL_Mm40_W=33.75 OTA_XT_MAGICAL_Mm40_M=1 OTA_XT_MAGICAL_Mm40_Nf=5
.param OTA_XT_MAGICAL_Mm41_L=0.3 OTA_XT_MAGICAL_Mm41_W=36 OTA_XT_MAGICAL_Mm41_M=1 OTA_XT_MAGICAL_Mm41_Nf=10
.param OTA_XT_MAGICAL_Mm31_L=0.3 OTA_XT_MAGICAL_Mm31_W=10 OTA_XT_MAGICAL_Mm31_M=1 OTA_XT_MAGICAL_Mm31_Nf=5
.param OTA_XT_MAGICAL_Mm57_L=0.35 OTA_XT_MAGICAL_Mm57_W=45 OTA_XT_MAGICAL_Mm57_M=1 OTA_XT_MAGICAL_Mm57_Nf=10
.param OTA_XT_MAGICAL_Mm64_L=0.35 OTA_XT_MAGICAL_Mm64_W=24 OTA_XT_MAGICAL_Mm64_M=1 OTA_XT_MAGICAL_Mm64_Nf=10
.param OTA_XT_MAGICAL_Mm67_L=0.35 OTA_XT_MAGICAL_Mm67_W=72 OTA_XT_MAGICAL_Mm67_M=1 OTA_XT_MAGICAL_Mm67_Nf=20
.param OTA_XT_MAGICAL_Mm66_L=0.35 OTA_XT_MAGICAL_Mm66_W=24 OTA_XT_MAGICAL_Mm66_M=1 OTA_XT_MAGICAL_Mm66_Nf=10
.param OTA_XT_MAGICAL_Mm8_L=0.35 OTA_XT_MAGICAL_Mm8_W=30 OTA_XT_MAGICAL_Mm8_M=1 OTA_XT_MAGICAL_Mm8_Nf=10
.param OTA_XT_MAGICAL_Mm61_L=0.35 OTA_XT_MAGICAL_Mm61_W=30 OTA_XT_MAGICAL_Mm61_M=1 OTA_XT_MAGICAL_Mm61_Nf=10
.param OTA_XT_MAGICAL_Mm56_L=0.35 OTA_XT_MAGICAL_Mm56_W=45 OTA_XT_MAGICAL_Mm56_M=1 OTA_XT_MAGICAL_Mm56_Nf=10
.param OTA_XT_MAGICAL_Mm9_L=0.35 OTA_XT_MAGICAL_Mm9_W=72 OTA_XT_MAGICAL_Mm9_M=1 OTA_XT_MAGICAL_Mm9_Nf=20
.param OTA_XT_MAGICAL_Mm58_L=0.35 OTA_XT_MAGICAL_Mm58_W=16 OTA_XT_MAGICAL_Mm58_M=1 OTA_XT_MAGICAL_Mm58_Nf=4
.param OTA_XT_MAGICAL_Mm63_L=0.4 OTA_XT_MAGICAL_Mm63_W=3.55 OTA_XT_MAGICAL_Mm63_M=1 OTA_XT_MAGICAL_Mm63_Nf=1
.param OTA_XT_MAGICAL_2_Mm29_L=0.4 OTA_XT_MAGICAL_2_Mm29_W=67.5 OTA_XT_MAGICAL_2_Mm29_M=2 OTA_XT_MAGICAL_2_Mm29_Nf=20
.param OTA_XT_MAGICAL_2_Mm5_L=0.3 OTA_XT_MAGICAL_2_Mm5_W=12 OTA_XT_MAGICAL_2_Mm5_M=1 OTA_XT_MAGICAL_2_Mm5_Nf=5
.param OTA_XT_MAGICAL_2_Mm30_L=0.3 OTA_XT_MAGICAL_2_Mm30_W=50 OTA_XT_MAGICAL_2_Mm30_M=1 OTA_XT_MAGICAL_2_Mm30_Nf=25
.param OTA_XT_MAGICAL_2_Mm53_L=0.3 OTA_XT_MAGICAL_2_Mm53_W=18 OTA_XT_MAGICAL_2_Mm53_M=1 OTA_XT_MAGICAL_2_Mm53_Nf=8
.param OTA_XT_MAGICAL_2_Mm12_L=0.3 OTA_XT_MAGICAL_2_Mm12_W=18 OTA_XT_MAGICAL_2_Mm12_M=1 OTA_XT_MAGICAL_2_Mm12_Nf=8
.param OTA_XT_MAGICAL_2_Mm50_L=0.3 OTA_XT_MAGICAL_2_Mm50_W=22.5 OTA_XT_MAGICAL_2_Mm50_M=1 OTA_XT_MAGICAL_2_Mm50_Nf=10
.param OTA_XT_MAGICAL_2_Mm49_L=0.3 OTA_XT_MAGICAL_2_Mm49_W=22.5 OTA_XT_MAGICAL_2_Mm49_M=1 OTA_XT_MAGICAL_2_Mm49_Nf=10
.param OTA_XT_MAGICAL_2_Mm51_L=0.3 OTA_XT_MAGICAL_2_Mm51_W=10 OTA_XT_MAGICAL_2_Mm51_M=1 OTA_XT_MAGICAL_2_Mm51_Nf=5
.param OTA_XT_MAGICAL_2_Mm47_L=0.3 OTA_XT_MAGICAL_2_Mm47_W=12 OTA_XT_MAGICAL_2_Mm47_M=1 OTA_XT_MAGICAL_2_Mm47_Nf=5
.param OTA_XT_MAGICAL_2_Mm38_L=0.3 OTA_XT_MAGICAL_2_Mm38_W=10 OTA_XT_MAGICAL_2_Mm38_M=1 OTA_XT_MAGICAL_2_Mm38_Nf=5
.param OTA_XT_MAGICAL_2_Mm7_L=0.3 OTA_XT_MAGICAL_2_Mm7_W=90 OTA_XT_MAGICAL_2_Mm7_M=1 OTA_XT_MAGICAL_2_Mm7_Nf=15
.param OTA_XT_MAGICAL_2_Mm43_L=0.3 OTA_XT_MAGICAL_2_Mm43_W=33.75 OTA_XT_MAGICAL_2_Mm43_M=1 OTA_XT_MAGICAL_2_Mm43_Nf=5
.param OTA_XT_MAGICAL_2_Mm10_L=0.3 OTA_XT_MAGICAL_2_Mm10_W=90 OTA_XT_MAGICAL_2_Mm10_M=1 OTA_XT_MAGICAL_2_Mm10_Nf=15
.param OTA_XT_MAGICAL_2_Mm40_L=0.3 OTA_XT_MAGICAL_2_Mm40_W=33.75 OTA_XT_MAGICAL_2_Mm40_M=1 OTA_XT_MAGICAL_2_Mm40_Nf=5
.param OTA_XT_MAGICAL_2_Mm41_L=0.3 OTA_XT_MAGICAL_2_Mm41_W=36 OTA_XT_MAGICAL_2_Mm41_M=1 OTA_XT_MAGICAL_2_Mm41_Nf=10
.param OTA_XT_MAGICAL_2_Mm31_L=0.3 OTA_XT_MAGICAL_2_Mm31_W=10 OTA_XT_MAGICAL_2_Mm31_M=1 OTA_XT_MAGICAL_2_Mm31_Nf=5
.param OTA_XT_MAGICAL_2_Mm57_L=0.35 OTA_XT_MAGICAL_2_Mm57_W=45 OTA_XT_MAGICAL_2_Mm57_M=1 OTA_XT_MAGICAL_2_Mm57_Nf=10
.param OTA_XT_MAGICAL_2_Mm64_L=0.35 OTA_XT_MAGICAL_2_Mm64_W=24 OTA_XT_MAGICAL_2_Mm64_M=1 OTA_XT_MAGICAL_2_Mm64_Nf=10
.param OTA_XT_MAGICAL_2_Mm67_L=0.35 OTA_XT_MAGICAL_2_Mm67_W=72 OTA_XT_MAGICAL_2_Mm67_M=1 OTA_XT_MAGICAL_2_Mm67_Nf=20
.param OTA_XT_MAGICAL_2_Mm66_L=0.35 OTA_XT_MAGICAL_2_Mm66_W=24 OTA_XT_MAGICAL_2_Mm66_M=1 OTA_XT_MAGICAL_2_Mm66_Nf=10
.param OTA_XT_MAGICAL_2_Mm8_L=0.35 OTA_XT_MAGICAL_2_Mm8_W=30 OTA_XT_MAGICAL_2_Mm8_M=1 OTA_XT_MAGICAL_2_Mm8_Nf=10
.param OTA_XT_MAGICAL_2_Mm61_L=0.35 OTA_XT_MAGICAL_2_Mm61_W=30 OTA_XT_MAGICAL_2_Mm61_M=1 OTA_XT_MAGICAL_2_Mm61_Nf=10
.param OTA_XT_MAGICAL_2_Mm56_L=0.35 OTA_XT_MAGICAL_2_Mm56_W=45 OTA_XT_MAGICAL_2_Mm56_M=1 OTA_XT_MAGICAL_2_Mm56_Nf=10
.param OTA_XT_MAGICAL_2_Mm9_L=0.35 OTA_XT_MAGICAL_2_Mm9_W=72 OTA_XT_MAGICAL_2_Mm9_M=1 OTA_XT_MAGICAL_2_Mm9_Nf=20
.param OTA_XT_MAGICAL_2_Mm58_L=0.35 OTA_XT_MAGICAL_2_Mm58_W=16 OTA_XT_MAGICAL_2_Mm58_M=1 OTA_XT_MAGICAL_2_Mm58_Nf=4
.param OTA_XT_MAGICAL_2_Mm63_L=0.4 OTA_XT_MAGICAL_2_Mm63_W=3.55 OTA_XT_MAGICAL_2_Mm63_M=1 OTA_XT_MAGICAL_2_Mm63_Nf=1
.param BUFFD4BWP_LVT_M0_L=0.35 BUFFD4BWP_LVT_M0_W=2.05 BUFFD4BWP_LVT_M0_M=1 BUFFD4BWP_LVT_M0_Nf=1
.param BUFFD4BWP_LVT_M1_L=0.35 BUFFD4BWP_LVT_M1_W=2.05 BUFFD4BWP_LVT_M1_M=1 BUFFD4BWP_LVT_M1_Nf=1
.param BUFFD4BWP_LVT_M2_L=0.35 BUFFD4BWP_LVT_M2_W=2.05 BUFFD4BWP_LVT_M2_M=1 BUFFD4BWP_LVT_M2_Nf=1
.param BUFFD4BWP_LVT_M3_L=0.35 BUFFD4BWP_LVT_M3_W=2.05 BUFFD4BWP_LVT_M3_M=1 BUFFD4BWP_LVT_M3_Nf=1
.param BUFFD4BWP_LVT_M4_L=0.35 BUFFD4BWP_LVT_M4_W=2.05 BUFFD4BWP_LVT_M4_M=1 BUFFD4BWP_LVT_M4_Nf=1
.param BUFFD4BWP_LVT_M5_L=0.35 BUFFD4BWP_LVT_M5_W=2.05 BUFFD4BWP_LVT_M5_M=1 BUFFD4BWP_LVT_M5_Nf=1
.param BUFFD4BWP_LVT_M6_L=0.2 BUFFD4BWP_LVT_M6_W=1.55 BUFFD4BWP_LVT_M6_M=1 BUFFD4BWP_LVT_M6_Nf=1
.param BUFFD4BWP_LVT_M7_L=0.2 BUFFD4BWP_LVT_M7_W=1.55 BUFFD4BWP_LVT_M7_M=1 BUFFD4BWP_LVT_M7_Nf=1
.param BUFFD4BWP_LVT_M8_L=0.2 BUFFD4BWP_LVT_M8_W=1.55 BUFFD4BWP_LVT_M8_M=1 BUFFD4BWP_LVT_M8_Nf=1
.param BUFFD4BWP_LVT_M9_L=0.2 BUFFD4BWP_LVT_M9_W=1.55 BUFFD4BWP_LVT_M9_M=1 BUFFD4BWP_LVT_M9_Nf=1
.param BUFFD4BWP_LVT_M10_L=0.2 BUFFD4BWP_LVT_M10_W=1.55 BUFFD4BWP_LVT_M10_M=1 BUFFD4BWP_LVT_M10_Nf=1
.param BUFFD4BWP_LVT_M11_L=0.2 BUFFD4BWP_LVT_M11_W=1.55 BUFFD4BWP_LVT_M11_M=1 BUFFD4BWP_LVT_M11_Nf=1
.param NR2D8BWP_LVT_M0_L=0.35 NR2D8BWP_LVT_M0_W=16.4 NR2D8BWP_LVT_M0_M=1 NR2D8BWP_LVT_M0_Nf=1
.param NR2D8BWP_LVT_M1_L=0.35 NR2D8BWP_LVT_M1_W=16.4 NR2D8BWP_LVT_M1_M=1 NR2D8BWP_LVT_M1_Nf=1
.param NR2D8BWP_LVT_M2_L=0.2 NR2D8BWP_LVT_M2_W=12.4 NR2D8BWP_LVT_M2_M=1 NR2D8BWP_LVT_M2_Nf=1
.param NR2D8BWP_LVT_M3_L=0.2 NR2D8BWP_LVT_M3_W=12.4 NR2D8BWP_LVT_M3_M=1 NR2D8BWP_LVT_M3_Nf=1
.param COMPARATOR_schematic_Mm0_L=2.5 COMPARATOR_schematic_Mm0_W=2.6 COMPARATOR_schematic_Mm0_M=1 COMPARATOR_schematic_Mm0_Nf=1
.param COMPARATOR_schematic_Mm22_L=2.5 COMPARATOR_schematic_Mm22_W=2.6 COMPARATOR_schematic_Mm22_M=1 COMPARATOR_schematic_Mm22_Nf=1
.param COMPARATOR_schematic_Mm16_L=0.15 COMPARATOR_schematic_Mm16_W=3.6 COMPARATOR_schematic_Mm16_M=1 COMPARATOR_schematic_Mm16_Nf=4
.param COMPARATOR_schematic_Mm17_L=0.15 COMPARATOR_schematic_Mm17_W=3.6 COMPARATOR_schematic_Mm17_M=1 COMPARATOR_schematic_Mm17_Nf=4
.param COMPARATOR_schematic_Mm4_L=0.15 COMPARATOR_schematic_Mm4_W=4.8 COMPARATOR_schematic_Mm4_M=1 COMPARATOR_schematic_Mm4_Nf=4
.param COMPARATOR_schematic_Mm3_L=0.15 COMPARATOR_schematic_Mm3_W=4.8 COMPARATOR_schematic_Mm3_M=1 COMPARATOR_schematic_Mm3_Nf=4
.param COMPARATOR_schematic_Mm7_L=0.15 COMPARATOR_schematic_Mm7_W=9.2 COMPARATOR_schematic_Mm7_M=1 COMPARATOR_schematic_Mm7_Nf=8
.param COMPARATOR_schematic_Mm5_L=0.15 COMPARATOR_schematic_Mm5_W=19.2 COMPARATOR_schematic_Mm5_M=1 COMPARATOR_schematic_Mm5_Nf=8
.param COMPARATOR_schematic_Mm6_L=0.15 COMPARATOR_schematic_Mm6_W=19.2 COMPARATOR_schematic_Mm6_M=1 COMPARATOR_schematic_Mm6_Nf=8
.param COMPARATOR_schematic_Mm8_L=0.35 COMPARATOR_schematic_Mm8_W=4.8 COMPARATOR_schematic_Mm8_M=1 COMPARATOR_schematic_Mm8_Nf=4
.param COMPARATOR_schematic_Mm18_L=0.35 COMPARATOR_schematic_Mm18_W=2.4 COMPARATOR_schematic_Mm18_M=1 COMPARATOR_schematic_Mm18_Nf=2
.param COMPARATOR_schematic_Mm15_L=0.35 COMPARATOR_schematic_Mm15_W=4.8 COMPARATOR_schematic_Mm15_M=1 COMPARATOR_schematic_Mm15_Nf=4
.param COMPARATOR_schematic_Mm2_L=0.35 COMPARATOR_schematic_Mm2_W=2.4 COMPARATOR_schematic_Mm2_M=1 COMPARATOR_schematic_Mm2_Nf=2
.param COMPARATOR_schematic_Mm1_L=0.35 COMPARATOR_schematic_Mm1_W=2.4 COMPARATOR_schematic_Mm1_M=1 COMPARATOR_schematic_Mm1_Nf=2
.param COMPARATOR_schematic_Mm12_L=0.35 COMPARATOR_schematic_Mm12_W=2.4 COMPARATOR_schematic_Mm12_M=1 COMPARATOR_schematic_Mm12_Nf=2
.param COMPARATOR_schematic_Mm14_L=0.35 COMPARATOR_schematic_Mm14_W=9.6 COMPARATOR_schematic_Mm14_M=1 COMPARATOR_schematic_Mm14_Nf=8
.param COMPARATOR_schematic_Mm13_L=0.35 COMPARATOR_schematic_Mm13_W=9.6 COMPARATOR_schematic_Mm13_M=1 COMPARATOR_schematic_Mm13_Nf=8


* --- CIRCUIT DEFINITION ---
** Generated for: hspiceD
** Generated on: Nov 12 20:24:11 2019
** Design library name: CTDSM_TOP
** Design cell name: CTDSM_TOP
** Design view name: schematic

.subckt INPUT_RES VINP VINN OTA1_INP OTA1_INN VSSA
xr13 OTA1_INP VINP VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_INPUT_RES_xr13_L} mult=1 m=1
xr14 VINN OTA1_INN VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_INPUT_RES_xr14_L} mult=1 m=1
.ends INPUT_RES


** .TEMP 25.0
** .OPTION
** +    ARTIST=2
** +    INGOLD=2
** +    PARHIER=LOCAL
** +    PSF=2
** .LIB "/usr/local/packages/tsmc_40/pdk/models/hspice/toplevel.l" top_tt

** Library name: STDLIB
** Cell name: INVD4BWP_LVT
** View name: schematic
** terminal mapping: I	= i
**                   ZN	= zn
**                   VDD	= vdd
**                   VSS	= vss
.subckt INVD4BWP_LVT i zn VDDA VSSA

** nch_lvt_mac Instance MU1_0-M_u2 = hspiceD device x0
XM0 zn i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={INVD4BWP_LVT_M0_L} W={INVD4BWP_LVT_M0_W} nf={INVD4BWP_LVT_M0_Nf} mult={INVD4BWP_LVT_M0_M} m={INVD4BWP_LVT_M0_M}

** nch_lvt_mac Instance MU1_3-M_u2 = hspiceD device x1
XM1 zn i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={INVD4BWP_LVT_M1_L} W={INVD4BWP_LVT_M1_W} nf={INVD4BWP_LVT_M1_Nf} mult={INVD4BWP_LVT_M1_M} m={INVD4BWP_LVT_M1_M}

** nch_lvt_mac Instance MU1_1-M_u2 = hspiceD device x2
XM2 zn i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={INVD4BWP_LVT_M2_L} W={INVD4BWP_LVT_M2_W} nf={INVD4BWP_LVT_M2_Nf} mult={INVD4BWP_LVT_M2_M} m={INVD4BWP_LVT_M2_M}

** nch_lvt_mac Instance MU1_2-M_u2 = hspiceD device x3
XM3 zn i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={INVD4BWP_LVT_M3_L} W={INVD4BWP_LVT_M3_W} nf={INVD4BWP_LVT_M3_Nf} mult={INVD4BWP_LVT_M3_M} m={INVD4BWP_LVT_M3_M}

** pch_lvt_mac Instance MU1_0-M_u3 = hspiceD device x4
XM4 zn i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={INVD4BWP_LVT_M4_L} W={INVD4BWP_LVT_M4_W} nf={INVD4BWP_LVT_M4_Nf} mult={INVD4BWP_LVT_M4_M} m={INVD4BWP_LVT_M4_M}

** pch_lvt_mac Instance MU1_1-M_u3 = hspiceD device x5
XM5 zn i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={INVD4BWP_LVT_M5_L} W={INVD4BWP_LVT_M5_W} nf={INVD4BWP_LVT_M5_Nf} mult={INVD4BWP_LVT_M5_M} m={INVD4BWP_LVT_M5_M}

** pch_lvt_mac Instance MU1_3-M_u3 = hspiceD device x6
XM6 zn i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={INVD4BWP_LVT_M6_L} W={INVD4BWP_LVT_M6_W} nf={INVD4BWP_LVT_M6_Nf} mult={INVD4BWP_LVT_M6_M} m={INVD4BWP_LVT_M6_M}

** pch_lvt_mac Instance MU1_2-M_u3 = hspiceD device x7
XM7 zn i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={INVD4BWP_LVT_M7_L} W={INVD4BWP_LVT_M7_W} nf={INVD4BWP_LVT_M7_Nf} mult={INVD4BWP_LVT_M7_M} m={INVD4BWP_LVT_M7_M}
.ends INVD4BWP_LVT
** End of subcircuit definition.

** Library name: STDLIB
** Cell name: DFCND4BWP_LVT
** View name: schematic
** terminal mapping: D	= d
**                   CP	= cp
**                   CDN	= cdn
**                   Q	= q
**                   QN	= qn
**                   VDD	= vdd
**                   VSS	= vss
.subckt DFCND4BWP_LVT_stupid d cp q qn VDDA VSSA

** pch_lvt_mac Instance MI14-M_u3 = hspiceD device x0
XM0 net175 net149 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M0_L} W={DFCND4BWP_LVT_stupid_M0_W} nf={DFCND4BWP_LVT_stupid_M0_Nf} mult={DFCND4BWP_LVT_stupid_M0_M} m={DFCND4BWP_LVT_stupid_M0_M}

** pch_lvt_mac Instance MI22-M_u3 = hspiceD device x1
XM1 q net149 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M1_L} W={DFCND4BWP_LVT_stupid_M1_W} nf={DFCND4BWP_LVT_stupid_M1_Nf} mult={DFCND4BWP_LVT_stupid_M1_M} m={DFCND4BWP_LVT_stupid_M1_M}

** pch_lvt_mac Instance MI28-M_u3 = hspiceD device x2
XM2 qn net175 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M2_L} W={DFCND4BWP_LVT_stupid_M2_W} nf={DFCND4BWP_LVT_stupid_M2_Nf} mult={DFCND4BWP_LVT_stupid_M2_M} m={DFCND4BWP_LVT_stupid_M2_M}

** pch_lvt_mac Instance MI23-M_u3 = hspiceD device x3
XM3 qn net175 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M3_L} W={DFCND4BWP_LVT_stupid_M3_W} nf={DFCND4BWP_LVT_stupid_M3_Nf} mult={DFCND4BWP_LVT_stupid_M3_M} m={DFCND4BWP_LVT_stupid_M3_M}

** pch_lvt_mac Instance MI43 = hspiceD device xmi43
XMmi43 net12 net145 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi43_L} W={DFCND4BWP_LVT_stupid_Mmi43_W} nf={DFCND4BWP_LVT_stupid_Mmi43_Nf} mult={DFCND4BWP_LVT_stupid_Mmi43_M} m={DFCND4BWP_LVT_stupid_Mmi43_M}

** pch_lvt_mac Instance MI39-M_u3 = hspiceD device x4
XM4 net95 net11 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M4_L} W={DFCND4BWP_LVT_stupid_M4_W} nf={DFCND4BWP_LVT_stupid_M4_Nf} mult={DFCND4BWP_LVT_stupid_M4_M} m={DFCND4BWP_LVT_stupid_M4_M}

** pch_lvt_mac Instance MI6 = hspiceD device xmi6
XMmi6 net9 d net1 VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi6_L} W={DFCND4BWP_LVT_stupid_Mmi6_W} nf={DFCND4BWP_LVT_stupid_Mmi6_Nf} mult={DFCND4BWP_LVT_stupid_Mmi6_M} m={DFCND4BWP_LVT_stupid_Mmi6_M}

** pch_lvt_mac Instance MI26-M_u3 = hspiceD device x5
XM5 qn net175 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M5_L} W={DFCND4BWP_LVT_stupid_M5_W} nf={DFCND4BWP_LVT_stupid_M5_Nf} mult={DFCND4BWP_LVT_stupid_M5_M} m={DFCND4BWP_LVT_stupid_M5_M}

** pch_lvt_mac Instance MI29-M_u3 = hspiceD device x6
XM6 qn net175 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M6_L} W={DFCND4BWP_LVT_stupid_M6_W} nf={DFCND4BWP_LVT_stupid_M6_Nf} mult={DFCND4BWP_LVT_stupid_M6_M} m={DFCND4BWP_LVT_stupid_M6_M}

** pch_lvt_mac Instance MI31-M_u3 = hspiceD device x7
XM7 net11 cp VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M7_L} W={DFCND4BWP_LVT_stupid_M7_W} nf={DFCND4BWP_LVT_stupid_M7_Nf} mult={DFCND4BWP_LVT_stupid_M7_M} m={DFCND4BWP_LVT_stupid_M7_M}

** pch_lvt_mac Instance MI27-M_u3 = hspiceD device x8
XM8 q net149 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M8_L} W={DFCND4BWP_LVT_stupid_M8_W} nf={DFCND4BWP_LVT_stupid_M8_Nf} mult={DFCND4BWP_LVT_stupid_M8_M} m={DFCND4BWP_LVT_stupid_M8_M}

** pch_lvt_mac Instance MI36-M_u2 = hspiceD device x9
XM9 net149 cdn VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M9_L} W={DFCND4BWP_LVT_stupid_M9_W} nf={DFCND4BWP_LVT_stupid_M9_Nf} mult={DFCND4BWP_LVT_stupid_M9_M} m={DFCND4BWP_LVT_stupid_M9_M}

** pch_lvt_mac Instance MI44 = hspiceD device xmi44
XMmi44 net12 cdn VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi44_L} W={DFCND4BWP_LVT_stupid_Mmi44_W} nf={DFCND4BWP_LVT_stupid_Mmi44_Nf} mult={DFCND4BWP_LVT_stupid_Mmi44_M} m={DFCND4BWP_LVT_stupid_Mmi44_M}

** pch_lvt_mac Instance MI17 = hspiceD device xmi17
XMmi17 net175 net95 net24 VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi17_L} W={DFCND4BWP_LVT_stupid_Mmi17_W} nf={DFCND4BWP_LVT_stupid_Mmi17_Nf} mult={DFCND4BWP_LVT_stupid_Mmi17_M} m={DFCND4BWP_LVT_stupid_Mmi17_M}

** pch_lvt_mac Instance MI36-M_u1 = hspiceD device x10
XM10 net149 net24 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M10_L} W={DFCND4BWP_LVT_stupid_M10_W} nf={DFCND4BWP_LVT_stupid_M10_Nf} mult={DFCND4BWP_LVT_stupid_M10_M} m={DFCND4BWP_LVT_stupid_M10_M}

** pch_lvt_mac Instance MI13-M_u3 = hspiceD device x11
XM11 net145 net9 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M11_L} W={DFCND4BWP_LVT_stupid_M11_W} nf={DFCND4BWP_LVT_stupid_M11_Nf} mult={DFCND4BWP_LVT_stupid_M11_M} m={DFCND4BWP_LVT_stupid_M11_M}

** pch_lvt_mac Instance MI24-M_u3 = hspiceD device x12
XM12 q net149 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M12_L} W={DFCND4BWP_LVT_stupid_M12_W} nf={DFCND4BWP_LVT_stupid_M12_Nf} mult={DFCND4BWP_LVT_stupid_M12_M} m={DFCND4BWP_LVT_stupid_M12_M}

** pch_lvt_mac Instance MI16 = hspiceD device xmi16
XMmi16 net145 net11 net24 VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi16_L} W={DFCND4BWP_LVT_stupid_Mmi16_W} nf={DFCND4BWP_LVT_stupid_Mmi16_Nf} mult={DFCND4BWP_LVT_stupid_Mmi16_M} m={DFCND4BWP_LVT_stupid_Mmi16_M}

** pch_lvt_mac Instance MI30-M_u1 = hspiceD device x13
XM13 net149 net24 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M13_L} W={DFCND4BWP_LVT_stupid_M13_W} nf={DFCND4BWP_LVT_stupid_M13_Nf} mult={DFCND4BWP_LVT_stupid_M13_M} m={DFCND4BWP_LVT_stupid_M13_M}

** pch_lvt_mac Instance MI30-M_u2 = hspiceD device x14
XM14 net149 cdn VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M14_L} W={DFCND4BWP_LVT_stupid_M14_W} nf={DFCND4BWP_LVT_stupid_M14_Nf} mult={DFCND4BWP_LVT_stupid_M14_M} m={DFCND4BWP_LVT_stupid_M14_M}

** pch_lvt_mac Instance MI45 = hspiceD device xmi45
XMmi45 net9 net11 net12 VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi45_L} W={DFCND4BWP_LVT_stupid_Mmi45_W} nf={DFCND4BWP_LVT_stupid_Mmi45_Nf} mult={DFCND4BWP_LVT_stupid_Mmi45_M} m={DFCND4BWP_LVT_stupid_Mmi45_M}

** pch_lvt_mac Instance MI25-M_u3 = hspiceD device x15
XM15 q net149 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M15_L} W={DFCND4BWP_LVT_stupid_M15_W} nf={DFCND4BWP_LVT_stupid_M15_Nf} mult={DFCND4BWP_LVT_stupid_M15_M} m={DFCND4BWP_LVT_stupid_M15_M}

** pch_lvt_mac Instance MI7 = hspiceD device xmi7
XMmi7 net1 net95 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi7_L} W={DFCND4BWP_LVT_stupid_Mmi7_W} nf={DFCND4BWP_LVT_stupid_Mmi7_Nf} mult={DFCND4BWP_LVT_stupid_Mmi7_M} m={DFCND4BWP_LVT_stupid_Mmi7_M}

** nch_lvt_mac Instance MI26-M_u2 = hspiceD device x16
XM16 qn net175 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M16_L} W={DFCND4BWP_LVT_stupid_M16_W} nf={DFCND4BWP_LVT_stupid_M16_Nf} mult={DFCND4BWP_LVT_stupid_M16_M} m={DFCND4BWP_LVT_stupid_M16_M}

** nch_lvt_mac Instance MI24-M_u2 = hspiceD device x17
XM17 q net149 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M17_L} W={DFCND4BWP_LVT_stupid_M17_W} nf={DFCND4BWP_LVT_stupid_M17_Nf} mult={DFCND4BWP_LVT_stupid_M17_M} m={DFCND4BWP_LVT_stupid_M17_M}

** nch_lvt_mac Instance MI29-M_u2 = hspiceD device x18
XM18 qn net175 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M18_L} W={DFCND4BWP_LVT_stupid_M18_W} nf={DFCND4BWP_LVT_stupid_M18_Nf} mult={DFCND4BWP_LVT_stupid_M18_M} m={DFCND4BWP_LVT_stupid_M18_M}

** nch_lvt_mac Instance MI30-M_u4 = hspiceD device x19
XM19 net169 cdn VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M19_L} W={DFCND4BWP_LVT_stupid_M19_W} nf={DFCND4BWP_LVT_stupid_M19_Nf} mult={DFCND4BWP_LVT_stupid_M19_M} m={DFCND4BWP_LVT_stupid_M19_M}

** nch_lvt_mac Instance MI4 = hspiceD device xmi4
XMmi4 net128 net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi4_L} W={DFCND4BWP_LVT_stupid_Mmi4_W} nf={DFCND4BWP_LVT_stupid_Mmi4_Nf} mult={DFCND4BWP_LVT_stupid_Mmi4_M} m={DFCND4BWP_LVT_stupid_Mmi4_M}

** nch_lvt_mac Instance MI23-M_u2 = hspiceD device x20
XM20 qn net175 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M20_L} W={DFCND4BWP_LVT_stupid_M20_W} nf={DFCND4BWP_LVT_stupid_M20_Nf} mult={DFCND4BWP_LVT_stupid_M20_M} m={DFCND4BWP_LVT_stupid_M20_M}

** nch_lvt_mac Instance MI18 = hspiceD device xmi18
XMmi18 net175 net11 net24 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi18_L} W={DFCND4BWP_LVT_stupid_Mmi18_W} nf={DFCND4BWP_LVT_stupid_Mmi18_Nf} mult={DFCND4BWP_LVT_stupid_Mmi18_M} m={DFCND4BWP_LVT_stupid_Mmi18_M}

** nch_lvt_mac Instance MI13-M_u2 = hspiceD device x21
XM21 net145 net9 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M21_L} W={DFCND4BWP_LVT_stupid_M21_W} nf={DFCND4BWP_LVT_stupid_M21_Nf} mult={DFCND4BWP_LVT_stupid_M21_M} m={DFCND4BWP_LVT_stupid_M21_M}

** nch_lvt_mac Instance MI30-M_u3 = hspiceD device x22
XM22 net149 net24 net169 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M22_L} W={DFCND4BWP_LVT_stupid_M22_W} nf={DFCND4BWP_LVT_stupid_M22_Nf} mult={DFCND4BWP_LVT_stupid_M22_M} m={DFCND4BWP_LVT_stupid_M22_M}

** nch_lvt_mac Instance MI15 = hspiceD device xmi15
XMmi15 net145 net95 net24 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi15_L} W={DFCND4BWP_LVT_stupid_Mmi15_W} nf={DFCND4BWP_LVT_stupid_Mmi15_Nf} mult={DFCND4BWP_LVT_stupid_Mmi15_M} m={DFCND4BWP_LVT_stupid_Mmi15_M}

** nch_lvt_mac Instance MI14-M_u2 = hspiceD device x23
XM23 net175 net149 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M23_L} W={DFCND4BWP_LVT_stupid_M23_W} nf={DFCND4BWP_LVT_stupid_M23_Nf} mult={DFCND4BWP_LVT_stupid_M23_M} m={DFCND4BWP_LVT_stupid_M23_M}

** nch_lvt_mac Instance MI25-M_u2 = hspiceD device x24
XM24 q net149 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M24_L} W={DFCND4BWP_LVT_stupid_M24_W} nf={DFCND4BWP_LVT_stupid_M24_Nf} mult={DFCND4BWP_LVT_stupid_M24_M} m={DFCND4BWP_LVT_stupid_M24_M}

** nch_lvt_mac Instance MI39-M_u2 = hspiceD device x25
XM25 net95 net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M25_L} W={DFCND4BWP_LVT_stupid_M25_W} nf={DFCND4BWP_LVT_stupid_M25_Nf} mult={DFCND4BWP_LVT_stupid_M25_M} m={DFCND4BWP_LVT_stupid_M25_M}

** nch_lvt_mac Instance MI36-M_u3 = hspiceD device x26
XM26 net149 net24 net132 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M26_L} W={DFCND4BWP_LVT_stupid_M26_W} nf={DFCND4BWP_LVT_stupid_M26_Nf} mult={DFCND4BWP_LVT_stupid_M26_M} m={DFCND4BWP_LVT_stupid_M26_M}

** nch_lvt_mac Instance MI5 = hspiceD device xmi5
XMmi5 net9 d net128 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi5_L} W={DFCND4BWP_LVT_stupid_Mmi5_W} nf={DFCND4BWP_LVT_stupid_Mmi5_Nf} mult={DFCND4BWP_LVT_stupid_Mmi5_M} m={DFCND4BWP_LVT_stupid_Mmi5_M}

** nch_lvt_mac Instance MI31-M_u2 = hspiceD device x27
XM27 net11 cp VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M27_L} W={DFCND4BWP_LVT_stupid_M27_W} nf={DFCND4BWP_LVT_stupid_M27_Nf} mult={DFCND4BWP_LVT_stupid_M27_M} m={DFCND4BWP_LVT_stupid_M27_M}

** nch_lvt_mac Instance MI49 = hspiceD device xmi49
XMmi49 net112 cdn VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi49_L} W={DFCND4BWP_LVT_stupid_Mmi49_W} nf={DFCND4BWP_LVT_stupid_Mmi49_Nf} mult={DFCND4BWP_LVT_stupid_Mmi49_M} m={DFCND4BWP_LVT_stupid_Mmi49_M}

** nch_lvt_mac Instance MI36-M_u4 = hspiceD device x28
XM28 net132 cdn VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M28_L} W={DFCND4BWP_LVT_stupid_M28_W} nf={DFCND4BWP_LVT_stupid_M28_Nf} mult={DFCND4BWP_LVT_stupid_M28_M} m={DFCND4BWP_LVT_stupid_M28_M}

** nch_lvt_mac Instance MI48 = hspiceD device xmi48
XMmi48 net96 net145 net112 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi48_L} W={DFCND4BWP_LVT_stupid_Mmi48_W} nf={DFCND4BWP_LVT_stupid_Mmi48_Nf} mult={DFCND4BWP_LVT_stupid_Mmi48_M} m={DFCND4BWP_LVT_stupid_Mmi48_M}

** nch_lvt_mac Instance MI27-M_u2 = hspiceD device x29
XM29 q net149 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M29_L} W={DFCND4BWP_LVT_stupid_M29_W} nf={DFCND4BWP_LVT_stupid_M29_Nf} mult={DFCND4BWP_LVT_stupid_M29_M} m={DFCND4BWP_LVT_stupid_M29_M}

** nch_lvt_mac Instance MI28-M_u2 = hspiceD device x30
XM30 qn net175 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M30_L} W={DFCND4BWP_LVT_stupid_M30_W} nf={DFCND4BWP_LVT_stupid_M30_Nf} mult={DFCND4BWP_LVT_stupid_M30_M} m={DFCND4BWP_LVT_stupid_M30_M}

** nch_lvt_mac Instance MI22-M_u2 = hspiceD device x31
XM31 q net149 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_M31_L} W={DFCND4BWP_LVT_stupid_M31_W} nf={DFCND4BWP_LVT_stupid_M31_Nf} mult={DFCND4BWP_LVT_stupid_M31_M} m={DFCND4BWP_LVT_stupid_M31_M}

** nch_lvt_mac Instance MI47 = hspiceD device xmi47
XMmi47 net9 net95 net96 VSSA sky130_fd_pr__nfet_01v8_lvt L={DFCND4BWP_LVT_stupid_Mmi47_L} W={DFCND4BWP_LVT_stupid_Mmi47_W} nf={DFCND4BWP_LVT_stupid_Mmi47_Nf} mult={DFCND4BWP_LVT_stupid_Mmi47_M} m={DFCND4BWP_LVT_stupid_Mmi47_M}
.ends DFCND4BWP_LVT_stupid
** End of subcircuit definition.

** Library name: CTDSM_TOP
** Cell name: OTA_XT_MAGICAL
** View name: schematic
** terminal mapping: GND	= gnd
**                   NCAS	= ncas
**                   VCM	= vcm
**                   VDD	= vdd
**                   VIM	= vim
**                   VIP	= vip
**                   VOM	= vom
**                   VOP	= vop
.subckt OTA_XT_MAGICAL VSSA ncas vcm VDDA vim vip vom vop

** nch_hvt_mac Instance M29 = hspiceD device xm29
XMm29 vs vcmon VSSA VSSA sky130_fd_pr__nfet_01v8 L={OTA_XT_MAGICAL_Mm29_L} W={OTA_XT_MAGICAL_Mm29_W} nf={OTA_XT_MAGICAL_Mm29_Nf} mult={OTA_XT_MAGICAL_Mm29_M} m={OTA_XT_MAGICAL_Mm29_M}

** nch_lvt_mac Instance M5 = hspiceD device xm5
XMm5 pcas vcm bias2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm5_L} W={OTA_XT_MAGICAL_Mm5_W} nf={OTA_XT_MAGICAL_Mm5_Nf} mult={OTA_XT_MAGICAL_Mm5_M} m={OTA_XT_MAGICAL_Mm5_M}

** nch_lvt_mac Instance M30 = hspiceD device xm30
XMm30 tail1 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm30_L} W={OTA_XT_MAGICAL_Mm30_W} nf={OTA_XT_MAGICAL_Mm30_Nf} mult={OTA_XT_MAGICAL_Mm30_M} m={OTA_XT_MAGICAL_Mm30_M}

** nch_lvt_mac Instance M53 = hspiceD device xm53
XMm53 vcmop net0108 vs2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm53_L} W={OTA_XT_MAGICAL_Mm53_W} nf={OTA_XT_MAGICAL_Mm53_Nf} mult={OTA_XT_MAGICAL_Mm53_M} m={OTA_XT_MAGICAL_Mm53_M}

** nch_lvt_mac Instance M12 = hspiceD device xm12
XMm12 vcmon vcm vs2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm12_L} W={OTA_XT_MAGICAL_Mm12_W} nf={OTA_XT_MAGICAL_Mm12_Nf} mult={OTA_XT_MAGICAL_Mm12_M} m={OTA_XT_MAGICAL_Mm12_M}

** nch_lvt_mac Instance M50 = hspiceD device xm50
XMm50 vo1p ncas casn VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm50_L} W={OTA_XT_MAGICAL_Mm50_W} nf={OTA_XT_MAGICAL_Mm50_Nf} mult={OTA_XT_MAGICAL_Mm50_M} m={OTA_XT_MAGICAL_Mm50_M}

** nch_lvt_mac Instance M49 = hspiceD device xm49
XMm49 vo1m ncas casp VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm49_L} W={OTA_XT_MAGICAL_Mm49_W} nf={OTA_XT_MAGICAL_Mm49_Nf} mult={OTA_XT_MAGICAL_Mm49_M} m={OTA_XT_MAGICAL_Mm49_M}

** nch_lvt_mac Instance M51 = hspiceD device xm51
XMm51 ncas ncas nbias_tail VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm51_L} W={OTA_XT_MAGICAL_Mm51_W} nf={OTA_XT_MAGICAL_Mm51_Nf} mult={OTA_XT_MAGICAL_Mm51_M} m={OTA_XT_MAGICAL_Mm51_M}

** nch_lvt_mac Instance M47 = hspiceD device xm47
XMm47 nbias_tail vcm bias1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm47_L} W={OTA_XT_MAGICAL_Mm47_W} nf={OTA_XT_MAGICAL_Mm47_Nf} mult={OTA_XT_MAGICAL_Mm47_M} m={OTA_XT_MAGICAL_Mm47_M}

** nch_lvt_mac Instance M38 = hspiceD device xm38
XMm38 bias1 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm38_L} W={OTA_XT_MAGICAL_Mm38_W} nf={OTA_XT_MAGICAL_Mm38_Nf} mult={OTA_XT_MAGICAL_Mm38_M} m={OTA_XT_MAGICAL_Mm38_M}

** nch_lvt_mac Instance M7 = hspiceD device xm7
XMm7 vop vim vs VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm7_L} W={OTA_XT_MAGICAL_Mm7_W} nf={OTA_XT_MAGICAL_Mm7_Nf} mult={OTA_XT_MAGICAL_Mm7_M} m={OTA_XT_MAGICAL_Mm7_M}

** nch_lvt_mac Instance M43 = hspiceD device xm43
XMm43 casn vim tail1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm43_L} W={OTA_XT_MAGICAL_Mm43_W} nf={OTA_XT_MAGICAL_Mm43_Nf} mult={OTA_XT_MAGICAL_Mm43_M} m={OTA_XT_MAGICAL_Mm43_M}

** nch_lvt_mac Instance M10 = hspiceD device xm10
XMm10 vom vip vs VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm10_L} W={OTA_XT_MAGICAL_Mm10_W} nf={OTA_XT_MAGICAL_Mm10_Nf} mult={OTA_XT_MAGICAL_Mm10_M} m={OTA_XT_MAGICAL_Mm10_M}

** nch_lvt_mac Instance M40 = hspiceD device xm40
XMm40 casp vip tail1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm40_L} W={OTA_XT_MAGICAL_Mm40_W} nf={OTA_XT_MAGICAL_Mm40_Nf} mult={OTA_XT_MAGICAL_Mm40_M} m={OTA_XT_MAGICAL_Mm40_M}

** nch_lvt_mac Instance M41 = hspiceD device xm41
XMm41 vs2 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm41_L} W={OTA_XT_MAGICAL_Mm41_W} nf={OTA_XT_MAGICAL_Mm41_Nf} mult={OTA_XT_MAGICAL_Mm41_M} m={OTA_XT_MAGICAL_Mm41_M}

** nch_lvt_mac Instance M31 = hspiceD device xm31
XMm31 bias2 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_Mm31_L} W={OTA_XT_MAGICAL_Mm31_W} nf={OTA_XT_MAGICAL_Mm31_Nf} mult={OTA_XT_MAGICAL_Mm31_M} m={OTA_XT_MAGICAL_Mm31_M}

** cfmom_2t Instance C0 = hspiceD device xc0
xc0 vo1p net096 sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc0_W} L={cap_OTA_XT_MAGICAL_xc0_L} MF=1 m=1

** cfmom_2t Instance C1 = hspiceD device xc1
xc1 vo1m net096 sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc1_W} L={cap_OTA_XT_MAGICAL_xc1_L} MF=1 m=1

** cfmom_2t Instance C4 = hspiceD device xc4
xc4 vcmon vop sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc4_W} L={cap_OTA_XT_MAGICAL_xc4_L} MF=1 m=1

** cfmom_2t Instance C7 = hspiceD device xc7
xc7 net0108 vop sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc7_W} L={cap_OTA_XT_MAGICAL_xc7_L} MF=1 m=1

** cfmom_2t Instance C3 = hspiceD device xc3
xc3 vcmon vom sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc3_W} L={cap_OTA_XT_MAGICAL_xc3_L} MF=1 m=1

** cfmom_2t Instance C6 = hspiceD device xc6
xc6 net0108 vom sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_xc6_W} L={cap_OTA_XT_MAGICAL_xc6_L} MF=1 m=1
**Series configuration of R10
xr10 net0108 vom VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_xr10_L} mult=1 m=1
**End of R10

**Series configuration of R1
xr1 vop net0108 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_xr1_L} mult=1 m=1
**End of R1

**Series configuration of R8
xr8 vo1m net096 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_xr8_L} mult=1 m=1
**End of R8

**Series configuration of R2
xr2 net096 vo1p VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_xr2_L} mult=1 m=1
**End of R2


** pch_lvt_mac Instance M57 = hspiceD device xm57
XMm57 vo1p pcas cas2n VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm57_L} W={OTA_XT_MAGICAL_Mm57_W} nf={OTA_XT_MAGICAL_Mm57_Nf} mult={OTA_XT_MAGICAL_Mm57_M} m={OTA_XT_MAGICAL_Mm57_M}

** pch_lvt_mac Instance M64 = hspiceD device xm64
XMm64 vcmon vcmop VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm64_L} W={OTA_XT_MAGICAL_Mm64_W} nf={OTA_XT_MAGICAL_Mm64_Nf} mult={OTA_XT_MAGICAL_Mm64_M} m={OTA_XT_MAGICAL_Mm64_M}

** pch_lvt_mac Instance M67 = hspiceD device xm67
XMm67 vom vo1p VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm67_L} W={OTA_XT_MAGICAL_Mm67_W} nf={OTA_XT_MAGICAL_Mm67_Nf} mult={OTA_XT_MAGICAL_Mm67_M} m={OTA_XT_MAGICAL_Mm67_M}

** pch_lvt_mac Instance M66 = hspiceD device xm66
XMm66 vcmop vcmop VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm66_L} W={OTA_XT_MAGICAL_Mm66_W} nf={OTA_XT_MAGICAL_Mm66_Nf} mult={OTA_XT_MAGICAL_Mm66_M} m={OTA_XT_MAGICAL_Mm66_M}

** pch_lvt_mac Instance M8 = hspiceD device xm8
XMm8 cas2n net096 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm8_L} W={OTA_XT_MAGICAL_Mm8_W} nf={OTA_XT_MAGICAL_Mm8_Nf} mult={OTA_XT_MAGICAL_Mm8_M} m={OTA_XT_MAGICAL_Mm8_M}

** pch_lvt_mac Instance M61 = hspiceD device xm61
XMm61 cas2p net096 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm61_L} W={OTA_XT_MAGICAL_Mm61_W} nf={OTA_XT_MAGICAL_Mm61_Nf} mult={OTA_XT_MAGICAL_Mm61_M} m={OTA_XT_MAGICAL_Mm61_M}

** pch_lvt_mac Instance M56 = hspiceD device xm56
XMm56 vo1m pcas cas2p VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm56_L} W={OTA_XT_MAGICAL_Mm56_W} nf={OTA_XT_MAGICAL_Mm56_Nf} mult={OTA_XT_MAGICAL_Mm56_M} m={OTA_XT_MAGICAL_Mm56_M}

** pch_lvt_mac Instance M9 = hspiceD device xm9
XMm9 vop vo1m VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm9_L} W={OTA_XT_MAGICAL_Mm9_W} nf={OTA_XT_MAGICAL_Mm9_Nf} mult={OTA_XT_MAGICAL_Mm9_M} m={OTA_XT_MAGICAL_Mm9_M}

** pch_lvt_mac Instance M58 = hspiceD device xm58
XMm58 pcas pcas net088 VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_Mm58_L} W={OTA_XT_MAGICAL_Mm58_W} nf={OTA_XT_MAGICAL_Mm58_Nf} mult={OTA_XT_MAGICAL_Mm58_M} m={OTA_XT_MAGICAL_Mm58_M}

** pch_hvt_mac Instance M63 = hspiceD device xm63
XMm63 net088 pcas VDDA VDDA sky130_fd_pr__pfet_01v8_hvt L={OTA_XT_MAGICAL_Mm63_L} W={OTA_XT_MAGICAL_Mm63_W} nf={OTA_XT_MAGICAL_Mm63_Nf} mult={OTA_XT_MAGICAL_Mm63_M} m={OTA_XT_MAGICAL_Mm63_M}
.ends OTA_XT_MAGICAL
** End of subcircuit definition.

.subckt OTA_XT_MAGICAL_2 VSSA ncas vcm VDDA vim vip vom vop

** nch_hvt_mac Instance M29 = hspiceD device xm29
XMm29 vs vcmon VSSA VSSA sky130_fd_pr__nfet_01v8 L={OTA_XT_MAGICAL_2_Mm29_L} W={OTA_XT_MAGICAL_2_Mm29_W} nf={OTA_XT_MAGICAL_2_Mm29_Nf} mult={OTA_XT_MAGICAL_2_Mm29_M} m={OTA_XT_MAGICAL_2_Mm29_M}

** nch_lvt_mac Instance M5 = hspiceD device xm5
XMm5 pcas vcm bias2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm5_L} W={OTA_XT_MAGICAL_2_Mm5_W} nf={OTA_XT_MAGICAL_2_Mm5_Nf} mult={OTA_XT_MAGICAL_2_Mm5_M} m={OTA_XT_MAGICAL_2_Mm5_M}

** nch_lvt_mac Instance M30 = hspiceD device xm30
XMm30 tail1 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm30_L} W={OTA_XT_MAGICAL_2_Mm30_W} nf={OTA_XT_MAGICAL_2_Mm30_Nf} mult={OTA_XT_MAGICAL_2_Mm30_M} m={OTA_XT_MAGICAL_2_Mm30_M}

** nch_lvt_mac Instance M53 = hspiceD device xm53
XMm53 vcmop net0108 vs2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm53_L} W={OTA_XT_MAGICAL_2_Mm53_W} nf={OTA_XT_MAGICAL_2_Mm53_Nf} mult={OTA_XT_MAGICAL_2_Mm53_M} m={OTA_XT_MAGICAL_2_Mm53_M}

** nch_lvt_mac Instance M12 = hspiceD device xm12
XMm12 vcmon vcm vs2 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm12_L} W={OTA_XT_MAGICAL_2_Mm12_W} nf={OTA_XT_MAGICAL_2_Mm12_Nf} mult={OTA_XT_MAGICAL_2_Mm12_M} m={OTA_XT_MAGICAL_2_Mm12_M}

** nch_lvt_mac Instance M50 = hspiceD device xm50
XMm50 vo1p ncas casn VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm50_L} W={OTA_XT_MAGICAL_2_Mm50_W} nf={OTA_XT_MAGICAL_2_Mm50_Nf} mult={OTA_XT_MAGICAL_2_Mm50_M} m={OTA_XT_MAGICAL_2_Mm50_M}

** nch_lvt_mac Instance M49 = hspiceD device xm49
XMm49 vo1m ncas casp VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm49_L} W={OTA_XT_MAGICAL_2_Mm49_W} nf={OTA_XT_MAGICAL_2_Mm49_Nf} mult={OTA_XT_MAGICAL_2_Mm49_M} m={OTA_XT_MAGICAL_2_Mm49_M}

** nch_lvt_mac Instance M51 = hspiceD device xm51
XMm51 ncas ncas nbias_tail VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm51_L} W={OTA_XT_MAGICAL_2_Mm51_W} nf={OTA_XT_MAGICAL_2_Mm51_Nf} mult={OTA_XT_MAGICAL_2_Mm51_M} m={OTA_XT_MAGICAL_2_Mm51_M}

** nch_lvt_mac Instance M47 = hspiceD device xm47
XMm47 nbias_tail vcm bias1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm47_L} W={OTA_XT_MAGICAL_2_Mm47_W} nf={OTA_XT_MAGICAL_2_Mm47_Nf} mult={OTA_XT_MAGICAL_2_Mm47_M} m={OTA_XT_MAGICAL_2_Mm47_M}

** nch_lvt_mac Instance M38 = hspiceD device xm38
XMm38 bias1 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm38_L} W={OTA_XT_MAGICAL_2_Mm38_W} nf={OTA_XT_MAGICAL_2_Mm38_Nf} mult={OTA_XT_MAGICAL_2_Mm38_M} m={OTA_XT_MAGICAL_2_Mm38_M}

** nch_lvt_mac Instance M7 = hspiceD device xm7
XMm7 vop vim vs VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm7_L} W={OTA_XT_MAGICAL_2_Mm7_W} nf={OTA_XT_MAGICAL_2_Mm7_Nf} mult={OTA_XT_MAGICAL_2_Mm7_M} m={OTA_XT_MAGICAL_2_Mm7_M}

** nch_lvt_mac Instance M43 = hspiceD device xm43
XMm43 casn vim tail1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm43_L} W={OTA_XT_MAGICAL_2_Mm43_W} nf={OTA_XT_MAGICAL_2_Mm43_Nf} mult={OTA_XT_MAGICAL_2_Mm43_M} m={OTA_XT_MAGICAL_2_Mm43_M}

** nch_lvt_mac Instance M10 = hspiceD device xm10
XMm10 vom vip vs VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm10_L} W={OTA_XT_MAGICAL_2_Mm10_W} nf={OTA_XT_MAGICAL_2_Mm10_Nf} mult={OTA_XT_MAGICAL_2_Mm10_M} m={OTA_XT_MAGICAL_2_Mm10_M}

** nch_lvt_mac Instance M40 = hspiceD device xm40
XMm40 casp vip tail1 VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm40_L} W={OTA_XT_MAGICAL_2_Mm40_W} nf={OTA_XT_MAGICAL_2_Mm40_Nf} mult={OTA_XT_MAGICAL_2_Mm40_M} m={OTA_XT_MAGICAL_2_Mm40_M}

** nch_lvt_mac Instance M41 = hspiceD device xm41
XMm41 vs2 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm41_L} W={OTA_XT_MAGICAL_2_Mm41_W} nf={OTA_XT_MAGICAL_2_Mm41_Nf} mult={OTA_XT_MAGICAL_2_Mm41_M} m={OTA_XT_MAGICAL_2_Mm41_M}

** nch_lvt_mac Instance M31 = hspiceD device xm31
XMm31 bias2 nbias_tail VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm31_L} W={OTA_XT_MAGICAL_2_Mm31_W} nf={OTA_XT_MAGICAL_2_Mm31_Nf} mult={OTA_XT_MAGICAL_2_Mm31_M} m={OTA_XT_MAGICAL_2_Mm31_M}

** cfmom_2t Instance C0 = hspiceD device xc0
xc0 vo1p net096 sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc0_W} L={cap_OTA_XT_MAGICAL_2_xc0_L} MF=1 m=1

** cfmom_2t Instance C1 = hspiceD device xc1
xc1 vo1m net096 sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc1_W} L={cap_OTA_XT_MAGICAL_2_xc1_L} MF=1 m=1

** cfmom_2t Instance C4 = hspiceD device xc4
xc4 vcmon vop sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc4_W} L={cap_OTA_XT_MAGICAL_2_xc4_L} MF=1 m=1

** cfmom_2t Instance C7 = hspiceD device xc7
xc7 net0108 vop sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc7_W} L={cap_OTA_XT_MAGICAL_2_xc7_L} MF=1 m=1

** cfmom_2t Instance C3 = hspiceD device xc3
xc3 vcmon vom sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc3_W} L={cap_OTA_XT_MAGICAL_2_xc3_L} MF=1 m=1

** cfmom_2t Instance C6 = hspiceD device xc6
xc6 net0108 vom sky130_fd_pr__cap_mim_m3_1 W={cap_OTA_XT_MAGICAL_2_xc6_W} L={cap_OTA_XT_MAGICAL_2_xc6_L} MF=1 m=1
**Series configuration of R10
xr10 net0108 vom VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_2_xr10_L} mult=1 m=1
**End of R10

**Series configuration of R1
xr1 vop net0108 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_2_xr1_L} mult=1 m=1
**End of R1

**Series configuration of R8
xr8 vo1m net096 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_2_xr8_L} mult=1 m=1
**End of R8

**Series configuration of R2
xr2 net096 vo1p VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_OTA_XT_MAGICAL_2_xr2_L} mult=1 m=1
**End of R2


** pch_lvt_mac Instance M57 = hspiceD device xm57
XMm57 vo1p pcas cas2n VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm57_L} W={OTA_XT_MAGICAL_2_Mm57_W} nf={OTA_XT_MAGICAL_2_Mm57_Nf} mult={OTA_XT_MAGICAL_2_Mm57_M} m={OTA_XT_MAGICAL_2_Mm57_M}

** pch_lvt_mac Instance M64 = hspiceD device xm64
XMm64 vcmon vcmop VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm64_L} W={OTA_XT_MAGICAL_2_Mm64_W} nf={OTA_XT_MAGICAL_2_Mm64_Nf} mult={OTA_XT_MAGICAL_2_Mm64_M} m={OTA_XT_MAGICAL_2_Mm64_M}

** pch_lvt_mac Instance M67 = hspiceD device xm67
XMm67 vom vo1p VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm67_L} W={OTA_XT_MAGICAL_2_Mm67_W} nf={OTA_XT_MAGICAL_2_Mm67_Nf} mult={OTA_XT_MAGICAL_2_Mm67_M} m={OTA_XT_MAGICAL_2_Mm67_M}

** pch_lvt_mac Instance M66 = hspiceD device xm66
XMm66 vcmop vcmop VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm66_L} W={OTA_XT_MAGICAL_2_Mm66_W} nf={OTA_XT_MAGICAL_2_Mm66_Nf} mult={OTA_XT_MAGICAL_2_Mm66_M} m={OTA_XT_MAGICAL_2_Mm66_M}

** pch_lvt_mac Instance M8 = hspiceD device xm8
XMm8 cas2n net096 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm8_L} W={OTA_XT_MAGICAL_2_Mm8_W} nf={OTA_XT_MAGICAL_2_Mm8_Nf} mult={OTA_XT_MAGICAL_2_Mm8_M} m={OTA_XT_MAGICAL_2_Mm8_M}

** pch_lvt_mac Instance M61 = hspiceD device xm61
XMm61 cas2p net096 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm61_L} W={OTA_XT_MAGICAL_2_Mm61_W} nf={OTA_XT_MAGICAL_2_Mm61_Nf} mult={OTA_XT_MAGICAL_2_Mm61_M} m={OTA_XT_MAGICAL_2_Mm61_M}

** pch_lvt_mac Instance M56 = hspiceD device xm56
XMm56 vo1m pcas cas2p VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm56_L} W={OTA_XT_MAGICAL_2_Mm56_W} nf={OTA_XT_MAGICAL_2_Mm56_Nf} mult={OTA_XT_MAGICAL_2_Mm56_M} m={OTA_XT_MAGICAL_2_Mm56_M}

** pch_lvt_mac Instance M9 = hspiceD device xm9
XMm9 vop vo1m VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm9_L} W={OTA_XT_MAGICAL_2_Mm9_W} nf={OTA_XT_MAGICAL_2_Mm9_Nf} mult={OTA_XT_MAGICAL_2_Mm9_M} m={OTA_XT_MAGICAL_2_Mm9_M}

** pch_lvt_mac Instance M58 = hspiceD device xm58
XMm58 pcas pcas net088 VDDA sky130_fd_pr__pfet_01v8_lvt L={OTA_XT_MAGICAL_2_Mm58_L} W={OTA_XT_MAGICAL_2_Mm58_W} nf={OTA_XT_MAGICAL_2_Mm58_Nf} mult={OTA_XT_MAGICAL_2_Mm58_M} m={OTA_XT_MAGICAL_2_Mm58_M}

** pch_hvt_mac Instance M63 = hspiceD device xm63
XMm63 net088 pcas VDDA VDDA sky130_fd_pr__pfet_01v8_hvt L={OTA_XT_MAGICAL_2_Mm63_L} W={OTA_XT_MAGICAL_2_Mm63_W} nf={OTA_XT_MAGICAL_2_Mm63_Nf} mult={OTA_XT_MAGICAL_2_Mm63_M} m={OTA_XT_MAGICAL_2_Mm63_M}
.ends OTA_XT_MAGICAL_2

** End of subcircuit definition.


** Library name: STDLIB
** Cell name: BUFFD4BWP_LVT
** View name: schematic
** terminal mapping: I	= i
**                   Z	= z
**                   VDD	= vdd
**                   VSS	= vss
.subckt BUFFD4BWP_LVT i z VDDA VSSA

** pch_lvt_mac Instance M_u3_0-M_u3 = hspiceD device x0
XM0 z net11 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M0_L} W={BUFFD4BWP_LVT_M0_W} nf={BUFFD4BWP_LVT_M0_Nf} mult={BUFFD4BWP_LVT_M0_M} m={BUFFD4BWP_LVT_M0_M}

** pch_lvt_mac Instance M_u2_1-M_u3 = hspiceD device x1
XM1 net11 i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M1_L} W={BUFFD4BWP_LVT_M1_W} nf={BUFFD4BWP_LVT_M1_Nf} mult={BUFFD4BWP_LVT_M1_M} m={BUFFD4BWP_LVT_M1_M}

** pch_lvt_mac Instance M_u2_0-M_u3 = hspiceD device x2
XM2 net11 i VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M2_L} W={BUFFD4BWP_LVT_M2_W} nf={BUFFD4BWP_LVT_M2_Nf} mult={BUFFD4BWP_LVT_M2_M} m={BUFFD4BWP_LVT_M2_M}

** pch_lvt_mac Instance M_u3_2-M_u3 = hspiceD device x3
XM3 z net11 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M3_L} W={BUFFD4BWP_LVT_M3_W} nf={BUFFD4BWP_LVT_M3_Nf} mult={BUFFD4BWP_LVT_M3_M} m={BUFFD4BWP_LVT_M3_M}

** pch_lvt_mac Instance M_u3_1-M_u3 = hspiceD device x4
XM4 z net11 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M4_L} W={BUFFD4BWP_LVT_M4_W} nf={BUFFD4BWP_LVT_M4_Nf} mult={BUFFD4BWP_LVT_M4_M} m={BUFFD4BWP_LVT_M4_M}

** pch_lvt_mac Instance M_u3_3-M_u3 = hspiceD device x5
XM5 z net11 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={BUFFD4BWP_LVT_M5_L} W={BUFFD4BWP_LVT_M5_W} nf={BUFFD4BWP_LVT_M5_Nf} mult={BUFFD4BWP_LVT_M5_M} m={BUFFD4BWP_LVT_M5_M}

** nch_lvt_mac Instance M_u3_1-M_u2 = hspiceD device x6
XM6 z net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M6_L} W={BUFFD4BWP_LVT_M6_W} nf={BUFFD4BWP_LVT_M6_Nf} mult={BUFFD4BWP_LVT_M6_M} m={BUFFD4BWP_LVT_M6_M}

** nch_lvt_mac Instance M_u3_2-M_u2 = hspiceD device x7
XM7 z net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M7_L} W={BUFFD4BWP_LVT_M7_W} nf={BUFFD4BWP_LVT_M7_Nf} mult={BUFFD4BWP_LVT_M7_M} m={BUFFD4BWP_LVT_M7_M}

** nch_lvt_mac Instance M_u3_3-M_u2 = hspiceD device x8
XM8 z net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M8_L} W={BUFFD4BWP_LVT_M8_W} nf={BUFFD4BWP_LVT_M8_Nf} mult={BUFFD4BWP_LVT_M8_M} m={BUFFD4BWP_LVT_M8_M}

** nch_lvt_mac Instance M_u2_1-M_u2 = hspiceD device x9
XM9 net11 i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M9_L} W={BUFFD4BWP_LVT_M9_W} nf={BUFFD4BWP_LVT_M9_Nf} mult={BUFFD4BWP_LVT_M9_M} m={BUFFD4BWP_LVT_M9_M}

** nch_lvt_mac Instance M_u3_0-M_u2 = hspiceD device x10
XM10 z net11 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M10_L} W={BUFFD4BWP_LVT_M10_W} nf={BUFFD4BWP_LVT_M10_Nf} mult={BUFFD4BWP_LVT_M10_M} m={BUFFD4BWP_LVT_M10_M}

** nch_lvt_mac Instance M_u2_0-M_u2 = hspiceD device x11
XM11 net11 i VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={BUFFD4BWP_LVT_M11_L} W={BUFFD4BWP_LVT_M11_W} nf={BUFFD4BWP_LVT_M11_Nf} mult={BUFFD4BWP_LVT_M11_M} m={BUFFD4BWP_LVT_M11_M}
.ends BUFFD4BWP_LVT
** End of subcircuit definition.

** Library name: STDLIB
** Cell name: NR2D8BWP_LVT
** View name: schematic
** terminal mapping: A1	= a1
**                   A2	= a2
**                   ZN	= zn
**                   VDD	= vdd
**                   VSS	= vss
.subckt NR2D8BWP_LVT a1 a2 zn VDDA VSSA

** pch_lvt_mac Instance MI1-M_u1 = hspiceD device x0
XM0 net13 a2 VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={NR2D8BWP_LVT_M0_L} W={NR2D8BWP_LVT_M0_W} nf={NR2D8BWP_LVT_M0_Nf} mult={NR2D8BWP_LVT_M0_M} m={NR2D8BWP_LVT_M0_M}

** pch_lvt_mac Instance MI1-M_u2 = hspiceD device x1
XM1 zn a1 net13 VDDA sky130_fd_pr__pfet_01v8_lvt L={NR2D8BWP_LVT_M1_L} W={NR2D8BWP_LVT_M1_W} nf={NR2D8BWP_LVT_M1_Nf} mult={NR2D8BWP_LVT_M1_M} m={NR2D8BWP_LVT_M1_M}

** nch_lvt_mac Instance MI1-M_u3 = hspiceD device x2
XM2 zn a2 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={NR2D8BWP_LVT_M2_L} W={NR2D8BWP_LVT_M2_W} nf={NR2D8BWP_LVT_M2_Nf} mult={NR2D8BWP_LVT_M2_M} m={NR2D8BWP_LVT_M2_M}

** nch_lvt_mac Instance MI1-M_u4 = hspiceD device x3
XM3 zn a1 VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={NR2D8BWP_LVT_M3_L} W={NR2D8BWP_LVT_M3_W} nf={NR2D8BWP_LVT_M3_Nf} mult={NR2D8BWP_LVT_M3_M} m={NR2D8BWP_LVT_M3_M}
.ends NR2D8BWP_LVT
** End of subcircuit definition.

** Library name: 2019_CTDSM_Mingjie
** Cell name: SR_Latch_LVT
** View name: schematic
** terminal mapping: Q	= q
**                   QB	= qb
**                   R	= r
**                   S	= s
**                   VDD	= vdd
**                   VSS	= vss
.subckt SR_Latch_LVT q qb r s VDDA VSSA

** NR2D8BWP_LVT Instance I1 = hspiceD device xi1
** Instance of Lib: STDLIB,  Cell: NR2D8BWP_LVT, View: schematic

** Port Connection: Instance  I1 of NR2D8BWP_LVT
** a1(r) a2(qb) zn(q) vdd(vdd) vss(vss)
xi1 r qb q VDDA VSSA NR2D8BWP_LVT

** NR2D8BWP_LVT Instance I0 = hspiceD device xi0
** Instance of Lib: STDLIB,  Cell: NR2D8BWP_LVT, View: schematic

** Port Connection: Instance  I0 of NR2D8BWP_LVT
** a1(s) a2(q) zn(qb) vdd(vdd) vss(vss)
xi0 s q qb VDDA VSSA NR2D8BWP_LVT
.ends SR_Latch_LVT
** End of subcircuit definition.

** Library name: CTDSM_TOP
** Cell name: COMPARATOR
** View name: schematic
** terminal mapping: CLK	= clk
**                   GND	= gnd
**                   OUTM	= outm
**                   OUTP	= outp
**                   VDD	= vdd
**                   VIP	= _net0
**                   VIM	= _net1
.subckt COMPARATOR_schematic clk VSSA outm outp VDDA _net0 _net1

** nch_lvt_mac Instance M0 = hspiceD device xm0
XMm0 VSSA intern VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm0_L} W={COMPARATOR_schematic_Mm0_W} nf={COMPARATOR_schematic_Mm0_Nf} mult={COMPARATOR_schematic_Mm0_M} m={COMPARATOR_schematic_Mm0_M}

** nch_lvt_mac Instance M22 = hspiceD device xm22
XMm22 VSSA interp VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm22_L} W={COMPARATOR_schematic_Mm22_W} nf={COMPARATOR_schematic_Mm22_Nf} mult={COMPARATOR_schematic_Mm22_M} m={COMPARATOR_schematic_Mm22_M}

** nch_lvt_mac Instance M16 = hspiceD device xm16
XMm16 outm crossp VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm16_L} W={COMPARATOR_schematic_Mm16_W} nf={COMPARATOR_schematic_Mm16_Nf} mult={COMPARATOR_schematic_Mm16_M} m={COMPARATOR_schematic_Mm16_M}

** nch_lvt_mac Instance M17 = hspiceD device xm17
XMm17 outp crossn VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm17_L} W={COMPARATOR_schematic_Mm17_W} nf={COMPARATOR_schematic_Mm17_Nf} mult={COMPARATOR_schematic_Mm17_M} m={COMPARATOR_schematic_Mm17_M}

** nch_lvt_mac Instance M4 = hspiceD device xm4
XMm4 crossn crossp intern VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm4_L} W={COMPARATOR_schematic_Mm4_W} nf={COMPARATOR_schematic_Mm4_Nf} mult={COMPARATOR_schematic_Mm4_M} m={COMPARATOR_schematic_Mm4_M}

** nch_lvt_mac Instance M3 = hspiceD device xm3
XMm3 crossp crossn interp VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm3_L} W={COMPARATOR_schematic_Mm3_W} nf={COMPARATOR_schematic_Mm3_Nf} mult={COMPARATOR_schematic_Mm3_M} m={COMPARATOR_schematic_Mm3_M}

** nch_lvt_mac Instance M7 = hspiceD device xm7
XMm7 net069 clk VSSA VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm7_L} W={COMPARATOR_schematic_Mm7_W} nf={COMPARATOR_schematic_Mm7_Nf} mult={COMPARATOR_schematic_Mm7_M} m={COMPARATOR_schematic_Mm7_M}

** nch_lvt_mac Instance M5 = hspiceD device xm5
XMm5 intern _net0 net069 VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm5_L} W={COMPARATOR_schematic_Mm5_W} nf={COMPARATOR_schematic_Mm5_Nf} mult={COMPARATOR_schematic_Mm5_M} m={COMPARATOR_schematic_Mm5_M}

** nch_lvt_mac Instance M6 = hspiceD device xm6
XMm6 interp _net1 net069 VSSA sky130_fd_pr__nfet_01v8_lvt L={COMPARATOR_schematic_Mm6_L} W={COMPARATOR_schematic_Mm6_W} nf={COMPARATOR_schematic_Mm6_Nf} mult={COMPARATOR_schematic_Mm6_M} m={COMPARATOR_schematic_Mm6_M}

** pch_lvt_mac Instance M8 = hspiceD device xm8
XMm8 outm crossp VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm8_L} W={COMPARATOR_schematic_Mm8_W} nf={COMPARATOR_schematic_Mm8_Nf} mult={COMPARATOR_schematic_Mm8_M} m={COMPARATOR_schematic_Mm8_M}

** pch_lvt_mac Instance M18 = hspiceD device xm18
XMm18 intern clk VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm18_L} W={COMPARATOR_schematic_Mm18_W} nf={COMPARATOR_schematic_Mm18_Nf} mult={COMPARATOR_schematic_Mm18_M} m={COMPARATOR_schematic_Mm18_M}

** pch_lvt_mac Instance M15 = hspiceD device xm15
XMm15 outp crossn VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm15_L} W={COMPARATOR_schematic_Mm15_W} nf={COMPARATOR_schematic_Mm15_Nf} mult={COMPARATOR_schematic_Mm15_M} m={COMPARATOR_schematic_Mm15_M}

** pch_lvt_mac Instance M2 = hspiceD device xm2
XMm2 interp clk VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm2_L} W={COMPARATOR_schematic_Mm2_W} nf={COMPARATOR_schematic_Mm2_Nf} mult={COMPARATOR_schematic_Mm2_M} m={COMPARATOR_schematic_Mm2_M}

** pch_lvt_mac Instance M1 = hspiceD device xm1
XMm1 crossn clk VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm1_L} W={COMPARATOR_schematic_Mm1_W} nf={COMPARATOR_schematic_Mm1_Nf} mult={COMPARATOR_schematic_Mm1_M} m={COMPARATOR_schematic_Mm1_M}

** pch_lvt_mac Instance M12 = hspiceD device xm12
XMm12 crossp clk VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm12_L} W={COMPARATOR_schematic_Mm12_W} nf={COMPARATOR_schematic_Mm12_Nf} mult={COMPARATOR_schematic_Mm12_M} m={COMPARATOR_schematic_Mm12_M}

** pch_lvt_mac Instance M14 = hspiceD device xm14
XMm14 crossn crossp VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm14_L} W={COMPARATOR_schematic_Mm14_W} nf={COMPARATOR_schematic_Mm14_Nf} mult={COMPARATOR_schematic_Mm14_M} m={COMPARATOR_schematic_Mm14_M}

** pch_lvt_mac Instance M13 = hspiceD device xm13
XMm13 crossp crossn VDDA VDDA sky130_fd_pr__pfet_01v8_lvt L={COMPARATOR_schematic_Mm13_L} W={COMPARATOR_schematic_Mm13_W} nf={COMPARATOR_schematic_Mm13_Nf} mult={COMPARATOR_schematic_Mm13_M} m={COMPARATOR_schematic_Mm13_M}
.ends COMPARATOR_schematic
** End of subcircuit definition.

.subckt RR1 net040 net010 VREF VSSA net025 SYS_CLKB VDDA net035
xi24 net040 net010 VREF VSSA BUFFD4BWP_LVT
xi25 net025 SYS_CLKB net040 net035 VDDA VSSA DFCND4BWP_LVT_stupid
.ends RR1

.subckt RRR1 net046 SYS_CLKB VDDA DO net038 VSSA net025 net028 net020 SYS_CLK
xi12 net046 SYS_CLKB DO net038 VDDA VSSA DFCND4BWP_LVT_stupid
xi6 net046 net025 net028 net020 VDDA VSSA SR_Latch_LVT
xi4 SYS_CLK SYS_CLKB VDDA VSSA INVD4BWP_LVT
.ends RRR1

** Library name: CTDSM_TOP
** Cell name: CTDSM_TOP
** View name: schematic
.subckt CTDSM_TOP DO VSSA IBIAS1 IBIAS2 SYS_CLK VCM VDDA VINN VINP OTA1_INN OTA1_INP OTA2_INN OTA2_INP SUM_N SUM_P VINT1N VINT1P VINT2N VINT2P VREF
** terminal mapping: DO	= do
**                   GND	= gnd
**                   IBIAS1	= ibias1
**                   IBIAS2	= ibias2
**                   SYS_CLK	= sys_clk
**                   VCM	= vcm
**                   VDD	= vdd
**                   VINN	= vinn
**                   VINP	= vinp
**                   OTA1_INN	= ota1_inn
**                   OTA1_INP	= ota1_inp
**                   OTA2_INN	= ota2_inn
**                   OTA2_INP	= ota2_inp
**                   SUM_N	= sum_n
**                   SUM_P	= sum_p
**                   VINT1N	= vint1n
**                   VINT1P	= vint1p
**                   VINT2N	= vint2n
**                   VINT2P	= vint2p
**                   VREF	= vref

Xinput_res VINP VINN OTA1_INP OTA1_INN VSSA INPUT_RES

**Series configuration of R47
xr47 OTA1_INN VINT2P VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr47_L} mult=1 m=1
**End of R47

**Series configuration of R28
xr28 OTA1_INP VINT2N VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr28_L} mult=1 m=1
**End of R28

**Series configuration of R21
xr21 net010 OTA1_INP VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr21_L} mult=1 m=1
**End of R21

**Series configuration of R20
xr20 net012 OTA1_INN VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr20_L} mult=1 m=1
**End of R20

**Series configuration of R23
xr23 net010 OTA2_INP VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr23_L} mult=1 m=1
**End of R23

**Series configuration of R25
xr25 net012 SUM_N VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr25_L} mult=1 m=1
**End of R25

**Series configuration of R24
xr24 net010 SUM_P VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr24_L} mult=1 m=1
**End of R24

**Series configuration of R22
xr22 net012 OTA2_INN VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr22_L} mult=1 m=1
**End of R22

xr19 VINT2N SUM_N VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr19_L} mult=1 m=1

**Series configuration of R16
xr16 VINT1N OTA2_INN VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr16_L} mult=1 m=1
**End of R16

**Series configuration of R17
xr17 VINT1P OTA2_INP VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr17_L} mult=1 m=1
**End of R17


xr18 VINT2P SUM_P VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_CTDSM_TOP_xr18_L} mult=1 m=1


** INVD4BWP_LVT Instance I4 = hspiceD device xi4
** Instance of Lib: STDLIB,  Cell: INVD4BWP_LVT, View: schematic

** Port Connection: Instance  I4 of INVD4BWP_LVT
** i(sys_clk) zn(sys_clkb) vdd(vdd) vss(gnd)
**xi4 SYS_CLK SYS_CLKB VDD GND INVD4BWP_LVT

** cfmom_2t Instance C4 = hspiceD device xc4
xc4 OTA1_INP VINT1N sky130_fd_pr__cap_mim_m3_1 W={cap_CTDSM_TOP_xc4_W} L={cap_CTDSM_TOP_xc4_L} MF=1 m=1

** cfmom_2t Instance C2 = hspiceD device xc2
xc2 OTA2_INN VINT2P sky130_fd_pr__cap_mim_m3_1 W={cap_CTDSM_TOP_xc2_W} L={cap_CTDSM_TOP_xc2_L} MF=1 m=1

** cfmom_2t Instance C0 = hspiceD device xc0
xc0 OTA1_INN VINT1P sky130_fd_pr__cap_mim_m3_1 W={cap_CTDSM_TOP_xc0_W} L={cap_CTDSM_TOP_xc0_L} MF=1 m=1

** cfmom_2t Instance C1 = hspiceD device xc1
xc1 OTA2_INP VINT2N sky130_fd_pr__cap_mim_m3_1 W={cap_CTDSM_TOP_xc1_W} L={cap_CTDSM_TOP_xc1_L} MF=1 m=1

** DFCND4BWP_LVT Instance I12 = hspiceD device xi12
** Instance of Lib: STDLIB,  Cell: DFCND4BWP_LVT, View: schematic

** Port Connection: Instance  I12 of DFCND4BWP_LVT
** d(net046) cp(sys_clkb) cdn(vdd) q(do) qn(net038) vdd(vdd) vss(gnd)
**xi12 net046 SYS_CLKB VDD DO net038 VDD GND DFCND4BWP_LVT

** DFCND4BWP_LVT Instance I25 = hspiceD device xi25
** Instance of Lib: STDLIB,  Cell: DFCND4BWP_LVT, View: schematic

** Port Connection: Instance  I25 of DFCND4BWP_LVT
** d(net025) cp(sys_clkb) cdn(vdd) q(net040) qn(net035) vdd(vdd) vss(gnd)
**xi25 net025 SYS_CLKB VDD net040 net035 VDD GND DFCND4BWP_LVT

** DFCND4BWP_LVT Instance I3 = hspiceD device xi3
** Instance of Lib: STDLIB,  Cell: DFCND4BWP_LVT, View: schematic

** Port Connection: Instance  I3 of DFCND4BWP_LVT
** d(net046) cp(sys_clkb) cdn(vdd) q(net026) qn(net022) vdd(vdd) vss(gnd)
**xi3 net046 SYS_CLKB VDD net026 net022 VDD GND DFCND4BWP_LVT

** OTA_XT_MAGICAL Instance I22 = hspiceD device xi22
** Instance of Lib: CTDSM_TOP,  Cell: OTA_XT_MAGICAL, View: schematic

** Port Connection: Instance  I22 of OTA_XT_MAGICAL
** gnd(gnd) ncas(ibias2) vcm(vcm) vdd(vdd) vim(ota2_inn) vip(ota2_inp) vom(vint2n) vop(vint2p)
xi22 VSSA IBIAS2 VCM VDDA OTA2_INN OTA2_INP VINT2N VINT2P OTA_XT_MAGICAL

** OTA_XT_MAGICAL Instance I20 = hspiceD device xi20
** Instance of Lib: CTDSM_TOP,  Cell: OTA_XT_MAGICAL, View: schematic

** Port Connection: Instance  I20 of OTA_XT_MAGICAL
** gnd(gnd) ncas(ibias1) vcm(vcm) vdd(vdd) vim(ota1_inp) vip(ota1_inn) vom(vint1p) vop(vint1n)
xi20 VSSA IBIAS1 VCM VDDA OTA1_INP OTA1_INN VINT1P VINT1N OTA_XT_MAGICAL

** BUFFD4BWP_LVT Instance I24 = hspiceD device xi24
** Instance of Lib: STDLIB,  Cell: BUFFD4BWP_LVT, View: schematic

** Port Connection: Instance  I24 of BUFFD4BWP_LVT
** i(net040) z(net010) vdd(vref) vss(gnd)
**xi24 net040 net010 VREF GND BUFFD4BWP_LVT

** BUFFD4BWP_LVT Instance I23 = hspiceD device xi23
** Instance of Lib: STDLIB,  Cell: BUFFD4BWP_LVT, View: schematic

** Port Connection: Instance  I23 of BUFFD4BWP_LVT
** i(net026) z(net012) vdd(vref) vss(gnd)
**xi23 net026 net012 VREF GND BUFFD4BWP_LVT

** SR_Latch_LVT Instance I6 = hspiceD device xi6
** Instance of Lib: 2019_CTDSM_Mingjie,  Cell: SR_Latch_LVT, View: schematic

** Port Connection: Instance  I6 of SR_Latch_LVT
** q(net046) qb(net025) r(net028) s(net020) vdd(vdd) vss(gnd)
**xi6 net046 net025 net028 net020 VDD GND SR_Latch_LVT

** COMPARATOR Instance I19 = hspiceD device xi19
** Instance of Lib: CTDSM_TOP,  Cell: COMPARATOR, View: schematic

** Port Connection: Instance  I19 of COMPARATOR
** clk(sys_clk) gnd(gnd) outm(net028) outp(net020) vdd(vdd) _net0(sum_p) _net1(sum_n)
xi19 SYS_CLK VSSA net028 net020 VDDA SUM_P SUM_N COMPARATOR_schematic

Xrr1 net040 net010 VREF VSSA net025 SYS_CLKB VDDA net035 RR1
Xrr2 net026 net012 VREF VSSA net046 SYS_CLKB VDDA net022 RR1

**xi24 net040 net010 VREF GND BUFFD4BWP_LVT
**xi25 net025 SYS_CLKB VDD net040 net035 VDD GND DFCND4BWP_LVT
**xi23 net026 net012 VREF GND BUFFD4BWP_LVT
**xi3  net046 SYS_CLKB VDD net026 net022 VDD GND DFCND4BWP_LVT

Xrrr1 net046 SYS_CLKB VDDA DO net038 VSSA net025 net028 net020 SYS_CLK RRR1

.ends CTDSM_TOP
** End of subcircuit definition.
** .END
