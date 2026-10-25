from pathlib import Path
from html import escape
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/pdf/Galala_QA_Self_Study_Implementation_Plan.pdf'
OUT.parent.mkdir(parents=True, exist_ok=True)
for name, filename in [('Arial','Arial.ttf'),('Arial-Bold','Arial Bold.ttf'),('Arial-Italic','Arial Italic.ttf')]:
    pdfmetrics.registerFont(TTFont(name, '/System/Library/Fonts/Supplemental/'+filename))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial-Italic', boldItalic='Arial-Bold')

NAVY=colors.HexColor('#20344F'); TEAL=colors.HexColor('#147D78'); GOLD=colors.HexColor('#B27626')
INK=colors.HexColor('#253649'); MUTED=colors.HexColor('#526477'); LIGHT=colors.HexColor('#EEF3F6'); LINE=colors.HexColor('#D6E0E6')
W,H=A4; CW=W-92
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyPlan',fontName='Arial',fontSize=10,leading=14.2,textColor=INK,spaceAfter=9))
styles.add(ParagraphStyle(name='SmallPlan',parent=styles['BodyPlan'],fontSize=8.5,leading=11.8,spaceAfter=6))
styles.add(ParagraphStyle(name='TablePlan',parent=styles['BodyPlan'],fontSize=8.5,leading=11.6,spaceAfter=0))
styles.add(ParagraphStyle(name='TableHeadPlan',parent=styles['TablePlan'],fontName='Arial-Bold',textColor=colors.white))
styles.add(ParagraphStyle(name='TitlePlan',fontName='Arial-Bold',fontSize=24,leading=29,textColor=NAVY,spaceAfter=13))
styles.add(ParagraphStyle(name='SubPlan',fontName='Arial-Bold',fontSize=12,leading=16,textColor=TEAL,spaceBefore=6,spaceAfter=7))
styles.add(ParagraphStyle(name='KickerPlan',fontName='Arial-Bold',fontSize=9,leading=12,textColor=TEAL,spaceAfter=9))
styles.add(ParagraphStyle(name='CoverTitle',fontName='Arial-Bold',fontSize=35,leading=41,textColor=NAVY,spaceAfter=20))
styles.add(ParagraphStyle(name='DiagramPlan',fontName='Arial',fontSize=9,leading=12,textColor=INK,alignment=TA_CENTER))

story=[]; page_titles=[]
def p(text,kind='BodyPlan'): return Paragraph(text,styles[kind])
def add(text,kind='BodyPlan'): story.append(p(text,kind))
def h(text): add(text,'SubPlan')
def bullets(items):
    for item in items: add('&#8226; '+item)
def table(headers,rows,widths=None):
    widths=widths or [CW/len(headers)]*len(headers)
    data=[[p(escape(str(v)),'TableHeadPlan') for v in headers]]+[[p(str(v),'TablePlan') for v in row] for row in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),0.5,NAVY),('LINEBELOW',(0,1),(-1,-1),0.4,LINE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT])]))
    story.append(t);story.append(Spacer(1,10))
def note(title,text):
    t=Table([[p('<b>'+title+'</b><br/>'+text,'SmallPlan')]],colWidths=[CW])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),LIGHT),('BOX',(0,0),(-1,-1),0.5,LINE),('LEFTPADDING',(0,0),(-1,-1),12),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),11),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    story.append(t);story.append(Spacer(1,10))
def page(title,kicker):
    if page_titles: story.append(PageBreak())
    page_titles.append(title)
    add(kicker.upper(),'KickerPlan');add(title,'TitlePlan')

class Graph(Flowable):
    def __init__(self,nodes,edges,height):
        Flowable.__init__(self);self.width=CW;self.height=height;self.nodes=nodes;self.edges=edges
    def draw(self):
        c=self.canv
        for src,dst,label in self.edges:
            a=self.nodes[src];b=self.nodes[dst]
            ax,ay,aw,ah,*_=a;bx,by,bw,bh,*_=b
            if abs((ax+aw/2)-(bx+bw/2))<20:
                x1,y1=ax+aw/2,ay;x2,y2=bx+bw/2,by+bh
                pts=[(x1,y1),(x2,y2)]
            elif abs(ay-by)<15:
                if ax<bx: x1,y1=ax+aw,ay+ah/2;x2,y2=bx,by+bh/2
                else:x1,y1=ax,ay+ah/2;x2,y2=bx+bw,by+bh/2
                pts=[(x1,y1),(x2,y2)]
            else:
                x1,y1=ax+aw/2,ay;x2,y2=bx+bw/2,by+bh
                mid=(y1+y2)/2;pts=[(x1,y1),(x1,mid),(x2,mid),(x2,y2)]
            c.setStrokeColor(MUTED);c.setLineWidth(.8);path=c.beginPath();path.moveTo(*pts[0])
            for pt in pts[1:]:path.lineTo(*pt)
            c.drawPath(path)
            import math
            px,py=pts[-2];ex,ey=pts[-1];theta=math.atan2(ey-py,ex-px)
            c.setFillColor(MUTED);q=c.beginPath();q.moveTo(ex,ey)
            q.lineTo(ex-5*math.cos(theta-.45),ey-5*math.sin(theta-.45));q.lineTo(ex-5*math.cos(theta+.45),ey-5*math.sin(theta+.45));q.close();c.drawPath(q,fill=1,stroke=0)
            if label:
                c.setFont('Arial',8);c.setFillColor(MUTED);c.drawString((x1+x2)/2+5,(y1+y2)/2+3,label)
        for x,y,w,hh,text,kind in self.nodes.values():
            fill=LIGHT if kind!='gate' else colors.HexColor('#E5F3EE')
            if kind=='risk':fill=colors.HexColor('#FCF1DF')
            c.setFillColor(fill);c.setStrokeColor(LINE);c.roundRect(x,y,w,hh,6,fill=1,stroke=1)
            par=p(text,'DiagramPlan');_,ph=par.wrap(w-16,hh-10)
            if ph>hh-8:raise ValueError('Graph node overflow: '+text)
            par.drawOn(c,x+8,y+(hh-ph)/2)

class Gantt(Flowable):
    def __init__(self):Flowable.__init__(self);self.width=CW;self.height=205
    def draw(self):
        c=self.canv;left=156;unit=(CW-left)/20;top=181
        c.setFont('Arial',8);c.setFillColor(MUTED)
        for w in range(1,21):c.drawCentredString(left+(w-.5)*unit,top+11,str(w))
        rows=[('P0  Contain and repair',1,2),('P1  Identity and storage',3,6),('P2  Evidence and course files',7,10),('P3  Study, data and review',9,14),('P4  Dossier publishing',15,17),('P5  Pilot and release',18,20)]
        for i,(label,start,end) in enumerate(rows):
            y=top-24-i*26;c.setFont('Arial',9);c.setFillColor(INK);c.drawString(0,y+4,label)
            c.setFillColor(LIGHT);c.rect(left,y,CW-left,17,fill=1,stroke=0)
            c.setFillColor(TEAL if i%2 else NAVY);c.roundRect(left+(start-1)*unit,y,(end-start+1)*unit,17,3,fill=1,stroke=0)

