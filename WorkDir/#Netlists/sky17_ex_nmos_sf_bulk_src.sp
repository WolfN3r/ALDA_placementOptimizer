* ============================================================
* Circuit : ex_nsf_bsrc
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky17_ex_nmos_sf_bulk_src.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 2
*   Device types : sky130_fd_pr__nfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: ERROR CASE: NMOS source follower, bulk = source.
*       Expected (012): ValueError — NMOS bulk off ground needs a deep n-well (not supported, plan D3).
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are illustrative:
*       W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MN1_L=0.5 MN1_W=4 MN1_Nf=2 MN1_M=2
.param MN2_L=0.5 MN2_W=4 MN2_Nf=2 MN2_M=2


* --- CIRCUIT DEFINITION ---

.subckt ex_nsf_bsrc vin vout vbn VDD VSS
    XMN1 VDD vin vout vout sky130_fd_pr__nfet_01v8 L={MN1_L} W={MN1_W} nf={MN1_Nf} mult={MN1_M} m={MN1_M}
    XMN2 vout vbn VSS VSS sky130_fd_pr__nfet_01v8 L={MN2_L} W={MN2_W} nf={MN2_Nf} mult={MN2_M} m={MN2_M}
.ends ex_nsf_bsrc
