# Designing Weave

The question I started with was simple. If someone handed me a timing diagram after the chip came back from fabrication, could I implement it by writing firmware? That shaped the instruction set. A program can drive a pin, release it, sample an input or wait for a pin level. It can also specify how many clocks to hold an output before moving on.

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

## How I checked the design

I wanted to catch two different mistakes. An instruction might update the wrong register, or it might produce the right byte one clock late. The Python model checks engine state cycle by cycle on seeded random programs. The protocol tests load firmware through the serial interface and check what a receiver would see at the pins.

To check the tests themselves, I used six deliberately broken copies of the RTL. One reversed the bit order. Another changed the time a pin held its value. The suite caught all six, including faults in CRC handling, output ownership, open-drain signaling and trace timing. For the FIFOs, formal checks cover occupancy and bounded ordering. The proof script also checks that Yosys exported the assertions before accepting a solver result.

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

## AI assistance declaration

I used AI assistance throughout development, including the RTL, assembler, firmware examples, verification code and documentation. Two critical tasks were building the Python reference model and debugging the FIFO proof so that its assertions reached the solver. I also used AI help to run the FPGA and ASIC tools and interpret their reports.

Because AI contributed to both the RTL and the model, they could share the same mistake. The pad-level protocol tests, deliberate RTL mutations, gate-level waveform and Xen-10 pin measurements gave me other ways to check the design. The repository includes the results so others can inspect those checks for themselves.
