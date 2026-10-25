"""Bounded read-concurrency check against isolated localhost:18080, never production."""
import argparse,asyncio,json,time,statistics
from pathlib import Path
import httpx
from dotenv import dotenv_values
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--requests',type=int,default=200);parser.add_argument('--concurrency',type=int,default=8);parser.add_argument('--max-p95-ms',type=float,default=1500);args=parser.parse_args()
if not 1<=args.concurrency<=20 or not 20<=args.requests<=500:raise SystemExit('Use 1–20 concurrent readers and 20–500 total requests.')
async def main():
    values=dotenv_values(ROOT/'.env');base='http://127.0.0.1:18080';times=[];statuses=[]
    async with httpx.AsyncClient(base_url=base,timeout=30) as client:
        token=(await client.get('/api/v1/auth/csrf/')).json()['csrfToken']
        login=await client.post('/api/v1/auth/login/',json={'username':values['GALALA_ADMIN_USERNAME'],'password':values['GALALA_ADMIN_PASSWORD']},headers={'X-CSRFToken':token,'Origin':base});login.raise_for_status()
        semaphore=asyncio.Semaphore(args.concurrency)
        async def read(index):
            async with semaphore:
                start=time.perf_counter();response=await client.get(['/api/v1/health/','/api/v1/studies/','/api/v1/record-workspaces/','/api/v1/courses/'][index%4]);times.append((time.perf_counter()-start)*1000);statuses.append(response.status_code)
        start=time.perf_counter();await asyncio.gather(*(read(i) for i in range(args.requests)));elapsed=time.perf_counter()-start
    ordered=sorted(times);p95=ordered[min(len(ordered)-1,int(len(ordered)*.95))]
    result={'scope':'synthetic isolated local read load; not a university capacity certification','requests':args.requests,'concurrency':args.concurrency,'errors':sum(s!=200 for s in statuses),'p50_ms':round(statistics.median(times),2),'p95_ms':round(p95,2),'max_ms':round(max(times),2),'requests_per_second':round(args.requests/elapsed,2),'p95_limit_ms':args.max_p95_ms}
    out=ROOT/'var/verification/loadcheck.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    if result['errors'] or p95>args.max_p95_ms:raise SystemExit('Local load check failed. Inspect the measured errors and latency.')
asyncio.run(main())
