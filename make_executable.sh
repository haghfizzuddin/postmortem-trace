#!/bin/bash
# Make v2 files executable
chmod +x cli_v2.py
chmod +x test_v2.py
chmod +x comparison_demo.py
chmod +x migrate_to_v2.py

echo "✅ Files made executable"
echo ""
echo "You can now run:"
echo "  ./test_v2.py          - Test the setup"
echo "  ./comparison_demo.py  - See old vs new comparison"
echo "  ./cli_v2.py analyze --tx <hash> --chain eth  - Run analysis"