# 01
page('','Implementation roadmap | Version 1.0 | 21 October 2026')
story.pop();story.append(Spacer(1,52))
add('Galala University<br/>Quality Assurance<br/>&amp; Self-Study Platform','CoverTitle')
add('Full working plan','SubPlan')
add('From the current course-file and evidence application to a secure, reviewable accreditation dossier and an approved self-study report.')
story.append(Spacer(1,26))
table(['Planning baseline','Delivery approach'],[['20 weeks, subject to discovery and staffing','Six phases with measurable acceptance gates'],['Program and institutional accreditation','Shared platform; separate studies and framework versions'],['Security + evidence integrity + reporting','Preserve useful course generators and source catalogs']],[CW*.44,CW*.56])
story.append(Spacer(1,19))
note('Document status','Implementation proposal for review. It does not claim that the proposed capabilities are already built, that academic evidence is complete, or that an accreditation submission has been approved.')
add('Prepared from the repository scan and workflow discussion of 21 October 2026. All schedule, capacity and service targets in this plan are estimates or proposed acceptance thresholds.','SmallPlan')

# 02
page('How to use this plan','Decision brief')
add('The immediate objective is to make evidence exports trustworthy. The final objective is to produce a complete, evidence-based self-study dossier with controlled access, independent review, approval and improvement follow-up.')
table(['Release gate','Required outcome'],[['G0 - Week 2','Reproduced security and export failures corrected; regression tests pass.'],['G1 - Week 6','Identity, scoped studies and durable storage demonstrated.'],['G2 - Week 10','Versioned evidence and course integration working; recovery rehearsed.'],['G3 - Week 14','A real pilot study can be authored, analyzed and reviewed.'],['G4 - Week 17','Arabic DOCX/PDF and scoped packages pass content and visual checks.'],['G5 - Week 20','Pilot owners approve release; restore, operations and rollback are ready.']],[112,CW-112])
h('Reading guide')
table(['Pages','Purpose'],[['3-7','Baseline, current/expected workflows, architecture and schedule'],['8-16','Implementation work: repair, storage, evidence, academics and study authoring'],['17-21','Evidence collection, approvals, improvement and publication'],['22-25','Tests, operating targets, rollout, staffing and decisions'],['26-28','Finding traceability, first ten working days and final release checklist']],[58,CW-58])
add('Use the acceptance checks to create tickets. Assign named owners at kickoff. Confirm academic templates and institutional policies before hard-coding required fields, evidence retention or rating scales.','SmallPlan')

# 03
page('Verified baseline and scope','What exists / what changes')
table(['Current capability','Observed boundary'],[['React + TypeScript; FastAPI','FastAPI serves the production frontend and generation endpoints.'],['Program catalog','7 standards, 34 indicators and 110 evidence requirements in the bundled framework.'],['Institutional catalog','12 standards, 54 indicators and 151 evidence requirements in the bundled framework.'],['Course-file generation','Six document types, a 13-folder ZIP and supporting uploads.'],['QA evidence packages','Indicator, standard and full-framework ZIP exports; evidence register DOCX.'],['Persistence','Browser-local QA blobs/metadata; one current course; no server database or authentication.'],['Validation baseline','29 backend tests and 30 frontend tests passed; frontend build passed in an isolated copy.']],[146,CW-146])
h('Included in this plan')
bullets(['Repair confirmed defects; implement access, persistence, evidence lifecycle, structured analysis, review and reliable export.','Support program and institutional studies through versioned framework definitions and separate study records.','Retain the existing course generation workflow, then connect its artifacts to the correct study requirements.'])
h('Boundaries')
add('No automatic regulator submission, accreditation guarantee, fabricated statistics or unattended approval. Full SIS/HR/finance integrations depend on separately confirmed access and data contracts; validated file import is the initial integration path. The plan is not an official university policy or a verified current NAQAAE template.','SmallPlan')
note('Verification limits','The scan did not inspect a live deployment or Git history. Tests used Python 3.10.9; Docker targets Python 3.13. The production image must be built and tested during P0.')

# 04
page('Current workflow','Implemented today')
nodes={
'open':(136,526,230,42,'Open app without login','normal'),
'qa':(0,450,237,49,'QA: choose framework, faculty,<br/>program and year','normal'),
'course':(266,450,237,49,'Course: select/import course<br/>and complete forms','normal'),
'qe':(0,362,237,60,'Narratives, notes and uploads<br/>Optional self-verification<br/>IndexedDB workspace','normal'),
'ce':(266,362,237,60,'CLOs, matrices, report and SIS import<br/>Course state: localStorage<br/>Supporting files: React memory','normal'),
'qo':(0,278,237,48,'Select indicator, standard<br/>or complete package','normal'),
'co':(266,278,237,48,'Request six DOCX outputs<br/>or course ZIP','normal'),
'api':(136,191,230,48,'FastAPI generates files in process<br/>No application resource controls','risk'),
'out':(136,111,230,48,'Download generated documents<br/>or evidence package','normal'),
'gap':(54,10,395,65,'Known gaps: unsafe static paths; false verification;<br/>missing/empty evidence; scope leakage; fragile local saves.<br/>No complete self-study, formal review or approval workflow.','risk')}
edges=[('open','qa',''),('open','course',''),('qa','qe',''),('course','ce',''),('qe','qo',''),('ce','co',''),('qo','api',''),('co','api',''),('api','out',''),('out','gap','')]
story.append(Graph(nodes,edges,578));story.append(Spacer(1,7))
add('Course-to-QA reuse currently requires manual generation/download/upload. A displayed completion or self-verification state is not an authenticated academic approval.','SmallPlan')

# 05
page('Expected workflow','Proposed end-to-end process')
nodes={
'start':(95,552,312,43,'1. Sign in; open a scoped study<br/>Program / faculty / year / cycle','normal'),
'scope':(95,487,312,43,'2. Confirm approved template and framework<br/>Assign standard owners and deadlines','normal'),
'inputs':(30,409,442,56,'3. Collect profile, course files, statistics and stakeholder feedback<br/>Upload evidence; validate, scan and version it<br/>Store durably and link it to requirements','normal'),
'ready':(95,341,312,43,'4. Preflight evidence, periods, hashes and applicability<br/>Return missing items to their owners','gate'),
'analysis':(30,263,442,56,'5. Analyze KPIs and CLO/PLO achievement<br/>Write findings, strengths and weaknesses with citations<br/>Build an improvement plan and self-study draft','normal'),
'review':(95,195,312,43,'6. Independent review and revision<br/>Resolve comments and record decisions','gate'),
'publish':(30,117,442,56,'7. Generate Arabic DOCX/PDF and check every file<br/>Obtain authorized approval; freeze the approved revision<br/>Validate selected-scope package and download','gate'),
'next':(95,49,312,43,'8. Track actions, assess impact and review feedback<br/>Start the next cycle with controlled rollover','normal')}
edges=[('start','scope',''),('scope','inputs',''),('inputs','ready',''),('ready','analysis',''),('analysis','review',''),('review','publish',''),('publish','next','')]
nodes={key:(x,y*.87,w,hh,text,kind) for key,(x,y,w,hh,text,kind) in nodes.items()}
story.append(Graph(nodes,edges,535))
note('Controls apply at every step','Server-side authorization, input limits, safe file handling, audit history, version checks, visible saves, backups, monitoring and regression tests. Failed checks return work for correction; draft export is visibly distinct from approved export.')

