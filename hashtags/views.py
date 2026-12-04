from django.apps import apps
from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .models import Hashtag
from .serializers import HashtagSerializer
from .validators import normalize_hashtag


class HashtagListCreateView(generics.ListCreateAPIView):
    serializer_class = HashtagSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Hashtag.objects.all().order_by("id")
        query = self.request.query_params.get("search")
        if query is not None and query.strip() != "":
            normalized = normalize_hashtag(query)
            queryset = queryset.filter(name__icontains=normalized)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"]

        hashtag, created = Hashtag.objects.get_or_create(name=name)
        data = self.get_serializer(hashtag).data
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response({"data": data}, status=code)


class PostHashtagsUpdateView(generics.UpdateAPIView):
    serializer_class = HashtagSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_url_kwarg = "post_id"
    http_method_names = ["put"]

    def get_queryset(self):
        Post = apps.get_model("posts", "Post")
        return Post.objects.all()

    def update(self, request, *args, **kwargs):
        post = self.get_object()

        if post.author_id != request.user.id:
            raise PermissionDenied("Танҳо муаллифи пост метавонад тегҳоро иваз кунад.")

        raw_ids = request.data.get("hashtag_ids")
        if not isinstance(raw_ids, list):
            raise ValidationError({"hashtag_ids": "Рӯйхат (list) интизор аст."})

        unique_ids = list(dict.fromkeys(raw_ids))
        hashtags = list(Hashtag.objects.filter(id__in=unique_ids))
        found_ids = {h.id for h in hashtags}
        missing_ids = [i for i in unique_ids if i not in found_ids]

        if missing_ids:
            raise ValidationError({"hashtag_ids": f"ID-ҳои номаълум: {missing_ids}"})

        by_id = {h.id: h for h in hashtags}
        ordered_hashtags = [by_id[i] for i in unique_ids]

        with transaction.atomic():
            post.hashtags.set(ordered_hashtags)
            post.save(update_fields=["updated_at"])

        data = self.get_serializer(ordered_hashtags, many=True).data
        return Response({"data": data}, status=status.HTTP_200_OK)