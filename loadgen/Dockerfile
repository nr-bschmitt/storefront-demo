FROM locustio/locust:2.32.4
COPY locustfile.py /mnt/locust/locustfile.py
ENTRYPOINT ["sh", "-c", "locust -f /mnt/locust/locustfile.py --headless -u ${LOADGEN_USERS:-10} -r ${LOADGEN_SPAWN_RATE:-2} --host ${TARGET_HOST:-http://app:8000}"]
