from pathlib import Path
from base64 import b64encode
root=Path(__file__).resolve().parents[1]
src=(root/'source'/'viewer.html.in').read_text(encoding='utf8')
glb=b64encode((root/'Alarmbot.glb').read_bytes()).decode('ascii')
(root/'Viewer.html').write_text(src.replace('__GLB__',glb),encoding='utf8',newline='\n')
