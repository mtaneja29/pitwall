# Hugging Face Spaces (Docker SDK) deployment for the PitWall backend — the
# dynamic fallback for races that aren't precomputed to static JSON.
# HF gives 16GB RAM and faster CPUs than Render's free tier, and routes
# traffic to port 7860. See HUGGINGFACE.md for the one-time Space setup.
#
# Render's own backend build ignores this file; it only matters to HF.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .

# main.py reads PORT (defaults to 8000); HF expects the app on 7860.
ENV PORT=7860
EXPOSE 7860
CMD ["python", "main.py"]
