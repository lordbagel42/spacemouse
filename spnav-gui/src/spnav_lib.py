import ctypes
import os

# Find the library
# Looking for it in ../../libspnav/libspnav.so.0.4 relative to this file
lib_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../libspnav/libspnav.so.0.4"))

try:
    lib = ctypes.CDLL(lib_path)
except OSError:
    print(f"Warning: Could not load libspnav from {lib_path}")
    lib = None

if lib:
    # Define functions
    try:
        lib.spnav_open.restype = ctypes.c_int
        lib.spnav_close.restype = ctypes.c_int

        lib.spnav_cfg_set_sens.argtypes = [ctypes.c_float]
        lib.spnav_cfg_set_sens.restype = ctypes.c_int

        lib.spnav_cfg_get_sens.restype = ctypes.c_float

        lib.spnav_cfg_set_lcd.argtypes = [ctypes.c_int, ctypes.c_char_p]
        lib.spnav_cfg_set_lcd.restype = ctypes.c_int

        lib.spnav_cfg_save.restype = ctypes.c_int

        lib.spnav_dev_type.restype = ctypes.c_int
    except AttributeError as e:
        print(f"Warning: Some functions missing in libspnav: {e}")

def spnav_open():
    if lib:
        return lib.spnav_open()
    return -1

def spnav_close():
    if lib:
        return lib.spnav_close()
    return -1

def set_sensitivity(val):
    if lib:
        return lib.spnav_cfg_set_sens(float(val))
    return -1

def set_lcd_label(bidx, label):
    if lib:
        return lib.spnav_cfg_set_lcd(bidx, label.encode('utf-8'))
    return -1

def save_config():
    if lib:
        return lib.spnav_cfg_save()
    return -1

def get_dev_type():
    if lib:
        return lib.spnav_dev_type()
    return -1
