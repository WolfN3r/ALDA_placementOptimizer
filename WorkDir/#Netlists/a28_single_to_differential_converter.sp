* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : single_to_differential_converter
* Source  : ALIGN analog layout examples
* File    : single_to_differential_converter\single_to_differential_converter.sp
* ============================================================
* Stats:
*   Subcircuits  : 2
*   Devices (M)  : 2
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 3 resistors, 3 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_single_to_differential_converter_R2_L=3.5
.param res_single_to_differential_converter_R1_L=0.62
.param res_single_to_differential_converter_R0_L=0.62
.param nfet2x_MN0_L=0.15 nfet2x_MN0_Nf=2
.param nfet2x_MN1_L=0.15 nfet2x_MN1_Nf=2


* --- CIRCUIT DEFINITION ---

.param nfpf=30 ngf=1 rbias=20k rload=900 	vbias=600m vps=0.85

.subckt nfet2x d g s b
.param p1=30
    XMN0 d g n1 b sky130_fd_pr__nfet_01v8 L={nfet2x_MN0_L} W=p1 nf={nfet2x_MN0_Nf}
    XMN1 n1 g s b sky130_fd_pr__nfet_01v8 L={nfet2x_MN1_L} W=p1 nf={nfet2x_MN1_Nf}
.ends nfet2x

.subckt single_to_differential_converter vb vin vout_sdc1 vout_sdc2 VDDA VSSA
.param fin_count=12 rb=20k rl=900 cc=30 cl=30

	xI0 vd net1 vs VSSA nfet2x p1=fin_count
	XR2 vb net1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_single_to_differential_converter_R2_L} mult=1 m=1
	XR1 vs VSSA VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_single_to_differential_converter_R1_L} mult=1 m=1
	XR0 VDDA vd VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_single_to_differential_converter_R0_L} mult=1 m=1
	XC2 vs vout_sdc2 sky130_fd_pr__cap_mim_m3_1 W=cl L=cl MF=1 m=1
	XC1 vd vout_sdc1 sky130_fd_pr__cap_mim_m3_1 W=cl L=cl MF=1 m=1
	XC0 vin net1 sky130_fd_pr__cap_mim_m3_1 W=cc L=cc MF=1 m=1
.ends single_to_differential_converter
