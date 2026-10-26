# -*- coding: utf-8 -*-
# Ansys Electronics Desktop 2026: Tools > Run Script.
import os
import sys
import __main__
folder = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, folder)
desktop = globals().get('oDesktop', getattr(__main__, 'oDesktop', None))
if desktop is None:
    import ScriptEnv
    ScriptEnv.Initialize('Ansoft.ElectronicsDesktop')
    desktop = globals().get('oDesktop', getattr(__main__, 'oDesktop', None))
if desktop is None:
    raise RuntimeError('Ruleaza scriptul din Ansys: Tools > Run Script.')
from aedt_native import run
run(desktop, folder, 'first_block')
