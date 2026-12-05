#
# ff7.lzss - LZSS compression and decompression algorithms
#
# Copyright (C) Christian Bauer <www.cebix.net>
#
# Permission to use, copy, modify, and/or distribute this software for any
# purpose with or without fee is hereby granted, provided that the above
# copyright notice and this permission notice appear in all copies.
#


# Final Fantasy VII uses references with 12-bit offsets and 4-bit lengths,
# corresponding to a 4096-byte window, and reference lengths in the range
# 3..18 bytes.
WSIZE = 0x1000    # window size
WMASK = 0x0fff    # window offset bit mask

MAX_REF_LEN = 18  # maximum reference length
MIN_REF_LEN = 3   # minimum reference length


# Decompress an 8-bit string from LZSS format.
def decompress(data):

    # Input offset and input size
    i = 0
    dataSize = len(data)

    # Output offset and output data
    j = 0
    output = bytearray()

    while i < dataSize:

        # Read next flags byte
        flags = data[i]
        i += 1

        # Process 8 literals or references
        for bit in range(8):
            if i >= dataSize:
                break

            if flags & (1 << bit):

                # Copy literal value
                output.append(data[i])
                i += 1
                j += 1

            else:

                # Resolve dictionary reference
                # (strange encoding: lower 8 bits of offset in first byte,
                # upper 4 bits of offset in upper 4 bits of second byte)
                offset = data[i] | ((data[i+1] & 0xf0) << 4)
                length = (data[i+1] & 0x0f) + MIN_REF_LEN
                i += 2

                ref = j - ((j + 0xfee - offset) & 0xfff)
                while length > 0:
                    if ref < 0:  # references before start of output resolve to 0 bytes
                        output.append(0)
                    else:
                        output.append(output[ref])

                    j += 1
                    ref += 1
                    length -= 1

    return output


def patch_literals_and_references(data, revised):
    """Try a same-size change without recompressing the surrounding file."""
    packed = bytearray(data)
    cursor = position = 0
    while cursor < len(data):
        flags = data[cursor]
        cursor += 1
        for bit in range(8):
            if cursor == len(data):
                break
            if flags & (1 << bit):
                packed[cursor] = revised[position]
                cursor += 1
                position += 1
                continue

            a, b = data[cursor:cursor + 2]
            length = (b & 15) + MIN_REF_LEN
            offset = a | ((b & 0xF0) << 4)
            reference = position - ((position + 0xFEE - offset) & WMASK)
            wanted = revised[position:position + length]
            prefix = bytes(min(max(-reference, 0), length))
            held = prefix + revised[max(reference, 0):max(reference + length, 0)]
            if wanted != held:
                reference = revised.rfind(wanted, max(0, position - WMASK), position + length - 1)
                if reference < 0:
                    return None
                offset = (reference + 0xFEE) & WMASK
                packed[cursor] = offset & 0xFF
                packed[cursor + 1] = ((offset >> 4) & 0xF0) | (length - MIN_REF_LEN)
            cursor += 2
            position += length
    if position != len(revised):
        raise ValueError("the fixed-sized LZSS edit changes the uncompressed length")
    return bytes(packed)


