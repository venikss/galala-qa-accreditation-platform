from rest_framework import serializers
from .models import Notification,NotificationPreference

class PasswordChangeSerializer(serializers.Serializer):
    current_password=serializers.CharField(trim_whitespace=False,max_length=1000)
    new_password=serializers.CharField(trim_whitespace=False,min_length=12,max_length=1000)
    confirm_password=serializers.CharField(trim_whitespace=False,max_length=1000)
    def validate(self,attrs):
        if attrs['new_password']!=attrs['confirm_password']:raise serializers.ValidationError({'confirm_password':'The passwords do not match.'})
        return attrs
class PasswordResetRequestSerializer(serializers.Serializer):
    email=serializers.EmailField()
class PasswordResetConfirmSerializer(serializers.Serializer):
    uid=serializers.CharField(max_length=100)
    token=serializers.CharField(max_length=200)
    new_password=serializers.CharField(trim_whitespace=False,min_length=12,max_length=1000)
    confirm_password=serializers.CharField(trim_whitespace=False,max_length=1000)
    def validate(self,attrs):
        if attrs['new_password']!=attrs['confirm_password']:raise serializers.ValidationError({'confirm_password':'The passwords do not match.'})
        return attrs
class AccountProfileSerializer(serializers.Serializer):
    first_name=serializers.CharField(max_length=150,allow_blank=True,required=False)
    last_name=serializers.CharField(max_length=150,allow_blank=True,required=False)
    def to_internal_value(self,data):
        if not isinstance(data,dict):raise serializers.ValidationError({'non_field_errors':['Expected an object of account fields.']})
        if set(data)-set(self.fields):raise serializers.ValidationError({'non_field_errors':['Only your first and last names can be changed here.']})
        return super().to_internal_value(data)
class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model=Notification
        fields=['id','kind','message','params','action_url','created_at','read_at']
        read_only_fields=fields
class PreferenceSerializer(serializers.ModelSerializer):
    due_soon_days=serializers.IntegerField(min_value=1,max_value=30)
    class Meta:
        model=NotificationPreference
        fields=['email_enabled','deadline_reminders','due_soon_days','language']

class NotificationInboxSerializer(serializers.Serializer):
    unread_count=serializers.IntegerField()
    results=NotificationSerializer(many=True)

class AdministratorRoleSerializer(serializers.Serializer):
    is_staff=serializers.BooleanField()
