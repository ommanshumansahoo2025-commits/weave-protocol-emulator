from pathlib import Path
import random,sys
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from weave import assemble,encode,frame,response,crc8,replay_program

def test_crc_standard_check_vector(): assert crc8(b'123456789')==0xf4

@pytest.mark.parametrize('source',list((ROOT/'examples').glob('*.wv')),ids=lambda p:p.stem)
def test_all_firmware_images_are_reproducible(source):
    words=assemble(source.read_text())
    assert 0<len(words)<=64
    assert ''.join(f'{w:08x}\n' for w in words)==source.with_suffix('.hex').read_text()

@pytest.mark.parametrize('source',['nop 0','nop 4097','drive 256 1','wait 1 0 4096',
    'out 8 lsb pp','in 1 typo','set missing 1','mov x missing','jmp always nowhere',
    'a: nop\na: nop','halt 1','\n'.join(['nop']*65)])
def test_assembler_rejects_invalid_source(source):
    with pytest.raises(ValueError): assemble(source)

def test_transports_reject_every_single_bit_corruption():
    body=bytes([0x5a,0,17])+bytes.fromhex('deadbeef')
    raw=body+bytes([crc8(body)])
    assert response(raw)==(0,17,0xdeadbeef)
    for bit in range(64):
        corrupt=(int.from_bytes(raw,'big')^(1<<bit)).to_bytes(8,'big')
        with pytest.raises(ValueError): response(corrupt)

def test_replay_long_durations_and_explicit_fault_injection():
    records=[0x40000001,(8199<<8)|0]
    words=replay_program(records,1)
    assert sum(((w>>16)&4095)+1 for w in words[:3])==8200
    assert words[3]&255==0
    mutant=replay_program(records,1,glitch_index=1,glitch_mask=1)
    assert mutant[3]&255==1
    with pytest.raises(ValueError): replay_program([0]*65)
    assert frame()[0]==0xa5
