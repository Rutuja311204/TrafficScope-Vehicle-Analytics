import os, uuid, threading, subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from . import db
from .vision import Counter, colour, VEHICLES
import cv2
app=FastAPI(title='Vehicle Analytics')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['*'],allow_headers=['*'])
ROOT=Path(os.getenv('DATA_DIR','runtime')); ROOT.mkdir(exist_ok=True,parents=True)
app.mount('/media',StaticFiles(directory=ROOT),name='media')
jobs={}; lock=threading.Lock()
@app.get('/api/health')
def health(): return {'status':'ok'}
@app.get('/api/analytics')
def analytics():
    try: return db.analytics()
    except Exception as e: raise HTTPException(503,'Database unavailable') from e
@app.get('/api/jobs/{job}')
def status(job:str):
    if job not in jobs: raise HTTPException(404,'Unknown job')
    return jobs[job]

def process(job,path):
    with lock:
        jobs[job].update(status='processing'); cap=None; writer=None
        try:
            from ultralytics import YOLO
            model=YOLO(os.getenv('YOLO_MODEL','yolov8n.pt')); cap=cv2.VideoCapture(str(path))
            if not cap.isOpened(): raise ValueError('Cannot open video')
            w,h=int(cap.get(3)),int(cap.get(4)); fps=cap.get(5) or 25; total=cap.get(7); line=int(h*.6); counter=Counter(); frame_no=0
            raw=ROOT/f'{job}-raw.mp4'; writer=cv2.VideoWriter(str(raw),cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
            if not writer.isOpened(): raise RuntimeError('Video writer failed')
            while True:
                ok,frame=cap.read()
                if not ok: break
                result=model.track(frame,persist=True,classes=list(VEHICLES),conf=.35,tracker='bytetrack.yaml',verbose=False)[0]
                if result.boxes.id is not None:
                    for box in result.boxes:
                        x1,y1,x2,y2=map(int,box.xyxy[0].tolist()); tid=int(box.id.item()); kind=VEHICLES[int(box.cls.item())]; c=colour(frame[max(0,y1):max(0,y2),max(0,x1):max(0,x2)]); direction=counter.update(tid,(y1+y2)/2,line)
                        if direction: db.record(job,tid,kind,c,direction)
                        cv2.rectangle(frame,(x1,y1),(x2,y2),(255,190,40),2); cv2.putText(frame,f'{kind} #{tid} {c} {box.conf.item():.2f}',(x1,max(15,y1-5)),0,.5,(255,190,40),2)
                cv2.line(frame,(0,line),(w,line),(0,220,255),2); writer.write(frame); frame_no+=1
                jobs[job].update(progress=min(99,int(100*frame_no/max(total,1))),count=len(counter.counted))
            if not frame_no: raise ValueError('Empty video')
            writer.release(); writer=None; out=ROOT/f'{job}.mp4'; subprocess.run(['ffmpeg','-y','-i',str(raw),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True,capture_output=True); raw.unlink(); jobs[job].update(status='complete',progress=100,video=f'/media/{out.name}')
        except Exception as e: jobs[job].update(status='failed',error=str(e))
        finally:
            if cap: cap.release()
            if writer: writer.release()
@app.post('/api/jobs',status_code=202)
async def upload(file:UploadFile):
    if not (file.filename or '').lower().endswith('.mp4'): raise HTTPException(400,'MP4 required')
    job=uuid.uuid4().hex; path=ROOT/f'{job}-input.mp4'; size=0
    with path.open('wb') as f:
        while chunk:=await file.read(1024*1024):
            size+=len(chunk)
            if size>200*1024*1024: f.close(); path.unlink(); raise HTTPException(413,'Maximum 200 MB')
            f.write(chunk)
    jobs[job]={'status':'queued','progress':0,'count':0}; threading.Thread(target=process,args=(job,path),daemon=True).start(); return {'id':job}
