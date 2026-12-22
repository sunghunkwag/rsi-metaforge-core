import ctypes, numpy as np, time, sys
L = ctypes.CDLL('/home/claude/work/libulm.so')
u8 = np.ctypeslib.ndpointer(np.uint8, flags='C'); i32 = np.ctypeslib.ndpointer(np.int32, flags='C'); i16 = np.ctypeslib.ndpointer(np.int16, flags='C'); i8 = np.ctypeslib.ndpointer(np.int8, flags='C'); f64 = np.ctypeslib.ndpointer(np.float64, flags='C')
L.ulm_scratch_new.restype = ctypes.c_void_p
L.ulm_mixers_new.restype = ctypes.c_void_p; L.ulm_mixers_new.argtypes = [ctypes.c_int]
L.ulm_slot.argtypes = [ctypes.c_void_p, ctypes.c_char_p, u8, i32, ctypes.c_int, i16]
L.ulm_selector.argtypes = [ctypes.c_void_p, ctypes.c_char_p, u8, i32, ctypes.c_int, u8, i8]
L.ulm_mix.argtypes = [ctypes.c_void_p, i16, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, u8, i32, ctypes.c_int, ctypes.c_float, ctypes.c_float, f64]
Z = np.load('/home/claude/work/streams.npz')
KIN = {p: [k for k in Z.files if k.startswith(p + '/')] for p in ('train', 'gate')}

class Batch:
    def __init__(self, names, inst, start, length):
        self.names = names
        self.data = np.ascontiguousarray(np.concatenate([Z[k][i][start:start + length] for k in names for i in inst]))
        self.n = len(names) * len(inst); self.inst = inst
        self.len = np.full(self.n, length, dtype=np.int32)
        self.scr = L.ulm_scratch_new(); self.mx = L.ulm_mixers_new(8)
    def slot(self, prog):
        out = np.empty(self.data.size * 8, dtype=np.int16)
        L.ulm_slot(self.scr, prog.encode(), self.data, self.len, self.n, out); return out
    def sel(self, prog):
        s = np.empty(self.data.size, dtype=np.uint8); r = np.empty(self.data.size, dtype=np.int8)
        L.ulm_selector(self.scr, prog.encode(), self.data, self.len, self.n, s, r); return s, r
    def mat(self, cols):
        X = np.zeros((self.data.size * 8, 16), dtype=np.int16)
        for i, c in enumerate(cols): X[:, i] = c
        return X
    def mix(self, X, mask, sels, w0, lr, extra=None, at=15):
        R = len(sels)
        ps = (ctypes.c_void_p * R)(*[s[0].ctypes.data for s in sels]); pr = (ctypes.c_void_p * R)(*[s[1].ctypes.data for s in sels])
        bits = np.empty(self.n)
        L.ulm_mix(self.mx, X, mask, None if extra is None else extra.ctypes.data, at, ps, pr, R, self.data, self.len, self.n, w0, lr, bits)
        return bits / self.len          # bits per byte of each stream
    def genome(self, slots, sels, w0=0.3, lr=0.02):
        X = self.mat([self.slot(p) for p in slots])
        return self.mix(X, (1 << len(slots)) - 1, [self.sel(s) for s in sels], w0, lr)

L.ulm_learner_new.restype = ctypes.c_void_p
L.ulm_learner_new.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_int]
L.ulm_learner_free.argtypes = [ctypes.c_void_p]
L.ulm_read.restype = L.ulm_ask.restype = ctypes.c_double
L.ulm_read.argtypes = L.ulm_ask.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
L.ulm_write.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_float, ctypes.c_uint64, ctypes.c_char_p]
TOK = "0123456789bpsAa+-*/%&|^<=>~mx?:hldr"
ALLOWED = bytes(1 if chr(i) in TOK else 0 for i in range(256))
LR = 0.01
def W0(n): return 1.5 / (n + 1)

class Learner:
    def __init__(self, slots, sels, cap=1 << 20):
        a = (ctypes.c_char_p * len(slots))(*[s.encode() for s in slots]); b = (ctypes.c_char_p * len(sels))(*[s.encode() for s in sels])
        self.h = L.ulm_learner_new(a, len(slots), b, len(sels), W0(len(slots)), LR, cap)
    def read(self, text): return L.ulm_read(self.h, text, len(text))
    def ask(self, text): return L.ulm_ask(self.h, text, len(text))
    def write(self, n, most=24, temperature=1.0, seed=1):
        buf = ctypes.create_string_buffer(n * (most + 1))
        L.ulm_write(self.h, n, most, ALLOWED, temperature, seed, buf)
        raw = buf.raw
        return [raw[i * (most + 1):(i + 1) * (most + 1)].split(b'\0', 1)[0].decode() for i in range(n)]
    def __del__(self): L.ulm_learner_free(self.h)

L.ulm_meaning.restype = ctypes.c_uint64
L.ulm_meaning.argtypes = [ctypes.c_void_p, ctypes.c_char_p, u8, i32, ctypes.c_int]
L.ulm_shorten.argtypes = [ctypes.c_void_p, ctypes.c_char_p, u8, i32, ctypes.c_int, ctypes.c_char_p]
class Sample:
    """A fixed sample of streams on which programs are compared by what they mean."""
    def __init__(self, seed, length=768):
        rng = np.random.default_rng([seed, 77])
        self.data = np.ascontiguousarray(np.concatenate([Z[k][int(rng.integers(0, 3))][(o := int(rng.integers(0, 16384 - length))):o + length] for k in KIN['train']]))
        self.len = np.full(len(KIN['train']), length, dtype=np.int32); self.scr = L.ulm_scratch_new()
    def meaning(self, p): return int(L.ulm_meaning(self.scr, p.encode(), self.data, self.len, len(self.len)))
    def shorten(self, p):
        b = ctypes.create_string_buffer(80); L.ulm_shorten(self.scr, p.encode(), self.data, self.len, len(self.len), b); return b.value.decode()
L.ulm_write_from.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_float, ctypes.c_uint64, ctypes.c_char_p]
