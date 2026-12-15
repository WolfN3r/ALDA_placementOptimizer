* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : vga_stage
* Source  : ALIGN analog layout examples
* File    : vga_stage\vga_stage.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__nfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param M02_M=1 M02_Nf=6
.param M01_M=1 M01_Nf=4
.param M00_Nf=4
.param Msw0_L=0.15 Msw0_Nf=6


* --- CIRCUIT DEFINITION ---
.subckt vga_stage vmirror_vga s0 vin1 vin2 vout_vga1 vout_vga2 VSSA
.param nfpf_sw=12 nfpf_cm=12 nfpf_dp=12 rl=400
	XM02 net3p vmirror_vga VSSA VSSA sky130_fd_pr__nfet_01v8 W=nfpf_cm nf={M02_Nf} mult={M02_M} m={M02_M}
	XM01 vout_vga2 vin2 net3 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M01_Nf} mult={M01_M} m={M01_M}
	XM00 vout_vga1 vin1 net3 VSSA sky130_fd_pr__nfet_01v8 W=nfpf_dp nf={M00_Nf}
	XMsw0 net3 s0 net3p VSSA sky130_fd_pr__nfet_01v8 L={Msw0_L} W=nfpf_sw nf={Msw0_Nf}
.ends vga_stage
