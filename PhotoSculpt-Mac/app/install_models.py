"""Install only the trusted configuration and safetensors weights for the two local models."""
import hashlib, os, subprocess
from pathlib import Path
FILES={
 'Small':('5426e4f0f36572d16453bbda7a8389317b1bef99','c56698d3643dde1f83ea2212759e6b31a22b8f827246a36dd007ee8a22b3ff75','3152477ce0d8d6978d76b995120de97cb5b928701fd0f817769f59e249a16b70'),
 'Base':('b1958afc87fb45a9e3746cb387596094de553ed8','1f616484953fbbddcc14da69ab81ef834fd58c11be04fa2f2eecf5696b2f7389','9996d15c334d264cfcc29f4318d7d3789a006ecc444782c2fb82f7eaa1acb8bf')
}
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
for name,(revision,config,weights) in FILES.items():
    folder=Path(os.environ['RELIEF_MODELS'])/name.lower()
    folder.mkdir(parents=True,exist_ok=True)
    for file,expected in [('config.json',config),('model.safetensors',weights)]:
        path=folder/file
        print(name,file,flush=True)
        if path.is_file() and digest(path)==expected: continue
        temp=path.with_suffix('.part')
        url=f'https://huggingface.co/depth-anything/Depth-Anything-V2-{name}-hf/resolve/{revision}/{file}'
        subprocess.run(['curl','-fL','--retry','3','--connect-timeout','30','--proto','=https','--proto-redir','=https',url,'-o',str(temp)],check=True)
        if digest(temp)!=expected:
            temp.unlink()
            raise SystemExit('File checksum mismatch. Run the installer again.')
        temp.replace(path)
