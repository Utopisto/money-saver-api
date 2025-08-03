from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

# Create your views here.

class PublicView(APIView):
    permission_classes = (AllowAny, )
    def get(self, request):
        return Response("Hello from public view")

class PrivateView(APIView):
    permission_classes = (IsAuthenticated, )
    def get(self, request):
        return Response("Hello from PRIVATE view")
