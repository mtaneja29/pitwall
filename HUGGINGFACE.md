# Deploying the PitWall backend to Hugging Face Spaces

The dynamic fallback backend (for races not precomputed to static JSON) runs
better on HF Spaces than Render's free tier: **16GB RAM** vs 512MB, faster
CPUs, and it only sleeps after 48h idle (vs 15 min). The static CDN layer
already handles the fast path; this is just the long tail.

## One-time setup (needs your Hugging Face account — I can't do this part)

1. Create a Space at https://huggingface.co/new-space
   - **SDK: Docker** (blank template)
   - Name it e.g. `pitwall-api`
2. In the new Space repo, add a `README.md` starting with this frontmatter so
   HF knows how to run it:
   ```
   ---
   title: PitWall API
   sdk: docker
   app_port: 7860
   ---
   ```
3. Copy `Dockerfile`, `main.py`, and `requirements.txt` from this repo into
   the Space repo (or point the Space at this GitHub repo). The Space builds
   from the `Dockerfile` here.
4. Wait for the build; the API is then live at
   `https://<your-username>-pitwall-api.hf.space`.

## Point the frontend's fallback at it

Once the Space URL exists, set it as the fallback backend — either:

- **Build-time:** set `VITE_API_URL=https://<your-username>-pitwall-api.hf.space`
  in the frontend's Render Static Site environment, or
- **Code default:** change the `API` constant in `frontend/src/api.js`.

The static precompute layer is unaffected — it serves from the CDN regardless
of which backend answers the fallback requests.

## Note on the disk cache

HF Spaces storage is ephemeral too, so `f1_cache/` resets on restart — the
first load of each race still pays the FastF1 parse cost, just far faster on
HF's hardware. The static precompute (`scripts/precompute.py`) is what makes
the featured races instant; HF only needs to be fast enough for the rest.
