"""Executable ISA specification; independent of RTL hierarchy or signal names."""
from dataclasses import dataclass, field

@dataclass
class Engine:
    program: dict = field(default_factory=dict)
    pc: int = 0
    registers: list = field(default_factory=lambda:[0]*4) # x,y,osr,isr
    delay: int = 0
    attempts: int = 0
    running: bool = False
    fault: int = 0
    value: int = 0
    direction: int = 0

    def fail(self,code):
        self.running=False; self.fault=code; self.direction=0

    def start(self,pc=0):
        self.pc=pc; self.registers=[0]*4; self.delay=0; self.attempts=0
        self.running=True; self.fault=0; self.value=0; self.direction=0

    def tick(self,pins=255,events=0,tx=None,rx_full=False,stop=False):
        effects={"pop":False,"push":None,"set":0,"clear":0}
        if stop:
            self.running=False; self.direction=0; self.delay=0; self.attempts=0
            return effects
        if not self.running: return effects
        if self.delay:
            self.delay-=1; return effects
        if self.pc not in self.program:
            self.fail(1); return effects
        word=self.program[self.pc]
        code=word>>28; timing=(word>>16)&4095; arg=word&65535
        mask=arg>>8; immediate=arg&255; reg=arg>>12; bit=arg&7
        match=(pins&mask)==(immediate&mask)
        blocks=code in (2,7,8) or (code==9 and reg==2)
        ready={2:match,7:tx is not None,8:not rx_full}.get(code,(events&immediate)==immediate)
        if blocks and not ready:
            self.attempts+=1
            if timing and self.attempts>=timing: self.fail(3)
            return effects
        self.pc=(self.pc+1)%64; self.attempts=0; self.delay=0 if blocks else timing
        if code==0 or code==2: pass
        elif code==1: self.value=immediate; self.direction=mask
        elif code==3:
            osr=self.registers[2]
            value=(osr>>7)&1 if arg&8 else osr&1
            self.registers[2]=((osr<<1)&255) if arg&8 else (osr>>1)
            self.value=(self.value&~(1<<bit)) | ((0 if arg&16 else value)<<bit)
            oe=(1-value) if arg&16 else 1
            self.direction=(self.direction&~(1<<bit)) | (oe<<bit)
        elif code==4:
            value=(pins>>bit)&1
            self.registers[3]=((self.registers[3]<<1)|value)&255 if arg&8 else (self.registers[3]>>1)|(value<<7)
        elif code==5:
            x,y,osr,isr=self.registers
            conditions=[True,x!=0,x!=0,y!=0,y!=0,osr!=0,isr!=0,((pins>>((arg>>9)&7))&1)==((arg>>8)&1)]
            if reg>7: self.fail(2)
            elif conditions[reg]: self.pc=arg&63
            if reg==2 and x: self.registers[0]-=1
            if reg==4 and y: self.registers[1]-=1
        elif code==6:
            if reg>7: self.fail(2)
            elif reg>3: self.registers[reg-4]=self.registers[arg&3]
            else: self.registers[reg]=immediate
        elif code==7: self.registers[2]=tx; effects['pop']=True
        elif code==8: effects['push']=self.registers[3]
        elif code==9:
            if reg==0: effects['set']=immediate
            elif reg==1: effects['clear']=immediate
            elif reg>2: self.fail(2)
        elif code==10:
            fn=(arg>>8)&15
            if reg>3 or fn>5: self.fail(2)
            else:
                v=self.registers[reg]
                values=[v^immediate,v&immediate,v|immediate,(v+immediate)&255,(v>>1)|((v&1)<<7),v^255]
                self.registers[reg]=values[fn]
        elif code==11: self.value=(self.value&~mask)|(immediate&mask)
        elif code==12: self.registers[3]=pins&immediate
        elif code==13:
            if not match: self.fail(4)
        elif code==14: self.direction=(self.direction&~mask)|(immediate&mask)
        elif code==15: self.running=False; self.direction=0
        return effects

    @property
    def debug(self):
        return (self.fault<<28)|(int(self.running)<<27)|(self.pc<<16)|(self.registers[2]<<8)|self.registers[3]
