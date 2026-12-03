import numpy as np
import pytest
from backend.vision import colour,Counter
from fastapi.testclient import TestClient
from backend.main import app
@pytest.mark.parametrize('bgr,expected',[((0,0,255),'Red'),((255,0,0),'Blue'),((255,255,255),'White'),((0,0,0),'Black'),((120,120,120),'Grey'),((0,255,0),'Other')])
def test_colour(bgr,expected):
    assert colour(np.full((40,40,3),bgr,dtype=np.uint8))==expected

def test_crossing():
    c=Counter();assert c.update(1,20,50) is None;assert c.update(1,49,50) is None;assert c.update(1,70,50)=='Down';assert c.update(1,20,50) is None;assert c.update(2,70,50) is None;assert c.update(2,20,50)=='Up'

def test_api():
    client=TestClient(app);assert client.get('/api/health').json()=={'status':'ok'};assert client.get('/api/jobs/missing').status_code==404;assert client.post('/api/jobs',files={'file':('bad.txt',b'bad')}).status_code==400

def test_database_error(monkeypatch):
    from backend import db
    def fail(): raise RuntimeError('test failure')
    monkeypatch.setattr(db,'analytics',fail);assert TestClient(app).get('/api/analytics').status_code==503
