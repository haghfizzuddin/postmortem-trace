"""
Bridge detection and cross-chain tracking
"""
from typing import Dict, List, Set, Optional
from config import BRIDGE_CONTRACTS
from utils import BlockchainAPI, format_address, format_value

class BridgeDetector:
    def __init__(self):
        self.bridge_contracts = self._flatten_bridge_contracts()
        self.apis = {}
        
    def _flatten_bridge_contracts(self) -> Dict[str, Dict]:
        """Flatten bridge contracts for easier lookup"""
        flattened = {}
        
        for bridge_name, chains in BRIDGE_CONTRACTS.items():
            for chain, address in chains.items():
                addr_lower = address.lower()
                flattened[addr_lower] = {
                    "name": bridge_name,
                    "chain": chain,
                    "address": address
                }
        
        return flattened
    
    def get_api(self, chain: str) -> BlockchainAPI:
        """Get or create API for a chain"""
        if chain not in self.apis:
            self.apis[chain] = BlockchainAPI(chain)
        return self.apis[chain]
    
    def detect_bridge_transaction(self, tx_hash: str, chain: str = 'eth') -> Dict:
        """Check if a transaction involves a bridge"""
        api = self.get_api(chain)
        tx = api.get_transaction(tx_hash)
        
        if not tx:
            return {"error": "Transaction not found"}
        
        result = {
            "transaction": tx_hash,
            "chain": chain,
            "is_bridge_tx": False,
            "bridge_name": None,
            "bridge_address": None,
            "direction": None,
            "cross_chain_data": {}
        }
        
        to_addr = tx.get('to', '').lower()
        
        # Check if it's a bridge transaction
        if to_addr in self.bridge_contracts:
            result['is_bridge_tx'] = True
            result['bridge_name'] = self.bridge_contracts[to_addr]['name']
            result['bridge_address'] = to_addr
            result['direction'] = "outgoing"  # Sending to bridge
            
            # Try to extract cross-chain data
            result['cross_chain_data'] = self._extract_cross_chain_data(tx, chain, api)
        
        return result
    
    def _extract_cross_chain_data(self, tx: Dict, chain: str, api: BlockchainAPI) -> Dict:
        """Extract cross-chain transfer data from transaction"""
        data = {
            "source_chain": chain,
            "possible_destination_chains": [],
            "recipient_address": None,
            "token": None,
            "amount": tx.get('value', '0')
        }
        
        # Get transaction receipt for logs
        receipt = api.get_transaction_receipt(tx['hash'])
        if receipt and 'logs' in receipt:
            # Parse logs for cross-chain info
            # This is simplified - real implementation would decode the logs
            data['has_logs'] = len(receipt['logs']) > 0
        
        # For known bridges, we can infer possible destinations
        to_addr = tx.get('to', '').lower()
        if to_addr in self.bridge_contracts:
            bridge_name = self.bridge_contracts[to_addr]['name']
            
            # Get all chains this bridge supports
            if bridge_name in BRIDGE_CONTRACTS:
                data['possible_destination_chains'] = [
                    c for c in BRIDGE_CONTRACTS[bridge_name].keys() 
                    if c != chain
                ]
        
        return data
    
    def track_cross_chain_transfer(self, tx_hash: str, source_chain: str) -> Dict:
        """Track a cross-chain transfer across multiple chains"""
        print(f"\n🌉 Tracking cross-chain transfer: {tx_hash}")
        
        result = {
            "source_tx": tx_hash,
            "source_chain": source_chain,
            "bridge_detected": False,
            "destination_chains_checked": [],
            "potential_destination_txs": [],
            "tracking_summary": ""
        }
        
        # First, check if it's a bridge transaction
        bridge_check = self.detect_bridge_transaction(tx_hash, source_chain)
        
        if not bridge_check['is_bridge_tx']:
            result['tracking_summary'] = "Not a bridge transaction"
            return result
        
        result['bridge_detected'] = True
        result['bridge_name'] = bridge_check['bridge_name']
        result['bridge_address'] = bridge_check['bridge_address']
        
        # Get source transaction details
        source_api = self.get_api(source_chain)
        source_tx = source_api.get_transaction(tx_hash)
        
        if not source_tx:
            result['tracking_summary'] = "Source transaction not found"
            return result
        
        sender = source_tx['from']
        value = int(source_tx.get('value', '0'))
        block_number = int(source_tx['blockNumber'], 16)
        
        # Search for corresponding transactions on destination chains
        possible_chains = bridge_check['cross_chain_data']['possible_destination_chains']
        
        for dest_chain in possible_chains:
            result['destination_chains_checked'].append(dest_chain)
            
            # Look for transactions from bridge contract to original sender
            # This is simplified - real bridges may send to different addresses
            dest_api = self.get_api(dest_chain)
            
            # Get bridge address on destination chain
            bridge_contracts = BRIDGE_CONTRACTS.get(bridge_check['bridge_name'], {})
            dest_bridge_addr = bridge_contracts.get(dest_chain)
            
            if dest_bridge_addr:
                # Look for outgoing transactions from bridge
                # In real implementation, we'd use event logs
                potential_txs = self._find_bridge_exit_transactions(
                    dest_api, dest_bridge_addr, sender, value, block_number
                )
                
                result['potential_destination_txs'].extend(potential_txs)
        
        # Generate summary
        if result['potential_destination_txs']:
            result['tracking_summary'] = f"Found {len(result['potential_destination_txs'])} potential destination transaction(s)"
        else:
            result['tracking_summary'] = "No destination transactions found (may be pending or require manual verification)"
        
        return result
    
    def _find_bridge_exit_transactions(self, api: BlockchainAPI, bridge_address: str, 
                                     original_sender: str, value: int, 
                                     source_block: int) -> List[Dict]:
        """Find potential exit transactions from bridge"""
        potential_txs = []
        
        # This is a simplified search - real implementation would use event logs
        # and bridge-specific APIs
        
        # For now, return empty list
        # In production, this would query bridge events and match transfers
        
        return potential_txs
    
    def analyze_bridge_usage(self, addresses: List[str]) -> Dict:
        """Analyze bridge usage patterns across addresses"""
        analysis = {
            "total_addresses": len(addresses),
            "addresses_using_bridges": 0,
            "bridge_transactions": [],
            "bridges_used": {},
            "chains_involved": set(),
            "total_volume_bridged": 0
        }
        
        for address in addresses:
            # Check transactions for each address
            for chain in ['eth', 'bsc', 'polygon']:
                api = self.get_api(chain)
                txs = api.get_normal_transactions(address)
                
                for tx in txs:
                    if tx['from'].lower() == address.lower():
                        # Check if it's a bridge transaction
                        to_addr = tx.get('to', '').lower()
                        
                        if to_addr in self.bridge_contracts:
                            bridge_info = self.bridge_contracts[to_addr]
                            
                            bridge_tx = {
                                "address": address,
                                "tx_hash": tx['hash'],
                                "bridge": bridge_info['name'],
                                "chain": chain,
                                "value": tx.get('value', '0'),
                                "timestamp": tx.get('timeStamp', '')
                            }
                            
                            analysis['bridge_transactions'].append(bridge_tx)
                            analysis['bridges_used'][bridge_info['name']] = \
                                analysis['bridges_used'].get(bridge_info['name'], 0) + 1
                            analysis['chains_involved'].add(chain)
                            analysis['total_volume_bridged'] += int(tx.get('value', '0'))
        
        # Count unique addresses using bridges
        bridge_users = set(tx['address'] for tx in analysis['bridge_transactions'])
        analysis['addresses_using_bridges'] = len(bridge_users)
        
        # Convert set to list for JSON serialization
        analysis['chains_involved'] = list(analysis['chains_involved'])
        
        return analysis
