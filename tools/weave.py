"""Weave assembler, CRC transport and host API. Python 3.10+, stdlib only."""
from __future__ import annotations
import argparse
import pathlib
import re
import struct

REGS = {"x": 0, "y": 1, "osr": 2, "isr": 3}
CONDS = {"always": 0, "xnz": 1, "xdec": 2, "ynz": 3, "ydec": 4, "osrnz": 5, "isrnz": 6}
ALUS = {"xor": 0, "and": 1, "or": 2, "add": 3, "ror": 4, "not": 5}

def number(value, maximum=255):
    n = int(str(value), 0)
    if not 0 <= n <= maximum:
        raise ValueError(f"{value} outside 0..{maximum}")
    return n

def encode(op, arg=0, cycles=1, *, timeout=None):
    t = number(timeout, 4095) if timeout is not None else number(cycles, 4096) - 1
    if t < 0:
        raise ValueError("hold must be at least one clock")
    return (number(op, 15) << 28) | (t << 16) | number(arg, 65535)

def assemble(source):
    labels, lines = {}, []
    for line_no, line in enumerate(source.splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" in line and re.match(r"^[A-Za-z_]\w*:", line):
            label, line = line.split(":", 1)
            if label in labels:
                raise ValueError(f"duplicate label {label}")
            labels[label] = len(lines)
            line = line.strip()
        if line:
            lines.append((line_no, line.replace(",", " ").split()))
    if len(lines) > 64:
        raise ValueError("program exceeds 64 instruction words")
    words = []
    for line_no, tokens in lines:
        op, *a = tokens
        try:
            n = lambda index, maximum=255: number(a[index], maximum)
            hold = lambda index: n(index, 4096) if len(a) > index else 1
            if op == "nop": word = encode(0, cycles=hold(0))
            elif op == "drive": word = encode(1, (n(1)<<8)|n(0), hold(2))
            elif op == "wait": word = encode(2, (n(0)<<8)|n(1), timeout=n(2,4095) if len(a)>2 else 0)
            elif op in ("out", "in"):
                if a[1] not in ("lsb", "msb"): raise ValueError("bit order must be lsb or msb")
                arg = n(0,7) | (8 if a[1]=="msb" else 0)
                if op == "out":
                    if a[2] not in ("pp", "od"): raise ValueError("drive mode must be pp or od")
                    arg |= 16 if a[2]=="od" else 0
                word = encode(3 if op=="out" else 4, arg, hold(3 if op=="out" else 2))
            elif op == "jmp":
                cond = CONDS[a[0]] if a[0] in CONDS else None
                arg = 0
                if cond is None:
                    match = re.fullmatch(r"pin([0-7])=([01])", a[0])
                    if not match: raise ValueError("invalid branch condition")
                    cond = 7
                    arg = (int(match[1])<<9) | (int(match[2])<<8)
                target = labels[a[1]] if a[1] in labels else number(a[1],63)
                if target >= len(lines): raise ValueError("branch target outside program")
                word = encode(5, (cond<<12)|arg|target, hold(2))
            elif op == "set": word = encode(6, (REGS[a[0]]<<12)|n(1), hold(2))
            elif op == "mov": word = encode(6, ((4+REGS[a[0]])<<12)|REGS[a[1]],hold(2))
            elif op in ("pull", "push"):
                word = encode(7 if op=="pull" else 8, timeout=n(0,4095) if a else 0)
            elif op == "event":
                mode = {"set":0,"clear":1,"wait":2}[a[0]]
                timing = n(2,4095) if len(a)>2 else (0 if mode==2 else 1)
                word = encode(9, (mode<<12)|n(1), timeout=timing) if mode==2 else encode(9,(mode<<12)|n(1),timing)
            elif op == "alu": word = encode(10,(REGS[a[0]]<<12)|(ALUS[a[1]]<<8)|n(2),hold(3))
            elif op in ("patch", "dir", "assert"):
                word = encode({"patch":11,"dir":14,"assert":13}[op],(n(0)<<8)|n(1),hold(2))
            elif op == "sample": word = encode(12,n(0),hold(1))
            elif op == "halt": word = encode(15)
            else: raise ValueError(f"unknown instruction {op}")
            # Reject extra arguments, so a misspelled hold cannot silently disappear.
            maxima={"nop":1,"drive":3,"wait":3,"out":4,"in":3,"jmp":3,"set":3,"mov":3,
                     "pull":1,"push":1,"event":3,"alu":4,"patch":3,"dir":3,"assert":3,"sample":2,"halt":0}
            if len(a)>maxima[op]: raise ValueError("too many operands")
            words.append(word)
        except (ValueError, KeyError, IndexError) as exc:
            raise ValueError(f"line {line_no}: {' '.join(tokens)}: {exc}") from exc
    return words

def crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return crc

def frame(command=0, address=0, data=0):
    raw = bytes([0xA5,number(command),number(address)]) + number(data,0xffffffff).to_bytes(4,"big")
    return raw + bytes([crc8(raw)])

def response(raw):
    if len(raw)!=8 or raw[0]!=0x5A or crc8(raw[:7])!=raw[7]:
        raise ValueError(f"invalid response: {raw.hex()}")
    return raw[1],raw[2],int.from_bytes(raw[3:7],"big")

class Host:
    """transfer(bytes)->bytes must send ONE continuous, mode-0 SPI frame."""
    def __init__(self, transfer): self.transfer=transfer
    def command(self, command=0,address=0,data=0):
        self.transfer(frame(command,address,data))
        status,got_addr,result=response(self.transfer(frame()))
        if status: raise RuntimeError(f"chip status {status} for command {command:#x}")
        if got_addr!=address: raise RuntimeError("response address mismatch")
        return result
    def stop(self): self.command(3,data=0x8c)
    def load(self,lane,words):
        number(lane,1)
        if not 1<=len(words)<=64: raise ValueError("program must contain 1..64 instructions")
        self.command(3,data=4<<lane)
        for address,word in enumerate(words):
            self.command(1+lane,address,word)
            if self.command(0x10+lane,address)!=word: raise RuntimeError("program readback mismatch")
        if len(words)<64: self.command(1+lane,len(words),encode(15))
    def start(self,lanes=1,pc=0): self.command(3,number(pc,63),number(lanes,3))
    def send(self,lane,value): self.command(6+number(lane,1),data=number(value))
    def receive(self,lane): return self.command(8+number(lane,1))
    def arm_trace(self,mask=255,trigger_mask=0,trigger_value=0):
        self.command(3,data=0x80)
        self.command(3,data=0x40)
        self.command(0x0c,data=number(mask)|(number(trigger_mask)<<8)|(number(trigger_value)<<16))
        self.command(3,data=0x20)
    def drain_trace(self):
        self.command(3,data=0x80)
        count=(self.command(0x0a)>>17)&127
        return [self.command(0x0b) for _ in range(count)]

def replay_program(records, mask=255, *, glitch_index=None, glitch_mask=0):
    """Reproduce sampled transition spacing. Heartbeats preserve long idle gaps.

    Record delta is cycles SINCE the prior record minus one. The first record's
    delta is discarded. Replay reflects synchronized samples, not analog edges.
    """
    if not records: raise ValueError("empty trace")
    mask=number(mask)
    values=[r&255 for r in records]
    if glitch_index is not None: values[glitch_index]^=number(glitch_mask)
    words=[]
    for i,value in enumerate(values):
        duration=(((records[i+1]>>8)&65535)+1) if i+1<len(records) else 1
        chunk=min(duration,4096)
        words.append(encode(1,(mask<<8)|(value&mask),chunk))
        duration-=chunk
        while duration:
            chunk=min(duration,4096); words.append(encode(0,cycles=chunk)); duration-=chunk
    words.append(encode(15))
    if len(words)>64: raise ValueError("trace exceeds instruction memory; select a smaller window")
    return words

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=pathlib.Path)
    parser.add_argument("-o","--output",type=pathlib.Path)
    args=parser.parse_args()
    words=assemble(args.source.read_text())
    if args.output:
        args.output.write_text("".join(f"{word:08x}\n" for word in words))
    else:
        for index,word in enumerate(words): print(f"{index:02d}  {word:08x}")

if __name__=="__main__": main()
