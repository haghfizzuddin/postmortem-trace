#!/bin/bash
# Cleanup script - removes all test/duplicate files
# BACKUP YOUR WORK BEFORE RUNNING THIS!

echo "🧹 Cleaning up duplicate and test files..."
echo "This will remove many files. Make sure you have a backup!"
echo "Press Ctrl+C to cancel, or Enter to continue..."
read

# Remove duplicate CLI files
echo "Removing duplicate CLI files..."
rm -f cli_v2.py
rm -f cli_v3.py
rm -f cli_patched.py
rm -f cli_v2_working.py

# Remove test files
echo "Removing test files..."
rm -f test_*.py
rm -f debug_*.py
rm -f demo_*.py
rm -f check_*.py
rm -f compare_*.py
rm -f analyze_*.py
rm -f trace_*.py
rm -f show_*.py
rm -f explain_*.py
rm -f find_*.py
rm -f fix_*.py
rm -f manual_*.py
rm -f migrate_*.py

# Remove shell scripts for tests
echo "Removing test shell scripts..."
rm -f run_debug*.sh
rm -f run_check*.sh
rm -f run_patched*.sh

# Remove analysis/comparison files
rm -f comparison_demo.py
rm -f quick_trace.py
rm -f arcadia_known_data.py
rm -f base_config_fix.py
rm -f contract_info_display.py
rm -f hack_patterns_reference.py

# Remove duplicate configs
echo "Removing duplicate configs..."
rm -f config_advanced.py
rm -f config_v2.py

# Remove duplicate utils
rm -f utils_v2.py
rm -f v2_improvements_summary.py

# Clean up core/v2 directory
echo "Cleaning up core/v2 directory..."
cd core/v2
rm -f professional_forensics_old.py
rm -f professional_forensics_enhanced.py
rm -f professional_forensics_fixed.py
rm -f professional_forensics_patched.py
rm -f professional_forensics_v3.py
rm -f blockchain_adapter_simple_old.py
rm -f cli_v2_updated.py
rm -f enhanced_forensics.py
rm -f patch_outgoing_flows.py
rm -f fund_flow_tracker.py
rm -f hack_pattern_detector.py
rm -f flash_loan_analyzer.py
rm -f enhanced_display.py
rm -f address_display.py
rm -f blockchain_adapter.py
rm -f blockchain_adapter_simple.py
cd ../..

# Remove documentation for old versions
echo "Removing old documentation..."
rm -f ENHANCED_V2_FEATURES.md
rm -f V1_VS_V2_LESSONS.md
rm -f RONIN_HACK_FIX.md
rm -f ASSET_DISTRIBUTION.md
rm -f BASE_SETUP_GUIDE.md
rm -f IMPLEMENTATION_PHASES.md
rm -f MVP_PLAN.md

echo "✅ Cleanup complete!"
echo ""
echo "Remaining files that matter:"
echo "- postmortem.py (main unified CLI)"
echo "- cli.py (original V1 - keep as backup)"
echo "- config.py (configuration)"
echo "- core/tracer.py (core tracing logic)"
echo "- utils/ (API and formatting utilities)"
echo "- requirements.txt"
echo "- README.md"
echo "- .env.example"

echo ""
echo "To use the unified version:"
echo "python postmortem.py trace --tx YOUR_TX_HASH"
