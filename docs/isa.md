# Writing a Weave program

I kept the instruction set focused on pin timing, byte transfers and short
loops. Each engine has 64 instruction words and four eight-bit registers.
X and Y work as counters, OSR supplies outgoing bits, and ISR collects inputs.

Each 32-bit word uses `[31:28] opcode | [27:16] timing | [15:0] operand`.

## Timing and assembly syntax

Normal timing encodes `hold_clocks-1`. Blocking instructions encode timeout
directly; zero means infinite. The assembler accepts decimal/hex literals,
labels, commas or spaces, and `#` comments. Brackets below mean optional.
Registers wrap to eight bits; PC wraps to six.

## Instruction reference

| Opcode | Assembly | Semantics |
|---|---|---|
| 0 | `nop [hold]` | wait without output changes |
| 1 | `drive value oe [hold]` | atomically set local values and enables |
| 2 | `wait mask value [timeout]` | wait for masked input equality |
| 3 | `out pin lsb/msb pp/od [hold]` | shift OSR bit; OD drives zero or releases |
| 4 | `in pin lsb/msb [hold]` | shift sampled pin into ISR |
| 5 | `jmp condition target [hold]` | conditional branch |
| 6 | `set register value [hold]` | set X, Y, OSR, or ISR |
| 6 | `mov destination source [hold]` | copy register |
| 7 | `pull [timeout]` | wait for TX byte, put in OSR |
| 8 | `push [timeout]` | wait for RX room, enqueue ISR |
| 9 | `event set/clear mask [hold]` | update shared event bits |
| 9 | `event wait mask [timeout]` | wait for all selected event bits |
| A | `alu register function immediate [hold]` | byte arithmetic or bit operation |
| B | `patch mask value [hold]` | replace selected values; keep directions |
| C | `sample mask [hold]` | ISR = synchronized pins AND mask |
| D | `assert mask value [hold]` | fault 4 on masked input mismatch |
| E | `dir mask oe [hold]` | replace selected enables; keep values |
| F | `halt` | stop and release local output enables |

## Operand encoding and bit order

DRIVE/WAIT/PATCH/ASSERT/DIR put mask or OE in the high operand byte and value
in the low byte. SAMPLE uses a low-byte mask. Unused bits are ignored.
IN/OUT select pin `[2:0]`, MSB order `[3]`, and OUT open-drain `[4]`.
LSB OUT shifts right; MSB OUT shifts left. LSB IN shifts right and samples
into bit 7; MSB IN shifts left and samples into bit 0. Eight samples yield
the byte in natural bit order.

JMP conditions are `always`, `xnz`, `xdec`, `ynz`, `ydec`, `osrnz`, `isrnz`,
and `pinN=0/1`. Condition 0-7 occupies `[15:12]`; a pin condition uses pin
`[11:9]` and expected value `[8]`. Target is `[5:0]`. XDEC/YDEC branch and
decrement when nonzero, otherwise fall through without wrapping. X=7 repeats
a loop body eight times. Hold applies to both branch paths.

SET modes `[15:12]` 0-3 select X, Y, OSR, ISR with immediate `[7:0]`.
Modes 4-7 copy to X, Y, OSR, ISR from source `[1:0]`. EVENT modes 0/1/2
mean set/clear/wait with mask `[7:0]`. ALU destination `[15:12]` uses 0-3;
function `[11:8]` uses 0 XOR, 1 AND, 2 OR, 3 ADD, 4 rotate right one bit,
5 NOT. ROR and NOT ignore immediate. Bad modes fault with code 2.

Default hold is one clock; default blocking timeout is infinite. To make a
pulse exactly N clocks, follow a pin-changing instruction with hold N by the
next pin-changing instruction: intervening events or branches also take time.

## A seven-clock pulse

This program drives pin 0 high for seven clocks and then low for thirteen.

```text
drive 1 1 7
drive 0 1 13
halt
```

At 50 MHz, those intervals last 140 ns and 260 ns. HALT then releases the pin.
The [custom challenge](../examples/custom_challenge.wv) uses the same timing
fields for a complete request and response. The [host guide](host.md) explains
how to assemble and upload the program.
