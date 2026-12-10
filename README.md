# Weave protocol emulator

For the Jane Street ASIC competition, I wanted a chip that could handle a protocol I hadn't thought of when the hardware was designed. In Weave, I can change what happens on the pins by uploading a short program over SPI. Two engines share eight pins, so one can send a UART byte while the other clocks an SPI transfer.

I also wanted to replay a signal captured during debugging. Weave records when its inputs change. The host turns those transitions into a program that drives the pins with the same spacing, and I can edit a value to see how a receiver responds.

**The 8x4 CMOS5L layout passed all 10 Tiny Tapeout prechecks and all 8
gate-level tests.** At 50 MHz, the worst post-route setup slack was +2.633 ns
and the worst hold slack was +0.126 ns. A Xen-10 FPGA also ran SPI and UART
concurrently. See the [official build](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)
and [measured results](reports/status.json).

## Trying a new protocol

UART, the four SPI modes, I2C writes and JTAG scans all use the same instruction set. To test its limits, I used a request and response format with an unusual timing rule. Each bit lasts seven clocks, and the reply ends with thirteen clocks low. The example program waits for a request, samples three pins and XORs the sample with `0xA5` before shifting out the result.

![Gate-level trace showing the custom response, eight seven-clock symbols and a thirteen-clock trailer](docs/challenge-waveform.svg)

In the official gate-level run, the host uploaded the program, asserted the
request and received `0xA9` for masked input `0x0C`. The final low interval
lasted 260 ns. See the [assembly](examples/custom_challenge.wv),
[test](test/test_weave.py) and [trace timestamps](reports/challenge-trace.json).

The trace-to-replay test captures a waveform, compiles a new program, reloads
the chip over its serial host interface, and checks transition intervals.
New programs require no RTL or FPGA bitstream change. See
[docs/architecture.md](docs/architecture.md), [docs/isa.md](docs/isa.md),
and [docs/host.md](docs/host.md).

## Evidence from simulation, layout and hardware

| Question | Recorded result | Where to look |
|---|---|---|
| Can firmware define a new protocol? | The same routed netlist ran the custom exchange shown above and replayed captured transition intervals. | [Gate-level tests](reports/gate-results.xml) |
| How thoroughly was the engine exercised? | Across four random seeds, the RTL and Python model agreed over 820 programs and 107,207 engine cycles. Six deliberately introduced RTL defects were caught by the tests. | [Regression results](reports/review-verification.json) · [Mutation results](reports/mutations.json) |
| Did the design fit and meet timing? | The routed 8×4 design met the 20 ns clock constraint. Routing DRC and LVS reported zero errors. The flow also reported slew, capacitance and fanout warnings. | [ASIC measurements](reports/asic.json) |
| What ran on the college board? | On the Xen-10, 512 boundary-scan samples showed both engines running and activity on SPI and UART. The scan checked pin levels. The gate-level tests checked payloads and timing. | [Board measurements](reports/xen10-board.json) |

For the reasoning behind the design choices, including where I used AI assistance, see the [technical write-up](docs/writeup.md).

## Hardware resources

| Resource | Implementation |
|---|---|
| Engines | 2 independent sequencers, one instruction action per clock |
| Program store | 64 x 32 bits per engine, writable while stopped |
| Registers | 8-bit X, Y, output shift register, input shift register |
| Pins | 8 bidirectional, disjoint configurable engine ownership |
| Byte queues | Separate 8-byte TX and RX FIFOs for each engine |
| Timing | 1-4096-clock action dwell; optional 1-4095-clock blocking timeout |
| Coordination | 8 shared event bits; atomic simultaneous engine start |
| Capture | 64 transition records, trigger, 16-bit interval, overflow flag |
| ASIC target | IHP SG13CMOS5L, Tiny Tapeout 8x4, 50 MHz timing target |
| FPGA | Xen-10, MAX 10 10M25SAE144C8G, 50 MHz |

## Run the verification

Use Linux or WSL with Python 3.11, Icarus, Verilator, Yosys, Z3, and Make.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r test/requirements.txt
make verify
```

Tests use pad-level interactions without internal-force shortcuts. `make rtl`
is also the suite used by the template's gate-level simulation. `make engine`
compares the engine against a separate Python specification; `make formal`
checks FIFO occupancy/order over a bounded time window and covers replacement
of a full queue. Formal checks guard against missing properties.
[verification/README.md](verification/README.md) describes scope and limitations.

## Assemble and run firmware

```sh
python tools/weave.py examples/uart_tx.wv -o uart.hex
python scripts/generate_examples.py
```

`tools/weave.py` supplies an assembler and a transport-independent host library.
Give `Host` an SPI transfer callable that keeps CS low for a complete eight-byte
frame and leaves it high between frames. The loader checks CRC-8 and length;
the library verifies program readback. Stop, reset, timeout, invalid fetch,
failed assertion, and emergency input release the affected output enables.

## Try it on the college Xen-10

Open `fpga/xen10.qpf` in Quartus. Pin assignments are included. Autonomous mode
loads both engines through the ASIC SPI loader, then runs SPI on UIO0-3 and
UART TX on UIO4. After FPGA configuration, this demo needs no external host.
On a physical Xen-10, 512 JTAG samples showed both engines running and the
fault signal low throughout. The samples captured both levels on SPI clock,
chip select, MOSI and UART TX. Payloads and bit times were tested in simulation.
See the [measured pin counts](reports/xen10-board.json) and
[board setup](fpga/README.md).

## ASIC implementation

The project starts from the official Tiny Tapeout IHP template. The GDS and
precheck workflow targets `ihp-sg13cmos5l` with `tt-gds-action@ttihp27a`, followed
by gate-level simulation. Consult the
[current ASIC runs](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/workflows/gds.yaml)
for build and precheck results.

See [docs/requirements.md](docs/requirements.md) for the requirement audit,
[docs/submission.md](docs/submission.md) for the source revision and evidence package, and
[docs/writeup.md](docs/writeup.md) for the technical narrative and development
disclosure.
License: Apache-2.0; the Tiny Tapeout template's license is retained.
