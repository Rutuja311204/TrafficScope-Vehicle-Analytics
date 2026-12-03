import cv2
import numpy as np

VEHICLES={2:'Car',3:'Motorcycle',5:'Bus',7:'Truck'}
def colour(image):
    if image.size == 0: return 'Other'
    h,w=image.shape[:2]; crop=image[h//4: max(h//4+1,3*h//4),w//4:max(w//4+1,3*w//4)]
    hsv=cv2.cvtColor(crop,cv2.COLOR_BGR2HSV); H,S,V=cv2.split(hsv)
    masks={'Black':V<55,'White':(S<45)&(V>190),'Grey':(S<65)&(V>=55)&(V<=190),'Red':((H<10)|(H>170))&(S>=65)&(V>=55),'Blue':(H>=95)&(H<=135)&(S>=65)&(V>=55)}
    scores={k:np.mean(v) for k,v in masks.items()}; scores['Other']=max(0,1-sum(scores.values())); return max(scores,key=scores.get)

class Counter:
    def __init__(self): self.sides={}; self.counted=set()
    def update(self, track_id,y,line):
        if abs(y-line)<5: return None
        side=1 if y>line else -1; previous=self.sides.get(track_id); self.sides[track_id]=side
        if previous is not None and previous!=side and track_id not in self.counted:
            self.counted.add(track_id); return 'Down' if side==1 else 'Up'