# 06
page('Target architecture','Proposed technical direction')
nodes={
'ui':(130,391,244,47,'React frontend<br/>Study dashboard, evidence, authoring and review','normal'),
'api':(130,302,244,54,'FastAPI application<br/>SSO/session, authorization, typed APIs<br/>Study and evidence domain services','gate'),
'db':(0,204,155,55,'PostgreSQL<br/>Metadata, versions, roles,<br/>citations and audit events','normal'),
'blob':(174,204,155,55,'Private object storage<br/>Originals and derivatives<br/>No public evidence URLs','normal'),
'queue':(348,204,155,55,'Durable job queue<br/>Bounded document/export<br/>and validation workers','normal'),
'worker':(260,101,243,55,'Isolated workers<br/>Scan, render, hash, package<br/>and clean temporary files','normal'),
'ops':(0,9,503,56,'Operating foundation<br/>Secret management, TLS, headers, CI, image scanning, logs,<br/>backup/restore, readiness checks and access monitoring','normal')}
edges=[('ui','api',''),('api','db',''),('api','blob',''),('api','queue',''),('queue','worker',''),('blob','worker',''),('worker','ops','')]
story.append(Graph(nodes,edges,455))
h('Architecture decisions to validate in P1')
bullets(['Keep one deployable API initially; run worker capacity separately so generation cannot block interactive requests.','Use S3-compatible private storage and PostgreSQL as proposed defaults. Confirm university hosting, location, backup and integration constraints before procurement.','Authorize every study, object and job request on the server. Short-lived download URLs are issued only after scope checks.'])
add('Avoid storing file bytes in the relational database or exposing internal object keys as authorization. Store checksums and references; link evidence through immutable evidence versions.','SmallPlan')

# 07
page('Delivery schedule and gates','20-week planning baseline')
add('T0 is the agreed kickoff after resources and access are available. Week numbers are relative; they are not committed calendar dates. P3 starts with template/data discovery in weeks 9-10, then expands after the evidence workstream completes.')
story.append(Gantt())
table(['Phase / owner','Work and dependency','Exit evidence'],[['P0 | W1-2\nEngineering + QA','Contain critical paths; fix export correctness; build actual image.','G0: exploit and corrupt-export regressions pass.'],['P1 | W3-6\nBackend + platform','SSO, scopes, database, storage, versioning; depends on IT decisions.','G1: two users/two programs remain isolated.'],['P2 | W7-10\nFull-stack + QA','Evidence workflow, migration, multi-course inventory and registration.','G2: real evidence round-trip and recovery pass.'],['P3 | W9-14\nFull-stack + domain','Structured data, study authoring, reviews and action planning.','G3: complete pilot draft reviewed.'],['P4 | W15-17\nEngineering + domain','Arabic DOCX/PDF, register, manifest and scoped export.','G4: approved revision exports consistently.'],['P5 | W18-20\nQA + domain + IT','Pilot, load/security checks, training, restore and release rehearsal.','G5: release checklist signed internally.']],[100,230,CW-330])
note('Estimate and capacity','Baseline assumes two full-stack engineers, one QA engineer from week 3, a 0.5 FTE academic QA lead and about 0.2 FTE platform support. Allow an 18-24 week range until P0 discovery; re-estimate at G0 and G2. Academic collection and university approvals can extend elapsed time.')

# 08
page('P0: stop unsafe and unreliable exports','Weeks 1-2 | Gate G0')
table(['Ticket','Implementation task','Acceptance check'],[['SEC-01','Replace unsafe SPA file fallback. Resolve paths and enforce dist-directory containment, including symlinks.','Encoded traversal, absolute paths and symlink escape cannot return an outside canary. Normal routes/assets still work.'],['EXP-01','Read each evidence upload once or rewind safely; verify archive entries against actual digests.','The same evidence linked to multiple indicators has identical non-empty bytes in every intended location.'],['EXP-02','Preflight canonical requirements and actual files. Stop silent omission and identify affected indicators.','Missing blob or upload blocks final export with an actionable validation error.'],['SEC-02','Filter scoped export data and uploads to the selected indicators and linked evidence versions.','A single-indicator ZIP contains no unrelated narrative, metadata or file.'],['INT-01','Add typed QA payload models; derive readiness server-side. Treat legacy self-verification as untrusted.','Forged timestamps, invented requirements and dangling evidence IDs cannot produce approved/verified output.'],['API-01','Handle model/JSON errors as 422; bound strings and collections; support Unicode download filenames.','Invalid shapes return 422; Arabic names produce successful downloads using an ASCII fallback and filename*.']],[60,220,CW-280])
h('Execution order')
add('Capture current failing cases first. Ship file-containment and scope fixes immediately in a controlled environment. Repair archive handling and validation next. Remove any implication that legacy self-verification is an authenticated approval. Keep draft generation available only with a clear draft state and access controls.')
note('G0 evidence','Run backend and frontend suites, targeted regressions and a production-image smoke test. Record the exact versions, result logs and generated sample packages. No repository repair is claimed by this planning document.')

# 09
page('P0: dependencies, upload and runtime controls','Security foundation')
table(['Ticket','Required work','Done when'],[['SEC-03','Audit the actual image; update FastAPI with compatible Starlette/python-multipart; lock Python transitives.','Exposed high/critical advisories are fixed or have a documented, approved usage-specific disposition.'],['SEC-04','Replace/vet the SIS workbook parser. Bound file size, rows and cells; parse in a worker with time limits.','Malformed or oversized workbooks cannot freeze the UI; known import fixtures still produce verified summaries.'],['SEC-05','Enforce request, file, aggregate-package, runtime, concurrency and per-user rate limits.','Excess input returns 413/429; jobs time out safely without blocking health or editing requests.'],['SEC-06','Validate signatures and MIME; quarantine/scan evidence; restrict active formats. Validate logos separately.','File extension spoofing is rejected; unscanned/rejected evidence cannot enter an approved package.'],['OPS-01','Use non-root image, npm ci and minimal runtime files; separate dev/extraction dependencies.','Image excludes student/source PDFs not needed at runtime; builds reproducibly and runs non-root.'],['OPS-02','Add CSP, frame protection, nosniff and referrer policy; configure TLS/HSTS at deployment.','Headers are verified on the deployed origin; CSP supports required app behavior.'],['OPS-03','Split liveness/readiness; fix catalog API documentation and add CI.','Missing required templates/frameworks fail readiness; CI checks both apps and the image.']],[60,220,CW-280])
add('Initial load-test configuration to confirm during discovery: 25 MB per file, 200 MB per package, at most two generation workers and a 120-second job budget. These are proposed starting limits, not measured infrastructure capacity. Make them configurable and tune against representative evidence.','SmallPlan')
note('Audit interpretation','The prior npm audit identified 25 affected packages, including development tools. Python audit results include aliases and temporary tooling. Do not treat advisory counts as counts of demonstrated application exploits; re-audit the deployed dependency graph and track reachability.')

