"""the open questions of one variable: what are they?"""
import sys,pickle,collections,ctypes; sys.path.insert(0,'/home/claude/w14')
import numpy as np
from opens import *
sys.path.insert(0,'/home/claude/lab13')
P=ctypes.c_void_p
def values(k,o,X):
    law=W.law('curated',k); x=np.ascontiguousarray(X,float); y=np.zeros(16); e=np.zeros(16); w=np.ascontiguousarray(o['way'],float)
    r=N.lib().question_values(ctypes.byref(law.c),w.ctypes.data_as(P),o['steps'],x.ctypes.data_as(P),y.ctypes.data_as(P),e.ctypes.data_as(P)); assert r==0; return y,e
