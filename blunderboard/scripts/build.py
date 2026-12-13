#!/usr/bin/env python3
"""Build Apple Silicon macOS 26 app using the installed Python 3.12 runtime."""
from pathlib import Path
import os, shutil, subprocess
ROOT=Path(__file__).resolve().parent.parent
APP=ROOT/'dist/Blunderboard.app'
CONTENTS=APP/'Contents'; RES=CONTENTS/'Resources'
PYTHON=Path(os.environ.get('BB_PYTHON_FRAMEWORK','/opt/homebrew/opt/python@3.12/Frameworks/Python.framework/Versions/3.12'))
def run(*args): subprocess.run(args,check=True)
if APP.exists(): shutil.rmtree(APP)
(CONTENTS/'MacOS').mkdir(parents=True); RES.mkdir()
for name in ['Web','backend','engines','Licenses']:
    shutil.copytree(ROOT/name,RES/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
shutil.copy(ROOT/'LICENSE',RES/'Licenses/BLUNDERBOARD_GPL.txt')
shutil.copy(ROOT/'Resources/Blunderboard.icns',RES/'Blunderboard.icns')
shutil.copy(ROOT/'README.md',RES/'README.md')
runtime=RES/'runtime'; (runtime/'bin').mkdir(parents=True); (runtime/'lib').mkdir()
shutil.copy(PYTHON/'Resources/Python.app/Contents/MacOS/Python',runtime/'bin/python3.12'); shutil.copy(PYTHON/'Python',runtime/'lib/libPython.dylib')
stdlib=runtime/'lib/python3.12'
shutil.copytree(PYTHON/'lib/python3.12',stdlib,ignore=shutil.ignore_patterns('__pycache__','*.pyc','site-packages','test','tests','idlelib','tkinter','turtledemo','ensurepip','config-*'))
# Keep only extensions whose linked libraries ship with macOS. No Homebrew runtime paths.
for lib in (stdlib/'lib-dynload').glob('*.so'):
    links=subprocess.check_output(['otool','-L',str(lib)],text=True)
    if any('/opt/homebrew/' in line for line in links.splitlines()[1:]): lib.unlink()
exe=runtime/'bin/python3.12'; lib=runtime/'lib/libPython.dylib'
exe.chmod(0o755); lib.chmod(0o755)
old=[line.strip().split(' (')[0] for line in subprocess.check_output(['otool','-L',str(exe)],text=True).splitlines()[1:] if '/Python' in line][0]
run('install_name_tool','-change',old,'@executable_path/../lib/libPython.dylib',str(exe))
run('install_name_tool','-id','@rpath/libPython.dylib',str(lib))
run('xcrun','swiftc','-O','-swift-version','5','-target','arm64-apple-macosx26.0','-module-cache-path',str(ROOT/'.build-cache'),str(ROOT/'Sources/App.swift'),'-framework','AppKit','-framework','WebKit','-o',str(CONTENTS/'MacOS/Blunderboard'))
(CONTENTS/'Info.plist').write_text('''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>Blunderboard</string><key>CFBundleIconFile</key><string>Blunderboard</string><key>CFBundleIdentifier</key><string>dev.blunderboard.mac</string><key>CFBundleName</key><string>Blunderboard</string><key>CFBundleShortVersionString</key><string>1.0.0</string><key>CFBundleVersion</key><string>100</string><key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>26.0</string><key>NSHighResolutionCapable</key><true/></dict></plist>''')
for binary in [*stdlib.glob('lib-dynload/*.so'),lib,exe,*((RES/'engines').glob('stockfish'))]: run('codesign','--force','--sign','-',str(binary))
run('codesign','--force','--deep','--sign','-',str(APP))
# Fail rather than ship a runtime with hidden Homebrew dependencies.
for binary in [lib,exe,*stdlib.glob('lib-dynload/*.so')]:
    assert '/opt/homebrew/' not in subprocess.check_output(['otool','-L',str(binary)],text=True), binary
print('Built',APP)
