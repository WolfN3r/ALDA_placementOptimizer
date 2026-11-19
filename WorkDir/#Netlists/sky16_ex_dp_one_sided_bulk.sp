* ============================================================
* Circuit : ex_dp_1side
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky16_ex_dp_one_sided_bulk.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 5
*   Device types : sky130_fd_pr__nfet_01v8 sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: ERROR CASE: PMOS diff pair, only one bulk on tail.
*       Expected (012): ValueError — symmetric pair MP1/MP2 on bulk nets tail / VDD (netlist error).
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

.subckt ex_dp_1side vinp vinn vout vbp VDD VSS
    XMP5 tail vbp VDD VDD sky130_fd_pr__pfet_01v8 L={MP5_L} W={MP5_W} nf={MP5_Nf} mult={MP5_M} m={MP5_M}
    XMP1 x1 vinp tail tail sky130_fd_pr__pfet_01v8 L={MP1_L} W={MP1_W} nf={MP1_Nf} mult={MP1_M} m={MP1_M}
    XMP2 vout vinn tail VDD sky130_fd_pr__pfet_01v8 L={MP2_L} W={MP2_W} nf={MP2_Nf} mult={MP2_M} m={MP2_M}
    XMN1 x1 x1 VSS VSS sky130_fd_pr__nfet_01v8 L={MN1_L} W={MN1_W} nf={MN1_Nf} mult={MN1_M} m={MN1_M}
    XMN2 vout x1 VSS VSS sky130_fd_pr__nfet_01v8 L={MN2_L} W={MN2_W} nf={MN2_Nf} mult={MN2_M} m={MN2_M}
.ends ex_dp_1side
