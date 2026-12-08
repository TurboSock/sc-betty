"""SC Betty.exe entry point: no arguments = the window (same as SC Betty.bat)."""
import sys

from betty.__main__ import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["ui"]))
