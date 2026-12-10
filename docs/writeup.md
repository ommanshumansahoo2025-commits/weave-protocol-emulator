# Designing Weave

The question I started with was simple. If someone handed me a timing diagram after the chip came back from fabrication, could I implement it by writing firmware? That shaped the instruction set. A program can drive a pin, release it, sample an input or wait for a pin level. It can also specify how many clocks to hold an output before moving on.

Each engine has 64 writable instruction words, enough for short timing loops
and byte transfers. Atomic value/direction updates,
masked updates, bit shifts, and exact dwell fields minimize housekeeping in
bit loops. Blocking waits have explicit timeout semantics. A malformed fetch,
bad operand, timeout, or failed assertion stops the engine and releases its
directions. Pin masks prevent two engine programs from owning the same output.

## The flexibility experiment

I first used the shared instruction set for UART, SPI modes 0–3, I2C writes
and a JTAG scan. I then used the custom challenge program to describe an
unfamiliar protocol. It waits for a request, samples selected pins, XORs
the value, copies it to the output shift register, sends seven-clock symbols
and emits a thirteen-clock trailer.
The test loads this program through the serial loader and checks its
resulting data and timing. The behavior comes from the uploaded instructions.

![Custom protocol response on the routed netlist](challenge-waveform.svg)

The figure uses pad transitions from the official functional gate-level
waveform. For masked input `0x0C`, the program computes `0xA9` and sends it
least-significant bit first. At 50 MHz, each symbol spans 140 ns. The low
trailer spans 260 ns. The [stored transitions](../reports/challenge-trace.json)
give the exact time origin in the archived FST waveform.

For the second experiment, I started with an observed waveform. The recorder captures triggered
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

I used standard cells for the program and trace memories to keep the physical
integration straightforward. Writable stores cost area and add read-mux
delay. Integrating SRAM also involves macro placement and power connections.
The routed 8x4 CMOS5L layout reached 73.91%
standard-cell utilization. The official flow
reported zero final routing DRC and LVS errors. At the 20 ns clock period,
worst setup slack was +2.633 ns and worst hold slack was +0.126 ns across
fast, typical and slow corners. All ten prechecks and eight functional
gate-level tests passed on the same layout revision.

The final flow metrics also report 348 max-slew, 197 max-capacitance and
473 max-fanout violations in their aggregate fields. The required checks
passed with these electrical warnings. Each corner's measurements are in
the [raw metrics](../reports/asic-metrics.csv).

Program memory, clock rate, pin count and queue depth bound what firmware
can implement. The tested examples cover UART TX/RX, SPI controller modes,
I2C writes with one controller, JTAG DR scans and custom exchanges. Trace
replay reproduces the captured digital transitions. Synchronizer latency,
pad delay and pull-up rise time affect how that replay appears on a real bus.

## Physical FPGA measurements

The physical Xen-10 test used the board's FT2232 and boundary scan to read
512 simultaneous pin snapshots. Both engines remained active, the fault line
stayed low, and all four observed protocol outputs changed level. The
asynchronous scan did not measure bit timing or decode traffic.
See the [board measurements](../reports/xen10-board.json).

## AI assistance declaration

I used AI assistance throughout development, including the RTL, assembler, firmware examples, verification code and documentation. Two critical tasks were building the Python reference model and debugging the FIFO proof so that its assertions reached the solver. I also used AI help to run the FPGA and ASIC tools and interpret their reports.

Because AI contributed to both the RTL and the model, they could share the same mistake. The pad-level protocol tests, deliberate RTL mutations, gate-level waveform and Xen-10 pin measurements gave me other ways to check the design. The repository includes the results so others can inspect those checks for themselves.
