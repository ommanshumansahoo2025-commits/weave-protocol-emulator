import random
import cocotb
from cocotb.triggers import Timer
from model import Engine

@cocotb.test()
@cocotb.parametrize(seed=[0x57564153, 0x1, 0xDEADBEEF, 0xFFFFFFFF])
async def differential_random_programs(d, seed):
    rng=random.Random(seed)
    def put(**values):
        for name,value in values.items(): getattr(d,name).value=value
    async def edge():
        d.clk.value=0; await Timer(5,unit="ns")
        d.clk.value=1; await Timer(5,unit="ns")
    put(clk=0,rst_n=0,start=0,stop=0,clear_fault=0,start_pc=0,prog_we=0,prog_addr=0,
        prog_data=0,pins=255,events=0,tx_empty=1,tx_data=0,rx_full=0)
    await edge(); put(rst_n=1)
    compared=0
    # Directed examples cover timeout, invalid fetch, PC wrap and all ALU ops.
    directed=[{0:0x10000101,1:0x20030100}, {}, {0:0x6000f001},
              {0:0x600020a5,1:0x30000010,2:0x40000008,3:0xf0000000},
              {i:(0xa0000000 | (r<<12) | (f<<8) | 0xa5) for i,(r,f) in enumerate((r,f) for r in range(4) for f in range(6))}]
    for trial in range(205):
        put(rst_n=0); await edge(); put(rst_n=1)
        if trial<len(directed): program=directed[trial]
        else:
            program={}
            for address in range(64):
                op=rng.choice([0,1,3,4,6,10,11,12,14]) if trial<105 else rng.randrange(16)
                timing=rng.randrange(0,5)
                arg=rng.randrange(65536)
                if op in (5,6,9,10):
                    reg=rng.randrange({5:8,6:8,9:3,10:4}[op])
                    arg=(arg&4095)|(reg<<12)
                    if op==10: arg=(arg&0xf0ff)|(rng.randrange(6)<<8)
                program[address]=(op<<28)|(timing<<16)|arg
        for address,word in program.items():
            put(prog_we=1,prog_addr=address,prog_data=word); await edge()
        put(prog_we=0,start=1,start_pc=0); await edge(); put(start=0)
        model=Engine(program=program); model.start()
        for cycle in range(250):
            pins=rng.randrange(256); events=rng.randrange(256)
            tx=rng.randrange(256) if rng.random()<0.6 else None
            full=rng.random()<0.3; stop=trial>=105 and rng.random()<0.003
            put(pins=pins,events=events,tx_empty=tx is None,tx_data=tx or 0,rx_full=full,stop=stop)
            await Timer(1,unit="ns")
            effects=model.tick(pins,events,tx,full,stop)
            assert int(d.tx_pop.value)==effects['pop'],(trial,cycle,'pop')
            assert int(d.rx_push.value)==(effects['push'] is not None),(trial,cycle,'push')
            if effects['push'] is not None: assert int(d.rx_data.value)==effects['push']
            assert int(d.event_set.value)==effects['set']
            assert int(d.event_clear.value)==effects['clear']
            await edge()
            assert int(d.debug.value)==model.debug,(trial,cycle,hex(int(d.debug.value)),hex(model.debug))
            assert int(d.pin_out.value)==model.value,(trial,cycle,'value')
            assert int(d.pin_oe.value)==model.direction,(trial,cycle,'direction')
            compared+=1
            if not model.running: break
        put(stop=1); await edge(); put(stop=0)
    d._log.info("Compared %d engine cycles across 205 programs; seed 0x%08x",compared,seed)
