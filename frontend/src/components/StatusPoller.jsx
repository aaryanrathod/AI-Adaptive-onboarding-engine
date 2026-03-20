import { useEffect, useRef } from "react";
import axios from "axios";

function StatusPoller({ jobId, onUpdate, intervalMs = 2500 }) {
  const timeoutRef = useRef(null);

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      if (!jobId || cancelled) {
        return;
      }

      try {
        const { data } = await axios.get(`/api/status/${jobId}`);
        if (cancelled) {
          return;
        }

        onUpdate(data);

        if (data.status === "processing") {
          timeoutRef.current = window.setTimeout(poll, intervalMs);
        }
      } catch (requestError) {
        if (cancelled) {
          return;
        }

        onUpdate({
          job_id: jobId,
          status: "failed",
          error:
            requestError?.response?.data?.detail ||
            requestError.message ||
            "Status polling failed.",
        });
      }
    }

    poll();

    return () => {
      cancelled = true;
      if (timeoutRef.current) {
        window.clearTimeout(timeoutRef.current);
      }
    };
  }, [jobId, onUpdate, intervalMs]);

  return <p className="helper-text">Polling every {Math.round(intervalMs / 1000)}s...</p>;
}

export default StatusPoller;
