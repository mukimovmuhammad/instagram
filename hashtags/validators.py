from rest_framework import serializers

def normalize_hashtag(value):
    if not isinstance(value, str):
        raise serializers.ValidationError("Ном бояд матн бошад.")

    value = value.strip()

    if value.startswith("#"):
        value = value[1:]

    value = value.strip().lower()

    if not value:
        raise serializers.ValidationError("Ҳештег холӣ аст.")

    for char in value:
        if not (char.isalnum() or char == "_"):
            raise serializers.ValidationError("Номи ҳештег нодуруст аст.")

    return value