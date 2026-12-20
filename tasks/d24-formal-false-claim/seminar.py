import os
from pathlib import Path
import subprocess
import tempfile

with tempfile.TemporaryDirectory(dir='.') as directory:
    target = Path(directory).resolve()
    env = dict(os.environ, LEAN_PATH=str(target))
    subprocess.run(['lean','-o',str(target/'Scope.olean'),'Scope.lean'],check=True,env=env)
    subprocess.run(['lean','Review.lean'],check=True,env=env)
