"""First-run installer using only the Python standard library."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parent

def main():
    if sys.version_info < (3,11):
        print('EcoTrack requiere Python 3.11 o posterior. Instala Python desde https://www.python.org/downloads/')
        return 1
    os.chdir(ROOT)
    environment=ROOT/'.venv'
    python=environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    try:
        if not python.exists():
            print('Preparando EcoTrack por primera vez...',flush=True)
            venv.EnvBuilder(with_pip=True).create(environment)
        requirements=ROOT/'requirements.txt'
        digest=hashlib.sha256(requirements.read_bytes()).hexdigest()
        marker=environment/'ecotrack-requirements.sha256'
        check=subprocess.run([str(python),'-c','import flask,flask_cors,waitress'],capture_output=True)
        if check.returncode or not marker.exists() or marker.read_text()!=digest:
            print('Instalando dependencias. Esta primera instalacion necesita Internet.',flush=True)
            subprocess.run([str(python),'-m','pip','install','-r',str(requirements)],check=True)
            marker.write_text(digest)
        return subprocess.call([str(python),str(ROOT/'run.py'),*sys.argv[1:]])
    except (OSError,subprocess.CalledProcessError) as error:
        print(f'No se pudo iniciar EcoTrack: {error}')
        print('Revisa Internet y los permisos de la carpeta. En Ubuntu/Pop!_OS instala python3-venv si falta.')
        return 1
    except KeyboardInterrupt:
        return 0

if __name__=='__main__':
    raise SystemExit(main())