# 10
page('P1: identity, studies and durable storage','Weeks 3-6 | Gate G1')
table(['Ticket','Deliverable','Acceptance check'],[['IAM-01','University OIDC/SAML integration through the confirmed provider; secure session handling and logout.','Unauthenticated requests fail; session expiry works; secrets remain server-side. Confirm CSRF defenses if cookies authorize mutations.'],['IAM-02','Roles and study membership: admin, coordinator, author, reviewer and approved read-only access.','Every endpoint and download checks program/study scope; cross-scope object IDs are rejected.'],['STU-01','Study inventory keyed by institution, program/faculty, year, cycle and framework version.','Two studies can use the same framework without sharing mutable responses or relabeling old evidence.'],['DAT-01','PostgreSQL migrations, transaction boundaries and object storage integration.','Metadata references only committed clean object versions; failed operations roll back or enter recoverable states.'],['DAT-02','Optimistic concurrency with revision tokens and explicit save states.','A stale edit cannot overwrite a newer revision silently; conflicts are shown with recovery options.'],['AUD-01','Server-generated audit events for changes, links, approvals, exports and access-sensitive operations.','Events record actor, study, action, version and time; authors cannot rewrite approval history.']],[60,220,CW-280])
h('Study lifecycle')
add('Draft -> collecting -> in review -> changes requested -> approved -> archived. A controlled amendment produces a new revision; it never silently mutates an approved snapshot. The university must confirm who is allowed to approve and archive a study.')
note('G1 demonstration','Create two studies and users with distinct memberships. Prove that changing the year/program creates or selects another study, that reload/cross-device access preserves data, and that cross-scope API and file access are denied.')

# 11
page('Domain model and API boundaries','Implementation contract')
table(['Entity','Minimum responsibilities'],[['Study / FrameworkVersion','Scope, year/cycle, approved source version, template version, state and membership.'],['StandardResponse / IndicatorResponse','Structured analysis, citations, requirement responses, applicability decisions and revisions.'],['Evidence / EvidenceVersion','Stable human-readable code; owner/issuer; dates; classification; scan state; object key; actual digest.'],['EvidenceLink / Citation','Many-to-many requirement links; exact version and page/section locator used in a narrative.'],['CourseFile / GeneratedArtifact','Course/year identity, input revision, template version and generated document digest.'],['MetricDefinition / Observation','Definition, unit, formula, period, numerator/denominator, baseline/target, actual and source.'],['Action / ImpactReview','Weakness/decision link, owner, due date, resources, target, progress, closure and measured impact.'],['Review / Approval / AuditEvent','Authenticated decisions tied to snapshots; append-only history and amendment references.'],['ExportJob / Manifest','Authorized scope, snapshot ID, build state, entry digests, expiry and download audit.']],[150,CW-150])
h('Proposed API groups')
add('<b>/api/studies</b> for inventory and versioned responses; <b>/evidence</b> for initiate/upload/finalize/version/link; <b>/courses</b> for course records and artifacts; <b>/metrics</b> and <b>/actions</b> for analysis; <b>/reviews</b> for decisions; <b>/exports</b> for asynchronous jobs and manifests. These are proposed contracts, not existing endpoints.')
bullets(['Use typed request/response schemas, pagination, idempotency for job creation and ETag/revision checks on mutations.','Resolve actor/scope from the authenticated session; never trust a client-provided approver or verified timestamp.','Persist UTC audit timestamps; display the user-selected institutional timezone consistently.'])
add('<b>Implementation map:</b> split backend/main.py into proposed routes, services and storage modules; extend backend/models; keep generators behind worker jobs. Replace browser-only QA persistence in frontend/src/context and utils with versioned API clients. Extend pages/types/tests; update Dockerfile, dependency locks and CI.','SmallPlan')

# 12
page('P2: evidence lifecycle and requirement semantics','Weeks 7-10 | Gate G2')
table(['Ticket','Working behavior','Acceptance check'],[['EVD-01','Upload -> quarantined -> scanned -> accepted/rejected -> linked -> superseded/archived.','Only accepted versions are eligible for final export; upload failures are visible and retryable.'],['EVD-02','Searchable evidence library with preview/download, owner, period, classification and approval metadata.','A user can find and link an existing authorized document without uploading a duplicate.'],['EVD-03','Enforce upload/form/hybrid/generated/link modes, required flags, repeatability and coverage periods.','An upload requirement cannot pass from notes alone; missing years and invalid generated artifacts are identified.'],['EVD-04','Stable evidence codes and immutable versions; safe deduplication of identical bytes.','Reuse preserves links and hashes; replacing a file creates a new version and identifies affected citations.'],['EVD-05','Explicit applicability decisions with justification and authorized reviewer acceptance.','Marking every item not applicable cannot bypass the final approval gate.'],['EVD-06','File integrity preflight on download/export; controlled orphan cleanup and safe deletion.','Referenced versions cannot be deleted accidentally; cleanup respects active jobs and retention rules.']],[60,220,CW-280])
h('Evidence integrity rules')
bullets(['Compute the authoritative checksum on the server. Client hashes may accelerate upload checks, but are not trusted proof.','Separate original files from previews, redacted copies and generated derivatives; preserve provenance for each.','Pin citations and approvals to versions. Superseding an approved source opens a review task; it does not rewrite historical approval.'])
note('G2 demonstration','Reuse one evidence version across indicators; generate scoped packages; replace the file; verify historical citations; recover the workspace and files from backup. The bytes, metadata and links must remain consistent.')

# 13
page('Migration and complete backup/restore','Preserve existing browser work')
table(['Step','Migration behavior'],[['1. Inventory','Detect localStorage course state, IndexedDB workspace records and blob IDs. Report counts, missing blobs and unsupported schema versions.'],['2. Protect','Create a downloadable, versioned backup containing metadata, original blobs and a hash manifest before changes. A JSON-only file is insufficient.'],['3. Map','Ask the authorized coordinator to map legacy work to the correct program, year and study. Preserve legacy IDs for reconciliation.'],['4. Import','Validate schema and checksums; upload via normal scan controls; make the import idempotent. Do not promote legacy verification to formal approval.'],['5. Reconcile','Compare records, original bytes, links and required periods. Show unresolved evidence as gaps with named owners.'],['6. Confirm','Have the coordinator review the imported study. Keep local originals until reconciliation and retention decisions are complete.']],[72,CW-72])
h('Backup/restore feature acceptance')
bullets(['Export and restore all metadata, evidence versions, artifacts and links into a clean authorized environment.','Detect corruption, missing objects and wrong framework/template versions before committing the restore.','Restore is previewable and idempotent; it cannot overwrite a newer approved study without an explicit controlled operation.','Handle browser quota denial, unsupported IndexedDB, interrupted uploads and unavailable network with visible recovery instructions.'])
note('Special recovery case','Supporting course uploads currently live only in React memory. Existing files are recoverable only if still present in the active session or available from the user/source. The migration must not imply that already lost files can be reconstructed.')
add('The server is the authoritative record after migration. If offline editing remains a requirement, specify a separate conflict/sync design and estimate it before adding that scope.','SmallPlan')

