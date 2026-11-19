* ============================================================
* Circuit : ex_pdp_tail
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky12_ex_pdp_tail_well.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 5
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: PMOS diff pair in one well tied to the common source (tail).
*       Expected (012): diff pair in one n-well tied to tail; MP5 in its own VDD ring; NMOS mirror on VSS.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are illustrative:
*       W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MP5_L=0.5 MP5_W=4 MP5_Nf=2 MP5_M=2
.param MP1_L=0.5 MP1_W=4 MP1_Nf=2 MP1_M=2
.param MP2_L=0.5 MP2_W=4 MP2_Nf=2 MP2_M=2
.param MN1_L=0.5 MN1_W=4 MN1_Nf=2 MN1_M=2
.param MN2_L=0.5 MN2_W=4 MN2_Nf=2 MN2_M=2


* --- CIRCUIT DEFINITION ---

.subckt ex_pdp_tail vinp vinn vout vbp VDD VSS
    XMP5 tail vbp VDD VDD sky130_fd_pr__pfet_01v8 L={MP5_L} W={MP5_W} nf={MP5_Nf} mult={MP5_M} m={MP5_M}
    XMP1 x1 vinp tail tail sky130_fd_pr__pfet_01v8 L={MP1_L} W={MP1_W} nf={MP1_Nf} mult={MP1_M} m={MP1_M}
    XMP2 vout vinn tail tail sky130_fd_pr__pfet_01v8 L={MP2_L} W={MP2_W} nf={MP2_Nf} mult={MP2_M} m={MP2_M}
    XMN1 x1 x1 VSS VSS sky130_fd_pr__nfet_01v8 L={MN1_L} W={MN1_W} nf={MN1_Nf} mult={MN1_M} m={MN1_M}
    XMN2 vout x1 VSS VSS sky130_fd_pr__nfet_01v8 L={MN2_L} W={MN2_W} nf={MN2_Nf} mult={MN2_M} m={MN2_M}
.ends ex_pdp_tail
