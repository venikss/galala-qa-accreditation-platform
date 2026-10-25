"""Build the plain-language role workflows as a vector PDF and editable Mermaid guide.

Run: PYTHONPATH=tmp/pdfs/workflow-deps .venv/bin/python scripts/build_user_workflow_guide.py
Documentation only. No application, account or database changes.
"""
from pathlib import Path
from html import escape
import json
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/pdf/Galala_QA_User_Workflows.pdf'
GUIDE=ROOT/'docs/USER_WORKFLOWS.md'
OUT.parent.mkdir(parents=True,exist_ok=True)
for name,file in [('Guide','Arial.ttf'),('GuideBold','Arial Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'/System/Library/Fonts/Supplemental/'+file))
pdfmetrics.registerFontFamily('Guide',normal='Guide',bold='GuideBold',italic='Guide',boldItalic='GuideBold')
W,H=A4;M=40;GAP=22;MAIN=316;SIDE=W-2*M-MAIN-GAP
INK=colors.HexColor('#173449');GREEN=colors.HexColor('#147351');MUTED=colors.HexColor('#506374')
LIGHT=colors.HexColor('#F1F6F4');LINE=colors.HexColor('#D4DFDA');GOLD=colors.HexColor('#986919');PALE=colors.HexColor('#FFF5DD');BLUE=colors.HexColor('#326B8C');BLUEPALE=colors.HexColor('#EEF5FA')
styles={
 'body':ParagraphStyle('body',fontName='Guide',fontSize=10.5,leading=15,textColor=INK),
 'small':ParagraphStyle('small',fontName='Guide',fontSize=9.3,leading=13.5,textColor=MUTED),
 'node':ParagraphStyle('node',fontName='Guide',fontSize=10,leading=13.3,textColor=INK),
 'head':ParagraphStyle('head',fontName='GuideBold',fontSize=12,leading=15,textColor=INK),
 'title':ParagraphStyle('title',fontName='GuideBold',fontSize=26,leading=30,textColor=INK),
}
ROLES=[
 dict(id='author',title='Author',example='Course coordinator, lecturer, data contributor or self-study writer',purpose='Prepare accurate records and evidence, then send them to another person for review.',scope='The faculty and programs in your memberships. Assignments show priorities; they do not create extra access.',start='My work → Open course records, or Academic records',steps=[
 ('You','Sign in and open your work','Start at My work. Open an assigned record or Academic records.'),
 ('You','Choose the correct period','Select the faculty, program, academic year and semester.'),
 ('You','Create or update the record','For a course, complete course details, learning outcomes, teaching, assessments and the course report as needed.'),
 ('You + website','Add supporting evidence','Upload the required documents. Wait for the website to accept each file after its safety check.'),
 ('You','Submit record for review','Save the work, then choose Submit record for review. Another authorized person checks it.'),
 ('Reviewer → you','Respond to the decision','If returned, read Required changes, correct and resubmit. If approved, the reviewed version can support a study.')],
 done='A reviewed record that can be reused in a course document or selected for a self-study.',remember='You cannot approve your own authored record. If you also write a self-study, follow page 9.',handoff='YOU PREPARE → REVIEWER CHECKS → STUDY TEAM REUSES',example_line='Example: prepare the Biology 101 course file for Fall, attach supporting material and submit it.'),
 dict(id='reviewer',title='Reviewer',example='Independent QA reviewer or academic reviewer',purpose='Check submitted work, explain changes clearly and approve only work you can independently assess.',scope='The faculty/programs you can access. You must be independent of the work you approve.',start='My work → Awaiting my review; or Academic records → Record reviews',steps=[
 ('You','Open the review queue','Use Awaiting my review, Record reviews or a notification to open the submitted record.'),
 ('You','Read the exact submitted version','Check the record, reporting period, supporting files and any previous feedback.'),
 ('You','Check accuracy and completeness','Confirm the information answers the requirements and the files support the claims.'),
 ('You','Choose your decision','Approve if the work is complete. Otherwise explain the changes and return it.'),
 ('You → author','Return for changes','Enter Required changes and choose Return for changes. The author corrects and resubmits.'),
 ('You → study team','Approve the record','Choose Review & approve record. The reviewed version becomes available for study selection.')],
 done='A recorded review decision, with either clear correction instructions or an approved record version.',remember='Record approval and final study approval are separate decisions. For a study, use Reviews and page 9.',handoff='COMPLETE → APPROVE     |     INCOMPLETE → RETURN → AUTHOR RESUBMITS',example_line='Example: return a course file because its assessment plan is missing; review it again after correction.',branch=True),
 dict(id='program-admin',title='Program administrator',example='Program QA coordinator or program leader given this role',purpose='Coordinate one program’s records, self-study preparation, reviews and improvement follow-up.',scope='Only the program and faculty covered by your memberships. Request account/access changes from a platform administrator.',start='Academic records for daily work; All studies for study preparation',steps=[
 ('You','Check the program records','Choose the right year and semester. Review course files, academic data, evidence, metrics and surveys.'),
 ('You','Start or open the program study','Use All studies → Create study → Program self-study. Choose the program and reporting period, then confirm setup.'),
 ('You + team','Define what must be collected','In Preparation checklist, configure required records, exact periods and codes. A different reviewer confirms the plan.'),
 ('You','Assign people and deadlines','Use the study Overview to assign standard owners and reviewers. Contributors need the right access first.'),
 ('Team + independent reviewer','Complete and review the study','Select reviewed records, complete Standards and Self-study, resolve checklist gaps and submit for independent approval.'),
 ('You + team','Generate reports and follow up','In Publishing & backup, use the approved snapshot for final study reports. Track Improvement actions and next-period work.')],
 done='A reviewed program study with traceable records, downloadable reports and owned improvement actions.',remember='If you authored content, another eligible reviewer must approve it. Program administration does not create platform accounts.',handoff='AUTHORS → RECORD REVIEWERS → PROGRAM STUDY TEAM → STUDY REVIEWER',example_line='Example: coordinate the Computing program’s course records and annual report for its study cycle.'),
 dict(id='faculty-admin',title='Faculty administrator',example='Faculty QA head or faculty coordinator given this role',purpose='Coordinate faculty-wide information and studies across the programs in your authorized faculty.',scope='Your authorized faculty, including its programs when membership is faculty-wide. Other faculties remain outside this scope.',start='All studies → Faculty self-study; Academic records → Faculty-wide',steps=[
 ('You','Review faculty-wide information','Choose the faculty-wide period. Collect staffing, resource, student and evidence records required by the study.'),
 ('You','Start or open the faculty study','Use All studies → Create study → Faculty self-study. Choose the faculty and reporting period, then confirm setup.'),
 ('You + reviewer','Agree the collection plan','List required faculty/program records and source periods. A different reviewer confirms the academic basis.'),
 ('You + program teams','Coordinate the contributors','Assign standard owners and reviewers in Overview. Ask program teams to fill gaps in the required records.'),
 ('Team + independent reviewer','Complete and submit the study','Select reviewed information, write the evaluation and report, resolve checklist gaps and obtain independent approval.'),
 ('You + team','Download and track improvements','Generate the approved study report and evidence dossier. Follow owned actions through completion and impact review.')],
 done='A reviewed faculty study supported by the required faculty and program records.',remember='Faculty and program studies are separate. Program content is reused through explicit reviewed-record selection, not an automatic merge.',handoff='FACULTY CONTRIBUTORS + PROGRAM TEAMS → FACULTY STUDY → REVIEWER',example_line='Example: coordinate an Engineering faculty study using shared faculty evidence and required program records.'),
 dict(id='platform-admin',title='Platform administrator',example='University platform coordinator or account administrator',purpose='Set up the organization and give people the correct account and faculty/program access.',scope='Platform-wide access across faculties. Global administrator access is separate from the five scoped membership roles.',start='Organization & access → Accounts, Memberships, Faculties or Programs',steps=[
 ('You','Set up faculties and programs','Open Organization & access. Create or update the faculty and program records needed by the academic teams.'),
 ('You','Create or update an account','In Accounts, enter the person’s name, username and email. Set an initial password when creating the account.'),
 ('You','Assign the right membership','In Memberships, choose the person, faculty, program if relevant, and role. Keep access aligned with their responsibilities.'),
 ('You → academic user','Help the user start','Help the person sign in and check access. They can change their password in My account.'),
 ('You','Support account changes','Edit or revoke memberships, send reset instructions, or deactivate/reactivate accounts when appropriate.'),
 ('You → superuser','Escalate global access changes','Ask a superuser to change global administrator access or Django dashboard permissions.')],
 done='An active account with the intended scope and role, ready for the academic workflow.',remember='You cannot deactivate your own account. Deactivation retains academic history. Academic approval still requires an independent person.',handoff='PLATFORM ADMIN SETS ACCESS → USER DOES ACADEMIC WORK → REVIEWER CHECKS',example_line='Example: add a new course coordinator as an Author in the Computing program, rather than giving university-wide access.'),
 dict(id='superuser',title='Superuser',example='Designated owner of the platform’s highest-level administration',purpose='Control global administrator privileges and maintain the study setup defaults used by academic teams.',scope='Highest-level administration across the platform, including the Django dashboard. This is not one of the five membership dropdown choices.',start='Organization & access; Django dashboard at /admin/',steps=[
 ('You','Review the access request','Confirm who needs platform-wide administration and why. Use a scoped membership when that is sufficient.'),
 ('You','Create or locate the account','Open Accounts and check that the intended person’s account and email details are correct.'),
 ('You','Grant or remove global administration','Choose Grant administrator or Remove administrator, then confirm. The affected account must sign in again.'),
 ('You','Manage advanced account privileges','Use the Django dashboard for superuser status and dashboard permissions. These are separate from academic memberships.'),
 ('You','Check the study setup defaults','In Django dashboard → Records → Study setup policies, check each study type’s framework, template and profile.'),
 ('You → platform/academic teams','Hand back the configured system','Platform administrators manage accounts and memberships. Academic teams follow their own role pages.')],
 done='Appropriate administrator access and compatible defaults for new faculty/program studies.',remember='Do not use a second privilege to approve your own authored work. Study approval inside this website is not external accreditation.',handoff='SUPERUSER SETS GLOBAL PRIVILEGES → PLATFORM ADMINS → ACADEMIC TEAMS',example_line='Example: authorize a new platform administrator, while keeping normal program leaders on scoped memberships.'),
 dict(id='viewer',title='Viewer',example='Dean, management reader or external observer given viewing access',purpose='Read information, follow progress and obtain permitted reports without changing academic content.',scope='Only the faculties/programs covered by your memberships. “Viewer” is the role; job title alone does not grant access.',start='All studies or Academic records',steps=[
 ('You','Sign in and select the scope','Open the faculty/program study or academic reporting period that you are authorized to see.'),
 ('You','Read the preparation status','Use Overview and Preparation checklist to see progress and what is still missing.'),
 ('You','Read the supporting information','Open Standards, Self-study, Course files, Evidence, Academic data and Metrics & surveys as relevant.'),
 ('You','Check decisions and follow-up','Read Reviews and Improvement to understand decisions, outstanding actions and responsibilities.'),
 ('You + website','Obtain a permitted report','Use Publishing & backup or Record exports. Final study reports require a ready, approved study.'),
 ('You → responsible team','Raise questions with the team','Ask the coordinator about issues. Ask a platform administrator for another role if you need to contribute.')],
 done='An informed understanding of the study and its supporting documents.',remember='You do not edit, submit, confirm collection plans or approve academic work. A visible button is not a grant of permission.',handoff='ACADEMIC TEAMS PRODUCE → VIEWER READS → COORDINATOR ANSWERS QUESTIONS',example_line='Example: a dean reads the approved faculty report and checks which improvement actions remain open.'),
]
SHARED=dict(id='self-study',title='How a self-study comes together',example='The shared handoffs between writers, coordinators and independent reviewers',purpose='Collect the right reviewed records, explain what they show, then approve and export the exact study version.',scope='A study can be started before the records are complete. Its checklist directs people back to missing work.',start='All studies → Create study, then Preparation checklist',steps=[
 ('Author or coordinator','Choose the study and reporting period','Choose Faculty self-study or Program self-study and confirm the suggested setup.'),
 ('Writer → different reviewer','Agree what must be collected','Configure the required records and source periods. A different reviewer confirms the collection plan.'),
 ('Authors → record reviewers','Complete missing records','Prepare course files, data and evidence in Academic records. Another person reviews each required record.'),
 ('Study writers','Select reviewed versions and explain them','In Preparation checklist, select the exact source versions. Write Standards, Self-study sections and improvement plans.'),
 ('Writer → study reviewer','Submit and make a decision','Resolve readiness gaps. Submit from Reviews. A different eligible reviewer requests changes or chooses Approve & freeze revision.'),
 ('Permitted user + website','Generate and download the documents','In Publishing & backup, choose the report/format and Use approved snapshot only for final reports. Wait for success.')],done='A report and evidence package tied to the exact approved study version.',remember='Record approval is not final study approval. Updating a source does not silently change a study; select a newer reviewed version explicitly.',handoff='MISSING ITEM? → AUTHOR → RECORD REVIEWER → BACK TO STUDY PREPARATION',example_line='Annual program reports use the exact selected record/period and remain working layouts pending academic template acceptance.')
ACCOUNT=dict(id='everyone',title='Steps everyone uses',example='Sign-in, personal settings, notifications and help',purpose='Keep your own account usable and use reminders to return to the right piece of work.',scope='The same website serves all roles. Your memberships control the records/studies you can access.',start='Sign in → My work; use My account and Notifications in the header',steps=[
 ('Everyone','Sign in','Use the username and password provided for your account. An administrator must create the account first.'),
 ('Everyone','Check My work','Open your authored/assigned records, pending reviews, study responsibilities and deadlines.'),
 ('Everyone','Open Notifications','Read the event, follow Open to its record/study, and mark the notification as read when finished.'),
 ('Everyone','Set your preferences','In My account, update your names and email/reminder preferences. Use the header for the website language.'),
 ('Everyone','Change or recover your password','Use My account → Change password, or Forgot password? Recovery needs your registered email.'),
 ('Everyone → platform admin','Get help with missing access','Ask a platform administrator to check your membership. An assignment alone does not grant access.')],done='A usable personal account, clear task list and the right reminders for your responsibilities.',remember='Local email currently goes to a private development mailbox. The local developer/admin must help retrieve recovery instructions; external delivery is not configured by default.',handoff='NOTIFICATION → OPEN THE WORK → DO YOUR ROLE’S STEP → MARK AS READ',example_line='A password change keeps your current session but signs out other sessions. Deactivation requires a new sign-in even after reactivation.')

c=canvas.Canvas(str(OUT),pagesize=A4,pageCompression=1)
c.setTitle('Galala University QA Platform User Workflows');c.setAuthor('Galala University QA Platform')
checks=[]
def para(text,x,top,width,kind='body',max_height=100):
    value=Paragraph(text,styles[kind]);_,height=value.wrap(width,1000)
    if height>max_height:raise ValueError(f'Text exceeds allocated space: {text[:70]} ({height}>{max_height})')
    value.drawOn(c,x,top-height)
    if top-height<42:raise ValueError('Text falls below page content area')
    checks.append({'text':text[:65],'bottom':round(top-height,2),'right':round(x+width,2)})
    return height

def arrow(x1,y1,x2,y2,color=GREEN):
    from math import atan2,cos,sin,pi
    c.setStrokeColor(color);c.setFillColor(color);c.setLineWidth(1.1);c.line(x1,y1,x2,y2)
    a=atan2(y2-y1,x2-x1);p=c.beginPath();p.moveTo(x2,y2)
    p.lineTo(x2-5*cos(a-pi/6),y2-5*sin(a-pi/6));p.lineTo(x2-5*cos(a+pi/6),y2-5*sin(a+pi/6));p.close();c.drawPath(p,stroke=0,fill=1)

def frame(page,title,kicker,subtitle):
    c.bookmarkPage(str(page));c.addOutlineEntry(title,str(page),0,False)
    c.setFillColor(GREEN);c.rect(0,H-9,W,9,fill=1,stroke=0)
    c.setFont('GuideBold',9);c.drawString(M,H-35,'GALALA UNIVERSITY  /  QUALITY ASSURANCE')
    c.setFillColor(MUTED);c.setFont('Guide',8.5);c.drawRightString(W-M,H-35,'USER WORKFLOW GUIDE  •  24 OCT 2026')
    para(title,M,H-68,W-2*M,'title',65)
    para(subtitle,M,H-112,W-2*M,'body',45)
    c.setStrokeColor(LINE);c.line(M,43,W-M,43)
    c.setFillColor(MUTED);c.setFont('Guide',8);c.drawString(M,29,kicker);c.drawRightString(W-M,29,f'{page} / 10')
    c.linkRect('',str(1),(M,20,M+170,43),relative=0,thickness=0)

def note(x,top,width,title,text,fill=LIGHT):
    body=Paragraph(text,styles['small']);_,height=body.wrap(width-22,1000)
    total=height+48;c.setFillColor(fill);c.roundRect(x,top-total,width,total,7,fill=1,stroke=0)
    para(title,x+11,top-12,width-22,'head',38);para(text,x+11,top-36,width-22,'small',height+1)
    return total

def node(index,owner,title,text,top,width=MAIN,x=M):
    height=78
    c.setFillColor(BLUEPALE if 'website' in owner.lower() else PALE if '→' in owner else LIGHT)
    c.setStrokeColor(LINE);c.setLineWidth(.6);c.roundRect(x,top-height,width,height,7,fill=1,stroke=1)
    c.setFillColor(GREEN);c.circle(x+17,top-18,9,fill=1,stroke=0);c.setFillColor(colors.white);c.setFont('GuideBold',9);c.drawCentredString(x+17,top-21,str(index))
    c.setFillColor(MUTED);c.setFont('Guide',8.2);c.drawString(x+34,top-20,owner.replace('→','>'))
    para(title,x+12,top-32,width-24,'head',17)
    para(escape(text),x+12,top-49,width-24,'node',28)
    return top-height

def role_page(role,page):
    frame(page,role['title'],role['example'],role['purpose'])
    top=H-165;side_x=M+MAIN+GAP
    side_top=top
    for title,text in [('Who this may be',role['example']),('Where to start',role['start']),('Your access',role['scope']),('Remember',role['remember'])]:
        side_top-=note(side_x,side_top,SIDE,title,escape(text),PALE if title=='Remember' else LIGHT)+12
    if side_top<124:raise ValueError('Sidebar too long: '+role['id'])
    if role.get('branch'):
        for i,step in enumerate(role['steps'][:3],1):
            bottom=node(i,*step,top);arrow(M+MAIN/2,bottom-2,M+MAIN/2,bottom-15);top=bottom-18
        h=56;mid=M+MAIN/2
        c.setFillColor(PALE);c.setStrokeColor(GOLD);p=c.beginPath();p.moveTo(mid,top);p.lineTo(M+MAIN,top-h/2);p.lineTo(mid,top-h);p.lineTo(M,top-h/2);p.close();c.drawPath(p,stroke=1,fill=1)
        para('<b>Is the record complete?</b>',M+72,top-20,MAIN-144,'node',30)
        box_top=top-h-33;bw=(MAIN-12)/2
        for j,(label,title,text) in enumerate([('NO','Return for changes','Explain what is missing. The author corrects and resubmits.'),('YES','Approve record','Record is reviewed and ready for study selection.')]):
            x=M+j*(bw+12);arrow(mid,top-h-1,x+bw/2,box_top+2)
            c.setFillColor(GOLD if j==0 else GREEN);c.setFont('GuideBold',8.5);c.drawCentredString(x+bw/2,box_top+9,label)
            c.setFillColor(PALE if j==0 else LIGHT);c.roundRect(x,box_top-104,bw,104,7,fill=1,stroke=0)
            para(title,x+10,box_top-13,bw-20,'head',32);para(text,x+10,box_top-47,bw-20,'node',55)
        c.setStrokeColor(GREEN);c.setLineWidth(1.1)
        c.line(M,box_top-52,M-12,box_top-52);c.line(M-12,box_top-52,M-12,H-165-96-39)
        arrow(M-12,H-165-96-39,M,H-165-96-39)
        para('Returned work comes back to step 2 after the author resubmits.',M,box_top-120,MAIN,'small',32)
    else:
        for i,step in enumerate(role['steps'],1):
            bottom=node(i,*step,top)
            if i<len(role['steps']):arrow(M+MAIN/2,bottom-2,M+MAIN/2,bottom-10)
            top=bottom-13
    note(M,127,W-2*M,'What you finish with',escape(role['done']),BLUEPALE)
    c.showPage()

# Overview and role directory.
frame(1,'Who does what','Start here','Academic records are prepared throughout the year. A self-study selects reviewed records and explains what they show.')
para('Read the arrows from top to bottom',M,H-171,MAIN,'head',20)
top=H-191
for i,(owner,title,text) in enumerate([
 ('Platform administrator','Set up people and access','Create the accounts and faculty/program memberships.'),
 ('Authors','Prepare the academic records','Complete course files, data and supporting evidence.'),
 ('Independent reviewers','Check the records','Approve complete work or return it for corrections.'),
 ('Study writers and coordinators','Build the self-study','Select reviewed versions and complete the evaluation.'),
 ('Independent study reviewer','Approve the study','Check readiness and freeze the approved version.')],1):
    bottom=node(i,owner,title,text,top)
    if i<5:arrow(M+MAIN/2,bottom-2,M+MAIN/2,bottom-10)
    top=bottom-13
para('<b>Then:</b> permitted users generate/download reports; viewers read; action owners follow up improvements.',M,top-4,MAIN,'body',48)
x=M+MAIN+GAP;y=H-171
para('Find your role',x,y,SIDE,'head',20);y-=33
for idx,role in enumerate(ROLES,2):
    n=para(f'<b>{role["title"]}</b><br/>Page {idx}',x,y,SIDE,'small',40)
    c.linkRect('',str(idx),(x,y-n-5,x+SIDE,y+3),relative=0,thickness=0);y-=n+14
note(M,127,W-2*M,'Two important distinctions','A job title is not a permission. The five membership roles are Author, Reviewer, Program administrator, Faculty administrator and Viewer. Platform administrator and Superuser are separate privileges.',PALE)
c.showPage()
for page,role in enumerate(ROLES,2):role_page(role,page)
role_page(SHARED,9);role_page(ACCOUNT,10)
c.save()

# Editable counterpart: the same role data and unambiguous correction loops.
lines=['# Galala QA website user workflows','','Plain-language guide to the website as implemented on 24 October 2026. The diagrams show the recommended user journey, not a new set of permissions. No browser was opened.','','## Start here','','Prepare records during the academic year. Start a self-study whenever needed; complete missing records from its preparation checklist. Record approval and final study approval are different decisions.','','```mermaid','flowchart TD','  P["Platform administrator: set up accounts and access"] --> A["Author: prepare records and evidence"]','  A --> R{"Independent reviewer: complete?"}','  R -->|"Changes needed"| C["Author: correct and resubmit"]','  C --> R','  R -->|"Approved"| S["Study team: select reviewed records and write evaluation"]','  S --> T{"Independent study reviewer: ready?"}','  T -->|"Changes needed"| S','  T -->|"Approve"| F["Approved study version"]','  F --> D["Permitted users: generate and download reports"]','  F --> V["Viewer: read and monitor improvements"]','```','','## Match the person to a system role','','| System role | Typical person | Role guide |','| --- | --- | --- |']
for idx,r in enumerate(ROLES,2):lines.append(f'| {r["title"]} | {r["example"]} | PDF page {idx} |')
lines+=['','The examples are suggested role assignments. A dean, lecturer, committee member or external reader does not receive access just because of their job title. Students do not currently have a separate student workflow. People may hold multiple memberships, but independent-review rules still apply.','','Faculty/program administrators do not automatically manage platform accounts or memberships. They request those changes from a platform administrator. Platform administrators do not automatically receive every Django dashboard permission; superusers manage those separately.','','## Quick access comparison','','| Role | Read within access | Write academic content | Independently review/approve | Manage platform accounts/memberships | Grant global administrators |','| --- | --- | --- | --- | --- | --- |','| Author | Yes | Yes | No | No | No |','| Reviewer | Yes | No | Yes | No | No |','| Program administrator | Own program | Yes | Yes, if independent | No | No |','| Faculty administrator | Own faculty/programs | Yes | Yes, if independent | No | No |','| Viewer | Yes | No | No | No | No |','| Platform administrator | Platform-wide | Yes | Yes, if independent | Yes | No |','| Superuser | Platform-wide | Yes | Yes, if independent | Yes | Yes |','','Reading access also permits requesting/downloading accessible exports under the existing export rules. “Viewer” does not mean all export buttons are disabled. Approved-only study exports require a ready, approved study. Assignments do not grant access.']
for idx,r in enumerate(ROLES+[SHARED,ACCOUNT],2):
    lines += ['',f'## {r["title"]}','',f'**Purpose:** {r["purpose"]}',f'**Where to start:** {r["start"]}',f'**Access:** {r["scope"]}','','```mermaid','flowchart TD']
    if r.get('branch'):
        labels=[f'{s[0]}: {s[1]}' for s in r['steps'][:3]]
        for n,label in enumerate(labels):lines.append(f'  N{n}["{label}"]'+(f' --> N{n+1}' if n<len(labels)-1 else ' --> D{"Is the record complete?"}'))
        lines += ['  D -->|"No"| C["Reviewer: return with required changes"]','  C --> A["Author: correct and resubmit"]','  A --> N1','  D -->|"Yes"| Y["Reviewer: approve record"]','  Y --> S["Study team: may select the reviewed version"]']
    else:
        for n,step in enumerate(r['steps']):
            lines.append(f'  N{n}["{step[0]}: {step[1]}"]'+(f' --> N{n+1}' if n<len(r['steps'])-1 else ''))
        if r['id']=='author':lines += ['  N5 -->|"Returned"| N2','  N5 -->|"Approved"| E["Ready for document generation or study selection"]']
    lines += ['```','']
    for n,(owner,title,text) in enumerate(r['steps'],1):lines.append(f'{n}. **{title}** ({owner}). {text}')
    lines += ['',f'**What you finish with:** {r["done"]}',f'**Remember:** {r["remember"]}',f'**Example / practical note:** {r["example_line"]}']
lines += ['','## Plain-language terms','','| Website term | Meaning |','| --- | --- |','| Membership | The role a person has in a particular faculty or program. |','| Record workspace | The folder of records for a faculty/program, academic year and semester. |','| Evidence | A supporting file that backs up a statement or result. |','| Reviewed record | A version another authorized person has checked and approved. |','| Collection plan | The agreed list of records and reporting periods the study needs. |','| Readiness | The website’s check for missing requirements before final approval. |','| Approved snapshot | A preserved copy of the exact study version that was approved. |','| Export job | The website preparing a downloadable document. Wait until it succeeds. |','| Improvement action | A named person’s task to address a gap, with a deadline and follow-up. |','','## Common questions','','- **Where do I make a course file?** Academic records → choose the period → Course files → Create course file. You do not need a self-study first.','- **Where does a reviewer find pending work?** My work → Awaiting my review, or Academic records → Record reviews. Study decisions are under the study’s Reviews page.','- **Where do I write the study?** All studies → open the study → Preparation checklist, Standards and Self-study.','- **What if something is missing?** Use Create or complete a missing record, submit it for review, then return to study preparation and select the reviewed version.','- **Does editing an original update every study?** No. Select the newer reviewed version explicitly. Existing approved copies and exports retain their exact content.','- **How do I obtain the annual program report?** Create/review the annual report record under Academic data, select it for the program study, then choose Annual program report and the exact record/period in Publishing & backup. Its layout remains subject to academic acceptance.','- **Who changes my access?** A platform administrator. Study assignments do not replace memberships.','- **Where are recovery emails?** In the current local setup, a private development mailbox. Ask the local developer/admin for help; external delivery is not configured by default.','- **Does website approval mean accreditation?** No. It records an internal decision. University academic acceptance and external accreditation are separate.','','## Verification basis','','Written from current code and routes, including `backend/api/permissions.py`, `backend/apps/organizations/models.py`, `backend/api/views.py`, `backend/apps/records/views.py`, `backend/apps/publishing/views.py`, `frontend/src/features/platform/PlatformApp.tsx`, and the record/study/review/account screens. This guide does not claim browser acceptance. University integrations and production operations are excluded.','']
GUIDE.write_text('\n'.join(lines))
(ROOT/'tmp/pdfs/workflow-layout-checks.json').write_text(json.dumps({'pages':10,'text_blocks':checks},indent=2)+'\n')
print('Built 10-page user workflow guide and editable Mermaid workflows.')