# 14
page('Course files and program-level academics','P2 integration + P3 analysis')
table(['Ticket','Deliverable','Acceptance check'],[['CRS-01','Multiple course records per study/program/year; preserve the existing six generators and per-document validation.','Switch courses without overwriting other work; regenerate from a stored input revision.'],['CRS-02','Persist supporting uploads and document artifacts; register generated outputs as evidence versions.','A generated course report can be linked directly to the intended study requirements.'],['CRS-03','Program specification and annual program report authoring with approved templates.','Reports aggregate only the selected program/cycle and cite validated academic inputs.'],['CRS-04','Program-wide curriculum-to-PLO mapping and coverage checks.','Identify missing mappings and unsupported claims; distinguish planned coverage from measured attainment.'],['CRS-05','CLO/PLO attainment aggregation from approved definitions and verified assessment inputs.','Recalculate a known fixture independently; preserve formula versions and exclude unapproved/duplicate records.'],['CRS-06','Bounded SIS import with mapping preview, row-error report and reconciliation before commit.','Coordinator confirms columns, grade scheme, cohort and totals; invalid input does not alter the study.']],[60,220,CW-280])
h('Academic controls')
bullets(['Keep catalog facts and manual overrides distinguishable. Record override reason, approver and source.','Do not convert a filled mapping or an uploaded report into a claim of achieved learning outcomes.','Remove hard-coded cohort assumptions when the approved course or program uses different assessment weights or grading rules.'])
note('Output lineage','Each generated artifact records course ID, study ID, source-data revision, generator/template version, timestamp and checksum. Regeneration creates a new artifact version and does not silently replace evidence used in a frozen study.')

# 15
page('Structured statistics, feedback and KPIs','P3 | Weeks 9-14')
table(['Dataset','Structured records and checks'],[['Students and graduates','Cohort, admission, progression, completion, withdrawal and employment data; clear period and denominator definitions.'],['Staffing and development','Appointments, qualifications, teaching load, program assignments and development participation; reconcile duplicates.'],['Resources and safety','Facilities, capacity, digital services, budgets, training and safety records; approved sources and coverage dates.'],['Stakeholder feedback','Instrument/version, respondent group, invited/responding counts, period, results, analysis and decisions.'],['Academic achievement','Assessment inputs, approved grading/attainment rules, CLO/PLO mappings, exclusions and aggregation method.']],[133,CW-133])
h('Metric contract')
add('Every KPI needs a stable code, definition, unit, formula version, responsible owner, reporting period, source, numerator/denominator where relevant, baseline, target, actual value, interpretation and a linked action when performance needs improvement.')
table(['Proposed example','Required qualification'],[['Survey response rate = responses / invited x 100','Define eligible invitations; avoid duplicate responses; show small samples.'],['Completion rate = completing cohort / eligible cohort x 100','Confirm cohort boundary, time window and exclusions with the academic owner.'],['Attainment against target','Use the program-approved method; do not infer attainment from grade averages alone.']],[215,CW-215])
note('No invented academic facts','Examples define data structures only. Targets, institutional results and interpretations must come from approved sources or named academic owners. Missing values remain explicit gaps, not zeros or generated text.')

# 16
page('Self-study builder and report structure','P3 | Main academic deliverable')
add('Implement a structured editor that assembles an evidence-based report from approved inputs. Confirm the university-approved template and current applicable framework before fixing the final section names, tables or assessment scale.')
table(['Proposed report section','Content to prepare'],[['Front matter','Title, institution/program, study period, framework/template version, preparation team and formal approvals.'],['Executive summary','Scope, major findings, key strengths, priority gaps and improvement commitments.'],['Profile and context','Mission, governance, program/faculty profile, academic structure and relevant context.'],['Methodology','Participants, data collection, self-evaluation method, evidence validation and limitations.'],['Standard evaluations','Indicator analyses supported by citations, quantitative results, strengths, weaknesses and justified judgments.'],['Integrated findings','Cross-standard issues, priorities, risk and the implications of stakeholder/academic results.'],['Improvement plan','Actions, owners, dates, resources, target KPIs and planned assessment of impact.'],['Evidence and appendices','Human-readable evidence register, supporting tables and approved attachments.']],[126,CW-126])
h('Reusable standard/indicator authoring template')
add('<b>Requirement</b> -> current practice -> verified evidence and period -> results/trends -> analysis and limitations -> strengths -> weaknesses -> justified judgment -> linked actions. Each citation points to an exact evidence version and a page/section when applicable.')
bullets(['Support Arabic RTL authoring and English where required; preserve headings, tables and citation semantics.','Provide completeness prompts and revision comparisons, without presenting an automated score as an accreditation decision.','Keep drafts editable; flag missing claims, data sources and unresolved comments before review.'])

# 17
page('Program evidence collection plan','Seven bundled standards | Owner assignments proposed')
add('Use the bundled requirement catalog as the initial collection inventory. These examples group evidence work; they do not replace the exact requirement list or establish a current official submission checklist.')
table(['Standard / proposed lead','Collect and analyze'],[['1. Mission and management\nProgram coordinator','Approved/published mission; review records; leadership selection/evaluation; public information; partnership evidence where applicable.'],['2. Program design\nCurriculum committee','Academic reference standards; approved program specification; curriculum balance and mappings; course specifications and approvals.'],['3. Teaching, learning and assessment\nTeaching and assessment leads','Delivery approaches; active learning; field training; assessment weights; blueprints; confidentiality/fairness; results analysis and feedback.'],['4. Students and graduates\nStudent affairs + alumni lead','Academic support; activities and careers; graduate contact and outcome data; documented analysis and follow-up.'],['5. Academic and supporting staff\nDepartment + HR liaison','Staff sufficiency and workloads; qualifications; fair selection; development; research/professional/community participation.'],['6. Resources and facilities\nResources + safety leads','Finance and allocations; teaching/training spaces; learning resources; safety and emergency records; digital infrastructure usage.'],['7. QA and evaluation\nAcademic QA lead','Feedback analysis; employer/graduate input; course and annual program reports; action plans and evidence of measured impact.']],[171,CW-171])
h('Collection workflow')
add('For every requirement, assign a responsible person and due date; record the source/version, coverage period and approval status; link actual evidence; assess sufficiency; return gaps for correction. Agree evidence periods with the academic QA lead rather than assuming every requirement needs the same number of years.')
note('Gate G3 academic check','All pilot indicators have a substantive draft or a clearly owned unresolved gap. No required document is treated as present merely because a note, file name or unverified evidence ID exists.')

