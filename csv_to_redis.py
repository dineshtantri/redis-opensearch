#!/usr/bin/env python3
import json
import sys

def cities_to_redis_resp(cities_file, output_file):
    """Convert GeoNames cities15000 data to Redis RESP protocol format for bulk loading"""
    
    with open(cities_file, 'r', encoding='utf-8') as f:
        with open(output_file, 'w', encoding='utf-8') as out:
            # Create index first - using RESP protocol format
            index_cmd = [
                'FT.CREATE', 'cities_index', 'ON', 'JSON', 'PREFIX', '1', 'city:', 'SCHEMA',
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
            ]
            
            # Write RESP array header
            out.write(f"*{len(index_cmd)}\r\n")
            for arg in index_cmd:
                out.write(f"${len(arg)}\r\n{arg}\r\n")
            
            count = 0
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
                    
                    json_str = json.dumps(doc, ensure_ascii=False)
                    key = f"city:{fields[0]}"
                    
                    # JSON.SET command in RESP format
                    out.write("*4\r\n")
                    out.write(f"${len('JSON.SET')}\r\nJSON.SET\r\n")
                    out.write(f"${len(key)}\r\n{key}\r\n")
                    out.write(f"$1\r\n$\r\n")
                    out.write(f"${len(json_str.encode('utf-8'))}\r\n{json_str}\r\n")
                    
                    count += 1
                    if count % 10000 == 0:
                        print(f"Processed {count} records...")
    
    print(f"Conversion complete! Processed {count} records.")

if __name__ == "__main__":
    cities_to_redis_resp("cities15000.txt", "cities_data.resp")