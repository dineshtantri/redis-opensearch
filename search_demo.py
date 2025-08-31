#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import redis
import time
import json
import argparse
import sys
from typing import List, Dict, Any

# Fix console encoding issues on Windows
if sys.platform == "win32":
    import os
    os.system("chcp 65001 >nul")
    sys.stdout.reconfigure(encoding='utf-8')

class CitiesSearchDemo:
    def __init__(self, host='localhost', port=6379):
        self.redis_client = redis.Redis(host=host, port=port, decode_responses=True)
        self.index_name = 'cities_index'
    
    def test_connection(self) -> bool:
        """Test Redis connection"""
        try:
            result = self.redis_client.ping()
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def get_index_info(self) -> Dict[str, Any]:
        """Get search index information"""
        try:
            info = self.redis_client.execute_command('FT.INFO', self.index_name)
            return dict(zip(info[::2], info[1::2]))
        except Exception as e:
            return {'error': str(e)}
    
    def search_cities(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Search cities data with latency measurement"""
        start_time = time.perf_counter()
        
        try:
            # Execute search
            result = self.redis_client.execute_command(
                'FT.SEARCH', self.index_name, query, 'LIMIT', 0, limit
            )
            
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            
            # Parse results
            total_results = result[0]
            documents = []
            
            for i in range(1, len(result), 2):
                doc_id = result[i]
                doc_data = result[i + 1]
                
                # Extract JSON data
                json_data = None
                for j in range(0, len(doc_data), 2):
                    if doc_data[j] == '$':
                        json_data = json.loads(doc_data[j + 1])
                        break
                
                documents.append({
                    'id': doc_id,
                    'data': json_data
                })
            
            return {
                'total_results': total_results,
                'returned_results': len(documents),
                'latency_ms': round(latency_ms, 3),
                'documents': documents
            }
            
        except Exception as e:
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            return {
                'error': str(e),
                'latency_ms': round(latency_ms, 3)
            }
    
    def run_demo_searches(self):
        """Run demonstration searches"""
        print("=== Redis Cities Search Demo ===\n")
        
        # Check connection
        if not self.test_connection():
            print("❌ Failed to connect to Redis")
            return
        print("✅ Connected to Redis")
        
        # Check index
        index_info = self.get_index_info()
        if 'error' in index_info:
            print(f"❌ Index error: {index_info['error']}")
            return
        
        print(f"📊 Index: {index_info.get('num_docs', 'unknown')} documents indexed\n")
        
        # Demo searches
        demo_queries = [
            ("London", "Search for city name"),
            ("@country_code:US", "Search for US cities"),
            ("@country_code:IN", "Search for Indian cities"),
            ("Mumbai", "Search for Mumbai"),
            ("@population:[1000000 +inf]", "Cities with population > 1M"),
            ("@country_code:FR @population:[100000 +inf]", "Large French cities"),
            ("New York", "Search for New York"),
            ("Tokyo", "Search for Tokyo"),
            ("@latitude:[40.0 41.0] @longitude:[-74.0 -73.0]", "Cities in NYC area by coordinates")
        ]
        
        for query, description in demo_queries:
            print(f"🔍 {description}")
            print(f"Query: {query}")
            
            result = self.search_cities(query, limit=5)
            
            if 'error' in result:
                print(f"❌ Error: {result['error']} (Latency: {result['latency_ms']}ms)\n")
                continue
            
            print(f"📈 Results: {result['total_results']} total, showing {result['returned_results']}")
            print(f"⚡ Latency: {result['latency_ms']}ms")
            
            for i, doc in enumerate(result['documents'][:3], 1):
                data = doc['data']
                print(f"  {i}. {data['name']} ({data['asciiname']}) - {data['country_code']}, Pop: {data['population']:,}")
            
            print()
    
    def interactive_search(self):
        """Interactive search mode"""
        print("=== Interactive Cities Search ===")
        print("Enter search queries (type 'quit' to exit):")
        print("Examples:")
        print("  - London (city name)")
        print("  - @country_code:US (country search)")
        print("  - @population:[1000000 +inf] (population range)")
        print("  - @country_code:IN Mumbai (complex search)")
        print()
        
        while True:
            try:
                query = input("Search> ").strip()
                if query.lower() in ['quit', 'exit', 'q']:
                    break
                
                if not query:
                    continue
                
                result = self.search_cities(query, limit=10)
                
                if 'error' in result:
                    print(f"❌ Error: {result['error']} (Latency: {result['latency_ms']}ms)")
                    continue
                
                print(f"📈 Found {result['total_results']} results in {result['latency_ms']}ms")
                
                for i, doc in enumerate(result['documents'], 1):
                    data = doc['data']
                    print(f"  {i}. {data['name']} ({data['asciiname']})")
                    print(f"      {data['country_code']}, Pop: {data['population']:,}, Coords: ({data['latitude']:.4f}, {data['longitude']:.4f})")
                
                print()
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(description='Redis Cities Search Demo')
    parser.add_argument('--host', default='localhost', help='Redis host')
    parser.add_argument('--port', type=int, default=6379, help='Redis port')
    parser.add_argument('--interactive', '-i', action='store_true', help='Interactive mode')
    
    args = parser.parse_args()
    
    demo = CitiesSearchDemo(host=args.host, port=args.port)
    
    if args.interactive:
        demo.interactive_search()
    else:
        demo.run_demo_searches()

if __name__ == "__main__":
    main()