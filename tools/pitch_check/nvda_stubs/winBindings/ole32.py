import ctypes

CoTaskMemAlloc = ctypes.windll.ole32.CoTaskMemAlloc
CoTaskMemAlloc.restype = ctypes.c_void_p
CoTaskMemAlloc.argtypes = [ctypes.c_size_t]
