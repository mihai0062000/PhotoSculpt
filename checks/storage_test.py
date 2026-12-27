"""Exercise the storage workflow on fixtures only. No user folders are opened."""
import os,subprocess,tempfile,shutil
from pathlib import Path
src=Path(__file__).resolve().parents[1]/"PhotoSculpt-Mac/4 Storage.command"
with tempfile.TemporaryDirectory() as test:
    home=Path(test).resolve()
    app=home/"Library/Application Support/PhotoSculpt"
    old=home/"Old Copy"
    env=old/".venv"
    trash=home/".Trash"
    script=home/"storage.sh"
    script.write_text(src.read_text().replace('export PATH=', 'curl(){ return 7; }\nstat(){ echo 1; }\nexport PATH='))
    for sub in ('cache','models','runtime-v11','python','deploy-photosculpt'):
        p=app/sub
        p.mkdir(parents=True)
        (p/'sample').write_text('keep')
    trash.mkdir()
    env.mkdir(parents=True)
    (old/'start.sh').write_text('exec .venv/bin/python -m uvicorn main:app')
    for f in ('main.py','engine.py','solid.py','requirements-ai.txt','.venv/pyvenv.cfg','.venv/requirements-ai.txt.installed'):
        (old/f).touch()
    def run(choice,folder=old,ok=True):
        result=subprocess.run(['bash',script,folder],input=choice,text=True,env={'HOME':str(home)},capture_output=True)
        assert (result.returncode==0)==ok,(choice,result.stdout,result.stderr)
    run('\n')
    run('2\nno\n')
    run('2\nMOVE\n',app,False)
    run('2\nMOVE\n',home,False)
    assert env.is_dir()
    run('2\nMOVE\n')
    assert not env.exists() and len(list(trash.iterdir()))==1 and (old/'main.py').exists()
    uv=shutil.which("uv")
    if uv:
        shutil.copyfile(uv,app/'uv-0.8.22')
        (app/'uv-0.8.22').chmod(0o700)
        run('1\nno\n')
        assert (app/'cache/sample').exists()
        run('1\nCLEAR\n')
        assert not (app/'cache/sample').exists()
        (app/'cache').rename(app/'removed')
        (app/'cache').symlink_to(app/'models')
        run('1\nCLEAR\n',ok=False)
        print('App cache clean and symlink refusal passed')
    for sub in ('models','runtime-v11','python','deploy-photosculpt'):
        assert (app/sub/'sample').read_text()=='keep'
    print('Storage report, cancellation, legacy move and protected paths passed')
