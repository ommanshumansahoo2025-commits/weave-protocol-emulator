# Verification evidence and boundaries

The check results and source hashes live in `reports/`. A passing source-level
test is distinct from a passing ASIC layout/precheck or an observed board demo.

## Layers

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
   percentage or proof that every remaining defect will be detected.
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

## Trust and remaining limits

AI assisted both implementation and the executable model. Their common origin
can produce shared assumptions. Pad-level protocol tests, cycle measurements,
formal FIFO properties, deliberate mutations, and real implementation tools
reduce that risk without eliminating it. Physical I/O timing, analog effects,
metastability probability, real devices, oscillator accuracy, and board wiring
still require hardware measurement. A functional gate-level simulation has
no claim to include extracted delay unless explicitly identified as such.
