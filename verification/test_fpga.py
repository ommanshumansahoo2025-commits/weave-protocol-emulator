import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge,Timer

@cocotb.test()
async def autonomous_demo_loads_via_real_serial_interface(d):
    cocotb.start_soon(Clock(d.clk50,20,unit='ns').start())
    spi_words=[]; data_bits=[]; previous=255; uart_edges=0
    for _ in range(160000):
        await FallingEdge(d.clk50)
        value=int(d.proto.value)
        if not value&8 and not previous&1 and value&1: data_bits.append((value>>1)&1)
        if not previous&8 and value&8 and data_bits:
            assert len(data_bits)==8
            spi_words.append(sum(b<<(7-i) for i,b in enumerate(data_bits))); data_bits=[]
        if (value^previous)&16: uart_edges+=1
        previous=value
    assert len(spi_words)>=9,spi_words
    assert all(w==0xa5 for w in spi_words),spi_words
    assert uart_edges>40
    assert int(d.led.value)&128
    assert not (int(d.led.value)&32) # no core fault
    assert int(d.led.value)&12==12 # both engines remain running
    d.emergency_stop.value=1; await Timer(1,unit='ns')
    assert int(d.proto.value)==255
