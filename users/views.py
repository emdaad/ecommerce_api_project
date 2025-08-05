from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .utils import generate_otp, send_otp_email
from .models import OTP, CustomUser
from .serializers import SignupSerializer
from django.utils import timezone
from datetime import timedelta

from django.contrib.auth import get_user_model

User = get_user_model()
from rest_framework_simplejwt.tokens import RefreshToken

class SignupView(APIView):
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save() 

           
            otp_code = generate_otp()
            OTP.objects.create(user=user, code=otp_code)

            
            send_otp_email(user.email, otp_code)

            return Response({"message": "User registered. OTP sent to email."},
                            status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class VerifyOTPView(APIView):
    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")

        if not email or not otp:
            return Response({"error": "Email and OTP are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = CustomUser.objects.get(email=email)
            otp_record = OTP.objects.filter(user=user, code=otp).last()

            if otp_record is None:
                return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)

            # Optional: OTP expiry check (e.g., 10 minutes)
            if timezone.now() - otp_record.created_at > timedelta(minutes=10):
                return Response({"error": "OTP expired"}, status=status.HTTP_400_BAD_REQUEST)

            user.is_active = True
            user.is_verified = True
            user.save()
            otp_record.delete()  # optional: cleanup OTPs

            return Response({"message": "OTP verified. Account activated."}, status=status.HTTP_200_OK)

        except CustomUser.DoesNotExist:
            return Response({"error": "User does not exist"}, status=status.HTTP_404_NOT_FOUND)