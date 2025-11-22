from saleae.analyzers import HighLevelAnalyzer, AnalyzerFrame, ChoicesSetting
from saleae.data import SaleaeTimeDelta
from enum import Enum
import struct

# High level analyzers must subclass the HighLevelAnalyzer class.
class IBus(HighLevelAnalyzer):
    # List of settings that a user can set for this High Level Analyzer.
    channel_filter = ChoicesSetting(choices=('All', 'CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5', 'CH 6', 'CH 7', 'CH 8', 'CH 9', 'CH 10', 'CH 11', 'CH 12', 'CH 13', 'CH 14'))
    output_format = ChoicesSetting(choices=('Raw', 'Percent'))

    # An optional list of types this analyzer produces, providing a way to customize the way frames are displayed in Logic 2.
    result_types = {
        'all': {'format': "CH{{data.channel}}: {{data.stick}}"},
        'one': {'format': "{{data.stick}}"},
        'checksum': {'format': "{{data.checksum}}"},
    }


    # State-machine states
    class State(Enum):
        preamble_1 = 0
        preamble_2 = 1
        channel_data = 2
        checksum = 3

    def __init__(self):
        self.lastByteEnd = None
        self.frameBytes = b''
        self.frameStart = None
        self.state = IBus.State.preamble_1

    def formatValue(self, value):
        if self.output_format == 'Raw':
            return value
        else:
            percent = (value - 1500)/5
            return f'{percent}%'

    def decode(self, frame: AnalyzerFrame):
        if self.lastByteEnd is None:
            self.lastByteEnd = frame.end_time
            return
        
        # check for timeout
        deltaTime = (frame.start_time - self.lastByteEnd)
        if deltaTime > SaleaeTimeDelta(millisecond = 1):
            self.frameBytes = b''
            self.state = IBus.State.preamble_1

        self.frameBytes += frame.data['data']
        self.lastByteEnd = frame.end_time

        data = int.from_bytes(frame.data['data'], 'big')

        # check for preamble        
        if self.state == IBus.State.preamble_1:
            if data == 0x20:
                self.start_of_packet = frame.start_time
                self.state = IBus.State.preamble_2
                return None       

        if self.state == IBus.State.preamble_2:
            if data == 0x40:
                # correct preamble! start decoding channels
                self.state = IBus.State.channel_data
                self.channel = 0
                return None
            else:
                # incorrect preamble, restart search
                self.frameBytes = b''
                self.state = IBus.State.preamble_1

                return None

        if self.state == IBus.State.channel_data:
            if len(self.frameBytes) % 2:
                self.frameStart = frame.start_time
            else:
                value = struct.unpack("H", self.frameBytes[-2:])[0]
                
                self.channel += 1
                if self.channel == 14:
                    self.state = IBus.State.checksum
                
                # if channel filter not enabled, make a match for each channel exactly where it is:
                if self.channel_filter == 'All':
                    return AnalyzerFrame('all', self.frameStart, frame.end_time, {"stick":self.formatValue(value), "channel":self.channel})
                elif str(self.channel) in self.channel_filter:
                    self.filtered_channel_value = value           

        # first byte of checksum
        if self.state == IBus.State.checksum and len(self.frameBytes)==31:
            self.frameStart = frame.start_time

        # second byte of checksum = last byte of packet
        if self.state == IBus.State.checksum and len(self.frameBytes)==32:
            computed_checksum = 0xFFFF - sum(self.frameBytes[:-2])
            checksum = struct.unpack("H", self.frameBytes[-2:])[0]
            self.end_of_packet = frame.end_time

            if self.channel_filter != 'All':
                if checksum == computed_checksum:
                    return AnalyzerFrame('one', self.start_of_packet, self.end_of_packet, {"stick":self.formatValue(self.filtered_channel_value)})
                else:
                    print(f"Wrong checksum! Got: {checksum} expected: {computed_checksum}")
                    return AnalyzerFrame('checksum', self.start_of_packet, self.end_of_packet, {'checksum':'WRONG CHECKSUM'}) 

            if self.channel_filter == 'All':
                if checksum == computed_checksum:
                    return AnalyzerFrame('checksum', self.frameStart, frame.end_time, {'checksum':'OK CHECK'})   
                    pass 
                else:
                    print(f"Wrong checksum! Got: {checksum} expected: {computed_checksum}")
                    return AnalyzerFrame('checksum', self.frameStart, frame.end_time, {'checksum':'WRONG CHECKSUM'}) 
            
            state = IBus.State.preamble_1