# 18
page('Institutional evidence collection plan','Twelve bundled standards | Separate study scope')
add('Reuse the platform capabilities while keeping institutional and program studies separate. Shared evidence is linked through authorized versions; an institutional report must not accidentally inherit program-only narratives or approvals.')
table(['Standard','Proposed evidence lead and collection focus'],[['1. Strategic planning','Leadership/strategy: approved plan, environmental analysis, objectives, monitoring and outcomes.'],['2. Leadership and governance','Governance: structures, delegated responsibilities, policies, decisions and evaluation.'],['3. Quality management and development','QA unit: internal systems, self-evaluation, reviews, improvements and impact.'],['4. Academic and supporting staff','Academic departments/HR: sufficiency, qualifications, workload and development.'],['5. Administrative staff','Administration/HR: staffing, responsibilities, capability and performance.'],['6. Financial and physical resources','Finance/facilities: allocations, infrastructure, adequacy, maintenance and safety.'],['7. Academic standards and programs','Academic affairs: reference standards, program design, approvals and review.'],['8. Teaching and learning','Teaching/assessment: delivery, evaluation, learning outcomes and improvement.'],['9. Students and graduates','Student affairs/alumni: support, participation, progression and graduate follow-up.'],['10. Research and scientific activities','Research office: strategy, activity, outputs, support and evaluation.'],['11. Postgraduate studies','Postgraduate office: approved provision, supervision, progress and quality review.'],['12. Community engagement','Community office: partnerships, needs, activities, outcomes and impact.']],[175,CW-175])
note('Applicability is a decision','If a requirement does not apply, preserve the rationale and its authorized reviewer decision. Do not pre-mark entire standards as not applicable. Confirm the exact framework/template and evidence periods before collection.')

# 19
page('Review, approval and accountability','P3 | Server-enforced workflow')
table(['Role','Allowed responsibility','Restriction'],[['Administrator','Manage configuration and memberships.','Technical administration does not automatically confer academic approval.'],['Coordinator','Manage study scope, assignments and readiness; submit for review.','Cannot rewrite audit records or silently alter approved snapshots.'],['Author / standard owner','Edit assigned responses; link evidence; answer comments.','Cannot formally approve their own work when separation is required.'],['Reviewer','Evaluate assigned content, evidence and applicability; request changes.','Cannot change author content without a recorded revision.'],['Authorized approver','Approve a specific reviewed study snapshot under the institution policy.','Approval is invalidated or superseded through a controlled amendment.'],['External/read-only reviewer','View/download an explicitly permitted approved scope.','No edit access; no access to unrelated studies or confidential originals.']],[101,207,CW-308])
h('Decision record')
add('Record authenticated actor, role, scope, decision, rationale, timestamp, reviewed response/evidence revisions and the approved snapshot digest. Client-provided names and dates are display inputs only until confirmed through authenticated server actions.')
h('State transitions and revision safety')
add('Draft -> submitted -> in review -> changes requested or accepted -> approved snapshot -> archived. Any content or evidence change after approval creates an amendment/new revision, identifies affected approvals and preserves the original approved package.')
note('Acceptance demonstration','An author cannot self-promote a draft by changing a timestamp or payload. A reviewer sees exactly the revision being decided. Concurrent edits cause a conflict, and replacing cited evidence prompts reassessment.')

# 20
page('Improvement plan and impact follow-up','Close the quality cycle')
table(['Action field','Required meaning'],[['Origin','Specific weakness, review finding, KPI exception or stakeholder issue; link to indicator and evidence.'],['Commitment','Concrete deliverable and expected change; avoid vague actions such as improve quality.'],['Accountability','Named responsible owner, approving authority and collaborating unit.'],['Timing and resources','Start/due dates, dependencies, resource needs and agreed feasibility.'],['Success measure','Baseline, approved target, measurement method and expected observation period.'],['Progress and closure','Status, obstacles, supporting completion evidence and closure decision.'],['Impact review','Measured result, comparison with the baseline/target, interpretation and further action if ineffective.']],[122,CW-122])
h('Working loop')
add('Identify weakness -> prioritize -> approve action -> execute -> attach completion evidence -> measure impact -> close or revise -> carry unresolved items into the next study cycle. Completion and effectiveness are separate states.')
h('Dashboard behavior')
bullets(['Show overdue actions, unresolved findings and indicators waiting for review; do not equate a file count with quality.','Let the coordinator trace an action back to the narrative, original finding, KPI and responsible owner.','Carry actions forward with explicit source-cycle references; retain the prior cycle rather than changing its dates.'])
note('Acceptance check','Using a training-only action with clearly labeled sample values, demonstrate that an action can be complete but still await impact review. The live study must use real approved baselines and results.')

# 21
page('P4: publishing and validated packages','Weeks 15-17 | Gate G4')
table(['Ticket','Deliverable','Acceptance check'],[['PUB-01','Editable Arabic RTL DOCX and a matching PDF, generated from a pinned template and study snapshot.','Correct fonts, shaping, mixed-direction text, tables, page numbers and contents; visual review in supported viewers.'],['PUB-02','Evidence register and cross-references with stable codes, exact versions and meaningful locations.','Every citation resolves; register entries reconcile to the selected scope and actual files.'],['PUB-03','Draft vs approved packages; indicator, standard and full-study exports.','Partial exports contain only permitted relevant content; draft output cannot look approved.'],['PUB-04','Manifest with snapshot ID, framework/template/generator versions, paths, sizes and SHA-256 digests.','No missing, empty, duplicate-conflicting or hash-mismatched entries; approval ties to the frozen revision.'],['PUB-05','Asynchronous jobs with progress, safe retries, cancellation and expiry/cleanup.','Repeated job creation does not create inconsistent copies; failed jobs return actionable errors.']],[60,220,CW-280])
h('Proposed package contents')
add('01 Self-study DOCX/PDF; 02 evidence register; 03 numbered standard/indicator evidence; 04 statistics and KPIs; 05 improvement plan; 06 approval records; manifest.json. Exact names and required formats follow the confirmed university template.')
note('Conversion security and fidelity','If PDF conversion uses LibreOffice or a similar engine, isolate it with resource limits, disabled macros and restricted network access. Compare final Word/PDF pagination and content. A cryptographic manifest is integrity metadata, not a legal digital signature.')

