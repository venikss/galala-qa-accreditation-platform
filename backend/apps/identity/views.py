from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status,viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema,OpenApiTypes
from .accounts import change_password,request_password_reset,confirm_password_reset
from .models import NotificationPreference
from .notifications import visible_notifications
from .serializers import AccountProfileSerializer,PasswordChangeSerializer,PasswordResetRequestSerializer,PasswordResetConfirmSerializer,NotificationSerializer,PreferenceSerializer,NotificationInboxSerializer

class RecoveryThrottle(SimpleRateThrottle):
    scope='account_recovery'
    rate='5/hour'
    def get_cache_key(self,request,view):return self.cache_format%{'scope':self.scope,'ident':self.get_ident(request)}
class ProfileView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        from backend.api.views import user_payload
        return Response(user_payload(request.user))
    @extend_schema(request=AccountProfileSerializer,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self,request):
        serializer=AccountProfileSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        user=get_user_model().objects.select_for_update().get(pk=request.user.pk)
        for field,value in serializer.validated_data.items():setattr(user,field,value)
        if serializer.validated_data:user.save(update_fields=list(serializer.validated_data))
        from backend.api.views import user_payload
        from backend.apps.studies.services import audit
        audit(user,'auth.profile_updated',user)
        return Response(user_payload(user))
class PasswordChangeView(APIView):
    @extend_schema(request=PasswordChangeSerializer,responses={204:None})
    def post(self,request):
        serializer=PasswordChangeSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        data=serializer.validated_data;change_password(request,data['current_password'],data['new_password']);return Response(status=204)
@method_decorator(csrf_protect,name='dispatch')
class PasswordResetRequestView(APIView):
    permission_classes=[AllowAny]
    throttle_classes=[RecoveryThrottle]
    @extend_schema(request=PasswordResetRequestSerializer,responses={202:OpenApiTypes.OBJECT})
    def post(self,request):
        serializer=PasswordResetRequestSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data['email'])
        return Response({'detail':'If an active account matches this email address, password reset instructions will be sent.'},status=202)
@method_decorator(csrf_protect,name='dispatch')
class PasswordResetConfirmView(APIView):
    permission_classes=[AllowAny]
    throttle_classes=[RecoveryThrottle]
    @extend_schema(request=PasswordResetConfirmSerializer,responses={204:None})
    def post(self,request):
        serializer=PasswordResetConfirmSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        data=serializer.validated_data;confirm_password_reset(data['uid'],data['token'],data['new_password']);return Response(status=204)
class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=NotificationSerializer
    def get_queryset(self):
        if getattr(self,'swagger_fake_view',False):
            from .models import Notification
            return Notification.objects.none()
        return visible_notifications(self.request.user).order_by('-created_at')
    @extend_schema(responses=NotificationInboxSerializer)
    def list(self,request,*args,**kwargs):
        qs=self.get_queryset();return Response({'unread_count':qs.filter(read_at__isnull=True).count(),'results':self.get_serializer(qs[:100],many=True).data})
    @extend_schema(request=None,responses=NotificationSerializer)
    @action(detail=True,methods=['post'])
    def read(self,request,pk=None):
        obj=self.get_object();type(obj).objects.filter(pk=obj.pk,read_at__isnull=True).update(read_at=timezone.now());obj.refresh_from_db();return Response(self.get_serializer(obj).data)
    @extend_schema(request=None,responses=OpenApiTypes.OBJECT)
    @action(detail=False,methods=['post'],url_path='read-all')
    def read_all(self,request):return Response({'updated':self.get_queryset().filter(read_at__isnull=True).update(read_at=timezone.now())})
class PreferenceView(APIView):
    @extend_schema(responses=PreferenceSerializer)
    def get(self,request):
        obj,_=NotificationPreference.objects.get_or_create(user=request.user);return Response(PreferenceSerializer(obj).data)
    @extend_schema(request=PreferenceSerializer,responses=PreferenceSerializer)
    def patch(self,request):
        obj,_=NotificationPreference.objects.get_or_create(user=request.user);serializer=PreferenceSerializer(obj,data=request.data,partial=True);serializer.is_valid(raise_exception=True);serializer.save();return Response(serializer.data)
