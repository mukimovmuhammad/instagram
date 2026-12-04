import re 
from rest_framework import serializers

TAG_PATTERN =re.compile(r"^[a-z0-9_]+$")
def  normalize_hashtag(raw_value: str) -> str:
    if not isinstance(raw_value, str):
        raise serializers.ValidationError("Номи ҳештег бояд матн бошад.")

    cleaned = raw_value.strip()
    if cleaned.startswith("#"):
        cleaned = cleaned[1:]
    cleaned = cleaned.strip().lower()

    if not cleaned:
        raise serializers.ValidationError("Ҳештег холӣ буда наметавонад.")

    if not TAG_PATTERN.match(cleaned):
        raise serializers.ValidationError("Танҳо ҳарфҳои лотинии a–z, рақамҳои 0–9 ва '_' иҷозат дода мешаванд.")

    return cleaned
