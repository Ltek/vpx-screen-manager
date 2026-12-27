#!/usr/bin/env python3
"""The app's old name (VPX DMD Fitter): run_fitter.bat on an installed copy still starts this file, and updates never
replace that .bat.  It only starts vpx_screen_manager.py."""

import sys

import vpx_screen_manager

if __name__ == "__main__":
    vpx_screen_manager._no_window_setup()
    sys.exit(vpx_screen_manager.main())
