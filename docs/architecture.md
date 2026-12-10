# How Weave executes a protocol

I used two independent engines so that one program can wait for an input
while another keeps a bus moving. Both engines execute the same instruction
set. Each instruction contains a
4-bit operation, a 12-bit timing field, and a 16-bit operand. Program memory
uses standard cells in this version, trading area for simpler integration.
Only a valid bitmap is reset; uninitialized program storage cannot execute.

## Timing and pin ownership

An action occurs on a rising clock edge. A dwell of N clocks makes the next
action occur N clocks later. Outputs persist through other instructions.
Separate output-enable and masked-value operations allow open-drain and mixed
direction buses. Engine pin ownership must be disjoint. Input sampling sees
all eight synchronized pins, allowing one engine to observe the other.

For example, holding a high output for seven clocks at 50 MHz produces a
140 ns interval. Branches and register operations between two pin changes
also contribute to the interval, so a firmware loop must account for them.

Blocking pin waits, byte-queue operations, and event waits check every clock.
They continue immediately when satisfied. A nonzero timeout counts unsuccessful
checks; timeout 1 fails on the first unsuccessful check. Timeout 0 waits
indefinitely. Wait durations are data dependent; output dwell is deterministic.

## Inputs, reset and faults

Each protocol input has two synchronization flops. Firmware must budget this
latency when reacting to an external signal. The external emergency-stop pin gates
output enables directly, then synchronizes to stop engine state. Reset and
deselection also gate enables. Start clears registers and local outputs;
stop/HALT releases directions. Fault codes persist until start or explicit
clear. Code 1 means invalid fetch, 2 means a bad operand or operation,
3 means timeout, and 4 means an assertion failed.

## Coordinating the engines

Both engines update events together. Set wins over clear in the same clock.
A wait sees that update on the following clock. Event waits do not consume
bits; software explicitly clears them. The host can start both engines on
one edge.

## Trace and replay

I included the recorder to turn an observed signal into something I could
replay. It observes synchronized pad inputs. An equality trigger starts
capture. With a zero trigger mask, capture starts on the clock after arming.
A change mask selects which pins cause a record to be written.

| Bits | Meaning |
|---|---|
| 31 | elapsed reached 65535; periodic record preserves long gaps |
| 30 | first trigger record |
| 29:24 | reserved zero |
| 23:8 | clocks since prior record minus one |
| 7:0 | sampled pin values |

Replay discards the first record's interval. Later records are separated by
`delta+1` clocks. Holds longer than 4096 clocks become multiple NOPs. The
compiler explicitly rejects programs exceeding 64 words. On a record that
cannot fit, capture stops with sticky overflow instead of overwriting data.
Host reads may drain the recorder while armed. Clear and arm are separate
operations; clear wins when both are requested together.

Replay reproduces sampled digital transitions. Synchronizer latency, pad and
mux delay, pull-up rise time, and analog line behavior are not reproduced
exactly. The finite buffer serves short windows, not continuous high-rate logs.

## Flexibility boundaries

The 64-word stores, four byte registers, queues, clock rate and eight pins
bound firmware complexity. The examples cover UART TX/RX, SPI controller
modes 0–3, I2C writes with ACK and clock stretching, JTAG DR shifts, and
custom data and pulse protocols. The I2C example covers one controller
writing to a target. External pull-ups, level shifters and transceivers
provide the electrical interface for the selected bus.

See the [instruction reference](isa.md) for encoding and timing details,
and the [host guide](host.md) for program loading and capture commands.
