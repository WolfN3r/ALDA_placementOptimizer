* converted from gpdk090 2026-12-15 (plans/remove_gpdk090_sky130_pdkjson.md §3)
* ============================================================
* Circuit : adder
* Source  : ALIGN analog layout examples
* File    : adder\adder.sp
* ============================================================
* Stats:
*   Subcircuits  : 3
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__cap_mim_m3_1 sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8 sky130_fd_pr__res_xhigh_po_0p35
*   Passives     : 3 resistors, 2 capacitors
* Note: Converted from FinFET-style to CMOS-style netlist.
* SIZES CONVERTED 2026-07-10 scale=7.14286 source_L_ref=0.014um
*       Device/passive sizes are scaled from the real source-netlist values
*       (see marker above) -- not random placeholders.
* ============================================================

* --- DEVICE PARAMETERS ---
.param res_adder_R0_L=3.5
.param cap_adder_C0_L=4.9 cap_adder_C0_W=4.9
.param res_adder_R1_L=3.5
.param cap_adder_C1_L=4.9 cap_adder_C1_W=4.9
.param res_adder_R2_L=0.62
.param nfet2x_MN0_L=0.15 nfet2x_MN0_W=85.7
.param nfet2x_MN1_L=0.15 nfet2x_MN1_W=85.7
.param pfet2x_MP0_L=0.15 pfet2x_MP0_W=85.7
.param pfet2x_MP1_L=0.15 pfet2x_MP1_W=85.7


* --- CIRCUIT DEFINITION ---

.subckt nfet2x d g s b
.param p1=2
    XMN0 d g n1 b sky130_fd_pr__nfet_01v8 L={nfet2x_MN0_L} W={nfet2x_MN0_W} nf=p1
    XMN1 n1 g s b sky130_fd_pr__nfet_01v8 L={nfet2x_MN1_L} W={nfet2x_MN1_W} nf=p1
.ends nfet2x

.subckt pfet2x d g s b
.param p1=2
    XMP0 d g n1 b sky130_fd_pr__pfet_01v8 L={pfet2x_MP0_L} W={pfet2x_MP0_W} nf=p1
    XMP1 n1 g s b sky130_fd_pr__pfet_01v8 L={pfet2x_MP1_L} W={pfet2x_MP1_W} nf=p1
.ends pfet2x

.subckt adder n1 n2 vin vout VDDA VSSA
.param cc=48f nfpf=4 rb=20K rl=500

    xI0 vout vbn1 VSSA VSSA nfet2x p1=nfpf
    xI1 vout vbp1 VDDA VDDA pfet2x p1=nfpf
    XR0 vbn1 n1 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_adder_R0_L} mult=1 m=1
    XC0 vin vbn1 sky130_fd_pr__cap_mim_m3_1 W={cap_adder_C0_W} L={cap_adder_C0_L} MF=1 m=1
    XR1 vbp1 n2 VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_adder_R1_L} mult=1 m=1
    XC1 vin vbp1 sky130_fd_pr__cap_mim_m3_1 W={cap_adder_C1_W} L={cap_adder_C1_L} MF=1 m=1
    XR2 VDDA vout VSSA sky130_fd_pr__res_xhigh_po_0p35 L={res_adder_R2_L} mult=1 m=1
.ends adder
