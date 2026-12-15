* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : linear_equalizer
* Source  : ALIGN analog layout examples
* File    : linear_equalizer\linear_equalizer.sp
* ============================================================
* Stats:
*   Subcircuits  : 2
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 4 resistors, 2 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_linear_equalizer_R1_L=0.62
.param res_linear_equalizer_R0_L=0.62
.param res_linear_equalizer_R4_L=0.62
.param res_linear_equalizer_R3_L=0.62
.param nfet2x_MN0_L=0.15 nfet2x_MN0_W=85.7
.param nfet2x_MN1_L=0.15 nfet2x_MN1_W=85.7
.param linear_equalizer_MN9_L=0.15 linear_equalizer_MN9_W=85.7
.param linear_equalizer_MN6_L=0.15 linear_equalizer_MN6_W=85.7


* --- CIRCUIT DEFINITION ---
.subckt nfet2x d g s b
.param p1=2
    XMN0 d g n1 b sky130_fd_pr__nfet_01v8 L={nfet2x_MN0_L} W={nfet2x_MN0_W} nf=p1
    XMN1 n1 g s b sky130_fd_pr__nfet_01v8 L={nfet2x_MN1_L} W={nfet2x_MN1_W} nf=p1
.ends nfet2x

.subckt linear_equalizer vmirror_ctle s0_ctle s3_ctle vin1 vin2 vout_ctle1 vout_ctle2 VDDA VSSA
.param nfpf_cm=6 nfpf_dp=4 nfpf_sw=4 Rsw=100 Csw=30 rl=800

	xI0 vout_ctle2 vin2 net8 VSSA nfet2x p1=nfpf_dp
	xI1 vout_ctle1 vin1 net5 VSSA nfet2x p1=nfpf_dp
	xI4 vmirror_ctle vmirror_ctle VSSA VSSA nfet2x p1=nfpf_cm
	xI3 net5 vmirror_ctle VSSA VSSA nfet2x p1=nfpf_cm
	xI2 net8 vmirror_ctle VSSA VSSA nfet2x p1=nfpf_cm
	XR1 VDDA vout_ctle2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_linear_equalizer_R1_L} mult=1 m=1
	XR0 VDDA vout_ctle1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_linear_equalizer_R0_L} mult=1 m=1
	XC4 net021 net8 sky130_fd_pr__cap_mim_m3_1 W=Csw L=Csw MF=1 m=1
	XC3 net5 net022 sky130_fd_pr__cap_mim_m3_1 W=Csw L=Csw MF=1 m=1
	XR4 net5 net016 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_linear_equalizer_R4_L} mult=1 m=1
	XR3 net015 net8 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_linear_equalizer_R3_L} mult=1 m=1
	XMN9 net021 s3_ctle net022 VSSA sky130_fd_pr__nfet_01v8 L={linear_equalizer_MN9_L} W={linear_equalizer_MN9_W} nf=nfpf_sw
	XMN6 net015 s0_ctle net016 VSSA sky130_fd_pr__nfet_01v8 L={linear_equalizer_MN6_L} W={linear_equalizer_MN6_W} nf=nfpf_sw
.ends linear_equalizer
