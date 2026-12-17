from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
root=Path(__file__).resolve().parents[1];styles=getSampleStyleSheet();story=[]
for fn in ['README.md','BRS.md','SRS.md','DATA_SOURCES.md']:
 p=root/fn
 if not p.exists():continue
 story.append(Paragraph(fn,styles['Title']))
 for line in p.read_text(encoding='utf-8').splitlines():
  t=line.strip().replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
  if not t:story.append(Spacer(1,2*mm));continue
  style=styles['Heading2'] if t.startswith('#') else styles['BodyText'];story.append(Paragraph(t.lstrip('# ').replace('**','').replace('`',''),style));story.append(Spacer(1,1.5*mm))
out=root/'artifacts';out.mkdir(exist_ok=True);SimpleDocTemplate(str(out/'Roche_OphthaBridge_Submission_Draft.pdf'),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm).build(story);print(out/'Roche_OphthaBridge_Submission_Draft.pdf')