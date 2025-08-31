FROM redis/redis-stack:latest

# Copy the RESP data file
COPY pincode_data.resp /data/pincode_data.resp

# Copy loading script
COPY load_data.sh /usr/local/bin/load_data.sh
RUN chmod +x /usr/local/bin/load_data.sh

# Create a Redis configuration file
COPY redis.conf /usr/local/etc/redis/redis.conf

# Expose Redis port
EXPOSE 6379

# Load data at startup
CMD ["/bin/bash", "-c", "/usr/local/bin/load_data.sh & redis-server /usr/local/etc/redis/redis.conf"]