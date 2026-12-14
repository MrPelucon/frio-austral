import json, os, subprocess, sys, tempfile, threading
from pathlib import Path
root=Path(__file__).resolve().parents[1]
script=root/'qa/recorrido_docente.cjs'
dest=root/'docs/is4/revision'
dest.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='recorrido-frio-') as temp:
    env=dict(os.environ,FRIOTRACK_DEMO_HOME=temp,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    proc=subprocess.Popen([sys.executable,'-u','-m','scripts.iniciar','--sin-navegador'],cwd=root,env=env,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    lines=[];ready=threading.Event()
    def drain():
        for raw in proc.stdout:
            line=raw.decode('utf8',errors='replace').strip()
            lines.append(line)
            if line.startswith(('[1/3]','[2/3]','[3/3]')):print(line,flush=True)
            if 'Presiona Enter' in line:ready.set()
        ready.set()
    threading.Thread(target=drain,daemon=True).start()
    try:
        if not ready.wait(210) or not any('Presiona Enter' in l for l in lines):
            raise RuntimeError('Arranque: '+' '.join(l for l in lines if 'error' in l.lower() or 'ocupado' in l.lower())[-1000:])
        password=next(l.split()[-1] for l in lines if 'administrador' in l.lower() and len(l.split())==3)
        data=dict(password=password,python=sys.executable,mailbox=str(Path(temp)/'correo-demo'),out=str(dest))
        subprocess.run(['node',str(script)],input=json.dumps(data),text=True,env=env,check=True,timeout=220)
    finally:
        if proc.poll() is None:
            proc.stdin.write(b'\r\n');proc.stdin.flush()
        proc.wait(timeout=50)
