from math import radians, sin, cos, sqrt, atan2

# Registered examination centre
CENTRE_LATITUDE = 12.984100
CENTRE_LONGITUDE = 77.757950
ALLOWED_RADIUS_METRES = 100


def calculate_distance(lat1, lon1, lat2, lon2):

    earth_radius = 6371000

    lat1 = radians(lat1)
    lon1 = radians(lon1)

    lat2 = radians(lat2)
    lon2 = radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


def verify_location(current_latitude, current_longitude):

    # Validate coordinates
    if not (-90 <= current_latitude <= 90):
        return False

    if not (-180 <= current_longitude <= 180):
        return False

    distance = calculate_distance(
        CENTRE_LATITUDE,
        CENTRE_LONGITUDE,
        current_latitude,
        current_longitude
    )

    print(f"Distance from examination centre: {distance:.2f} metres")

    return distance <= ALLOWED_RADIUS_METRES