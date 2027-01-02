# Current APK defect regression

Run on the verification branch only, against the installed debug APK on the accelerated `vayu_api35` emulator:

```
python3 internal/a2-android-verification/tests/test_current_apk_defects.py
```

The checks require:

- Safety overlay controls reachable after scroll
- 130 percent text keeps Sandbox Armed and Open calendar unclipped
- Listening notification includes Stop
- Mic-off banner appears once

The current A2 debug APK is expected to fail these checks. A corrected APK should pass them. Product sources are not edited by this suite.
