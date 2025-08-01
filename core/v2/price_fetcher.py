"""
CoinGecko Price Fetcher for accurate token pricing
"""

import os
import requests
from typing import Dict, Optional
from datetime import datetime, timedelta
import time

class PriceFetcher:
    """Fetches real-time token prices from CoinGecko"""
    
    def __init__(self):
        self.api_key = os.getenv('COINGECKO_API_KEY', '')
        self.base_url = 'https://api.coingecko.com/api/v3'
        self.cache = {}
        self.cache_duration = timedelta(minutes=5)
        
        # Token symbol to CoinGecko ID mapping
        self.token_mapping = {
            'ETH': 'ethereum',
            'WETH': 'ethereum',
            'BTC': 'bitcoin',
            'WBTC': 'bitcoin',
            'cbBTC': 'bitcoin',  # Coinbase wrapped BTC
            'USDC': 'usd-coin',
            'USDT': 'tether',
            'DAI': 'dai',
            'BNB': 'binancecoin',
            'MATIC': 'matic-network',
            'AVAX': 'avalanche-2',
            'LINK': 'chainlink',
            'UNI': 'uniswap',
            'AAVE': 'aave',
            'CRV': 'curve-dao-token',
            'SUSHI': 'sushi',
            'YFI': 'yearn-finance',
            'COMP': 'compound-governance-token',
            'MKR': 'maker',
            'SNX': 'havven',
            'BAL': 'balancer',
            'GRT': 'the-graph',
            'ENS': 'ethereum-name-service',
            'FXS': 'frax-share',
            'CVX': 'convex-finance',
            'LDO': 'lido-dao',
            'RPL': 'rocket-pool',
            'FRAX': 'frax',
            'LUSD': 'liquity-usd',
            'SUSD': 'susd',
            'TUSD': 'true-usd',
            'USDP': 'pax-dollar',
            'GUSD': 'gemini-dollar',
            'BUSD': 'binance-usd'
        }
        
    def get_token_price(self, symbol: str, vs_currency: str = 'usd') -> Optional[float]:
        """
        Get current price for a token
        
        Args:
            symbol: Token symbol (e.g., 'ETH', 'WBTC', 'USDC')
            vs_currency: Target currency (default: 'usd')
            
        Returns:
            Current price or None if not found
        """
        # Check cache first
        cache_key = f"{symbol}_{vs_currency}"
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < self.cache_duration:
                return cached_data['price']
        
        # Get CoinGecko ID
        coingecko_id = self.token_mapping.get(symbol.upper())
        if not coingecko_id:
            # For unknown tokens, try to use symbol directly (lowercase)
            coingecko_id = symbol.lower()
        
        # Special handling for stablecoins
        if symbol.upper() in ['USDC', 'USDT', 'DAI', 'BUSD', 'TUSD', 'USDP', 'GUSD', 'SUSD', 'LUSD', 'FRAX']:
            # Stablecoins are assumed to be $1
            price = 1.0
            self.cache[cache_key] = {
                'price': price,
                'timestamp': datetime.now()
            }
            return price
        
        try:
            # Build API URL
            url = f"{self.base_url}/simple/price"
            params = {
                'ids': coingecko_id,
                'vs_currencies': vs_currency
            }
            
            # Add API key if available
            if self.api_key:
                params['x_cg_api_key'] = self.api_key
            
            # Make request
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if coingecko_id in data and vs_currency in data[coingecko_id]:
                    price = float(data[coingecko_id][vs_currency])
                    
                    # Cache the result
                    self.cache[cache_key] = {
                        'price': price,
                        'timestamp': datetime.now()
                    }
                    
                    return price
            elif response.status_code == 429:
                # Rate limited
                print(f"Rate limited by CoinGecko, using fallback prices")
                return self._get_fallback_price(symbol)
                
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            
        # Fallback to hardcoded prices if API fails
        return self._get_fallback_price(symbol)
    
    def _get_fallback_price(self, symbol: str) -> Optional[float]:
        """Fallback prices when API is unavailable"""
        fallback_prices = {
            'ETH': 3000.0,
            'WETH': 3000.0,
            'BTC': 65000.0,
            'WBTC': 65000.0,
            'cbBTC': 65000.0,
            'BNB': 300.0,
            'MATIC': 0.70,
            'AVAX': 35.0,
            'USDC': 1.0,
            'USDT': 1.0,
            'DAI': 1.0,
            'LINK': 15.0,
            'UNI': 6.0,
            'AAVE': 100.0,
            'CRV': 0.60,
            'SUSHI': 1.50,
            'YFI': 8000.0,
            'COMP': 50.0,
            'MKR': 1500.0,
            'SNX': 3.0,
            'BAL': 5.0,
            'GRT': 0.15,
            'ENS': 20.0,
            'FXS': 7.0,
            'CVX': 4.0,
            'LDO': 2.0,
            'RPL': 25.0
        }
        
        return fallback_prices.get(symbol.upper())
    
    def get_multiple_prices(self, symbols: list, vs_currency: str = 'usd') -> Dict[str, float]:
        """
        Get prices for multiple tokens at once
        
        Args:
            symbols: List of token symbols
            vs_currency: Target currency (default: 'usd')
            
        Returns:
            Dictionary mapping symbol to price
        """
        prices = {}
        
        # Group symbols by whether they're in cache
        uncached_symbols = []
        
        for symbol in symbols:
            cache_key = f"{symbol}_{vs_currency}"
            if cache_key in self.cache:
                cached_data = self.cache[cache_key]
                if datetime.now() - cached_data['timestamp'] < self.cache_duration:
                    prices[symbol] = cached_data['price']
                else:
                    uncached_symbols.append(symbol)
            else:
                uncached_symbols.append(symbol)
        
        # Fetch uncached prices
        if uncached_symbols:
            # Get CoinGecko IDs
            ids = []
            symbol_to_id = {}
            
            for symbol in uncached_symbols:
                coingecko_id = self.token_mapping.get(symbol.upper(), symbol.lower())
                ids.append(coingecko_id)
                symbol_to_id[symbol] = coingecko_id
            
            try:
                # Build API URL
                url = f"{self.base_url}/simple/price"
                params = {
                    'ids': ','.join(ids),
                    'vs_currencies': vs_currency
                }
                
                # Add API key if available
                if self.api_key:
                    params['x_cg_api_key'] = self.api_key
                
                # Make request
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    for symbol in uncached_symbols:
                        coingecko_id = symbol_to_id[symbol]
                        if coingecko_id in data and vs_currency in data[coingecko_id]:
                            price = float(data[coingecko_id][vs_currency])
                            prices[symbol] = price
                            
                            # Cache the result
                            cache_key = f"{symbol}_{vs_currency}"
                            self.cache[cache_key] = {
                                'price': price,
                                'timestamp': datetime.now()
                            }
                        else:
                            # Use fallback
                            fallback_price = self._get_fallback_price(symbol)
                            if fallback_price:
                                prices[symbol] = fallback_price
                                
            except Exception as e:
                print(f"Error fetching multiple prices: {e}")
                # Use fallback prices
                for symbol in uncached_symbols:
                    fallback_price = self._get_fallback_price(symbol)
                    if fallback_price:
                        prices[symbol] = fallback_price
        
        return prices


# Singleton instance
price_fetcher = PriceFetcher()
