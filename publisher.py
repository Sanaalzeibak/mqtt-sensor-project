import random
import time
from pathlib import Path

from awscrt import mqtt
from awsiot import mqtt_connection_builder

ENDPOINT = "a2iqxinmxbnd6f-ats.iot.us-east-1.amazonaws.com"
CERTIFICATES = Path(__file__).resolve().parent / "certificates"


def temperature_sensor():
    return round(random.uniform(15, 30), 2)


def humidity_sensor():
    return round(random.uniform(30, 85), 2)


# Connect once, before taking any readings.
connection = mqtt_connection_builder.mtls_from_path(
    endpoint=ENDPOINT,
    port=8883,
    cert_filepath=str(CERTIFICATES / "device.pem.crt"),
    pri_key_filepath=str(CERTIFICATES / "private.pem.key"),
    ca_filepath=str(CERTIFICATES / "AmazonRootCA1.pem"),
    client_id="publisher-1-237",
)

connection.connect().result(timeout=15)
print("Connected to AWS IoT Core")

try:
    while True:
        temperature = temperature_sensor()
        humidity = humidity_sensor()

        # Send each reading to its own MQTT topic.
        for topic, reading in (
            ("sensor/1-237/temperature", temperature),
            ("sensor/1-237/humidity", humidity),
        ):
            sent, _ = connection.publish(
                topic=topic,
                payload=str(reading),
                qos=mqtt.QoS.AT_LEAST_ONCE,
            )
            sent.result(timeout=15)
            print(f"Published {reading} to {topic}")

        time.sleep(5)
except KeyboardInterrupt:
    print("Stopping publisher")
finally:
    connection.disconnect().result(timeout=5)