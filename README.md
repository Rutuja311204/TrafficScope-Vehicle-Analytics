# TrafficScope - Real-Time Vehicle Detection and Analytics System

Computer Vision Internship Assignment - Elansol Technologies

## Project Overview

TrafficScope is a vehicle detection, tracking, counting and analytics system using YOLO, NVIDIA DeepStream, PostgreSQL and React.

## Technology Stack

- Python 3.12
- NVIDIA DeepStream 7.1
- YOLOv8
- TensorRT
- NvDCF Tracker
- OpenCV
- FastAPI
- PostgreSQL 16
- MediaMTX
- React, Tailwind CSS and Recharts
- Docker Desktop

## Implemented Features

- GPU-based vehicle detection
- Vehicle classification
- Unique tracking IDs
- Vehicle colour detection
- Line-crossing vehicle counting
- Annotated MP4 output
- PostgreSQL event storage
- Analytics dashboard
- Video upload and processing
- RTSP publishing and connection

## System Requirements

- Windows 10/11
- Python 3.12
- Node.js
- Docker Desktop with WSL 2
- FFmpeg
- NVIDIA GPU for GPU processing

## Database Setup

Run from the project root:

```powershell
docker compose up -d postgres mediamtx
```

PostgreSQL port: 5434

MediaMTX port: 8554

## Backend Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
$env:DATABASE_URL="postgresql://vehicle:vehicle_local@127.0.0.1:5434/vehicles"
python -m uvicorn backend.main:app --port 8000
```

Backend API: http://localhost:8000

API Documentation: http://localhost:8000/docs

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Dashboard: http://localhost:5173

The dashboard upload uses the separate Python YOLO and ByteTrack pipeline. CUDA acceleration is available when compatible PyTorch CUDA packages are installed.

## DeepStream GPU Pipeline

The DeepStream pipeline was tested using Docker Desktop, WSL 2 and an NVIDIA GeForce RTX 4050 Laptop GPU.

Local Docker image:

```text
vehicle-analytics-deepstream:7.1-local
```

This image was created locally and is not included in the source-code package.

Required DeepStream assets:

- yolov8n.onnx
- labels.txt
- libnvdsinfer_custom_impl_Yolo.so
- infer.txt

Inside a configured DeepStream container, run:

```bash
cd /workspace/vehicle-analytics
export DATABASE_URL="postgresql://vehicle:vehicle_local@postgres:5432/vehicles"
python3 -m deepstream.pipeline file:///workspace/vehicle-analytics/traffic.mp4
```

The container must be connected to the PostgreSQL Docker network.

Output file:

```text
deepstream_output.mp4
```

The output includes bounding boxes, vehicle types, tracking IDs, colours, confidence scores and a counting line.

DeepStream crossing events are stored in PostgreSQL and displayed on the analytics dashboard.

## MediaMTX Streaming

Publish a local traffic video:

```powershell
ffmpeg -re -stream_loop -1 -i traffic.mp4 -an -c:v libx264 -f rtsp -rtsp_transport tcp rtsp://127.0.0.1:8554/traffic
```

RTSP publishing and connection were tested successfully. Full DeepStream RTSP inference remains unresolved due to a native segmentation fault.

## Testing Results

| Test | Result |
|---|---|
| Backend automated tests | 9/9 Passed |
| Frontend production build | Passed |
| CUDA GPU test | Passed |
| DeepStream MP4 detection | Passed |
| NvDCF tracking | Passed |
| Annotated MP4 output | Passed |
| Database integration | Passed |
| Analytics dashboard | Passed |
| RTSP connection | Passed |
| DeepStream live RTSP inference | Pending |

## Known Limitations

- DeepStream live RTSP inference requires further debugging.
- Colour detection uses an HSV-based heuristic.
- Detection and counting accuracy have not been formally benchmarked.
- Tracking ID changes may cause duplicate counts.
- Reprocessing the same video creates a separate counting job.
- DeepStream output is currently saved as a separate MP4 file.
- Output video currently uses a fixed frame rate of 24 FPS.
- The frontend build reports a bundle-size warning.
- The local Docker image is not a portable installation package.

## References and Licensing

- NVIDIA DeepStream: https://docs.nvidia.com/metropolis/deepstream/7.1/
- Ultralytics: https://github.com/ultralytics/ultralytics
- DeepStream YOLO: https://github.com/marcoslucianops/DeepStream-Yolo
- MediaMTX: https://github.com/bluenviron/mediamtx

Review third-party model, software and video licensing before redistribution.

This project is developed for local internship evaluation. No production deployment is included.