# Dictionary for LZSS compression
class Dictionary:

    # Initialize the dictionary.
    def __init__(self):

        # For each reference length there is one dictionary mapping substrings
        # to dictionary offsets.
        self.d = [{} for i in range(0, MAX_REF_LEN + 1)]
        self.ptr = 0

        # For each reference length there is also a reverse dictionary
        # mapping dictionary offsets to substrings. This makes removing
        # dictionary entries more efficient.
        self.r = [{} for i in range(0, MAX_REF_LEN + 1)]

    # Add all initial substrings of a string to the dictionary.
    def add(self, s):
        s = bytes(s)

        maxLength = MAX_REF_LEN
        if maxLength > len(s):
            maxLength = len(s)

        offset = self.ptr

        # Generate all substrings
        for length in range(MIN_REF_LEN, maxLength + 1):
            substr = s[:length]

            # Remove obsolete mapping, if present
            try:
                prevOffset = self.d[length][substr]
                del self.r[length][prevOffset]
            except KeyError:
                pass

            try:
                prevSubstr = self.r[length][offset]
                del self.d[length][prevSubstr]
            except KeyError:
                pass

            # Add new mapping
            self.d[length][substr] = offset
            self.r[length][offset] = substr

        # Advance dictionary pointer
        self.ptr = (self.ptr + 1) & WMASK

    # Find any of the initial substrings of a string in the dictionary,
    # looking for long matches first. Returns an (offset, length) tuple if
    # found. Raises KeyError if not found.
    def find(self, s):
        s = bytes(s)

        maxLength = MAX_REF_LEN
        if maxLength > len(s):
            maxLength = len(s)

        for length in range(maxLength, MIN_REF_LEN - 1, -1):
            substr = s[:length]

            try:
                offset = self.d[length][substr]
                if offset != self.ptr:  # the FF7 LZSS decompressor can't handle this case
                    return (offset, length)
            except KeyError:
                pass

        raise KeyError


def start_dictionary(data):
    dictionary = Dictionary()
    dictionary.ptr = WSIZE - 2*MAX_REF_LEN
    for i in range(MAX_REF_LEN):
        dictionary.add(b'\0' * (MAX_REF_LEN - i) + data[:i])
    return dictionary


# Compress an 8-bit string to LZSS format.
def compress(data):
    dictionary = start_dictionary(data)

    # Output data
    output = bytearray()

    i = 0
    dataSize = len(data)

    while i < dataSize:

        # Accumulated output chunk
        accum = bytearray()

        # Process 8 literals or references at a time
        flags = 0
        for bit in range(8):
            if i >= dataSize:
                break

            # Next substring in dictionary?
            try:
                substr = data[i:i + MAX_REF_LEN]
                offset, length = dictionary.find(substr)

                # Yes, append dictionary reference
                accum.append(offset & 0xff)
                accum.append(((offset >> 4) & 0xf0) | (length - MIN_REF_LEN))

                # Update dictionary
                for j in range(length):
                    dictionary.add(data[i + j:i + j + MAX_REF_LEN])

                i += length

            except KeyError:

                # Append literal value
                v = data[i]
                accum.append(v)

                flags |= (1 << bit)

                # Update dictionary
                dictionary.add(data[i:i + MAX_REF_LEN])

                i += 1

        # Chunk complete, add to output
        output.append(flags)
        output.extend(accum)

    return output


def compress_compact(data):
    """Choose the least expensive literal/reference path through the FF7 dictionary."""
    dictionary = start_dictionary(data)
    matches = []
    for position in range(len(data)):
        tail = data[position:position + MAX_REF_LEN]
        try:
            matches.append(dictionary.find(tail))
        except KeyError:
            matches.append((0, 0))
        dictionary.add(tail)

    # Starting a group of eight tokens costs an additional flags byte.
    costs = [[0] * (len(data) + 1) for _ in range(8)]
    choices = [bytearray(len(data)) for _ in range(8)]
    for position in range(len(data) - 1, -1, -1):
        _, maximum = matches[position]
        for bit in range(8):
            following = costs[(bit + 1) % 8]
            size = 1 + following[position + 1]
            advance = 1
            for length in range(MIN_REF_LEN, maximum + 1):
                candidate = 2 + following[position + length]
                if candidate <= size:
                    size, advance = candidate, length
            costs[bit][position] = size + (bit == 0)
            choices[bit][position] = advance

    output = bytearray()
    position = 0
    while position < len(data):
        flag_index = len(output)
        output.append(0)
        for bit in range(8):
            if position == len(data):
                break
            length = choices[bit][position]
            if length == 1:
                output[flag_index] |= 1 << bit
                output.append(data[position])
            else:
                offset, _ = matches[position]
                output.append(offset & 0xff)
                output.append(((offset >> 4) & 0xf0) | (length - MIN_REF_LEN))
            position += length
    return output
