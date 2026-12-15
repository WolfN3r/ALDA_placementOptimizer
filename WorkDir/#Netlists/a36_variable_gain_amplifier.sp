* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : variable_gain_amplifier
* Source  : ALIGN analog layout examples
* File    : variable_gain_amplifier\variable_gain_amplifier.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 17
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 2 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_R5_L=0.62
.param res_R6_L=0.62
.param M03_M=1 M03_Nf=6
.param M02_M=1 M02_Nf=6
.param M01_M=1 M01_Nf=4
.param M00_Nf=4
.param Msw0_L=0.15 Msw0_Nf=6
.param Msw1_L=0.15 Msw1_Nf=6
.param M12_Nf=6
.param M11_Nf=4
.param M10_Nf=4
.param Msw2_L=0.15 Msw2_Nf=6
.param M22_Nf=6
.param M21_Nf=4
.param M20_Nf=4
.param Msw3_L=0.15 Msw3_Nf=6
.param M32_Nf=6
.param M31_Nf=4
.param M30_Nf=4


* --- CIRCUIT DEFINITION ---
.subckt variable_gain_amplifier vmirror_vga s0 s1 s2 s3 vin1 vin2 vout_vga1 vout_vga2 VDDA VSSA
.param nfpf_sw=12 nfpf_cm=12 nfpf_dp=12 rl=400

        XM03 vmirror_vga vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M03_Nf} mult={M03_M} m={M03_M}
		XM02 net3p vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M02_Nf} mult={M02_M} m={M02_M}
		XM01 vout_vga2 vin2 net3 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M01_Nf} mult={M01_M} m={M01_M}
		XM00 vout_vga1 vin1 net3 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M00_Nf}
		XMsw0 net3 s0 net3p VSSA sky130_fd_pr__nfet_01v8 L={Msw0_L} W=nfpf_sw nf={Msw0_Nf}
		XMsw1 net5 s1 net5p VSSA sky130_fd_pr__nfet_01v8 L={Msw1_L} W=nfpf_sw nf={Msw1_Nf}
		XM12 net5p vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M12_Nf}
		XM11 vout_vga2 vin2 net5 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M11_Nf}
		XM10 vout_vga1 vin1 net5 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M10_Nf}
		XMsw2 net4 s2 net4p VSSA sky130_fd_pr__nfet_01v8 L={Msw2_L} W=nfpf_sw nf={Msw2_Nf}
		XM22 net4p vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M22_Nf}
		XM21 vout_vga2 vin2 net4 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M21_Nf}
		XM20 vout_vga1 vin1 net4 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M20_Nf}
		XMsw3 net6 s3 net6p VSSA sky130_fd_pr__nfet_01v8 L={Msw3_L} W=nfpf_sw nf={Msw3_Nf}
		XM32 net6p vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M32_Nf}
		XM31 vout_vga2 vin2 net6 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M31_Nf}
		XM30 vout_vga1 vin1 net6 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M30_Nf}
		XR5 VDDA vout_vga2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_R5_L} mult=1 m=1
		XR6 VDDA vout_vga1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_R6_L} mult=1 m=1
.ends variable_gain_amplifier
