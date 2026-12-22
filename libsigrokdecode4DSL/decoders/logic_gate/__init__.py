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

'''
Combine two to eight logic channels with one logic operation and show when
the result is high or low.

With more than two inputs, XOR is high when an odd number of inputs is high
and XNOR is high when an even number is. NAND and NOR invert the AND and OR
of all inputs together.

The shortest and longest high and low pulses are marked, and listed in a
summary. The first and last level are left out, because the capture cuts them
off and their real length is unknown.
'''

from .pd import Decoder
