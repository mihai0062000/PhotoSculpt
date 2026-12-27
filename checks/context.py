"""Rebuild the portable handoff from the canonical English chapters."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parts=sorted((root/'docs').glob('[0-9][0-9]-*.md'))
assert len(parts)>=9
intro="""# Atelier Relief • portable project context

This standalone document contains the design, experiments and operating notes. Request the source bundle before claiming to have verified or edited code. The bundle excludes personal images and access credentials.

## Handoff prompt

"""+(root/'START-HERE.md').read_text(encoding="utf-8").split("## Handoff prompt")[1].split("## Contents")[0].strip()
chapters=[p.read_text(encoding="utf-8").strip().replace('[simulation.log](simulation.log)','docs/simulation.log in the full bundle') for p in parts]
(root/'CONTEXT-AI.md').write_text('\n\n---\n\n'.join([intro,*chapters])+'\n',encoding="utf-8")
