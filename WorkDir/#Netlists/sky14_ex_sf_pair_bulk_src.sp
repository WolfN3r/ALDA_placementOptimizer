* ============================================================
* Circuit : ex_sf_pair
* Source  : bulk-aware wells examples (ALDA, 2026-11-19), plan .claude/plans/bulk_aware_wells.md
* File    : sky14_ex_sf_pair_bulk_src.sp
* ============================================================
* Stats:
*   Subcircuits  : 1
*   Devices (M)  : 4
*   Device types : sky130_fd_pr__pfet_01v8
*   Passives     : 0 resistors, 0 capacitors
* Note: Pseudo-differential PMOS source followers, bulk = source.
*       Expected (012): not grouped yet (pseudo-differential seed, plan D4): four single blocks.
*       PDK sky130 (prefix 'sky' -> 012 generator, --pdk sky130). Sizes are illustrative:
*       W per copy, nf fingers per copy, M copies. Schematic: same name, .png.
* ============================================================

* --- DEVICE PARAMETERS ---
.param MP3_L=0.5 MP3_W=4 MP3_Nf=2 MP3_M=2
.param MP4_L=0.5 MP4_W=4 MP4_Nf=2 MP4_M=2
.param MP1_L=0.5 MP1_W=4 MP1_Nf=2 MP1_M=2
.param MP2_L=0.5 MP2_W=4 MP2_Nf=2 MP2_M=2


* --- CIRCUIT DEFINITION ---

.subckt ex_sf_pair inp inn outp outn vbp VDD VSS
    XMP3 outp vbp VDD VDD sky130_fd_pr__pfet_01v8 L={MP3_L} W={MP3_W} nf={MP3_Nf} mult={MP3_M} m={MP3_M}
    XMP4 outn vbp VDD VDD sky130_fd_pr__pfet_01v8 L={MP4_L} W={MP4_W} nf={MP4_Nf} mult={MP4_M} m={MP4_M}
    XMP1 VSS inp outp outp sky130_fd_pr__pfet_01v8 L={MP1_L} W={MP1_W} nf={MP1_Nf} mult={MP1_M} m={MP1_M}
    XMP2 VSS inn outn outn sky130_fd_pr__pfet_01v8 L={MP2_L} W={MP2_W} nf={MP2_Nf} mult={MP2_M} m={MP2_M}
.ends ex_sf_pair
