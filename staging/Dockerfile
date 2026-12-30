FROM vayu-validation:925eeb4
COPY --chmod=0444 vayu_engine/tools/notes_store.py /usr/local/lib/python3.12/site-packages/vayu_engine/tools/notes_store.py
COPY --chmod=0444 vayu_engine/api/app.py /usr/local/lib/python3.12/site-packages/vayu_engine/api/app.py
COPY --chmod=0444 vayu_engine/api/access.py /usr/local/lib/python3.12/site-packages/vayu_engine/api/access.py
COPY --chmod=0444 vayu_engine/agent/orchestrator.py /usr/local/lib/python3.12/site-packages/vayu_engine/agent/orchestrator.py
COPY --chmod=0444 vayu_engine/models/checkpoints.py /usr/local/lib/python3.12/site-packages/vayu_engine/models/checkpoints.py
COPY --from=zones --chmod=0555 / /usr/local/lib/python3.12/site-packages/
