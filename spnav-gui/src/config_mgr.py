import os

CONFIG_FILE = "/etc/spnavrc"

def read_spnavrc():
    config = {}
    if not os.path.exists(CONFIG_FILE):
        return config

    try:
        with open(CONFIG_FILE, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    key, val = line.split('=', 1)
                    config[key.strip()] = val.strip()
    except Exception as e:
        print(f"Error reading config: {e}")
    return config

def write_spnavrc(config):
    lines = []
    for key, val in config.items():
        lines.append(f"{key} = {val}")

    # In a real scenario, this might need sudo
    try:
        # We'll just return the string for now or try to write if we have permission
        content = "\n".join(lines)
        # with open(CONFIG_FILE, 'w') as f:
        #    f.write(content)
        return content
    except Exception as e:
        print(f"Error writing config: {e}")
        return None

# Button name mapping for SpaceMouse Enterprise
ENTERPRISE_BUTTONS = {
    0: "Button 1", 1: "Button 2", 2: "Button 3", 3: "Button 4",
    4: "Button 5", 5: "Button 6", 6: "Button 7", 7: "Button 8",
    8: "Button 9", 9: "Button 10", 10: "Button 11", 11: "Button 12",
    12: "Menu", 13: "Fit", 14: "Top", 15: "Right", 16: "Front",
    17: "Roll Clockwise", 18: "Esc", 19: "Alt", 20: "Shift",
    21: "Ctrl", 22: "Rotate Lock", 23: "Enter", 24: "Delete",
    25: "Tab", 26: "Space", 27: "V1", 28: "V2", 29: "V3", 30: "Iso"
}