# 22
page('Verification and acceptance matrix','Tests that protect the actual workflow')
table(['Test family','Required scenarios','Pass evidence'],[['Security isolation','Encoded paths, symlinks, object-ID scope changes, expired sessions, CSRF where relevant, unauthorized downloads.','No outside file returned; no cross-study data or mutation.'],['Upload safety','Oversized/spoofed/malicious files, scan errors, zip/format bombs and dangerous active formats.','Rejected or quarantined; bounded resources; actionable status.'],['Export integrity','Shared evidence, missing blobs, wrong hashes, scoped metadata, conflicting names and Unicode downloads.','Every entry matches the selected approved snapshot.'],['Workflow integrity','Forged verifiedAt, unsupported requirements, invalid applicability, stale revisions and post-approval changes.','No unearned readiness/approval; valid transitions only.'],['Persistence/recovery','Refresh, network interruption, quota denial, failed transactions, import retries, backup restore and concurrent edits.','No silent data loss; counts, bytes, links and versions reconcile.'],['Academic correctness','Known grading/attainment fixtures, denominator checks, duplicate cohorts, survey counts and missing inputs.','Independent expected calculations match; gaps remain visible.'],['Document fidelity','Arabic RTL, English/Arabic mixtures, long narratives/tables, contents, citations and 6 course outputs.','Rendered pages and native target viewers reviewed; no clipping or broken references.'],['Production behavior','Actual Python 3.13 image, dependency scan, job cancellation, readiness failure, representative concurrency.','Editing stays responsive; limits hold; health reflects readiness.']],[96,241,CW-337])
add('Keep the existing 29 backend and 30 frontend tests as a baseline, not a ceiling. Add focused regression tests for confirmed failures and browser journeys for author -> reviewer -> approval -> export -> restore. Store representative sanitized fixtures and package verification outputs in CI.','SmallPlan')
note('Release criterion','All required checks pass. No unresolved critical/high finding affecting confidentiality, evidence integrity or availability is accepted by default. Any exception needs a named owner, written rationale, compensating control and expiry under the institution policy.')

# 23
page('Operations, privacy and service targets','Proposed targets to validate')
table(['Area','Initial acceptance target / operating rule'],[['Interactive use','At least 20 concurrent pilot users; ordinary edits/list requests meet a proposed p95 of 1 second, excluding uploads and generation. Measure in the intended environment.'],['Generation','Bounded workers and queue depth; proposed p95 under 120 seconds for the agreed representative dossier. Reject requests above configured limits.'],['Backup and recovery','Proposed RPO: 24 hours; RTO: 4 hours. Back up database and object versions consistently; rehearse a full restore before release.'],['Observability','Structured job/request IDs, error rate, queue depth, scan failures, missing objects, quota use, export failures and backup/restore alerts.'],['Privacy and retention','Classify evidence, redact student identifiers when unnecessary, restrict originals, log sensitive access and agree retention/deletion policy with institutional owners.'],['Configuration and secrets','Managed secret storage; separate development/staging/production; least privilege for database/storage/queue; credential rotation procedure.'],['Release and rollback','Versioned images and migrations; staged deployment; compatibility checks; reversible release steps and documented rollback triggers.']],[114,CW-114])
h('Runbooks to produce')
bullets(['Failed export or scan; storage full; broken evidence reference; expired identity-provider access; dependency emergency.','Restore from backup; reconcile metadata and object versions; recover a failed migration; revoke a compromised session.','Who is on call, who owns academic corrections, who may authorize access and who approves incident communications.'])
add('Thresholds and policies above are proposals. Confirm infrastructure capacity, university privacy/retention requirements and operational support before launch; this document does not provide legal compliance certification.','SmallPlan')

# 24
page('P5: pilot, training and controlled release','Weeks 18-20 | Gate G5')
table(['Stage','Execution','Exit condition'],[['Pilot preparation','Select one program and a bounded institutional sample; appoint real authors/reviewers; agree training data vs live evidence.','Pilot scope, owners, required periods and template version confirmed.'],['End-to-end trial','Collect actual approved sources; migrate legacy records; author the draft; review; approve; export; restore.','All assigned journeys work; file/citation/KPI reconciliation passes.'],['Adversarial and load trial','Run security regressions and agreed representative concurrency/package tests in staging.','No gate-blocking defect; resource controls and monitoring demonstrated.'],['Training and handover','Provide role-based guides, evidence naming rules, review protocol, backup instructions and support contacts.','Coordinators and reviewers complete the workflow without engineering assistance.'],['Release rehearsal','Deploy versioned image; verify readiness, SSO, access scope, scans, worker jobs and backup alerts. Rehearse rollback.','Operations owner accepts runbooks and restore evidence.'],['Controlled rollout','Open a limited cohort, monitor failures and expand by readiness; retain a clear correction path.','Pilot owner and university IT approve operational release.']],[94,239,CW-333])
h('Rollback triggers')
add('Any cross-study disclosure, corrupt approved package, untraceable approval, failed restore or repeated loss of saved evidence pauses expansion. Disable affected export/write paths, preserve audit records, restore the last safe service state and reconcile affected study versions before resuming.')
note('Academic approval remains separate','A platform release does not approve a study or authorize external submission. The authorized academic body approves the dossier version using the institution process.')

# 25
page('People, risks and decisions','Delivery governance')
table(['Role / capacity assumption','Accountability'],[['2 full-stack engineers','Domain/API/storage, frontend workflows, generation and integration. Appoint one technical lead.'],['1 QA engineer from week 3','Regression coverage, browser journeys, package integrity, migration/restore and release checks.'],['Academic QA lead: 0.5 FTE','Template/framework decisions, evidence standards, pilot coordination and academic acceptance.'],['Platform/IT: about 0.2 FTE','SSO, hosting, secrets, storage, CI, backups and operating acceptance.'],['Standard owners + approvers','Supply and validate content; participate at named gates. Their availability is a schedule dependency.']],[171,CW-171])
table(['Decision / risk','Owner and required action'],[['Current template and framework uncertain','Academic QA lead: confirm scope/version at kickoff; do not infer official currency from catalog filenames.'],['SSO or hosting access delayed','University IT: resolve by end of week 2; adjust plan rather than bypassing access controls.'],['Missing or inconsistent evidence','Coordinator: maintain a gap register with source owners, dates and impact on readiness.'],['Arabic rendering/conversion complexity','Technical + academic leads: prototype representative tables and mixed text by week 6.'],['Capacity or scope exceeds baseline','Sponsor + technical lead: re-estimate at G0/G2; defer optional integrations, not integrity checks.']],[192,CW-192])
add('<b>Cost model:</b> agreed person-days x local day rates, plus hosting, managed database/storage, backups, conversion/scan capacity and identity integration. No currency estimate is asserted because rates, hosting and procurement choices are unknown.','SmallPlan')

