"""Black-box tests: same pad-level suite runs on RTL and the ASIC netlist."""
from pathlib import Path
import sys
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer,FallingEdge
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from weave import assemble,frame,response,replay_program

class Bus:
    def __init__(self,d): self.d=d; self.kill=0
    async def ticks(self,n=1): await Timer(20*n,unit='ns')
    def ui(self,sclk=0,mosi=0,cs=1): self.d.ui_in.value=(cs<<2)|(mosi<<1)|sclk|(self.kill<<3)
    async def reset(self):
        self.d.ena.value=1; self.d.rst_n.value=0; self.d.external_pins.value=255; self.ui()
        cocotb.start_soon(Clock(self.d.clk,20,unit='ns').start())
        await self.ticks(8); self.d.rst_n.value=1; await self.ticks(8)
    async def transfer(self,raw,bits=None):
        self.ui(cs=0); await self.ticks(8)
        result=0; value=int.from_bytes(raw,'big'); length=bits or len(raw)*8
        for bit in range(length):
            b=(value>>(len(raw)*8-1-bit))&1 if bit<len(raw)*8 else 0
            self.ui(0,b,0); await self.ticks(8)
            self.ui(1,b,0); await self.ticks(8)
            result=(result<<1)|(int(self.d.uo_out.value)&1)
        self.ui(0,0,0); await self.ticks(8)
        self.ui(); await self.ticks(8)
        return result.to_bytes((length+7)//8,'big')
    async def command(self,cmd=0,addr=0,data=0,status=0):
        await self.transfer(frame(cmd,addr,data))
        raw=await self.transfer(frame())
        code,got_addr,value=response(raw)
        assert code==status,(cmd,addr,code,status)
        if code==0: assert got_addr==addr
        return value
    async def load(self,words,lane=0):
        await self.command(3,data=4<<lane)
        for i,word in enumerate(words): await self.command(lane+1,i,word)
        for i,word in enumerate(words): assert await self.command(0x10+lane,i)==word
    async def capture(self,cycles):
        values=[]
        for _ in range(cycles):
            await FallingEdge(self.d.clk)
            values.append((int(self.d.uio_in.value),int(self.d.uio_oe.value)))
        return values
    async def trace(self):
        await self.command(3,data=0x80)
        count=((await self.command(0xa))>>17)&127
        return [await self.command(0xb) for _ in range(count)]

async def setup(d):
    b=Bus(d); await b.reset(); return b

@cocotb.test()
async def loader_rejects_corruption_and_invalid_commands(d):
    b=await setup(d)
    assert await b.command()==0x57560100
    assert await b.command(0xa,2)==0xf00f
    bad=bytearray(frame(1,0,0xf0000000)); bad[-1]^=1
    await b.transfer(bad)
    assert response(await b.transfer(frame()))[0]==1
    assert await b.command(0x10,0)==0
    for length in (17,63,65):
        await b.transfer(frame(1,0,0x12345678),bits=length)
        assert response(await b.transfer(frame()))[0]==1
    assert await b.command(0x10,0)==0
    await b.command(0xfe,status=2)
    await b.command(1,64,0,status=4)
    await b.command(4,data=0xf0,status=7)
    await b.command(3,data=1)
    assert (await b.command(0xd))>>28==1 # unprogrammed fetch
    await b.command(3,data=0x410)
    assert ((await b.command(0xa))>>5)&15==0

@cocotb.test()
async def exact_uart_transmit_and_receive(d):
    b=await setup(d)
    tx=assemble((ROOT/'examples/uart_tx.wv').read_text())
    await b.load(tx); await b.command(6,data=0xa5)
    task=cocotb.start_soon(b.capture(6500))
    await b.command(3,data=1)
    samples=await task
    bits=[v&1 for v,_ in samples]
    start=next(i for i in range(1,len(bits)) if bits[i-1] and not bits[i])
    decoded=sum(bits[start+651+434*i]<<i for i in range(8))
    assert decoded==0xa5
    assert bits[start+4123]==1
    # 0xA5 begins with 1 then 0, so these transitions test exact hold durations.
    assert bits[start+433]==0 and bits[start+434]==1
    assert bits[start+867]==1 and bits[start+868]==0
    await b.command(3,data=4)
    rx=assemble((ROOT/'examples/uart_rx.wv').read_text())
    await b.load(rx,1); await b.command(3,data=2)
    for byte in (0x3c,0x81):
        d.external_pins.value=0xef; await b.ticks(434)
        for bit in range(8):
            d.external_pins.value=0xff if (byte>>bit)&1 else 0xef
            await b.ticks(434)
        d.external_pins.value=255; await b.ticks(600)
    assert await b.command(9)==0x3c
    assert await b.command(9)==0x81
    assert (await b.command(0xe))>>28==0

@cocotb.test()
async def spi_all_modes_and_queue_backpressure(d):
    b=await setup(d)
    for mode in range(4):
        await b.load(assemble((ROOT/f'examples/spi_mode{mode}.wv').read_text()))
        await b.command(3,data=0x100)
        await b.command(6,data=0xa6)
        task=cocotb.start_soon(b.capture(5000))
        await b.command(3,data=1)
        samples=await task
        selected=[v for v,oe in samples if (oe&8) and not (v&8)]
        edges=[]
        edge_positions=[]
        idle=(mode>>1)&1
        for i in range(1,len(selected)):
            old=selected[i-1]&1; now=selected[i]&1
            if old!=now and now==(idle if mode&1 else 1-idle):
                edges.append((selected[i]>>1)&1); edge_positions.append(i)
        assert len(edges)==8,(mode,len(edges))
        assert sum(bit<<(7-i) for i,bit in enumerate(edges))==0xa6,(mode,edges)
        assert all(b-a==100 for a,b in zip(edge_positions,edge_positions[1:]))
        assert await b.command(8)==255
        assert (await b.command(0xd))>>28==0
        await b.command(1,0,0,status=3) # no live program modification
        await b.command(4,data=0x0f,status=3)
        await b.command(3,data=4)
    # TX queue rejects the ninth byte and preserves the first eight.
    await b.command(3,data=0x100)
    for i in range(8): await b.command(6,data=i)
    await b.command(6,data=99,status=6)
    assert ((await b.command(0xa,1))>>8)&15==8

@cocotb.test()
async def i2c_open_drain_ack_and_stretch(d):
    b=await setup(d)
    await b.load(assemble((ROOT/'examples/i2c_write.wv').read_text()))
    await b.command(6,data=0) # one byte in the transaction
    await b.command(6,data=0xa0)
    bits=[]
    state={'started':False,'edges':0,'old':3,'ack':False,'stretch':0,'did_stretch':False,'stretch_pending':False}
    async def target():
        for _ in range(18000):
            await FallingEdge(d.clk)
            p=int(d.uio_in.value)&3; oe=int(d.uio_oe.value)&3
            assert (int(d.uio_out.value)&oe&3)==0 # never actively drives a high
            if state['old']==3 and p==1: state['started']=True
            if state['started']:
                if not (state['old']&1) and p&1:
                    state['edges']+=1
                    if state['edges']<=8: bits.append((p>>1)&1)
                if (state['old']&1) and not (p&1):
                    if state['edges']==8: state['ack']=True
                    if state['edges']==9: state['ack']=False
                if oe&1 and state['edges']==1 and not state['did_stretch']:
                    state['stretch_pending']=True; state['did_stretch']=True
                if state['stretch_pending'] and not (oe&1):
                    state['stretch_pending']=False; state['stretch']=40
            state['old']=p
            ext=255
            if state['ack']: ext&=~2
            if state['stretch_pending']: ext&=~1
            if state['stretch']:
                ext&=~1; state['stretch']-=1
            d.external_pins.value=ext
    target_task=cocotb.start_soon(target())
    await b.command(3,data=1)
    await target_task
    assert bits==[1,0,1,0,0,0,0,0],bits
    assert state['did_stretch']
    assert await b.command(8)==0
    assert (await b.command(0xd))>>28==0
    assert int(d.uio_oe.value)&3==0

@cocotb.test()
async def trace_to_replay_preserves_transition_intervals(d):
    b=await setup(d)
    original=assemble('drive 0 1 10\npatch 1 1 20\npatch 1 0 30\npatch 1 1 40\nhalt')
    await b.load(original)
    await b.command(3,data=0x40); await b.command(0xc,data=1); await b.command(3,data=0x20)
    await b.command(3,data=1)
    records=await b.trace()
    assert len(records)==5,[hex(r) for r in records]
    assert [(r>>8)&65535 for r in records[2:]]==[9,19,29]
    replay=replay_program(records,1)
    await b.load(replay)
    await b.command(3,data=0x40); await b.command(3,data=0x20)
    await b.command(3,data=1)
    await b.ticks(sum(((r>>8)&65535)+1 for r in records[1:])+50)
    replayed=await b.trace()
    assert [r&1 for r in replayed]==[r&1 for r in records]
    assert [(r>>8)&65535 for r in replayed[2:]]==[9,19,29]

@cocotb.test()
async def new_protocol_events_timeout_and_emergency_stop(d):
    b=await setup(d)
    # New request/response pulse protocol: firmware only, no RTL extension.
    p0=assemble('wait 1 0\ndrive 2 2 7\npatch 2 0 13\nevent set 1\nevent wait 2 100\nhalt')
    p1=assemble('event wait 1\ndrive 16 16 11\npatch 16 0\nevent set 2\nhalt')
    await b.load(p0); await b.load(p1,1)
    task=cocotb.start_soon(b.capture(4000))
    await b.command(3,data=3)
    d.external_pins.value=254
    samples=await task
    assert sum(1 for v,oe in samples if oe&2 and v&2)==7
    assert sum(1 for v,oe in samples if oe&16 and v&16)==11
    assert (await b.command(0xd))>>28==0 and (await b.command(0xe))>>28==0
    assert (await b.command(0xa))>>24==3
    await b.load(assemble('drive 1 1\nwait 2 0 3'))
    d.external_pins.value=255
    await b.command(3,data=1)
    assert (await b.command(0xd))>>28==3
    assert int(d.uio_oe.value)==0

@cocotb.test()
async def firmware_only_custom_data_protocol(d):
    b=await setup(d)
    await b.load(assemble((ROOT/'examples/custom_challenge.wv').read_text()))
    task=cocotb.start_soon(b.capture(4000))
    await b.command(3,data=1)
    d.external_pins.value=254 # request low, other sampled pins high
    samples=await task
    values=[(v>>1)&1 for v,oe in samples]
    falling=next(i for i in range(1,len(values)) if values[i-1] and not values[i])
    start=falling-7
    decoded=sum(values[start+3+7*i]<<i for i in range(8))
    assert decoded==(12^165)
    assert values[start+56:start+69]==[0]*13
    assert values[start+69]==1
    assert (await b.command(0xd))>>28==0

@cocotb.test()
async def jtag_tap_sequence_and_data_shift(d):
    b=await setup(d)
    await b.load(assemble((ROOT/'examples/jtag_dr.wv').read_text()))
    await b.command(6,data=0x96)
    task=cocotb.start_soon(b.capture(5000))
    await b.command(3,data=1)
    samples=await task
    edges=[]
    for (a,oa),(v,ov) in zip(samples,samples[1:]):
        if ov&1 and not a&1 and v&1: edges.append(v)
    expected=[1]*5+[0,1,0,0]+[0]*7+[1,1,0]
    assert [(v>>3)&1 for v in edges]==expected
    assert sum(((v>>1)&1)<<i for i,v in enumerate(edges[9:17]))==0x96
    assert await b.command(8)==255
    assert int(d.uio_in.value)&9==0 # remains in idle, TCK low
    await b.load(assemble('drive 1 1\nloop: jmp always loop'))
    await b.command(3,data=1)
    assert int(d.uio_oe.value)==1
    b.kill=1; b.ui(); await Timer(1,unit='ns')
    assert int(d.uio_oe.value)==0
    await b.ticks(8)
    assert not ((await b.command(0xa))&1)
    b.kill=0; b.ui()
    await b.command(3,data=1)
    d.ena.value=0; await Timer(1,unit='ns')
    assert int(d.uio_oe.value)==0
