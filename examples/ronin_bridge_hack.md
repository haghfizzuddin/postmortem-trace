# Example: Ronin Bridge Hack Analysis

This example shows how to analyze the Ronin Bridge hack using the DeFi Hack Forensics Toolkit.

## Quick Analysis

```bash
# Analyze the initial exploit transaction
python cli.py trace --tx 0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7 --chain eth

# Check for mixer usage
python cli.py check-mixer --address 0x098b716b8aaf21512996dc57eb0615e2383e2f96 --chain eth

# Generate full analysis
python cli.py analyze --name "Ronin Bridge Hack" --tx 0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7
```

## Key Findings

1. **Initial Exploit**: The attacker exploited the Ronin Bridge validator system
2. **Amount Stolen**: ~173,600 ETH and 25.5M USDC
3. **Mixer Usage**: Funds were later sent through Tornado Cash
4. **Current Status**: Some funds recovered, investigation ongoing

## Transaction List for Batch Analysis

Create a file `ronin_txs.txt`:
```
0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7
0xed2c72ef1a552ddaec6dd1f5cddf0b59a8f37f82bdda5257d9c7c37db7bb9b08
```

Then run:
```bash
python cli.py batch --file ronin_txs.txt --output ronin_batch_results.json
```