# 26
page('Finding-to-delivery traceability','Coverage of the repository scan')
table(['Finding','Tickets / workstream','Verification gate'],[['S1 - arbitrary server-file read','SEC-01: safe static paths and containment','G0: traversal/canary tests'],['S2 - resource exhaustion','SEC-05 + worker architecture','G0 limits; G5 load trial'],['S3 - scope leakage','SEC-02 + PUB-03','G0 and G4 scoped-content checks'],['S4 - forged verification','INT-01 + IAM-02 + approval workflow','G0 rejection; G3 authenticated review'],['S5 - unsafe uploaded documents','SEC-06 + EVD-01','G2 quarantine and file validation'],['S6 - no identity/authorization/audit','IAM-01/02 + AUD-01','G1 scope matrix; G3 approval lineage'],['S7 - missing security headers','OPS-02','G0/staging header verification'],['S8 - runtime/build hardening','SEC-03 + OPS-01','G0 actual-image build and scan'],['B1 - empty reused evidence','EXP-01','G0 repeated-file hash checks'],['B2 - missing evidence/false readiness','EXP-02 + EVD-03/05 + PUB-04','G0 and G4 negative export cases'],['B3 - invalid input/Arabic filename 500','API-01 + PUB-01','G0 schema and Unicode tests'],['B4 - local loss and mixed study scopes','STU-01 + DAT-01/02 + migration','G1 isolation; G2 complete restore'],['B5 - misleading readiness/docs/no CI','OPS-03','G0 readiness and pipeline checks']],[166,195,CW-361])
add('Feature coverage: self-study builder (page 16); program/institutional collection (17-18); structured KPIs (15); multiple course files and program analysis (14); review/approval (19); impact tracking (20); evidence search/versioning (12); recovery (13/23); bilingual publishing (21); quality and rollout (22/24).','SmallPlan')
note('Dependency backlog','Attach the original machine-readable audits to internal tickets and regenerate them against the fixed image/lockfiles. Keep runtime, development-only and unreachable findings distinct; assign owners and review dates for remaining exceptions.')

# 27
page('First ten working days','Concrete kickoff sequence')
table(['Day','Engineering and QA','Academic / IT dependency'],[['1','Create an isolated working branch/checkpoint; reproduce confirmed failures; preserve sanitized fixtures.','Name sponsor, technical lead, QA lead and pilot coordinator.'],['2','Specify regressions for traversal, shared evidence, missing files, scope leakage and forged verification.','Confirm program vs institutional pilot and collect the official current template.'],['3','Implement SEC-01 and SEC-02; verify normal app routes and selected-scope exports.','Confirm data classification and who may access the pilot.'],['4','Implement EXP-01 and EXP-02; add digest/content package checks.','Identify real evidence examples and required reporting periods.'],['5','Implement INT-01 and API-01; distinguish draft output from approval.','Agree approval roles and applicability decisions.'],['6','Upgrade compatible dependencies; address SIS parser; split runtime/dev packages.','University IT supplies SSO and staging integration requirements.'],['7','Implement body/file/package limits, bounded jobs and upload validation controls.','Confirm initial file formats, operational limits and hosting constraints.'],['8','Harden Docker/static headers; add CI, liveness/readiness and image smoke tests.','Confirm database/storage/backup ownership and location.'],['9','Run the actual target image and negative tests; inspect representative output and Arabic filenames.','Academic reviewer checks that repaired exports still meet intended document needs.'],['10','Close G0 review; demonstrate fixes; re-estimate foundation and reporting work.','Sponsor/QA/IT confirm next gate, owners and unresolved decisions.']],[35,281,CW-316])
note('Definition of done for every ticket','Code reviewed; meaningful acceptance tests pass; authorization and error paths checked; migration/rollback addressed when relevant; user-facing behavior documented; demonstration and evidence attached. Do not mark work complete from code presence alone.')

# 28
page('Release checklist and reference basis','Final review record')
table(['Gate question','Required release evidence'],[['Secure?','No outside-file read or cross-study leakage; scope/session/headers/limits validated; exposed dependency issues resolved or formally dispositioned.'],['Durable?','Saves are visible and versioned; complete backup/restore succeeds; legacy counts, files and links reconcile.'],['Academically grounded?','Current template/framework confirmed; required evidence and periods validated; metrics trace to approved sources.'],['Reviewable?','Comments resolved; reviewer and approver actions authenticated; approved snapshot cannot mutate silently.'],['Exportable?','Arabic DOCX/PDF visually checked; citations resolve; scoped package and manifest match every actual file.'],['Operable?','Pilot accepted; monitoring, ownership, training, restore and rollback evidence handed over.']],[91,CW-91])
h('Reference basis and limitations')
add('Primary project sources: README.md; backend/main.py; backend/models/course_data.py; Dockerfile; requirements.txt; frontend/package.json and lockfile; QAWorkspaceContext, qaStorage, quality types and API utilities; framework JSON catalogs; generators and tests. Finding IDs S1-S8 and B1-B5 refer to the repository scan of 21 October 2026.','SmallPlan')
add('External technical references used in that scan:<br/><link href="https://github.com/Kludex/python-multipart/security/advisories/GHSA-59g5-xgcq-4qw3" color="#147D78">python-multipart maintainer advisory: GHSA-59g5-xgcq-4qw3</link><br/><link href="https://github.com/Kludex/starlette/security/advisories/GHSA-2c2j-9gv5-cj73" color="#147D78">Starlette maintainer advisory: GHSA-2c2j-9gv5-cj73</link>','SmallPlan')
add('Academic context: the NAQAAE-authored self-evaluation/self-study guide hosted by Ain Shams University is dated July 2015. It supports the general evidence-based evaluation and improvement approach; it is not asserted to be the current applicable submission template.<br/><link href="https://qaac.asu.edu.eg/storage/uploads/mediacenter/2025/5tE4FisTTeBufWIl.pdf" color="#147D78">NAQAAE guide - Ain Shams University mirror</link>','SmallPlan')
note('Next concrete milestone','Approve the planning assumptions, assign named owners and execute the ten-day G0 sequence. Implementation, deployment and academic submission are separate actions; this PDF authorizes or claims none of them by itself.')

TOTAL=len(page_titles)
assert TOTAL==28,TOTAL
class PlanCanvas(canvas.Canvas):
    def showPage(self):
        super().showPage()
def footer(c,doc):
    n=doc.page;c.saveState()
    c.bookmarkPage(f'page-{n}')
    c.addOutlineEntry(page_titles[n-1] or 'Cover',f'page-{n}',level=0,closed=False)
    c.setStrokeColor(LINE);c.setLineWidth(.5);c.line(46,43,W-46,43)
    c.setFont('Arial',8);c.setFillColor(MUTED);c.drawString(46,29,'GALALA QA  /  IMPLEMENTATION PLAN  /  PROPOSED')
    c.drawRightString(W-46,29,f'{n:02d} / {TOTAL}')
    if n>1:
        c.setFont('Arial',8);c.drawString(46,H-29,'21 OCTOBER 2026  |  VERSION 1.0')
        c.setStrokeColor(TEAL);c.setLineWidth(2);c.line(46,H-41,84,H-41)
    c.restoreState()

doc=SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=46,leftMargin=46,topMargin=58,bottomMargin=57,title='Galala QA and Self-Study Platform - Full Implementation Plan',author='Prepared for project planning',subject='Security remediation, evidence governance and self-study delivery roadmap',pageCompression=1)
doc.build(story,onFirstPage=footer,onLaterPages=footer,canvasmaker=PlanCanvas)
print(OUT)
Path(ROOT/'tmp/pdfs/plan_page_titles.json').write_text(json.dumps(page_titles,indent=2))
