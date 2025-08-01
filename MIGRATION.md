# Migration to Unified Version

## What Changed

We've consolidated all the different versions into ONE working tool: `postmortem.py`

## How to Use

Instead of the old commands:
```bash
# OLD
python cli.py trace --tx YOUR_TX
python cli_v2.py analyze --tx YOUR_TX
python cli_v2_working.py --tx YOUR_TX
```

Now use:
```bash
# NEW - One unified command
python postmortem.py trace --tx YOUR_TX
```

## Cleanup

To remove all the duplicate files, run:
```bash
chmod +x cleanup.sh
./cleanup.sh
```

⚠️ **WARNING**: This will delete many files. Make sure you have a backup!

## What Stays

After cleanup, you'll have:
- `postmortem.py` - The unified CLI
- `cli.py` - Original V1 (kept as backup)
- `config.py` - Configuration
- `core/tracer.py` - Core logic
- `utils/` - Utilities
- `requirements.txt` - Dependencies

## Why This Change

- Too many versions were confusing
- V2 had fake features that didn't work
- V1 logic works perfectly
- Now we have V1's functionality with cleaner code

The unified version:
✅ Traces funds correctly
✅ Shows full addresses
✅ No fake metrics
✅ Clean, maintainable code
