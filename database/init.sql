CREATE TABLE IF NOT EXISTS events (
 id BIGSERIAL PRIMARY KEY, job_id TEXT NOT NULL, tracking_id BIGINT NOT NULL,
 vehicle_type TEXT NOT NULL, colour TEXT NOT NULL, timestamp TIMESTAMPTZ NOT NULL DEFAULT now(),
 direction TEXT NOT NULL CHECK(direction IN ('Up','Down')), UNIQUE(job_id,tracking_id)
);
CREATE INDEX IF NOT EXISTS events_timestamp_idx ON events(timestamp);
