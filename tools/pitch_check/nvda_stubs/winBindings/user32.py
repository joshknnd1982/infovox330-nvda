import ctypes
from ctypes import wintypes

_user32 = ctypes.windll.user32
PeekMessage = _user32.PeekMessageW
GetMessage = _user32.GetMessageW
GetMessage.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
TranslateMessage = _user32.TranslateMessage
DispatchMessage = _user32.DispatchMessageW
PostThreadMessage = _user32.PostThreadMessageW
PostThreadMessage.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
