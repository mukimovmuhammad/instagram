from django.db import transaction
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from . import selectors, services
from .models import PostImage, PostLike
from .pagination import PostsPagination
from .serializers import (
    CaptionSerializer,
    CommentCreateSerializer,
    CommentSerializer,
    ImageSerializer,
    ImageUploadSerializer,
    LikeSerializer,
    PostCreateSerializer,
    PostSerializer,
)


PostResponse = inline_serializer("PostResponse", fields={"data": PostSerializer()})
ImageResponse = inline_serializer("PostImageResponse", fields={"data": ImageSerializer()})
LikeResponse = inline_serializer("PostLikeResponse", fields={"data": LikeSerializer()})
CommentResponse = inline_serializer("PostCommentResponse", fields={"data": CommentSerializer()})


class PostsAPI(generics.GenericAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    filter_backends = []

    def render_data(self, instance, serializer_class, status_code=status.HTTP_200_OK):
        serializer = serializer_class(instance, context=self.get_serializer_context())
        return Response({"data": serializer.data}, status=status_code)

    def render_page(self, queryset):
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        if isinstance(response.data, dict) and "detail" in response.data:
            detail = response.data["detail"]
            error = {"code": getattr(detail, "code", "error"), "message": str(detail)}
        else:
            error = {"code": "validation_error", "message": "Invalid input.", "fields": response.data}
        response.data = {"error": error}
        return response

    def get_post(self, lock=False, owner_only=False):
        queryset = selectors.visible_posts(self.request.user.pk)
        if lock:
            queryset = queryset.select_for_update()
        post = generics.get_object_or_404(queryset, pk=self.kwargs["post_id"])
        if owner_only and post.author_id != self.request.user.pk:
            raise PermissionDenied()
        return post


class PostListView(PostsAPI):
    serializer_class = PostSerializer
    pagination_class = PostsPagination
    parser_classes = [JSONParser, MultiPartParser]

    @extend_schema(responses=PostSerializer(many=True))
    def get(self, request):
        queryset = selectors.visible_posts(request.user.pk).prefetch_related("images", "hashtags")
        return self.render_page(queryset)

    @extend_schema(
        request={"application/json": CaptionSerializer, "multipart/form-data": PostCreateSerializer},
        responses={201: PostResponse},
    )
    @transaction.atomic
    def post(self, request):
        serializer = PostCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = services.create_post(request.user, **serializer.validated_data)
        return self.render_data(post, PostSerializer, status.HTTP_201_CREATED)


class UserPostListView(PostsAPI):
    serializer_class = PostSerializer
    pagination_class = PostsPagination

    @extend_schema(responses=PostSerializer(many=True))
    def get(self, request, user_id):
        generics.get_object_or_404(selectors.visible_users(request.user.pk), pk=user_id)
        queryset = (
            selectors.visible_posts(request.user.pk)
            .filter(author_id=user_id)
            .prefetch_related("images", "hashtags")
        )
        return self.render_page(queryset)


class PostDetailView(PostsAPI):
    serializer_class = PostSerializer

    @extend_schema(responses=PostResponse)
    def get(self, request, post_id):
        return self.render_data(self.get_post(), PostSerializer)

    @extend_schema(request=CaptionSerializer, responses=PostResponse)
    @transaction.atomic
    def patch(self, request, post_id):
        post = self.get_post(lock=True, owner_only=True)
        serializer = CaptionSerializer(post, data=request.data)
        serializer.is_valid(raise_exception=True)
        caption = serializer.validated_data["caption"]
        if post.caption != caption:
            post.caption = caption
            post.save(update_fields=("caption", "updated_at"))
        return self.render_data(post, PostSerializer)

    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request, post_id):
        self.get_post(lock=True, owner_only=True).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostImageView(PostsAPI):
    serializer_class = ImageSerializer
    parser_classes = [MultiPartParser]

    @extend_schema(request=ImageUploadSerializer, responses={201: ImageResponse})
    @transaction.atomic
    def post(self, request, post_id):
        post = self.get_post(lock=True, owner_only=True)
        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        image = services.add_image(post, serializer.validated_data["image"])
        return self.render_data(image, ImageSerializer, status.HTTP_201_CREATED)


class PostImageMediaView(PostsAPI):
    @extend_schema(responses={(200, "image/jpeg"): OpenApiTypes.BINARY, (200, "image/png"): OpenApiTypes.BINARY})
    def get(self, request, post_id, image_id):
        post = self.get_post()
        image = generics.get_object_or_404(PostImage, post=post, pk=image_id)
        try:
            response = FileResponse(image.image.open("rb"))
        except FileNotFoundError:
            raise NotFound() from None
        response["Cache-Control"] = "private, no-store"
        return response


class PostLikeView(PostsAPI):
    serializer_class = LikeSerializer

    @extend_schema(request=None, responses={200: LikeResponse, 201: LikeResponse})
    @transaction.atomic
    def post(self, request, post_id):
        like, created = services.like_post(self.get_post(lock=True), request.user)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return self.render_data(like, LikeSerializer, status_code)

    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request, post_id):
        post = self.get_post(lock=True)
        PostLike.objects.filter(post=post, user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostCommentsView(PostsAPI):
    serializer_class = CommentSerializer
    pagination_class = PostsPagination

    @extend_schema(responses=CommentSerializer(many=True))
    def get(self, request, post_id):
        return self.render_page(selectors.visible_comments(self.get_post(), request.user.pk))

    @extend_schema(request=CommentCreateSerializer, responses={201: CommentResponse})
    @transaction.atomic
    def post(self, request, post_id):
        post = self.get_post(lock=True)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = services.add_comment(post, request.user, serializer.validated_data["text"])
        return self.render_data(comment, CommentSerializer, status.HTTP_201_CREATED)


class CommentDetailView(PostsAPI):
    serializer_class = CommentSerializer

    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request, post_id, comment_id):
        post = self.get_post(lock=True)
        own_comment = post.comments.filter(pk=comment_id, author=request.user).first()
        if own_comment is not None:
            own_comment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        generics.get_object_or_404(selectors.visible_comments(post, request.user.pk), pk=comment_id)
        raise PermissionDenied()
