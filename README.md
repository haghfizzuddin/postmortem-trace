# 🔍 Postmortem Trace - DeFi Hack Forensics Tool

A blockchain forensics tool for tracing stolen funds in DeFi hacks. Follow the money through complex transaction paths with complete transparency.

## 🎯 What It Does

Traces cryptocurrency flows from hack transactions, showing:
- **Complete fund flow** - Every transaction from the initial hack
- **Internal transactions** - Contract interactions often missed
- **Token transfers** - All ERC20 movements
- **Full addresses** - Complete addresses, no truncation
- **Multi-depth analysis** - Configurable trace depth

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/haghfizzuddin/postmortem-trace.git
cd postmortem-trace

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Usage

```bash
# Basic trace
python postmortem.py trace --tx 0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7

# Specify chain and depth
python postmortem.py trace --tx YOUR_TX_HASH --chain eth --depth 10

# Save results
python postmortem.py trace --tx YOUR_TX_HASH --output results.json

# Quick transaction check
python postmortem.py check --tx YOUR_TX_HASH
```

## 📊 Example Output

```
🔍 Starting transaction trace...
Transaction: 0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7
Chain: eth
Max depth: 10

💰 Fund Flow Analysis
Initial Transaction: 0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7

💰 INITIAL TRANSACTION (Depth 0)
   0x1a2a1c938ce3ec39b6d47113c7955baa9dd454f2 → 0x098b716b8aaf21512996dc57eb0615e2383e2f96
   Value: 173,600.0000 ETH

└─ DEPTH 1 (4 transactions from 1 addresses)
  📤 0x1a2a1c938ce3ec39b6d47113c7955baa9dd454f2 is sending 4 transactions:
    💸→ 0x098b716b8aaf21512996dc57eb0615e2383e2f96 173,600.0000 ETH
      📞 Internal TX
    💸→ 0x098b716b8aaf21512996dc57eb0615e2383e2f96 25,000.0000 USDC
      🪙 USDC
    ...

📊 Summary:
Total transactions: 847
Unique addresses: 185
Total ETH moved: 176,506.9824
High-value transactions (>100 ETH): 219
Token transfers: 512
```

## 🛠️ Supported Chains

- **Ethereum** (`eth`)
- **Binance Smart Chain** (`bsc`)
- **Polygon** (`polygon`)
- **Base** (`base`)

## 🔑 API Configuration

Create `.env` file with your API keys:

```env
# Required
ETHERSCAN_API_KEY=your_key_here

# Optional for other chains
BSCSCAN_API_KEY=your_key_here
POLYGONSCAN_API_KEY=your_key_here
BASESCAN_API_KEY=your_key_here
```

Get free API keys from:
- [Etherscan](https://etherscan.io/apis)
- [BscScan](https://bscscan.com/apis)
- [PolygonScan](https://polygonscan.com/apis)
- [BaseScan](https://basescan.org/apis)

## 📁 Project Structure

```
postmortem-trace/
├── postmortem.py         # Main CLI (unified version)
├── config.py             # Configuration
├── requirements.txt      # Dependencies
├── .env.example         # Environment template
├── core/
│   ├── tracer.py        # Core tracing logic
│   └── v2/              # V2 modules (being phased out)
└── utils/
    ├── __init__.py
    ├── blockchain_api.py # API interactions
    ├── formatters.py    # Output formatting
    └── known_hacks.py   # Known hack database
```

## 💡 Commands

### `trace`
Main command to trace fund flows from a transaction.

**Options:**
- `--tx` (required): Transaction hash to trace
- `--chain`: Blockchain (default: eth)
- `--depth`: Maximum trace depth (default: 10)
- `--output`: Save results to JSON file

### `check`
Quick check to view basic transaction details.

**Options:**
- `--tx` (required): Transaction hash
- `--chain`: Blockchain (default: eth)

### `version`
Display version and feature information.

## 🚨 Notes

This tool:
- **Shows facts** - Where funds actually went
- **Traces deeply** - Follows money through multiple hops
- **Includes everything** - Internal TXs, tokens, etc.

This tool does NOT:
- Make predictions about future movements
- Calculate arbitrary "risk scores"
- Promise recovery possibilities
- Provide legal or financial advice

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch
3. Keep it simple and focused
4. Submit a pull request

## ⚖️ License

MIT License - see LICENSE file

## 🙏 Acknowledgments

Built for the DeFi security community to help trace stolen funds effectively.

---

**Remember**: This is a forensics tool. It shows what happened, not what might happen.
