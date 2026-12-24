# visuals2d

This package defines the new story-directed 2D production contract.

- `character_bible.json` locks the recurring host's visual identity and required animation coverage.
- `manifest.py` validates shot manifests before rendering.
- `../docs/RECURRING_2D_VISUAL_SYSTEM.md` explains the target art direction and production pipeline.

The current legacy renderer remains available. This package is a new path and must not silently replace production rendering until a rendered proof-of-concept passes the visual QA gate.

Run validation:

```powershell
python -m visuals2d.manifest path\to\shot_manifest.json
```

A valid manifest is only a structural pass. A human must still inspect the rendered frames for artwork quality, host identity, expression, motion, and scene relevance.
