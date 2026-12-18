import struct
import numpy as np

NC_DIMENSION, NC_VARIABLE, NC_ATTRIBUTE = 10, 11, 12
TSIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 4, 6: 8}


class _R:
    def __init__(self, b):
        self.b, self.i = b, 0

    def u4(self):
        v = struct.unpack_from(">i", self.b, self.i)[0]; self.i += 4; return v

    def u8(self):
        v = struct.unpack_from(">q", self.b, self.i)[0]; self.i += 8; return v

    def name(self):
        n = self.u4()
        s = self.b[self.i:self.i + n].decode("utf-8", "replace")
        self.i += n + (-n % 4)
        return s

    def attrs(self):
        tag = self.u4(); n = self.u4()
        out = {}
        if tag == 0:
            return out
        assert tag == NC_ATTRIBUTE, f"bad attribute tag {tag}"
        for _ in range(n):
            nm = self.name(); t = self.u4(); ne = self.u4()
            nb = TSIZE[t] * ne
            raw = self.b[self.i:self.i + nb]; self.i += nb + (-nb % 4)
            if t == 2:
                out[nm] = raw.decode("utf-8", "replace")
            else:
                dt = {1: "i1", 3: ">i2", 4: ">i4", 5: ">f4", 6: ">f8"}[t]
                out[nm] = np.frombuffer(raw, dtype=dt)
        return out


def parse_header(buf):
    """{var: {shape, begin, dtype, attrs}} from a netCDF-3 header prefix."""
    assert buf[:3] == b"CDF", "not a netCDF-3 file"
    ver = buf[3]
    r = _R(buf); r.i = 4
    r.u4()                                   # numrecs
    tag = r.u4(); nd = r.u4()                # dim_list
    dims = []
    if tag == NC_DIMENSION:
        for _ in range(nd):
            dims.append((r.name(), r.u4()))
    r.attrs()                                # global attributes
    tag = r.u4(); nv = r.u4()                # var_list
    out = {}
    if tag != NC_VARIABLE:
        return out
    for _ in range(nv):
        nm = r.name()
        ndim = r.u4()
        ids = [r.u4() for _ in range(ndim)]
        at = r.attrs()
        t = r.u4(); r.u4()                   # nc_type, vsize
        begin = r.u4() if ver == 1 else r.u8()
        out[nm] = {"shape": tuple(dims[i][1] for i in ids),
                   "dims": [dims[i][0] for i in ids],
                   "begin": begin, "nc_type": t, "attrs": at}
    return out
