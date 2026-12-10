# How I checked Weave

I wanted to check both the data a program produces and the clock at which it
changes a pin. The engine model checks internal state cycle by cycle. The
protocol tests check behavior through the loading interface and the pins.
The reports link those checks to the source, firmware and layout revisions.
[Regression record](../reports/review-verification.json)

## What each check exercises

1. **Software checks.** Assemble every supplied program and reproduce its hex
   image. Reject invalid operands, labels, oversized programs, and durations.
   Check CRC against the standard `123456789` vector. Corrupt every response
   bit independently and require rejection. Check long replay holds and
   explicitly requested data corruption.
2. **Engine differential simulation.** Compare pad values, output enables,
   running/fault state, PC, shift registers, queue effects, and events against
   `model.py`. A fixed seed `0x57564153` generates 205 programs, including long
   straight-line operation streams and branch/blocking/fault cases. Inputs,
   available TX data, RX backpressure, and stop requests vary each clock.
   This is model-based testing, not an exhaustive proof of the engine.
3. **Complete-chip black-box tests.** All uploads and readback use the actual
   serial interface. The same suite can run on the gate-level netlist. It
   checks CRC/length rejection; pin ownership; UART TX/RX and exact bit holds;
   all SPI modes, data and 100-clock periods; I2C ACK, open-drain behavior,
   and target clock stretching; capture/replay intervals; two-lane event
   synchronization, timeout, and emergency/deselection release; a custom
   data-transform protocol; and a JTAG TAP sequence/DR shift.
4. **FPGA wrapper simulation.** The autonomous loader serializes the generated
   real command frames, programs both engines, and repeatedly streams SPI and
   UART while draining RX. Tests check repeated SPI bytes, UART activity,
   running lanes, and emergency stop. This catches wrapper/firmware-loader
   integration errors independently of Quartus fitting.
5. **FIFO formal checks.** A reference queue checks order and occupancy for a
   4-entry, 8-bit FIFO over 16 steps with unconstrained push/pop/clear/data.
   A cover reaches simultaneous pop/push on full at step 6. Induction proves
   occupancy, full, and empty behavior for the actual 8-entry byte queues and
   the 64-entry trace queue. Ordering is bounded; the whole chip is not
   formally proved. Scripts require the exported assertions and cover to
   exist before invoking the solver, preventing vacuous success.
6. **Mutation checks.** In scratch copies, deliberately alter dwell length,
   bit order, CRC enforcement, ownership enforcement, open-drain direction,
   and trace interval counting. The corresponding black-box tests must fail.
   Compile errors do not count as detection. These six selected mutations
   assess sensitivity to specific defects; they are not a general coverage
   percentage or exhaustive proof of correctness.
7. **Implementation.** Strict Verilator lint, Yosys synthesis, Quartus mapping,
   fitting and timing, then the official Tiny Tapeout CMOS5L flow, precheck,
   and gate-level simulation. See recorded reports for which stages finished.

## Reproduce mutation checks

Use a fresh directory outside the repository:

```sh
python scripts/mutation_check.py --work /tmp/weave-mutations
```

The production RTL is never edited by this script. The result JSON records
each mutation separately.

## Scope of the measurements

AI assisted both implementation and the executable model. Their common origin
can produce shared assumptions. Pad-level protocol tests, cycle measurements,
formal FIFO properties, deliberate mutations, and real implementation tools
provide additional checks. The physical board scan records digital levels.
The gate-level run uses functional cell models. Pad delays, analog rise
times, oscillator accuracy and metastability behavior belong to physical
measurements with an appropriate time reference.


## Reproduce the submission evidence

Use Python 3.11 and the pinned requirements in `test/requirements.txt`. The
default system Python on a recent distribution may be newer than cocotb
supports; do not force an unsupported interpreter version.

`make verify` also checks that all five production RTL files match the
recorded hardened-source hashes and that all nine checked-in firmware images
can be reproduced by the assembler. `make unit` includes negative checks that
deliberately change source, firmware and layout evidence in temporary copies;
the evidence checker must reject each altered copy.

The differential engine regression runs four fixed seeds: `0x57564153`,
`0x00000001`, `0xDEADBEEF`, and `0xFFFFFFFF`. Each seed runs 205 programs,
for 820 programs in total. The seed is included in each test case name and
the log so any failure can be reproduced. This broadens sampled coverage;
it does not constitute a proof of the whole engine.

To additionally check the original layout ZIP, run:

```sh
python scripts/check_evidence.py --archive /path/to/weave-tt-submission.zip
```

This verifies the ZIP checksum, its member integrity, and the contained GDS
checksum against the recorded manifest. With no `--archive`, the output
explicitly marks that archive check as unperformed. Matching a manifest proves
artifact identity, not that physical sign-off has been rerun. Keep the linked
official hardening, precheck and gate-level workflow evidence with the entry.


The host test suite also compiles the production `weave_spi.v` module with
Icarus and drives its real serial pins. It checks 1,256 valid host-generated
CRC frames, 1,256 frames with a flipped CRC bit, and all 64 single-bit
corruptions of a reference frame. Every frame must produce exactly one
acceptance or rejection, and accepted request data must match. This exercises
the actual RTL CRC and framing logic, rather than a Python transcription of
the hardware algorithm. It is sampled functional evidence, not formal
equivalence or a physical SPI measurement.
