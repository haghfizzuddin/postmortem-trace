"""
Configuration management for the DeFi Hack Forensics Toolkit
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Keys
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY', '')
BSCSCAN_API_KEY = os.getenv('BSCSCAN_API_KEY', '')
POLYGONSCAN_API_KEY = os.getenv('POLYGONSCAN_API_KEY', '')
BASESCAN_API_KEY = os.getenv('BASESCAN_API_KEY', '')
ALCHEMY_API_KEY = os.getenv('ALCHEMY_API_KEY', '')
INFURA_PROJECT_ID = os.getenv('INFURA_PROJECT_ID', '')

# Chain configurations
CHAINS = {
    'eth': {
        'name': 'Ethereum',
        'chain_id': 1,
        'explorer_api': 'https://api.etherscan.io/api',
        'explorer_url': 'https://etherscan.io',
        'api_key': ETHERSCAN_API_KEY,
        'rpc_url': os.getenv('ETH_RPC_URL', 'https://eth-mainnet.g.alchemy.com/v2/' + ALCHEMY_API_KEY),
        'native_token': 'ETH',
        'decimals': 18
    },
    'base': {
        'name': 'Base',
        'chain_id': 8453,
        'explorer_api': 'https://api.etherscan.io/v2/api',  # Use V2 API
        'explorer_url': 'https://basescan.org',
        'api_key': ETHERSCAN_API_KEY,  # Use Etherscan key for V2
        'rpc_url': os.getenv('BASE_RPC_URL', 'https://mainnet.base.org'),
        'native_token': 'ETH',
        'decimals': 18
    },
    'bsc': {
        'name': 'Binance Smart Chain',
        'chain_id': 56,
        'explorer_api': 'https://api.bscscan.com/api',
        'explorer_url': 'https://bscscan.com',
        'api_key': BSCSCAN_API_KEY,
        'rpc_url': os.getenv('BSC_RPC_URL', 'https://bsc-dataseed.binance.org/'),
        'native_token': 'BNB',
        'decimals': 18
    },
    'polygon': {
        'name': 'Polygon',
        'chain_id': 137,
        'explorer_api': 'https://api.polygonscan.com/api',
        'explorer_url': 'https://polygonscan.com',
        'api_key': POLYGONSCAN_API_KEY,
        'rpc_url': os.getenv('POLYGON_RPC_URL', 'https://polygon-rpc.com/'),
        'native_token': 'MATIC',
        'decimals': 18
    }
}

# Mixer contracts
TORNADO_CASH_CONTRACTS = {
    'eth': {
        '0.1': '0x12D66f87A04A9E220743712cE6d9bB1B5616B8Fc',
        '1': '0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936',
        '10': '0x910Cbd523D972eb0a6f4cAe4618aD62622b39DbF',
        '100': '0xA160cdAB225685dA1d56aa342Ad8841c3b53f291'
    },
    'bsc': {
        '0.1': '0x84443CFd09A48AF6eF360C6976C5392aC5023a1F',
        '1': '0xd47438C816c9E7f2E2888E060936a499Af9582b3',
        '10': '0x330bdFADE01eE9bF63C209Ee33102DD334618e0a',
        '100': '0x1E34A77868E19A6647b1f2F47B51ed72dEDE95DD'
    }
}

# Bridge contracts
BRIDGE_CONTRACTS = {
    'multichain': {
        'eth': '0x6b7a87899490EcE95443e979cA9485CBE7E71522',
        'bsc': '0xf9736EC3926703e85C843FC972BD89A7f8E827C0',
        'polygon': '0x4f3Aff3A747fCADe12598081e80c6605A8be192F'
    },
    'celer': {
        'eth': '0x5427FEFA711Eff984124bFBB1AB6fbf5E3DA1820',
        'bsc': '0xdd90E5E87A2081Dcf0391920868eBc2FFB81a1aF',
        'polygon': '0x88DCDC47D2f83a99CF0000FDF667A468bB958a78'
    }
}

# Analysis settings
DEFAULT_TRACE_DEPTH = int(os.getenv('DEFAULT_TRACE_DEPTH', '10'))
DEFAULT_BATCH_SIZE = int(os.getenv('DEFAULT_BATCH_SIZE', '50'))
RATE_LIMIT_DELAY = float(os.getenv('RATE_LIMIT_DELAY', '0.2'))

# Report settings
REPORT_TEMPLATE_PATH = 'templates/report_template.md'
DEFAULT_OUTPUT_DIR = 'reports'
