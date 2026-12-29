from pathlib import Path
import json
def publish(out):
    sets={k:json.loads(out[k].to_json(orient='records',force_ascii=False)) for k in ['benchmark','trends','queue','diagnostics','history','reach']}
    html=Path('dashboard.template.html').read_text(encoding='utf8')
    Path('docs/index.html').write_text(html.replace('__DATA__',json.dumps(sets).replace('</','<\\/')),encoding='utf8')
    import powerbi_build
