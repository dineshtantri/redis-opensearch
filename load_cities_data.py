#!/usr/bin/env python3
import csv
import json
import redis
import sys
from time import sleep

def load_cities_data():
    """Load GeoNames cities15000 data into Redis with proper indexing"""
    
    # Connect to Redis
    try:
        r = redis.Redis(host='localhost', port=6379, decode_responses=True)
        r.ping()
        print("Connected to Redis successfully!")
    except Exception as e:
        print(f"Failed to connect to Redis: {e}")
        return False
    
    # Create search index
    try:
        index_created = False
        try:
            r.execute_command('FT.INFO', 'cities_index')
            print("Search index already exists")
            index_created = True
        except:
            print("Creating search index...")
            r.execute_command(
                'FT.CREATE', 'cities_index',
                'ON', 'JSON', 
                'PREFIX', '1', 'city:',
                'SCHEMA',
                '$.geonameid', 'AS', 'geonameid', 'NUMERIC', 'SORTABLE',
                '$.name', 'AS', 'name', 'TEXT', 'SORTABLE',
                '$.asciiname', 'AS', 'asciiname', 'TEXT', 'SORTABLE',
                '$.country_code', 'AS', 'country_code', 'TAG', 'SORTABLE',
                '$.admin1_code', 'AS', 'admin1_code', 'TAG',
                '$.admin2_code', 'AS', 'admin2_code', 'TAG',
                '$.population', 'AS', 'population', 'NUMERIC', 'SORTABLE',
                '$.latitude', 'AS', 'latitude', 'NUMERIC', 'SORTABLE',
                '$.longitude', 'AS', 'longitude', 'NUMERIC', 'SORTABLE',
                '$.feature_class', 'AS', 'feature_class', 'TAG',
                '$.feature_code', 'AS', 'feature_code', 'TAG',
                '$.timezone', 'AS', 'timezone', 'TAG',
                '$.elevation', 'AS', 'elevation', 'NUMERIC'
            )
            print("Search index created successfully!")
            index_created = True
    except Exception as e:
        print(f"Failed to create search index: {e}")
        return False
    
    if not index_created:
        return False
    
    # Load tab-delimited data
    print("Loading cities data...")
    count = 0
    
    try:
        with open('cities15000.txt', 'r', encoding='utf-8') as f:
            pipe = r.pipeline()
            batch_size = 1000
            
            for line in f:
                # Split tab-delimited data
                fields = line.strip().split('\t')
                
                if len(fields) >= 19:  # Ensure we have all required fields
                    # Create JSON document
                    doc = {
                        'geonameid': int(fields[0]) if fields[0] else None,
                        'name': fields[1],
                        'asciiname': fields[2],
                        'alternatenames': fields[3],
                        'latitude': float(fields[4]) if fields[4] else None,
                        'longitude': float(fields[5]) if fields[5] else None,
                        'feature_class': fields[6],
                        'feature_code': fields[7],
                        'country_code': fields[8],
                        'cc2': fields[9],
                        'admin1_code': fields[10],
                        'admin2_code': fields[11],
                        'admin3_code': fields[12],
                        'admin4_code': fields[13],
                        'population': int(fields[14]) if fields[14] else 0,
                        'elevation': int(fields[15]) if fields[15] else None,
                        'dem': int(fields[16]) if fields[16] else None,
                        'timezone': fields[17],
                        'modification_date': fields[18]
                    }
                    
                    key = f"city:{fields[0]}"
                    
                    # Add to pipeline
                    pipe.execute_command('JSON.SET', key, '$', json.dumps(doc))
                    count += 1
                    
                    # Execute batch
                    if count % batch_size == 0:
                        pipe.execute()
                        pipe = r.pipeline()
                        print(f"Loaded {count} records...")
            
            # Execute remaining commands
            if len(pipe.command_stack) > 0:
                pipe.execute()
                
        print(f"Data loading complete! Loaded {count} records.")
        
        # Get index info
        try:
            info = r.execute_command('FT.INFO', 'cities_index')
            info_dict = dict(zip(info[::2], info[1::2]))
            print(f"Index now contains {info_dict.get('num_docs', 'unknown')} documents")
        except Exception as e:
            print(f"Could not get index info: {e}")
        
        return True
        
    except Exception as e:
        print(f"Failed to load data: {e}")
        return False

if __name__ == "__main__":
    load_cities_data()