#!/bin/sh
# Provision Mosquitto users + ACL from environment, then launch the broker.
# Runs on every container start; the password/acl files live on the writable
# data volume so the read-only config mount is never modified.
set -e

PWFILE=/mosquitto/data/passwordfile
ACLFILE=/mosquitto/data/aclfile

# The official image's entrypoint (which we override) normally chowns /mosquitto
# to the mosquitto user. mosquitto drops root → mosquitto at startup, so the data
# dir and the files we generate must be owned/readable by that user.
chown -R mosquitto:mosquitto /mosquitto/data 2>/dev/null || true

echo "[entrypoint] provisioning MQTT credentials..."
# -c creates/overwrites; subsequent -b calls append users.
mosquitto_passwd -b -c "$PWFILE" "$MQTT_ADMIN_USER"   "$MQTT_ADMIN_PASSWORD"
mosquitto_passwd -b    "$PWFILE" "$MQTT_SIM_USER"     "$MQTT_SIM_PASSWORD"
mosquitto_passwd -b    "$PWFILE" "$MQTT_NODERED_USER" "$MQTT_NODERED_PASSWORD"
chown mosquitto:mosquitto "$PWFILE"
chmod 0700 "$PWFILE"

echo "[entrypoint] rendering ACL file..."
sed -e "s/__ADMIN__/${MQTT_ADMIN_USER}/g" \
    -e "s/__SIM__/${MQTT_SIM_USER}/g" \
    -e "s/__NODERED__/${MQTT_NODERED_USER}/g" \
    /mosquitto/config/aclfile.template > "$ACLFILE"
chown mosquitto:mosquitto "$ACLFILE"
chmod 0700 "$ACLFILE"

echo "[entrypoint] starting mosquitto..."
exec /usr/sbin/mosquitto -c /mosquitto/config/mosquitto.conf
