# Example: Analyzing Tornado Cash Usage

This example demonstrates how to detect and analyze Tornado Cash usage in hack incidents.

## Common Tornado Cash Addresses

### Ethereum Mainnet
- 0.1 ETH: `0x12D66f87A04A9E220743712cE6d9bB1B5616B8Fc`
- 1 ETH: `0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936`
- 10 ETH: `0x910Cbd523D972eb0a6f4cAe4618aD62622b39DbF`
- 100 ETH: `0xA160cdAB225685dA1d56aa342Ad8841c3b53f291`

## Detection Example

```bash
# Check if an address has used Tornado Cash
python cli.py check-mixer --address 0x23773e65ed146a459791799d01336db287f25334 --chain eth

# Analyze a Tornado Cash deposit transaction
python cli.py trace --tx 0x[tornado_cash_deposit_tx] --depth 1
```

## Identifying Patterns

1. **Deposit Pattern**: 
   - Funds sent TO Tornado Cash contract
   - Usually in fixed denominations (0.1, 1, 10, 100 ETH)
   - No immediate output transaction

2. **Withdrawal Pattern**:
   - Funds received FROM Tornado Cash contract
   - To a fresh address with no history
   - Often quickly moved to exchanges

## Risk Scoring

The toolkit assigns risk scores based on:
- Number of mixer interactions
- Whether deposits or withdrawals
- Percentage of funds mixed
- Time between deposits and withdrawals

## Example Output

```json
{
  "address": "0x23773e65ed146a459791799d01336db287f25334",
  "has_mixer_interaction": true,
  "risk_score": 85.0,
  "tornado_cash_deposits": 3,
  "summary": "Found 3 mixer interaction(s). 3 deposit(s) to Tornado Cash. Risk Score: 85.0/100 (HIGH)"
}
```
