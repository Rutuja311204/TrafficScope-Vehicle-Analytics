"""DeepStream 7.1 Python bindings, run on Linux NVIDIA host. RTSP or MP4 input."""
import argparse, uuid, sys
from pathlib import Path
import gi
gi.require_version('Gst','1.0')
gi.require_version('GstVideo', '1.0')
from gi.repository import Gst, GLib, GstVideo
import pyds
import numpy as np
import cv2
from backend.vision import Counter, colour, VEHICLES
from backend.db import record

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('uri'); parser.add_argument('--job',default=uuid.uuid4().hex); parser.add_argument('--infer',default='deepstream/infer.txt'); parser.add_argument('--tracker-config',default='/opt/nvidia/deepstream/deepstream/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml'); args=parser.parse_args()
    Gst.init(None); loop=GLib.MainLoop(); counter=Counter(); failure=[]; writer=None
    pipeline=Gst.parse_launch('uridecodebin name=source ! queue ! nvvideoconvert ! video/x-raw(memory:NVMM),format=NV12 ! mux.sink_0 nvstreammux name=mux batch-size=1 width=1280 height=720 batched-push-timeout=40000 ! nvinfer name=infer ! nvtracker name=tracker ! nvvideoconvert ! video/x-raw,format=BGR ! identity name=osd ! fakesink sync=false')
    pipeline.get_by_name('source').set_property('uri',args.uri); pipeline.get_by_name('infer').set_property('config-file-path',str(Path(args.infer).resolve())); tracker=pipeline.get_by_name('tracker'); tracker.set_property('ll-lib-file','/opt/nvidia/deepstream/deepstream/lib/libnvds_nvmultiobjecttracker.so'); tracker.set_property('ll-config-file',args.tracker_config); tracker.set_property('tracker-width',640); tracker.set_property('tracker-height',384)
    def probe(pad,info):
        nonlocal writer
        try:
            buf=info.get_buffer(); batch=pyds.gst_buffer_get_nvds_batch_meta(hash(buf)); frames=batch.frame_meta_list
            while frames:
                f=pyds.NvDsFrameMeta.cast(frames.data); caps=pad.get_current_caps()
                vi=GstVideo.VideoInfo.new_from_caps(caps)
                ok,mapped=buf.map(Gst.MapFlags.READ)
                if not ok:
                    raise RuntimeError('Frame mapping failed')
                try:
                    image=np.ndarray(
                        (vi.height,vi.width,3),
                        dtype=np.uint8,
                        buffer=mapped.data,
                        offset=vi.offset[0],
                        strides=(vi.stride[0],3,1)
                    ).copy()
                finally:
                    buf.unmap(mapped); objects=f.obj_meta_list; line=int(image.shape[0]*.6)
                while objects:
                    o=pyds.NvDsObjectMeta.cast(objects.data); r=o.rect_params
                    if o.class_id in VEHICLES and o.object_id!=18446744073709551615:
                        x,y=max(0,int(r.left)),max(0,int(r.top)); x2,y2=int(r.left+r.width),int(r.top+r.height); c=colour(image[y:y2,x:x2]); direction=counter.update(o.object_id,r.top+r.height/2,line); kind=VEHICLES[o.class_id]
                        print(f'Detected: {kind} | Track ID: {o.object_id} | Colour: {c}', flush=True)
                        if direction:
                            record(args.job,o.object_id,kind,c,direction)
                            print(f'Crossing: {kind} | {direction}', flush=True)
                        label=f'{kind} #{o.object_id} {c} {o.confidence:.2f}'
                        o.text_params.display_text=label
                        cv2.rectangle(image,(x,y),(x2,y2),(255,100,0),2)
                        cv2.putText(image,label,(x,max(20,y-8)),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,255),2)
                    else: r.border_width=0; o.text_params.display_text=''
                    try: objects=objects.next
                    except StopIteration: break
                display=pyds.nvds_acquire_display_meta_from_pool(batch); display.num_lines=1; l=display.line_params[0]; l.x1=0;l.x2=image.shape[1]-1;l.y1=line;l.y2=line;l.line_width=3;l.line_color.set(1,1,0,1);pyds.nvds_add_display_meta_to_frame(f,display)
                cv2.line(image,(0,line),(image.shape[1]-1,line),(0,255,255),3)
                if writer is None:
                    writer=cv2.VideoWriter('deepstream_output.mp4',cv2.VideoWriter_fourcc(*'mp4v'),24,(image.shape[1],image.shape[0]))
                    if not writer.isOpened():
                        raise RuntimeError('Video writer failed')
                writer.write(image)
                try: frames=frames.next
                except StopIteration: break
        except Exception as e: failure.append(str(e)); loop.quit()
        return Gst.PadProbeReturn.OK
    pipeline.get_by_name('osd').get_static_pad('sink').add_probe(Gst.PadProbeType.BUFFER,probe)
    bus=pipeline.get_bus();bus.add_signal_watch()
    def message(bus,msg):
        if msg.type==Gst.MessageType.ERROR: failure.append(str(msg.parse_error()));loop.quit()
        elif msg.type==Gst.MessageType.EOS: loop.quit()
    bus.connect('message',message);pipeline.set_state(Gst.State.PLAYING)
    try: loop.run()
    finally:
        pipeline.set_state(Gst.State.NULL)
        if writer is not None:
            writer.release()
            print('Output saved: deepstream_output.mp4')
    if failure: raise RuntimeError(failure[0])
if __name__=='__main__': main()
