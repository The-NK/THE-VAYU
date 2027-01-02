# Restart load

The restart check creates one pending confirmation, lists tasks eight times, then restarts the service.

The recorded results stay separate:

- time to first usable input: `/health` after restart
- time to a reconciled receipt: task readback after restart
- duplicate effects: the pending task stays one task and the delivery counter stays zero

This is a bounded local load. It is not a native or staging load test.
