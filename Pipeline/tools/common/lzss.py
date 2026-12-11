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


def _match(padded, position):
    """Longest match, breaking ties toward the most recent source position."""
    end = min(MAX_REF_LEN, len(padded) - position)
    if end < MIN_REF_LEN:
        return 0, 0

    # The prefix models the decompressor's zero-filled history. References may
    # overlap their output, but may not begin at the current position or use
    # the circular window's current slot (distance WSIZE).
    start = max(0, position - WMASK)
    at = padded.rfind(padded[position:position + end], start, position + end - 1)
    if at >= 0:
        return (at - 2 * MAX_REF_LEN) & WMASK, end

    lower = MIN_REF_LEN
    if lower == end:
        return 0, 0
    at = padded.rfind(padded[position:position + lower], start, position + lower - 1)
    if at < 0:
        return 0, 0
    # If a prefix has no match, no longer prefix can have one either.
    while lower + 1 < end:
        length = (lower + end) // 2
        trial = padded.rfind(padded[position:position + length], start, position + length - 1)
        if trial < 0:
            end = length
        else:
            lower, at = length, trial
    return (at - 2 * MAX_REF_LEN) & WMASK, lower


def compress(data):
    """Compress using the FF7 greedy longest-match policy."""
    padded = bytes(MAX_REF_LEN) + bytes(data)
    output = bytearray()
    position = MAX_REF_LEN
    while position < len(padded):
        flag_index = len(output)
        output.append(0)
        for bit in range(8):
            if position == len(padded):
                break
            offset, length = _match(padded, position)
            if length:
                output.append(offset & 0xff)
                output.append(((offset >> 4) & 0xf0) | (length - MIN_REF_LEN))
                position += length
            else:
                output[flag_index] |= 1 << bit
                output.append(padded[position])
                position += 1
    return output


def compress_compact(data):
    """Choose the least expensive literal/reference path through the FF7 dictionary."""
    padded = bytes(MAX_REF_LEN) + bytes(data)
    matches = [_match(padded, position) for position in range(MAX_REF_LEN, len(padded))]

    # Starting a group of eight tokens costs an additional flags byte.
    costs = [[0] * (len(data) + 1) for _ in range(8)]
    choices = [bytearray(len(data)) for _ in range(8)]
    for position in range(len(data) - 1, -1, -1):
        _, maximum = matches[position]
        for bit in range(8):
            following = costs[(bit + 1) % 8]
            size = 1 + following[position + 1]
            advance = 1
            if maximum >= MIN_REF_LEN:
                # Scan the small cost range in C. Reversing selects the longest
                # reference on a tie, just like the original <= loop.
                references = following[position + maximum:position + MIN_REF_LEN - 1:-1]
                best = min(references)
                candidate = 2 + best
                if candidate <= size:
                    size = candidate
                    advance = maximum - references.index(best)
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
