from pathlib import Path
from threading import Event

from awscrt import mqtt
from awsiot import mqtt_connection_builder

# Use the same AWS MQTT broker as the publisher.
ENDPOINT = "a2iqxinmxbnd6f-ats.iot.us-east-1.amazonaws.com"
CERTIFICATES = Path(__file__).resolve().parent / "certificates"

ALERT_TOPIC = "sensor/1-237/alert"

# Each sensor has a name, a minimum, a maximum, and a unit.
SENSORS = {
    "sensor/1-237/temperature": ("Temperature", 18, 26, "°C"),
    "sensor/1-237/humidity": ("Humidity", 40, 70, "%"),
}


# The MQTT library calls this function whenever a reading arrives.
def on_reading(topic, payload, **kwargs):
    try:
        value = float(payload)  # Turn a message like "24.5" into a number.
    except ValueError:
        print(f"Invalid reading on {topic}: {payload!r}")
        return

    name, minimum, maximum, unit = SENSORS[topic]
    print(f"Received {name}: {value} {unit}")

    if value < minimum:
        warning = f"WARNING: {name} is too low: {value} {unit}"
    elif value > maximum:
        warning = f"WARNING: {name} is too high: {value} {unit}"
    else:
        return  # This reading is within range. Keep listening.

    # Send the warning to the broker and show it in the terminal.
    connection.publish(
        topic=ALERT_TOPIC,
        payload=warning,
        qos=mqtt.QoS.AT_LEAST_ONCE,
    )
    print(warning)


# Set up the connection using the subscriber's certificate and key.
connection = mqtt_connection_builder.mtls_from_path(
    endpoint=ENDPOINT,
    port=8883,
    cert_filepath=str(CERTIFICATES / "subscriber.pem.crt"),
    pri_key_filepath=str(CERTIFICATES / "subscriber-private.pem.key"),
    ca_filepath=str(CERTIFICATES / "AmazonRootCA1.pem"),
    client_id="subscriber-1-237",
)

connection.connect().result(timeout=15)

try:
    # Subscribe to both sensor topics.
    for topic in SENSORS:
        subscribed, _ = connection.subscribe(
            topic=topic,
            qos=mqtt.QoS.AT_LEAST_ONCE,
            callback=on_reading,
        )
        subscribed.result(timeout=15)
        print(f"Listening on {topic}")

    Event().wait()  # Stay open so readings can arrive.
except KeyboardInterrupt:
    print("Stopping subscriber")
finally:
    connection.disconnect().result(timeout=5)