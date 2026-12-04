# Weave: one instruction set, two timing engines, observable behavior

Weave's design question is how to make a small protocol emulator useful when
the next protocol is unknown. Two engine programs control values and output
enables independently; they sample synchronized pins, branch on conditions,
move and transform bytes, wait on inputs, exchange events, and communicate
with the host through byte queues. No instruction is named after a protocol.

Each engine has 64 writable instruction words. These are intentionally small
programs rather than large protocol stacks. Atomic value/direction updates,
masked updates, bit shifts, and exact dwell fields minimize housekeeping in
bit loops. Blocking waits have explicit timeout semantics. A malformed fetch,
bad operand, timeout, or failed assertion stops the engine and releases its
directions. Pin masks prevent two engine programs from owning the same output.

## The flexibility experiment

The standard examples use one shared ISA for UART, SPI modes 0-3, I2C, and
JTAG. The custom challenge program then defines an unfamiliar protocol:
wait for a request, sample selected pins, XOR the value, copy it to the output
shift register, send seven-clock symbols, and emit a thirteen-clock trailer.
The test loads this program through the same serial loader and checks its
resulting data and timing. There is no corresponding hardwired protocol block.

![Custom protocol response on the routed netlist](challenge-waveform.svg)

The figure uses pad transitions from the official functional gate-level
waveform. For masked input `0x0C`, the program computes `0xA9` and sends it
least-significant bit first. At 50 MHz, each symbol spans 140 ns. The low
trailer spans 260 ns. The [stored transitions](../reports/challenge-trace.json)
give the exact time origin in the archived FST waveform.

The second experiment starts with observation. A recorder captures triggered
pin transitions with elapsed-clock information. Host software compiles them
into DRIVE and NOP instructions, splitting long holds and rejecting traces
that exceed program capacity. Reloading this program reproduces the measured
transition intervals. A host option changes a selected data value for deliberate
fault injection. These functions serve hardware debugging and reverse
engineering, within the finite trace window and synchronizer limitations.

Two engines can run different protocols at once. The autonomous Xen-10 demo
loads SPI and UART programs using CRC-protected serial frames, starts them
together, streams bytes, and drains SPI receive results. Another test uses
events to coordinate a custom pulse exchange. Disjoint output ownership and
shared input visibility make these patterns explicit rather than relying on
software conventions about which engine may drive a wire.

## Verification that checks the verification

The implementation is checked at several abstraction levels. An executable
Python specification predicts engine state and observable effects for seeded
random programs. Pad-level tests use only the externally available loader and
pin interface, and measure output timing rather than trusting register values.
Formal FIFO checks separately cover occupancy, ordering over a bounded window,
and a reachable full-queue replacement case.

The verification flow also checks its own sensitivity. Six deliberate RTL
defects alter exact dwell timing, bit order, CRC acceptance, pin ownership,
open-drain behavior, and trace intervals. Every selected defect must be caught
by its associated black-box test. The formal flow checks that properties
survive export: newer Yosys `$check` handling must be lowered correctly before
SMT output, and a solver success with no exported properties is rejected.

This is evidence for particular behaviors, not a claim of complete correctness.
The full design is not formally proved. The model and RTL were both assisted
by AI, so agreement alone is insufficient; protocol-level tests, measurements,
mutations and implementation checks provide additional evidence.

## Implementation tradeoffs and limitations

The first version uses standard-cell program and trace memories to keep the
physical integration straightforward. Writable stores cost area and read mux
delay. An SRAM version could improve density but adds macro integration and
power verification work. The routed 8x4 CMOS5L layout reached 73.91%
standard-cell utilization. The official flow
reported zero final routing DRC and LVS errors. At the 20 ns clock period,
worst setup slack was +2.633 ns and worst hold slack was +0.126 ns across
fast, typical and slow corners. All ten prechecks and eight functional
gate-level tests passed on the same layout revision.

The final flow metrics also report 348 max-slew, 197 max-capacitance and
473 max-fanout violations in their aggregate fields. The required checks
passed with these electrical warnings. Each corner's measurements are in
the [raw metrics](../reports/asic-metrics.csv).

The ISA supports further firmware development within memory, clock, pin and
queue constraints. This entry does not claim verified USB, Ethernet, CAN,
multi-controller I2C arbitration, or all controller/target roles. Trace replay
reproduces synchronized digital transitions, not analog bus behavior. A future
extension can be evaluated by writing firmware first and measuring which
specific resource limit it reaches.

## Physical FPGA measurements

The physical Xen-10 test used the board's FT2232 and boundary scan to read
512 simultaneous pin snapshots. Both engines remained active, the fault line
stayed low, and all four observed protocol outputs changed level. The
asynchronous scan did not measure bit timing or decode traffic.
See the [board measurements](../reports/xen10-board.json).

## AI assistance disclosure

AI tools assisted development, test generation, and documentation. The RTL and
reference model share that development context. Independent protocol checks,
formal properties, mutation tests, and the physical FPGA measurements provide
additional validation.
