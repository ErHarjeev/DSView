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
        ('extreme-low', 'Shortest/longest low'),
        ('extreme-high', 'Shortest/longest high'),
        ('summary', 'Min/max summary'),
    )
    annotation_rows = (
        ('output', 'Output', (0, 1)),
        ('extremes', 'Shortest/longest', (2, 3)),
        ('summary', 'Min/max', (4,)),
    )

    def __init__(self):
        self.reset()

    def reset(self):
        self.samplerate = None
        self.output = None
        self.start_sample = 0
        self.first_sample = None
        # Shortest and longest complete pulse per level, as (start, end).
        self.shortest = [None, None]
        self.longest = [None, None]

    def metadata(self, key, value):
        if key == srd.SRD_CONF_SAMPLERATE:
            self.samplerate = value

    def start(self):
        self.out_ann = self.register(srd.OUTPUT_ANN)

    def format_duration(self, sample_count):
        if not self.samplerate:
            return '%d samples' % sample_count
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

    def measure_pulse(self, end_sample):
        # The first level started before the data did, so its length is
        # unknown. The last one is cut off too and never gets here.
        if self.output is None or self.start_sample == self.first_sample:
            return
        level = int(self.output)
        length = end_sample - self.start_sample
        pulse = (self.start_sample, end_sample)
        shortest, longest = self.shortest[level], self.longest[level]
        if shortest is None or length < shortest[1] - shortest[0]:
            self.shortest[level] = pulse
        if longest is None or length > longest[1] - longest[0]:
            self.longest[level] = pulse

    def put_extremes(self):
        # Mark the pulses themselves, in time order.
        marks = []
        for level, name in ((0, 'LOW'), (1, 'HIGH')):
            shortest, longest = self.shortest[level], self.longest[level]
            if shortest is None:
                continue
            if shortest == longest:
                marks.append((shortest, level, 'MIN/MAX', name))
            else:
                marks.append((shortest, level, 'MIN', name))
                marks.append((longest, level, 'MAX', name))
        for (start, end), level, kind, name in sorted(marks):
            duration = self.format_duration(end - start)
            self.put(start, end, self.out_ann, [2 + level,
                     ['%s %s %s' % (kind, name, duration),
                      '%s %s' % (kind, name), kind]])

    def put_summary(self, end_sample):
        parts = []
        for level, name in ((1, 'HIGH'), (0, 'LOW')):
            if self.shortest[level] is None:
                parts.append('%s: no complete pulse' % name)
                continue
            shortest, longest = [
                self.format_duration(end - start) for start, end
                in (self.shortest[level], self.longest[level])]
            parts.append('%s min %s, max %s' % (name, shortest, longest))
        self.put(self.first_sample, end_sample, self.out_ann,
                 [4, [' | '.join(parts), 'Min/max']])

    def end(self):
        if self.first_sample is None:
            return
        self.put_output(self.last_samplenum)
        self.put_extremes()
        self.put_summary(self.last_samplenum)

    def decode(self):
        connected = [index for index in range(MAX_INPUTS)
                     if self.has_channel(index)]
        input_count = len(connected)
        operation = OPERATIONS[self.options['operation']]
        any_edge = [{index: 'e'} for index in connected]

        # The first wait returns the levels at the first sample. Copy the pins
        # every time: the tuple is reused, and wait() fails if it is still held.
        pins = list(self.wait())
        self.first_sample = self.samplenum
        while True:
            high_count = sum(pins[index] for index in connected)
            output = operation(high_count, input_count)
            if output != self.output:
                self.put_output(self.samplenum)
                self.measure_pulse(self.samplenum)
                self.output = output
                self.start_sample = self.samplenum
            pins = list(self.wait(any_edge))
