##
## This file is part of the libsigrokdecode project.
##
## This program is free software; you can redistribute it and/or modify
## it under the terms of the GNU General Public License as published by
## the Free Software Foundation; either version 2 of the License, or
## (at your option) any later version.
##
## This program is distributed in the hope that it will be useful,
## but WITHOUT ANY WARRANTY; without even the implied warranty of
## MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
## GNU General Public License for more details.
##
## You should have received a copy of the GNU General Public License
## along with this program; if not, see <http://www.gnu.org/licenses/>.
##

import sigrokdecode as srd

MIN_INPUTS = 2
MAX_INPUTS = 8

# Each operation takes the number of high inputs and the number of inputs.
OPERATIONS = {
    'AND': lambda high_count, input_count: high_count == input_count,
    'OR': lambda high_count, input_count: high_count > 0,
    'XOR': lambda high_count, input_count: high_count % 2 == 1,
    'NAND': lambda high_count, input_count: high_count != input_count,
    'NOR': lambda high_count, input_count: high_count == 0,
    'XNOR': lambda high_count, input_count: high_count % 2 == 0,
}

def input_channels(first, last):
    return tuple({'id': 'in%d' % number, 'name': 'IN%d' % number,
                  'desc': 'Input %d' % number,
                  'idn': 'dec_logic_gate_chan_in%d' % number}
                 for number in range(first, last + 1))

class Decoder(srd.Decoder):
    api_version = 3
    id = 'logic_gate'
    name = 'Logic gate'
    longname = 'Logic operation on channels'
    desc = 'AND, OR, XOR, NAND, NOR or XNOR of two to eight channels.'
    license = 'gplv2+'
    inputs = ['logic']
    outputs = []
    tags = ['Util']
    channels = input_channels(1, MIN_INPUTS)
    optional_channels = input_channels(MIN_INPUTS + 1, MAX_INPUTS)
    options = (
        {'id': 'operation', 'desc': 'Operation', 'default': 'AND',
            'values': ('AND', 'OR', 'XOR', 'NAND', 'NOR', 'XNOR'),
            'idn': 'dec_logic_gate_opt_operation'},
    )
    annotations = (
        ('low', 'Low'),
        ('high', 'High'),
    )
    annotation_rows = (
        # DSView draws a row with the id 'wave' as a signal: (low, high).
        ('wave', 'Output', (0, 1)),
    )

    def __init__(self):
        self.reset()

    def reset(self):
        self.samplerate = None
        self.output = None
        self.start_sample = 0

    def metadata(self, key, value):
        if key == srd.SRD_CONF_SAMPLERATE:
            self.samplerate = value

    def start(self):
        self.out_ann = self.register(srd.OUTPUT_ANN)

    def format_duration(self, sample_count):
        seconds = sample_count / self.samplerate
        for unit, scale in (('s', 1), ('ms', 1e3), ('us', 1e6)):
            if seconds * scale >= 1:
                return '%.4g %s' % (seconds * scale, unit)
        return '%.4g ns' % (seconds * 1e9)

    def put_output(self, end_sample):
        # Show the level that lasted from start_sample to end_sample.
        if self.output is None or end_sample <= self.start_sample:
            return
        level = int(self.output)
        name = 'HIGH' if level else 'LOW'
        texts = [name, name[0]]
        if self.samplerate:
            duration = self.format_duration(end_sample - self.start_sample)
            texts.insert(0, '%s %s' % (name, duration))
        self.put(self.start_sample, end_sample, self.out_ann, [level, texts])

    def end(self):
        self.put_output(self.last_samplenum)

    def decode(self):
        connected = [index for index in range(MAX_INPUTS)
                     if self.has_channel(index)]
        input_count = len(connected)
        operation = OPERATIONS[self.options['operation']]
        any_edge = [{index: 'e'} for index in connected]

        # The first wait returns the levels at the first sample. Copy the pins
        # every time: the tuple is reused, and wait() fails if it is still held.
        pins = list(self.wait())
        while True:
            high_count = sum(pins[index] for index in connected)
            output = operation(high_count, input_count)
            if output != self.output:
                self.put_output(self.samplenum)
                self.output = output
                self.start_sample = self.samplenum
            pins = list(self.wait(any_edge))
